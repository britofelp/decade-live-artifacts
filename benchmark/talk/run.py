"""Runs the conversations on the five engines.

    python3 -m benchmark.talk.run prepare  --stores DIR                 # copy or build the stores
    python3 -m benchmark.talk.run estimate --stores DIR                 # dry run on fakes, then US$
    python3 -m benchmark.talk.run pilot --stores DIR --name NAME --max-calls N --max-cost US$
    python3 -m benchmark.talk.run run --stores DIR --name NAME --runs 1 --max-calls N --max-cost US$
    python3 -m benchmark.talk.run pages --name NAME                     # the readable pages

`pilot` plays four cases of a campaign first. The same campaign's `run` finds them done.

A campaign is one name: its code version, its limits and its cases are fixed when it starts. The
same command goes on where it stopped: finished cases are kept, and the calls of an unfinished one
are replayed. A run starts cold: nothing an engine keeps goes from one run, case or person to another.
`run` asks the model only with --model claude. Everything goes under
outputs/benchmark-conversations/, which git ignores.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import hashlib
import io
import json
import multiprocessing
import os
import random
import tempfile
from typing import Any, NamedTuple

from cashflow import paths, rebuild

from benchmark.adapters._shared import client
from benchmark.conversations import cases
from benchmark.conversations.contract import Turn, problems
from benchmark.paid import LimitReached
from benchmark.run import frozen_code
from benchmark.talk import ai, costs, ours, pages, pipeline
from benchmark.talk.base import Capped, Json, lay
from benchmark.talk.fake import FakeTalk

ENGINES: dict[str, Any] = {
    e.name: e
    for e in (ours.ENGINE, ai.Regenerate, ai.AiCode, pipeline.ResolveOnce, pipeline.RulesOnly)
}
OUT = os.path.join(paths.HERE.outputs, "benchmark-conversations")
# one case per property, with every kind, both invented people and a given one
PILOT = (
    "d12-wordings-one-payee",  # edge: four wordings
    "c14-stale-after-correction",  # sad: a question, a correction, the question again
    "f19-rent-then-a-yearly-rise",  # happy: a correction and two months
    "v04-real-history-bookshop",  # happy: real history
)
RESERVE = 0.05  # US$ kept for each person's call under way when the limit is near


class Blind(NamedTuple):
    """A case without its answers: all the runner and the engines get."""

    id: str
    turns: list[Json]  # do, user, today, conversation, text
    user: str
    today: str


def blind() -> list[Blind]:
    told = ("do", "user", "today", "conversation", "text")
    return [
        Blind(c.id, [{k: getattr(t, k) for k in told} for t in c.turns], c.user, c.today)
        for c in cases.load_all()
    ]


def fingerprint() -> str:
    return hashlib.sha256(json.dumps(blind(), sort_keys=True).encode()).hexdigest()


def write(path: str, value: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=1, sort_keys=True, default=str)
    os.replace(path + ".tmp", path)


def read(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def play(engine: Any, case: Blind, folder: str, run: int) -> list[Json]:
    """Every turn of one case -> the replies. A person is started just before their first turn, at
    the day the case opens, or at that turn's day if they come in later."""
    replies: list[Json] = []
    started: set[str] = set()
    for t in case.turns:
        turn = Turn(**t, export_dir=cases.export_dir(t["user"]), workdir=folder, run=run)
        if turn.user not in started:
            opens = case.today if turn.user == case.user else turn.today
            engine.reply(Turn(**{**turn.__dict__, "do": "start", "today": opens, "text": ""}))
            started.add(turn.user)
        got = engine.reply(turn)
        bad = problems(got, turn.do)
        if bad:
            raise RuntimeError("%s, %s: %s" % (engine.name, case.id, "; ".join(bad)))
        replies.append(got)
    engine.close(folder)
    return replies


def of_one_person(job: Json) -> Json:
    """All cases of one person, in rounds: one case on every engine, in a drawn order, then the
    next. It runs in a process of its own, since what may never be sent is kept per process."""
    known = {c.id: c for c in blind()}
    transport = FakeTalk() if job["model"] == "fake" else client("claude")
    capped = Capped(job["budget"], job["max_calls"], job["max_cost"], transport)
    engines = {
        name: ENGINES[name](job["stores"], capped if ENGINES[name].uses_model else None)
        for name in job["engines"]
    }
    done = 0
    for run, mine in enumerate(job["runs"], 1):  # a later run only after the whole one before it
        for case in (known[i] for i in mine):
            order = sorted(engines)
            random.Random("%s/%d" % (case.id, run)).shuffle(order)  # noqa: S311 - a fair order
            for name in order:
                folder = os.path.join(job["folder"], "run-%d" % run, name, case.id)
                path = os.path.join(folder, "replies.json")
                if os.path.exists(path):
                    continue
                try:
                    write(path, play(engines[name], case, folder, run))
                except LimitReached as why:
                    return {"done": done, "stopped": str(why)}
                done += 1
    return {"done": done, "stopped": None}


def campaign(a: argparse.Namespace, some: list[Blind], folder: str, code: str) -> list[Json]:
    """Start or go on with a campaign -> what each person's process did."""
    fixed = {"code": code, "cases": fingerprint(), "model": a.model}
    if a.do != "pilot":  # a pilot has its own, lower limit; its calls count in the campaign's
        fixed.update(max_calls=a.max_calls, max_cost=a.max_cost)
    path = os.path.join(folder, "campaign.json")
    if os.path.exists(path):
        was = read(path)
        changed = [k for k, v in fixed.items() if was.get(k, v) != v]
        if changed:
            raise SystemExit("this campaign was started with another %s" % ", ".join(changed))
        fixed = {**was, **fixed}
    write(path, fixed)
    again = {c.id for c in cases.load_all() if c.property == a.more}
    people: dict[str, list[str]] = {}
    for c in some:
        people.setdefault(c.user, []).append(c.id)
    jobs = [
        {
            "stores": os.path.abspath(a.stores),
            "engines": a.engines,
            "runs": [mine] * a.runs + [[i for i in mine if i in again]] * a.more_runs,
            "model": a.model,
            "folder": folder,
            "budget": os.path.join(folder, "budget.json"),
            "max_calls": a.max_calls,
            "max_cost": a.max_cost - RESERVE * len(people),
        }
        for mine in people.values()
    ]
    if a.workers == 1:
        return [of_one_person(j) for j in jobs]
    with concurrent.futures.ProcessPoolExecutor(
        min(a.workers, len(jobs)), multiprocessing.get_context("spawn")
    ) as pool:
        return list(pool.map(of_one_person, jobs))


def number(user: str) -> int:
    return int(user[1:]) if user[1:].isdigit() else 1


def prepare(a: argparse.Namespace, some: list[Blind]) -> dict[str, tuple[int, float]]:
    """One store per person, with every month read and every payee decided -> calls and US$ of the
    stores that had to be built. The three given people are copied from the project's own runs."""
    need = {}
    for user in sorted({t["user"] for c in some for t in c.turns}):
        target = os.path.join(a.stores, user, "store.sqlite")
        if os.path.exists(target):
            continue
        if user[1:].isdigit():
            lay(paths.Folders(a.main, "").main(number(user)), target)
            continue
        # kept, so a build that stopped goes on from the payees already decided
        root = os.path.join(a.stores, user, "build-" + a.model)
        os.makedirs(os.path.join(root, "storage", "main"), exist_ok=True)
        asked = client("claude") if a.model == "claude" else FakeTalk()
        limited = rebuild.Limited(asked, a.max_calls)
        told = io.StringIO()
        with contextlib.redirect_stdout(told):
            failed = rebuild.rebuild(
                paths.under(root), 1, ["--export-dir", cases.export_dir(user)], limited
            )
        if failed:
            raise SystemExit("the store of %s stopped: %s" % (user, told.getvalue()[-500:]))
        lay(paths.under(root).main(1), target)
        need[user] = sum(asked.stats["calls"].values()), round(asked.stats["cost_usd"], 4)
    return need


Need = dict[tuple[str, str], tuple[int, float]]  # (engine, case) -> calls and US$ of one run


def dry(a: argparse.Namespace, some: list[Blind]) -> Need:
    """Play every case once on fakes -> what the real one would need. A run starts cold, so each run
    needs the same."""
    once = {"do": "dry", "runs": 1, "more_runs": 0, "model": "fake"}
    fake = argparse.Namespace(**{**vars(a), **once, "max_calls": 10**6, "max_cost": 10.0**6})
    need = {}
    with tempfile.TemporaryDirectory(prefix="conversation-dry-") as folder:
        for did in campaign(fake, some, folder, "dry"):
            if did["stopped"]:
                raise SystemExit(did["stopped"])
        for name in a.engines:
            for _, case, replies in pages.results(folder, name):
                use = [r["usage"] for r in replies]
                need[name, case] = sum(u["calls"] for u in use), sum(u["cost_usd"] for u in use)
    return need


def show(title: str, need: Need, times: dict[str, int]) -> tuple[int, float]:
    """Print an estimate; times: how often each case is run -> (calls, US$)."""
    prop = {c.id: c.property for c in cases.load_all()}
    print("%s, without retries:" % title)
    print("%-13s" % "" + "".join("%20s" % p for p in (*cases.PROPERTIES, "all", "hours")))
    total = [0, 0.0]
    for name in dict.fromkeys(e for e, _ in need):
        cells = []
        for wanted in (*((p,) for p in cases.PROPERTIES), cases.PROPERTIES):
            some = [
                (x, times.get(c, 0))
                for (e, c), x in need.items()
                if e == name and prop[c] in wanted
            ]
            cells.append((sum(x[0] * n for x, n in some), sum(x[1] * n for x, n in some)))
        whole = cells[-1]
        total = [total[0] + whole[0], total[1] + whole[1]]
        said = "".join("%20s" % ("%d, US$%.2f" % c) for c in cells)
        print("%-13s%s%20.1f" % (name, said, whole[0] * costs.EACH[name] / 3600))
    print("Together: %d calls, US$%.2f\n" % (total[0], total[1]))
    return int(total[0]), total[1]


def often(
    some: list[Blind], runs: int, more: str | None = None, more_runs: int = 0
) -> dict[str, int]:
    prop = {c.id: c.property for c in cases.load_all()}
    return {c.id: runs + more_runs * (prop[c.id] == more) for c in some}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="The conversation benchmark")
    ap.add_argument("do", choices=("prepare", "estimate", "pilot", "run", "pages"))
    ap.add_argument("--stores", default=os.path.join(OUT, "stores"))
    ap.add_argument(
        "--main", default=paths.HERE.storage, help="where the given people's stores are"
    )
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--name", default="dry")
    ap.add_argument("--engines", nargs="+", choices=list(ENGINES), default=list(ENGINES))
    ap.add_argument("--cases", nargs="+", help="only these, by id")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--more", choices=cases.PROPERTIES, help="a property to run more often")
    ap.add_argument("--more-runs", type=int, default=0, help="how many runs more, after --runs")
    ap.add_argument("--workers", type=int, default=4, help="people side by side")
    ap.add_argument("--model", choices=("fake", "claude"), default="fake")
    ap.add_argument("--max-calls", type=int, default=0)
    ap.add_argument("--max-cost", type=float, default=0.0)
    a = ap.parse_args(argv)
    if bool(a.more) != bool(a.more_runs):
        ap.error("--more and --more-runs go together")
    some = [c for c in blind() if not a.cases or c.id in a.cases]
    if a.do == "prepare":
        if a.model == "fake":
            print("On fakes: stores for a dry run only, never for a campaign.")
        print("Calls and US$ of the stores built: %s" % (prepare(a, some) or 0))
        return 0
    if a.do == "estimate":
        need = dry(a, some)
        show("Pilot, %d cases" % len(PILOT), need, {c: 1 for c in PILOT})
        show("One run, %d cases" % len(some), need, often(some, 1))
        show("One run and two more of determinism", need, often(some, 1, "determinism", 2))
        show("Three runs", need, often(some, 3))
        return 0
    if a.do == "pilot":
        some, a.runs, a.more, a.more_runs = [c for c in some if c.id in PILOT], 1, None, 0
    folder = os.path.join(a.out, a.name)
    if a.do == "pages":
        print("\n".join(pages.write_all(folder, cases.load_all())))
        return 0
    if a.max_calls <= 0 or a.max_cost <= 0:
        ap.error("a run needs --max-calls and --max-cost")
    if a.model == "claude" and any(
        not os.path.exists(os.path.join(a.stores, t["user"], "store.sqlite"))
        for c in some
        for t in c.turns
    ):
        ap.error("prepare the stores first")
    code = "fake"
    if a.model == "claude":
        code = frozen_code()
        calls, dollars = show("Estimate", dry(a, some), often(some, a.runs, a.more, a.more_runs))
        if calls > a.max_calls or dollars > a.max_cost:
            print("STOPPED before any call: the estimate is above the limit of this campaign.")
            return 3
    done = campaign(a, some, folder, code)
    for x in done:
        print("%d cases done%s" % (x["done"], "; stopped: " + x["stopped"] if x["stopped"] else ""))
    return 3 if any(x["stopped"] for x in done) else 0


if __name__ == "__main__":
    raise SystemExit(main())

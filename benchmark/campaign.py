"""The paid benchmark: every engine over the approved design, in rounds.

    BENCHMARK_DATA=... BENCHMARK_BUDGET=... python3 benchmark/campaign.py --out <outputs/benchmark> [--pilot]

A round is one case in one run, for every engine at once. The next round starts when all have
finished, so if a limit is reached every engine has been asked the same cases. The order of the
cases was drawn once, by a fixed seed. The same command continues where it stopped. A finished
result, good or bad, is never run again.

It stops at MAX_CALLS or MAX_COST, when the model cannot be reached, or when the project's shared
budget file holds fewer calls than were made here.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import random
import subprocess
import sys
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import paid  # noqa: E402
from benchmark.cases import load_all  # noqa: E402

MAX_CALLS, MAX_COST = 480, 8.0  # approved by the owner on 2026-12-15, for the whole benchmark
PILOT = ("a11-u2-correction-holds", "b02-easy-same-input")  # every kind of step, both kinds of user
MAIN = (
    ("regenerate", "claude"),
    ("ai_code", "claude"),
    ("resolve_once", "claude"),
    ("ours", "claude"),
    ("rules_only", "none"),
)
SONNET = (("regenerate", "claude:sonnet"), ("ai_code", "claude:sonnet"))
Round = tuple[str, int, tuple[tuple[str, str], ...]]


def rounds(pilot: bool) -> list[Round]:
    """(case, run, engines), in order: the pilot, the rest of run 1, the invented users' months
    again in runs 2 and 3, and those months once with the AI engines on Sonnet."""
    names = [case["id"] for case in load_all()]
    random.Random(20261215).shuffle(names)  # noqa: S311 - an order, not a secret
    names = [*PILOT, *(n for n in names if n not in PILOT)]
    if pilot:
        return [(n, 1, MAIN) for n in PILOT]
    months = [n for n in names if n[0] == "b"]
    again = [(n, r, MAIN[:4]) for r in (2, 3) for n in months]
    return [(n, 1, MAIN) for n in names] + again + [(n, 1, SONNET) for n in months]


def base(out: str, engine: str, model: str, run: int) -> str:
    return os.path.join(out, engine, model.replace(":", "-"), "run-%d" % run)


def finished(out: str, engine: str, model: str, case: str, run: int) -> dict[str, Any] | None:
    path = os.path.join(base(out, engine, model, run), "results", case + ".json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        made: dict[str, Any] = json.load(handle)
    return made


def spent(out: str) -> dict[str, Any]:
    folders = glob.glob(os.path.join(out, "*", "claude*", "run-*", "steps", "*", "calls"))
    return paid.total([r for f in folders for r in paid.records(f)])


def shared_calls() -> int:
    with open(os.environ["BENCHMARK_BUDGET"], encoding="utf-8") as handle:
        return int(json.load(handle)["calls"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--pilot", action="store_true")
    args = parser.parse_args()
    plan = rounds(args.pilot)
    offset = shared_calls() - spent(args.out)["calls"]
    for number, (case, run, engines) in enumerate(plan, 1):
        todo = [
            (e, m)
            for e, m in engines
            if (finished(args.out, e, m, case, run) or {"status": "not_run"})["status"] == "not_run"
        ]
        if not todo:
            continue
        so_far = spent(args.out)
        paying = sum(m != "none" for _, m in todo) or 1
        calls, cost = MAX_CALLS - so_far["calls"], MAX_COST - so_far["cost_usd"]
        limits = ["--max-calls", str(calls // paying), "--max-cost", "%.4f" % (cost / paying)]
        command = [sys.executable, os.path.join(HERE, "run.py"), "--only-run", str(run)]
        command += ["--out", args.out, "--case", case, *limits]
        working = [
            subprocess.Popen(  # noqa: S603 - fixed arguments
                [*command, "--engine", e, "--model", m],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
            )
            for e, m in todo
        ]
        noise = [w.communicate()[1] for w in working]
        crashed = [(e, n[-600:]) for (e, _), w, n in zip(todo, working, noise) if w.returncode]
        made = {e: finished(args.out, e, m, case, run) or {"status": "?"} for e, m in todo}
        now = spent(args.out)
        states = ", ".join("%s %s" % (e, r["status"]) for e, r in made.items())
        line = "%d/%d %s run %d: %s | %d calls US$%.3f"
        print(
            line % (number, len(plan), case, run, states, now["calls"], now["cost_usd"]), flush=True
        )
        for engine, result in made.items():
            if result["status"] != "ok":
                print("    %s: %s" % (engine, result.get("why")), flush=True)
        lost = offset + now["calls"] - shared_calls()
        if lost > 0:
            print("STOPPED: the shared budget file is missing %d calls" % lost)
            return 1
        if crashed:
            print("STOPPED: the runner crashed: %s" % crashed)
            return 1
        if any(r["status"] == "not_run" for r in made.values()):
            print("STOPPED: a limit was reached, or the model could not be")
            return 1
    print("DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())

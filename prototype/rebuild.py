"""Rebuild every cut and report of the main stores after a change to the ledger.

    uv run prototype/rebuild.py --limit 4                  count the calls, change nothing
    uv run prototype/rebuild.py --limit 4 --model claude   back up, count, then rebuild

The count comes first, always: the whole rebuild runs on a throwaway copy with a client that
answers nothing and notes what it is asked. Stored decisions and cached paragraphs are reused,
because run.py asks only for what the store does not have. If the count is over --limit, it stops
there. The limit also holds during the rebuild: a paragraph that fails its number check is asked
again once, and that second call counts too.
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
from typing import cast

import run
from llm import BudgetExceeded, ClaudeCodeClient, Client, FakeClient, PartialReply

CHECKS = "corrections-check"  # the reports quote it, so a copy without it would count wrong
BUDGET = "model_budget.json"
ATTEMPTS = 2  # judgment.ask and report.prose ask at most twice


class Counting(Client):
    """Answers nothing and keeps each different question, so a second attempt is not counted."""

    gives_up = False

    def __init__(self) -> None:
        super().__init__()
        self.asked: dict[str, str] = {}

    def _send(self, model: str, system: str, prompt: str) -> PartialReply:
        self.asked[model + "\n" + system + "\n" + prompt] = model
        return {"error": "counting only"}


class Limited(Client):
    """Passes calls on to another client until the limit, then raises BudgetExceeded."""

    def __init__(self, inner: Client, limit: int) -> None:
        super().__init__()
        self.inner, self.limit, self.made = inner, limit, 0

    def _before(self) -> None:
        if self.made >= self.limit:
            raise BudgetExceeded("the limit of %d calls is reached" % self.limit)

    def _send(self, model: str, system: str, prompt: str) -> PartialReply:
        reply = self.inner.call(model, system, prompt)
        self.made += 1
        return cast(PartialReply, reply)


def copy_runs(src: str, dst: str, users: list[int]) -> None:
    """Copy the users' folders and what their reports read. Stores go through SQLite's own backup,
    which is safe while a page has them open."""
    names = ["u%d" % n for n in users] + [CHECKS, BUDGET]
    for name in names:
        path = os.path.join(src, name)
        if os.path.isdir(path):
            shutil.copytree(
                path, os.path.join(dst, name), ignore=shutil.ignore_patterns("*.sqlite*")
            )
        elif os.path.exists(path):
            shutil.copy2(path, os.path.join(dst, name))
        for folder, _, files in os.walk(path):
            for f in files:
                if f.endswith(".sqlite"):
                    store = os.path.join(folder, f)
                    copy_store(store, os.path.join(dst, os.path.relpath(store, src)))


def copy_store(src: str, dst: str) -> None:
    with (
        contextlib.closing(sqlite3.connect(src)) as a,
        contextlib.closing(sqlite3.connect(dst)) as b,
    ):
        a.execute("PRAGMA query_only=1")
        a.backup(b)


def counts(root: str, user: int) -> dict[str, int]:
    """Rows of the tables a rebuild must not grow unless the model was asked."""
    store = os.path.join(root, "u%d" % user, "store.sqlite")
    with contextlib.closing(sqlite3.connect(store)) as c:
        return {
            t: int(c.execute("SELECT COUNT(*) FROM " + t).fetchone()[0])  # noqa: S608 - fixed names
            for t in ("decisions", "llm_calls")
        }


def rebuild(root: str, user: int, source: list[str], client: Client) -> int:
    """Every cut, then the report of the last one. -> the exit code of run.py."""
    base = ["--user", str(user), "--runs-root", root, *source]
    code = int(run.main([*base, "--all-cuts"], client))
    if code and not (code == 4 and not client.gives_up):  # 4: not judged, as when only counting
        return code
    with contextlib.closing(sqlite3.connect(os.path.join(root, "u%d" % user, "store.sqlite"))) as c:
        last = str(c.execute("SELECT MAX(cut) FROM sync_log").fetchone()[0])
    return int(run.main([*base, "--report", "--cut", last], client))


def count_calls(runs: str, users: list[int], source: list[str]) -> dict[int, dict[str, int]]:
    """{user: {model: calls needed}}, from a full rebuild of a throwaway copy."""
    out: dict[int, dict[str, int]] = {}
    with tempfile.TemporaryDirectory(prefix="decade-rebuild-") as tmp:
        copy_runs(runs, tmp, users)
        for n in users:
            client, quiet = Counting(), io.StringIO()
            with contextlib.redirect_stdout(quiet):
                code = rebuild(tmp, n, source, client)
            if code:
                raise SystemExit("the trial run of U%d failed:\n%s" % (n, quiet.getvalue()[-2000:]))
            models = list(client.asked.values())
            out[n] = {m: models.count(m) for m in sorted(set(models))}
            if any("\nItems:\n" in q for q in client.asked):  # judgment.ask, not a paragraph
                print(
                    "U%d has payees no stored decision covers: a first answer the model is unsure "
                    "of goes to a second model, so its count is a minimum." % n
                )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Count, then rebuild the main stores and reports")
    ap.add_argument("--limit", type=int, required=True, help="the most model calls allowed")
    ap.add_argument("--model", help="claude or fake:<fixture.json>; leave out to only count")
    ap.add_argument("--users", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--runs-root", default=os.path.join(run.ROOT, "runs"))
    ap.add_argument("--data-root", default=os.path.join(run.ROOT, "data", "openfinance"))
    ap.add_argument("--export-dir", help="as in run.py, for one user")
    args = ap.parse_args(argv)
    if args.model and args.model != "claude" and not args.model.startswith("fake:"):
        ap.error("--model is claude or fake:<fixture>")
    runs, users = os.path.abspath(args.runs_root), list(args.users)
    for n in users:
        if not os.path.exists(os.path.join(runs, "u%d" % n, "store.sqlite")):
            ap.error("no store for user %d under %s" % (n, runs))
    source = ["--data-root", args.data_root]
    source += ["--export-dir", args.export_dir] if args.export_dir else []

    if args.model:
        backup = os.path.join(
            runs, "backup-" + datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S-%f")
        )
        os.makedirs(backup)
        copy_runs(runs, backup, users)
        print("Backup: %s" % backup)

    need = count_calls(runs, users, source)
    for n, by in need.items():
        each = ", ".join("%s %d" % kv for kv in by.items())
        print("U%d needs %d model calls%s" % (n, sum(by.values()), " (%s)" % each if by else ""))
    total = sum(sum(by.values()) for by in need.values())
    print(
        "Model calls needed: %d; at most %d if every first reply is refused. Limit: %d."
        % (total, ATTEMPTS * total, args.limit)
    )
    if total > args.limit:
        print(
            "STOPPED before any call: the rebuild needs more than the limit. Nothing was changed."
        )
        return 3
    if not args.model:
        print("Only counted: no call made, nothing changed. Add --model claude to rebuild.")
        return 0

    inner: Client
    if args.model == "claude":
        budget = os.path.join(runs, BUDGET)
        inner = ClaudeCodeClient(budget)
        spent = 0
        if os.path.exists(budget):
            with open(budget, encoding="utf-8") as f:
                spent = int(json.load(f)["calls"])
        if total > inner.max_calls - spent:
            print(
                "STOPPED before any call: the project's own cap of %d calls has %d left."
                % (inner.max_calls, inner.max_calls - spent)
            )
            return 3
    else:
        inner = FakeClient(args.model[5:])
    client = Limited(inner, args.limit)
    for n in users:
        old, made = counts(runs, n), client.made
        code = rebuild(runs, n, source, client)
        if code:
            print("U%d stopped after %d calls; run it again to go on." % (n, client.made))
            return code
        new = counts(runs, n)
        with open(os.path.join(runs, "u%d" % n, "report", "runs.jsonl"), encoding="utf-8") as f:
            paragraphs = json.loads(f.readlines()[-1])["paragraphs"]
        print(
            "U%d rebuilt: %d calls; decisions %d -> %d; paragraphs without a model text: %s"
            % (
                n,
                client.made - made,
                old["decisions"],
                new["decisions"],
                ", ".join(s for s, why in paragraphs.items() if why.startswith("template"))
                or "none",
            )
        )
    print("Done: %d model calls, US$%.4f" % (client.made, client.stats["cost_usd"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Rebuild every cut and report of the main stores after a change to the ledger.

    python3 -m cashflow.rebuild --limit 4                  count the calls, change nothing
    python3 -m cashflow.rebuild --limit 4 --model claude   back up, count, then rebuild

The count comes first, always: the whole rebuild runs on a throwaway copy with a client that
answers nothing and notes what it is asked. Stored decisions and cached paragraphs are reused,
because cli.py asks only for what the store does not have. If the count is over --limit, it stops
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

from cashflow import cli as run
from cashflow import paths
from cashflow.llm import BudgetExceeded, ClaudeCodeClient, Client, FakeClient, PartialReply
from cashflow.paths import Folders

CHECKS = "corrections-check"  # the reports quote it, so a copy without it would count wrong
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


def copy_runs(src: Folders, dst: Folders, users: list[int]) -> None:
    """Copy the users' files and what their reports read. Stores go through SQLite's own backup,
    which is safe while a page has them open."""
    files = [(src.budget, dst.budget)]
    for n in users:
        files += [(src.main(n), dst.main(n)), (src.mock(n), dst.mock(n))]
    for name in [os.path.basename(src.output(n)) for n in users] + [CHECKS]:
        for folder, _, names in os.walk(os.path.join(src.outputs, name)):
            to = os.path.join(dst.outputs, os.path.relpath(folder, src.outputs))
            files += [(os.path.join(folder, f), os.path.join(to, f)) for f in names]
    for a, b in files:
        if not os.path.exists(a):
            continue
        os.makedirs(os.path.dirname(b), exist_ok=True)
        if a.endswith(".sqlite"):
            copy_store(a, b)
        else:
            shutil.copy2(a, b)


def copy_store(src: str, dst: str) -> None:
    with (
        contextlib.closing(sqlite3.connect(src)) as a,
        contextlib.closing(sqlite3.connect(dst)) as b,
    ):
        a.execute("PRAGMA query_only=1")
        a.backup(b)


def counts(folders: Folders, user: int) -> dict[str, int]:
    """Rows of the tables a rebuild must not grow unless the model was asked."""
    with contextlib.closing(sqlite3.connect(folders.main(user))) as c:
        return {
            t: int(c.execute("SELECT COUNT(*) FROM " + t).fetchone()[0])  # noqa: S608 - fixed names
            for t in ("decisions", "llm_calls")
        }


def rebuild(folders: Folders, user: int, source: list[str], client: Client) -> int:
    """Every cut, then the report of the last one. -> the exit code of cli.py."""
    base = [
        "--user",
        str(user),
        "--storage",
        folders.storage,
        "--outputs",
        folders.outputs,
        *source,
    ]
    store = folders.main(user)
    code = int(run.main([*base, "--all-cuts"], client, store))
    if code and not (code == 4 and not client.gives_up):  # 4: not judged, as when only counting
        return code
    with contextlib.closing(sqlite3.connect(store)) as c:
        last = str(c.execute("SELECT MAX(cut) FROM sync_log").fetchone()[0])
    return int(run.main([*base, "--report", "--cut", last], client, store))


def count_calls(folders: Folders, users: list[int], source: list[str]) -> dict[int, dict[str, int]]:
    """{user: {model: calls needed}}, from a full rebuild of a throwaway copy."""
    out: dict[int, dict[str, int]] = {}
    with tempfile.TemporaryDirectory(prefix="decade-rebuild-") as tmp:
        copy = paths.under(tmp)
        copy_runs(folders, copy, users)
        for n in users:
            client, quiet = Counting(), io.StringIO()
            with contextlib.redirect_stdout(quiet):
                code = rebuild(copy, n, source, client)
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
    paths.add_options(ap)
    ap.add_argument("--data-root", default=paths.DATA)
    ap.add_argument("--export-dir", help="as in cli.py, for one user")
    args = ap.parse_args(argv)
    if args.model and args.model != "claude" and not args.model.startswith("fake:"):
        ap.error("--model is claude or fake:<fixture>")
    folders, users = paths.chosen(args), list(args.users)
    for n in users:
        if not os.path.exists(folders.main(n)):
            ap.error("no store for user %d: %s" % (n, folders.main(n)))
    source = ["--data-root", args.data_root]
    source += ["--export-dir", args.export_dir] if args.export_dir else []

    if args.model:
        backup = os.path.join(
            folders.storage, "backup-" + datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S-%f")
        )
        os.makedirs(backup)
        copy_runs(folders, paths.under(backup), users)
        print("Backup: %s" % backup)

    need = count_calls(folders, users, source)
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
        budget = folders.budget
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
        old, made = counts(folders, n), client.made
        code = rebuild(folders, n, source, client)
        if code:
            print("U%d stopped after %d calls; run it again to go on." % (n, client.made))
            return code
        new = counts(folders, n)
        with open(os.path.join(folders.output(n), "report", "runs.jsonl"), encoding="utf-8") as f:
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
    for n in users:
        if os.path.exists(folders.work(n)):
            print("%s comes from the store before this rebuild: move it away." % folders.work(n))
    print("Done: %d model calls, US$%.4f" % (client.made, client.stats["cost_usd"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

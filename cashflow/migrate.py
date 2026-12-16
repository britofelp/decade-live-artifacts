"""Moves a checkout from the old runs/ folder to storage/ and outputs/ (paths.py).

    python3 -m cashflow.migrate --dry-run                   say what would be copied, change nothing
    python3 -m cashflow.migrate                             copy it
    python3 -m cashflow.migrate --rebuilt <other runs/>     take u<N>/ from a copy rebuild.py ran on

Stop the page first. It only copies: every copy is compared with its original by SHA-256, nothing
in runs/ is changed, and nothing is deleted or overwritten. A file already at its new place stays,
and is named if it differs. Run it again to go on after a stop.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys

from cashflow import paths
from cashflow.paths import Folders

LEFT = re.compile(r"u1-increment1|backup-.*")  # old copies: they stay in runs/
USER = re.compile(r"u(\d+)")


def digest(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def new_place(name: str, to: Folders) -> str | None:
    """Where runs/<name> goes; None if it stays."""
    top, _, rest = name.partition(os.sep)
    if LEFT.fullmatch(top) or os.path.basename(name) in (".DS_Store", "model_budget.json.lock"):
        return None
    user = USER.fullmatch(top)
    if user and rest == "store.sqlite":
        return to.main(int(user.group(1)))
    if user and rest == "mock_counters.json":
        return to.mock(int(user.group(1)))
    if name == "model_budget.json":
        return to.budget
    if top == "ui":
        return os.path.join(to.page, rest)
    return os.path.join(to.outputs, name)


def files(runs: str, rebuilt: str | None) -> list[tuple[str, str]]:
    """(path, name inside runs/) of every file, with u<N>/ read from rebuilt if it is given."""
    out = []
    for root in [runs] + ([rebuilt] if rebuilt else []):
        for folder, _, names in os.walk(root):
            for n in names:
                path = os.path.join(folder, n)
                name = os.path.relpath(path, root)
                is_user = bool(USER.fullmatch(name.split(os.sep)[0]))
                if not rebuilt or is_user == (root == rebuilt):
                    out.append((path, name))
    return sorted(out, key=lambda f: f[1])


def copy(src: str, dst: str) -> None:
    before = digest(src)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    part = dst + ".part"
    shutil.copy2(src, part)
    if not digest(part) == before == digest(src):
        raise SystemExit("%s changed while it was copied: is the page still running?" % src)
    os.replace(part, dst)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Copy runs/ to storage/ and outputs/")
    ap.add_argument("--runs", default=os.path.join(paths.ROOT, "runs"))
    ap.add_argument("--rebuilt", help="another runs/ to take u<N>/ from")
    ap.add_argument("--dry-run", action="store_true")
    paths.add_options(ap)
    args = ap.parse_args(argv)
    to = paths.chosen(args)
    for d in filter(None, (args.runs, args.rebuilt)):
        if not os.path.isdir(d):
            ap.error("no such folder: " + d)
    found = files(args.runs, args.rebuilt)
    busy = [p for p, _ in found if p.endswith((".sqlite-journal", ".sqlite-wal", ".sqlite-shm"))]
    if busy:
        raise SystemExit("a store is in use, stop the page first: " + busy[0])

    done: dict[str, list[int]] = {}  # new folder -> [files to copy, bytes, already there]
    kept, left, mains = [], set(), []
    for path, name in found:
        dst = new_place(name, to)
        if dst is None:
            left.add(name.split(os.sep)[0])
            continue
        base = to.storage if dst.startswith(to.storage + os.sep) else to.outputs
        group = os.path.join(base, os.path.relpath(dst, base).split(os.sep)[0])
        count = done.setdefault(group, [0, 0, 0])
        if os.path.exists(dst):
            if digest(dst) == digest(path):
                count[2] += 1
            elif os.path.dirname(dst) == os.path.join(to.storage, "main"):
                mains.append(dst)
            else:
                kept.append((path, dst))
            continue
        count[0] += 1
        count[1] += os.path.getsize(path)
        if not args.dry_run:
            copy(path, dst)
    verb = "to copy" if args.dry_run else "copied"
    for group, (new, size, same) in sorted(done.items()):
        line = "%5d %s %7.1f MB, %d already there  %s"
        print(line % (new, verb, size / 1e6, same, os.path.relpath(group)))
    for name in sorted(left):
        print("stays in runs/: " + name)
    for dst in mains:
        print("not copied, the repository's own rebuilt store stays: " + dst)
    for path, dst in kept:
        print("DIFFERENT, the one already there was kept: %s (from %s)" % (dst, path))
    if args.dry_run:
        print("Dry run: nothing was changed.")
    else:
        print("Every copy has the hash of its original. %s is as it was." % args.runs)
    return 1 if kept else 0


if __name__ == "__main__":
    sys.exit(main())

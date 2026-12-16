"""Cases, answers, scoring and the contract are locked: results from two engines compare only if none of it moved.

python3 -m benchmark.conversations.lock          says what changed since the lock
python3 -m benchmark.conversations.lock --write  locks again; say why in LOCK-HISTORY.md
"""

from __future__ import annotations

import glob
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOCKED = (
    "*/[a-z][0-9]*.md",
    "answers*.json",
    "users/*/key.json",
    "users/*/export/*.json",
    "contract.py",
    "cases.py",
    "scoring.py",
)


def sums() -> dict[str, str]:
    found = {}
    for pattern in LOCKED:
        for path in glob.glob(os.path.join(HERE, pattern)):
            with open(path, "rb") as handle:
                found[os.path.relpath(path, HERE)] = hashlib.sha256(handle.read()).hexdigest()
    return found


def locked() -> dict[str, str]:
    with open(os.path.join(HERE, "LOCK"), encoding="utf-8") as handle:
        return {
            path: digest
            for digest, path in (line.split(None, 1) for line in handle.read().splitlines())
        }


def changes() -> list[str]:
    then, now = locked(), sums()
    return sorted(path for path in set(then) | set(now) if then.get(path) != now.get(path))


if __name__ == "__main__":
    if "--write" in sys.argv:
        with open(os.path.join(HERE, "LOCK"), "w", encoding="utf-8") as out:
            out.writelines("%s  %s\n" % (digest, path) for path, digest in sorted(sums().items()))
    print("\n".join(changes()) or "nothing changed since the lock")

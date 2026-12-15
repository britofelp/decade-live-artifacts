"""Locks the answers. LOCK holds a sha256 of every case, invented export, key and the schema, and of the provided
exports the key was computed from.

    python3 benchmark/lock.py          check, and print what changed
    python3 benchmark/lock.py --write  lock again after a deliberate change (say why in the commit)
"""

from __future__ import annotations

import glob
import hashlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark.data import DataMissing, provided_export

LOCK = os.path.join(HERE, "LOCK")
EXPORTS = ("accounts", "credit_cards", "credit_operations", "exchanges")


def digest(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def answers() -> dict[str, str]:
    found = ["case.schema.json"]
    for pattern in ("cases/*", "keys/*", "users/*/export/*"):
        found += [os.path.relpath(p, HERE) for p in glob.glob(os.path.join(HERE, pattern))]
    return {name: digest(os.path.join(HERE, name)) for name in sorted(found)}


def provided() -> dict[str, str]:
    """Raises DataMissing when the provided exports are not there."""
    return {
        "provided/%s/%s.json" % (user, name): digest(
            os.path.join(provided_export(user), name + ".json")
        )
        for user in ("u1", "u2", "u3")
        for name in EXPORTS
    }


def locked() -> dict[str, str]:
    with open(LOCK, encoding="utf-8") as handle:
        return {name: value for value, name in (line.split() for line in handle if line.strip())}


def differences(now: dict[str, str], part: str) -> list[str]:
    """part: "answers" or "provided"."""
    was = {n: v for n, v in locked().items() if n.startswith("provided/") == (part == "provided")}
    return sorted(n for n in set(was) | set(now) if was.get(n) != now.get(n))


def main() -> int:
    if "--write" in sys.argv[1:]:
        lines = ["%s  %s\n" % (value, name) for name, value in {**answers(), **provided()}.items()]
        with open(LOCK, "w", encoding="utf-8") as handle:
            handle.writelines(lines)
        print("locked %d files" % len(lines))
        return 0
    changed = differences(answers(), "answers")
    try:
        changed += differences(provided(), "provided")
    except DataMissing as missing:
        print("provided exports not checked:", missing)
    print("\n".join("changed: " + name for name in changed) or "nothing changed since the lock")
    return bool(changed)


if __name__ == "__main__":
    sys.exit(main())

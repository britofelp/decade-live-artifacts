"""Two claims of docs/evaluation.md, worked out again from the saved files. No model, no scoring.

    python3 docs/worklog/research/scripts/inc6_claims.py <runs>

<runs> holds benchmark/ (first results) and benchmark-second/ (ours and resolve_once with the
corrected name lookup).
1. For each request: the result in both runs, and whether the model got the same question. A saved
   call keeps a sha256 of model, instructions and prompt, so equal hashes mean equal text.
2. What `regenerate` leaves open on the tricky user, by the category the locked key accepts.
"""

import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
from benchmark.cases import load_all, load_key
from benchmark.run import opening

OPEN = ("unknown", "transfer_person")
NOT_RESULT = ("asked_of_engine", "later_checks")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def questions(base, case, n):
    folder = os.path.join(base, "steps", opening(case, n, False), "calls", "*.json")
    return [read(p)["sha256"] for p in sorted(glob.glob(folder))]


def result(base, case):
    counts = read(os.path.join(base, "results", case["id"] + ".json"))["measures"]["requests"]
    return ", ".join("%s %d" % (k, v) for k, v in sorted(counts.items()) if k not in NOT_RESULT)


def requests(root, engine):
    first, second = (
        os.path.join(root, d, engine, "claude", "run-1") for d in ("benchmark", "benchmark-second")
    )
    tally = Counter()
    print("\n%s: case, step | question | first run -> second run (per case)" % engine)
    for case in load_all():
        for n, step in enumerate(case["steps"]):
            if step["do"] != "request":
                continue
            a, b = questions(first, case, n), questions(second, case, n)
            same = "nothing sent before" if not a else "same" if a == b else "DIFFERENT"
            tally[same] += 1
            x, y = result(first, case), result(second, case)
            change = x if x == y else "%s -> %s" % (x, y)
            print("%s %s | %s | %s" % (case["id"], step["id"], same, change))
    print("%s: %s" % (engine, dict(tally)))


def left_open(root):
    print("\nregenerate, tricky user: rows left open though the key knows, by what the key accepts")
    case = next(c for c in load_all() if c["id"] == "b09-tricky-four-months")
    at = next(e["at"] for e in case["expect"] if e["check"] == "accuracy")
    n = [s["id"] for s in case["steps"]].index(at)
    accept = {r["id"]: r["accept"] for r in load_key(case["user"])["rows"]}
    every = Counter()
    for run in (1, 2, 3):
        base = os.path.join(root, "benchmark", "regenerate", "claude", "run-%d" % run)
        path = os.path.join(base, "steps", opening(case, n, False), "step.json")
        found = Counter(
            "/".join(accept[r["id"]])
            for r in read(path)["output"]["rows"]
            if r["category"] in OPEN and r["category"] not in accept.get(r["id"], OPEN)
        )
        every += found
        print("run %d: %s" % (run, dict(found)))
    own = sum(v for k, v in every.items() if "own_transfer" in k)
    print("own accounts: %d of %d" % (own, sum(every.values())))


if __name__ == "__main__":
    for name in ("ours", "resolve_once"):
        requests(sys.argv[1], name)
    left_open(sys.argv[1])

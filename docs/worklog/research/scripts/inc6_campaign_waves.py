"""benchmark/campaign.py's rounds, several at a time. Only the waiting is shorter.

    BENCHMARK_DATA=... BENCHMARK_BUDGET=... python3 docs/research/scripts/inc6_campaign_waves.py <runs/benchmark>

It lives outside benchmark/ because that folder is frozen. A wave takes the next rounds in the
drawn order, one per user, because cases of the same user share steps on disk. All engines of a
round still run together, and the next wave starts when all have finished. The limits, the order
of the phases and the stops are campaign.py's. Near the limit the waves get smaller.
"""

import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from benchmark import campaign as c  # noqa: E402
from benchmark.cases import load_all  # noqa: E402

ROUNDS, CALLS_EACH, COST_EACH = 6, 12, 0.6  # a wave starts only with this much left per process


def todo(out, round_):
    case, run, engines = round_
    made = [(e, m, c.finished(out, e, m, case, run)) for e, m in engines]
    return [(e, m) for e, m, r in made if not r or r["status"] == "not_run"]


def phase(round_):
    return round_[1], round_[2] == c.SONNET


def wave(out, users):
    """The next rounds of one phase, one per user -> [(case, run, engines still to run)]."""
    left = [r for r in c.rounds(False) if todo(out, r)]
    chosen, seen = [], set()
    for r in left:
        if phase(r) == phase(left[0]) and users[r[0]] not in seen:
            seen.add(users[r[0]])
            chosen.append((r[0], r[1], todo(out, r)))
    return chosen[:ROUNDS], len(left)


def main(out):
    users = {case["id"]: case["user"] for case in load_all()}
    offset = c.shared_calls() - c.spent(out)["calls"]
    while True:
        chosen, left = wave(out, users)
        if not chosen:
            print("DONE")
            return 0
        so_far = c.spent(out)
        calls, cost = c.MAX_CALLS - so_far["calls"], c.MAX_COST - so_far["cost_usd"]
        while len(chosen) > 1:
            paying = sum(m != "none" for _, _, es in chosen for _, m in es) or 1
            if calls / paying >= CALLS_EACH and cost / paying >= COST_EACH / 4:
                break
            chosen.pop()
        paying = sum(m != "none" for _, _, es in chosen for _, m in es) or 1
        jobs = []
        for case, run, engines in chosen:
            for e, m in engines:
                command = [sys.executable, os.path.join(c.HERE, "run.py"), "--only-run", str(run)]
                command += ["--out", out, "--case", case, "--engine", e, "--model", m]
                command += ["--max-calls", str(calls // paying), "--max-cost", "%.4f" % (cost / paying)]
                log = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
                jobs.append((case, run, e, m, log))
        noise = [j[4].communicate()[1] for j in jobs]
        now, stop = c.spent(out), []
        states = {}
        for (case, run, e, m, work), err in zip(jobs, noise):
            made = c.finished(out, e, m, case, run) or {"status": "?", "why": ""}
            states.setdefault("%s run %d" % (case, run), []).append("%s %s" % (e, made["status"]))
            if made["status"] != "ok":
                print("    %s run %d %s: %s" % (case, run, e, made["why"]))
            if made["status"] == "not_run":
                stop.append("a limit was reached, or the model could not be")
            if work.returncode:
                stop.append("the runner crashed: " + err[-500:])
        for name, what in states.items():
            print("%s: %s" % (name, ", ".join(what)))
        print("%s  %d rounds left, %d calls US$%.3f" % (
            time.strftime("%H:%M"), left - len(chosen), now["calls"], now["cost_usd"]), flush=True)  # fmt: skip
        lost = offset + now["calls"] - c.shared_calls()
        if lost > 0:
            stop.append("the shared budget file is missing %d calls" % lost)
        if stop:
            print("STOPPED: " + json.dumps(sorted(set(stop))))
            return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

"""The tables of docs/evaluation.md, from the saved results. No model, no judgment.

    python3 docs/research/scripts/inc6_benchmark_tables.py benchmark/results/main

It reads the packed results (inc9_commit_results.py) or a folder benchmark/run.py wrote.
Counts are added over cases and runs; each percentage shows them, and the lowest and highest run
where there are several. An engine's unanswered checks (its step failed) are listed, not scored.
"""

import glob
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from benchmark import paid  # noqa: E402
from benchmark.report import LINES, share  # noqa: E402

ENGINES = [("regenerate", "claude"), ("ai_code", "claude"), ("resolve_once", "claude"),
           ("rules_only", "none"), ("ours", "claude")]  # fmt: skip
SONNET = [("regenerate", "claude-sonnet"), ("ai_code", "claude-sonnet")]
PARTS = {"a": "provided users", "b": "invented users' months", "c": "requests"}


def packed(root, engine, model):
    """The lines of the engine's packed file, or None. Sonnet's are beside the main ones."""
    main_ = os.path.basename(os.path.normpath(root)) == "main"
    if "sonnet" in model:
        root = os.path.join(root, "..", "sonnet") if main_ else os.path.join(root, "none")
    path = os.path.join(root, engine + ".jsonl")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load(root, engine, model):
    lines = packed(root, engine, model)
    if lines:
        return lines[1:]
    paths = sorted(glob.glob(os.path.join(root, engine, model, "run-*", "results", "*.json")))
    return [json.load(open(p, encoding="utf-8")) for p in paths]


def pooled(results, measure):
    runs = {}
    for r in results:
        runs.setdefault(r["run"], Counter()).update(r["measures"].get(measure, {}))
    return [dict(c) for c in runs.values()]


def row(label, values):
    print("| %s | %s |" % (label, " | ".join(values)))


def table(title, columns, pick):
    print("\n### %s" % title)
    names = [e + (" (Sonnet)" if "sonnet" in m else "") for e, m, _ in columns]
    row("", names)
    row("---", ["---"] * len(names))
    chosen = [[r for r in results if pick(r)] for _, _, results in columns]
    states = [Counter(r["status"] for r in c) for c in chosen]
    row("case runs finished / failed / not run",
        ["%d / %d / %d" % (s["ok"], s["error"], s["not_run"]) for s in states])  # fmt: skip
    for measure, lines in LINES.items():
        counts = [pooled(c, measure) for c in chosen]
        if not any(any(c) for c in counts):
            continue
        for label, top, bottom in lines:
            cells = [share(c, top, bottom) for c in counts]
            if bottom == "asked_of_engine" and not any(x.get(top) for c in counts for x in c):
                continue
            if set(cells) != {"not measured"}:
                row("%s: %s" % (measure, label.strip()), cells)
        for label, names_ in (
            ("not answered", ("checks_not_run", "not_run", "later_not_run")),
            ("not measurable", ("not_measurable", "later_not_measurable")),
        ):
            n = [sum(x.get(k, 0) for x in c for k in names_) for c in counts]
            if any(n):
                row("%s: checks %s" % (measure, label), [str(x) for x in n])


def costs(root, columns):
    print("\n### cost by kind of step, each shared step once, all runs")
    row("", [e + (" (Sonnet)" if "sonnet" in m else "") for e, m, _ in columns])
    row("---", ["---"] * len(columns))
    kinds = []
    for _, _, results in columns:
        steps = {}
        for r in results:
            for name, s in r["steps"].items():
                steps[r["run"], name] = s
        by = {}
        for s in steps.values():
            by.setdefault(s["do"], []).append(s["usage"])
        kinds.append(by)
    for do in ("first_run", "new_month", "same_again", "request"):
        cells = []
        for by in kinds:
            u = by.get(do, [])
            mean = [sum(x[k] or 0 for x in u) / max(1, len(u)) for k in ("calls", "cost_usd", "seconds")]
            cells.append("%d steps: %.2f calls, US$%.4f, %.0f s" % (len(u), *mean))
        row(do, cells)
    cells = []
    for engine, model, _ in columns:
        where = os.path.join(root, engine, model, "run-*", "steps", "*", "calls")
        t = paid.total([r for f in glob.glob(where) for r in paid.records(f)])
        for spent in (packed(root, engine, model) or [{"paid_by_run": {}}])[0]["paid_by_run"].values():
            t = {k: t[k] + v for k, v in spent.items()}
        cells.append("%d calls, %.2fM in, %.2fM out, US$%.2f, %d timeouts" % (
            t["calls"], t["tokens_in"] / 1e6, t["tokens_out"] / 1e6, t["cost_usd"], t["timeouts"]))  # fmt: skip
    row("everything paid for", cells)


def main(root):
    main_ = [(e, m, load(root, e, m)) for e, m in ENGINES]
    both = main_ + [(e, m, load(root, e, m)) for e, m in SONNET]
    for part, what in PARTS.items():
        table("part %s: %s" % (part, what), both if part == "b" else main_,
              lambda r, p=part: r["case"][0] == p)  # fmt: skip
    for bucket in ("happy", "sad", "edge"):
        table("bucket %s, run 1" % bucket, main_,
              lambda r, b=bucket: r["bucket"] == b and r["run"] == 1)  # fmt: skip
    costs(root, both)
    print("\n### requests, case by case (run 1)")
    for e, _, results in main_:
        for r in results:
            if "requests" in r["measures"]:
                print("%-13s %-28s %-7s %s" % (e, r["case"], r["status"], r["measures"]["requests"]))
    print("\n### failed")
    for e, m, results in both:
        for r in results:
            if r["status"] != "ok":
                print("%s %s run %d %s: %s" % (e, m, r["run"], r["case"], r["why"]))
    print("\ncode:", sorted({c for _, _, results in both for r in results for c in r.get("code", [])}))


if __name__ == "__main__":
    main(sys.argv[1])

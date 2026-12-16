"""Packs the benchmark's results from runs/ (git-ignored) into benchmark/results/ (committed).

    python3 docs/research/scripts/inc9_commit_results.py <runs folder>           # pack, then check
    python3 docs/research/scripts/inc9_commit_results.py <runs folder> --check   # only check

The source is only read. One file per engine and set of runs: main, sonnet, replaced, second. Its
first line says the engine, the model and what each run paid in all. Then comes one line per run and
case, in that order: the result as benchmark/run.py wrote it, plus "answers", what the engine gave
where the case has totals or a request. Left out: the model's replies, prompts, rows, the engines'
messages (both may name people) and the stores.

The check packs the source again and compares every line, then prints the tables of
docs/evaluation.md from both sides. inc7_explore_check.mjs compares the page with either of them.
"""

import contextlib
import glob
import io
import json
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.dirname(os.path.abspath(__file__))]
import inc6_benchmark_tables as tables  # noqa: E402
from benchmark import paid, run  # noqa: E402

OUT = os.path.join(ROOT, "benchmark", "results")
# set: (folder in runs/, the engines and their model there)
SETS = {
    "main": ("benchmark", tables.ENGINES),
    "sonnet": ("benchmark", tables.SONNET),
    "replaced": ("benchmark-replaced", tables.ENGINES),
    "second": ("benchmark-second", tables.ENGINES),
}


def read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def answers(case, base):
    """{step: {opening, totals, outcome, views}}, for the steps with totals or a request to check."""
    out = {}
    steps = {e["at"] for e in case["expect"] if e["check"] in ("totals", "request")}
    steps |= {s for e in case["expect"] for s in e.get("effects", {})}
    for n, step in enumerate(case["steps"]):
        opening = run.opening(case, n, False)
        path = os.path.join(base, "steps", opening, "step.json")
        if step["id"] not in steps or not os.path.exists(path):
            continue
        made = read(path)
        if made["status"] != "ok":
            continue
        o = made["output"]
        out[step["id"]] = {
            "opening": opening,
            "totals": {"%s|%s" % (x["month"], x["direction"]): x["cents"] for x in o["totals"]},
            "outcome": (o.get("request") or {}).get("outcome"),
            "views": {x["request_id"]: x["values"] for x in o.get("views") or []},
        }
    return out


def packed(source):
    """{path inside benchmark/results: its lines}"""
    out = {}
    cases = {
        c["id"]: c for c in map(read, glob.glob(os.path.join(ROOT, "benchmark", "cases", "*.json")))
    }
    for name, (folder, engines) in SETS.items():
        for engine, model in engines:
            spent, lines = {}, []
            for base in sorted(glob.glob(os.path.join(source, folder, engine, model, "run-*"))):
                calls = glob.glob(os.path.join(base, "steps", "*", "calls"))
                number = base.rsplit("-", 1)[1]
                spent[number] = paid.total([r for f in calls for r in paid.records(f)])
                for path in sorted(glob.glob(os.path.join(base, "results", "*.json"))):
                    result = read(path)
                    lines.append(dict(result, answers=answers(cases[result["case"]], base)))
            if lines:
                about = {"engine": engine, "model": model, "paid_by_run": spent}
                out["%s/%s.jsonl" % (name, engine)] = [about] + lines
    return out


def figures(value):
    if isinstance(value, (dict, list)):
        return sum(map(figures, value.values() if isinstance(value, dict) else value))
    return int(isinstance(value, (int, float)) and not isinstance(value, bool))


def printed(root):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        tables.main(root)
    return out.getvalue()


def check(source):
    want, bad, size = packed(source), [], 0
    there = {os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, "*", "*"))}
    bad += ["not in the source: " + p for p in sorted(there - set(want))]
    bad += ["missing: " + p for p in sorted(set(want) - there)]
    for p in sorted(there & set(want)):
        with open(os.path.join(OUT, p), encoding="utf-8") as f:
            lines = f.read().splitlines()
        size += os.path.getsize(os.path.join(OUT, p))
        if len(lines) != len(want[p]):
            bad.append("%s: %d lines, not %d" % (p, len(lines), len(want[p])))
        for n, (line, value) in enumerate(zip(lines, want[p]), 1):
            if json.loads(line) != value:
                bad.append("%s line %d differs" % (p, n))
    for name, (folder, _) in SETS.items():
        if name != "sonnet":  # in the tables of main
            if printed(os.path.join(OUT, name)) != printed(os.path.join(source, folder)):
                bad.append("the tables differ: " + name)
    told = (len(there), size / 1e6, sum(map(figures, want.values())), len(bad))
    print("%d files, %.2f MB, %d figures compared, %d problems" % told)
    print("\n".join(bad[:20]), end="\n" if bad else "")
    return not bad


def main(source, only_check):
    if not only_check:
        made = packed(source)
        if not made:
            sys.exit("no results in " + source)
        shutil.rmtree(OUT, ignore_errors=True)
        for inside, lines in made.items():
            path = os.path.join(OUT, inside)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                for line in lines:
                    f.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
    return check(source)


if __name__ == "__main__":
    sys.exit(not main(os.path.abspath(sys.argv[1]), "--check" in sys.argv))

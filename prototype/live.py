"""Runs one invented case of the benchmark for /explore's live test.

BenchmarkCases is what the page uses: it lists the small cases, estimates from the saved results,
and runs one in a process of its own. That process loads an invented person's holder words and the
benchmark's engines, and neither may reach the page, which may be showing somebody else. It never
starts the full benchmark: one case, once, with a ceiling on calls and cost.

    python3 prototype/live.py <case> <engine> <model> <folder> <max calls> <max US$>

is the child. It writes <folder>/answer.json and nothing else that is kept. Code written by a model
runs where the benchmark's adapter runs it: sandbox.run.
"""

from __future__ import annotations

import glob
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
from collections import Counter
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CASES = os.path.join(ROOT, "benchmark", "cases")
RESULTS = os.path.join(ROOT, "benchmark", "results")
MINUTES = 20
Json = dict[str, Any]


def read(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def small(case: Json) -> bool:
    """Few months, or one request on the user with the fewest rows. Never a provided user."""
    if case["part"] == "provided":
        return False
    requests = [s for s in case["steps"] if s["do"] == "request"]
    return len(case["steps"]) <= 3 or (case["user"] == "easy" and len(requests) == 1)


class BenchmarkCases:
    """explore.Cases over benchmark/. model: "claude", or "fake:good" for the stand-in."""

    def __init__(
        self,
        model: str,
        budget: str | None = None,
        results: str = RESULTS,
        minutes: float = MINUTES,
    ) -> None:
        self.model, self.budget, self.results, self.minutes = model, budget, results, minutes
        self.cases = [
            c for c in map(read, sorted(glob.glob(os.path.join(CASES, "*.json")))) if small(c)
        ]

    def listing(self) -> list[Json]:
        return [{"id": c["id"], "title": c["title"]} for c in self.cases]

    def estimate(self, case: str, engine: str) -> Json:
        """What the case took in the saved runs, and the ceiling this run gets: one more try for
        every call, and three times the cost."""
        runs, path = [], os.path.join(self.results, "main", engine + ".jsonl")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for result in list(map(json.loads, f))[1:]:
                    if result["case"] == case:
                        used = [s["usage"] for s in result["steps"].values()]
                        keys = ("calls", "cost_usd", "seconds")
                        runs.append([sum(u[k] or 0 for u in used) for k in keys])
        if not runs:
            raise FileNotFoundError("no saved run of this case to estimate from")
        calls, cost, seconds = (max(r[n] for r in runs) for n in range(3))
        return {
            "calls": 2 * calls,
            "cost_usd": math.ceil(100 * (3 * cost + 0.02)) / 100 if calls else 0.0,
            "usual_calls": calls,
            "usual_cost_usd": round(cost, 4),
            "usual_seconds": round(seconds),
        }

    def run(self, case: str, engine: str, client: Any) -> Json:
        most = self.estimate(case, engine)
        env = dict(os.environ)
        if self.budget:  # the file exists: the page read what is left of it (LiveTest.left)
            env["BENCHMARK_BUDGET"] = self.budget  # the child counts in the same shared limit
        with tempfile.TemporaryDirectory(prefix="cashflow-live-") as folder:
            # the runner starts no step with nothing left, not even one that calls no model
            calls, cost = max(1, most["calls"]), max(0.01, most["cost_usd"])
            told = [case, engine, self.model, folder, str(calls), str(cost)]
            child = subprocess.Popen(  # noqa: S603 - ids from our own lists, no shell
                [sys.executable, os.path.abspath(__file__), *told],
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            try:
                child.wait(self.minutes * 60)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)  # and the model call it may be waiting for
                child.wait()
                return failed("took too long")
            answer = os.path.join(folder, "answer.json")
            if child.returncode or not os.path.exists(answer):
                return failed("stopped before an answer")
            made: Json = read(answer)
            return made


def failed(why: str) -> Json:
    return {"status": "error", "why": why, "checks": [], "used": None}


# -------------------------------------------------- in the child
def compared(case: Json, expect: Json, outputs: Json) -> list[Json]:
    """What the case expects beside what the engine answered, line by line. The score is the
    benchmark's own (scoring.py); these lines only show what it looked at."""
    from benchmark import scoring

    at = expect["at"]
    if expect["check"] == "counting":
        rows = scoring.rows_of(outputs[at]) or {}
        out = []
        for g in expect["groups"]:
            given = sum(r["cents"] for x in g["rows"] for r in rows.get(x, []))
            out.append(line("cents", g["what"], at, g["cents"], given))
        return out
    if expect["check"] != "request":
        return []
    request_id = scoring.request_ids(case)[at]
    said = outputs[at]["request"]
    out = [line("outcome", None, at, expect["outcomes"], said["outcome"])]
    for step, effects in expect["effects"].items():
        if step not in outputs:
            continue
        for e in effects:
            if e["kind"] == "label":
                rows = scoring.rows_of(outputs[step]) or {}
                given = Counter(r["category"] for x in e["rows"] for r in rows.get(x, [])[:1])
                out.append(line("label", len(e["rows"]), step, e["accept"], dict(given)))
            elif e["kind"] == "view":
                views = outputs[step].get("views") or []
                got: Json = next((v["values"] for v in views if v["request_id"] == request_id), {})
                shape = next(s for s in case["steps"] if s["id"] == at)["answer_shape"]
                unit = "cents" if shape["unit"] == "cents" else "share"
                out += [line(unit, k, step, v, got.get(k)) for k, v in e["values"].items()]
    return out


def line(kind: str, what: Any, at: str, expected: Any, given: Any) -> Json:
    return {"kind": kind, "what": what, "at": at, "expected": expected, "given": given}


def child(case_id: str, engine: str, model: str, folder: str, calls: int, cost: float) -> None:
    sys.path.insert(0, ROOT)
    from benchmark import adapters, paid, run, scoring
    from benchmark.cases import load_all, load_key

    case = next(c for c in load_all() if c["id"] == case_id)
    if not small(case):
        raise SystemExit("not one of the small cases")
    runner = run.Runner(adapters.load(engine), model, folder, calls, cost)
    result = runner.one_case(case, 1)
    outputs: Json = {}
    for n, step in enumerate(case["steps"]):
        done = os.path.join(folder, "run-1", "steps", run.opening(case, n, False), "step.json")
        if os.path.exists(done) and read(done)["status"] == "ok":
            outputs[step["id"]] = read(done)["output"]
    key = load_key(case["user"])
    checks = []
    for expect in case["expect"]:
        there = expect["at"] in outputs
        alone = scoring.score(dict(case, expect=[expect]), key, outputs)
        checks.append(
            {
                "check": expect["check"],
                "at": expect["at"],
                "measures": {m: dict(c) for m, c in alone.items()},
                "lines": compared(case, expect, outputs) if there else [],
            }
        )
    spent = paid.total(runner.new)
    answer = {
        "status": result["status"],
        "why": result["why"],
        "checks": checks,
        "used": {k: spent[k] for k in ("calls", "cost_usd", "model_seconds", "without_cost")},
    }
    run.write(os.path.join(folder, "answer.json"), answer)


if __name__ == "__main__":
    a = sys.argv[1:]
    child(a[0], a[1], a[2], a[3], int(a[4]), float(a[5]))

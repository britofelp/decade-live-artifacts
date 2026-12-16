"""Runs cases against an engine and writes what happened.

    python3 benchmark/run.py --engine perfect --case all --runs 3 --model none
    python3 benchmark/run.py --engine <name> --case b04-messy-four-months --model claude --max-calls 50 --max-cost 2

Results go to outputs/benchmark/<engine>/<model>/run-<n>/ (git-ignored). Each finished step is kept, so the same
command continues where it stopped. Each model reply is kept too (paid.py), also in a step that did not finish: it is
never paid twice. After changing an engine, --redo works every step out again and asks only the questions that changed. Cases that open with the same steps share them: every step has its own copy of
the engine's folder, and a later step starts from a copy of the one before, so nothing said in one case can reach
another.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import adapters, paid, report, scoring
from benchmark.cases import Json, load_all, load_key
from benchmark.contract import VERSION, LimitReached, Step, problems
from benchmark.data import DataMissing, export_for


def write(path: str, value: Any) -> None:
    """Whole file or nothing, so an interrupted run never leaves half a result."""
    with open(path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(path + ".tmp", path)


def read(path: str) -> Any:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def opening(case: Json, upto: int, fake: bool) -> str:
    """The same opening gives the same name: user and every step so far, as the engine sees them."""
    seen = [
        [s["do"], s["cut"], s.get("text"), s.get("answer_shape")] for s in case["steps"][: upto + 1]
    ]
    parts = [
        VERSION,
        case["user"],
        seen,
        [case["id"]] if fake else [],
    ]  # a fake's answers depend on the case
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


def frozen_code() -> str:
    """The last commit that changed the engines or the benchmark. A paid run needs both committed,
    so every result names the code, prompts and cases it came from."""

    def git(*args: str) -> str:
        cmd = ["git", "-C", os.path.dirname(HERE), *args, "--", "cashflow", "benchmark"]
        return subprocess.run(  # noqa: S603 - fixed arguments
            cmd, capture_output=True, text=True, check=True
        ).stdout.strip()

    if git("status", "--porcelain"):
        raise SystemExit("commit the changes in cashflow/ and benchmark/ before a paid run")
    return git("log", "-1", "--format=%H")


class Runner:
    code: str | None = None  # frozen_code(), for paid runs

    def __init__(
        self,
        engine: Any,
        model: str,
        out: str,
        max_calls: int | None,
        max_cost: float | None,
        redo: bool = False,
    ) -> None:
        self.engine, self.model, self.out = engine, model, out
        self.max_calls, self.max_cost = max_calls, max_cost
        self.fake = bool(getattr(engine, "needs_answers", False))
        self.calls, self.cost = (
            0,
            0.0,
        )  # spent by this command; finished steps of an earlier one are free
        self.redo, self.redone = redo, set[str]()
        self.new: list[Json] = []  # every model call this command made, finished step or not

    def left(self) -> tuple[int | None, float | None]:
        return (
            None if self.max_calls is None else self.max_calls - self.calls,
            None if self.max_cost is None else self.max_cost - self.cost,
        )

    def one_step(
        self, case: Json, key: Json | None, number: int, run: int, base: str, export: str
    ) -> Json:
        """{"status": "ok" | "not_run" | "error", "output" or "why"}. Only "ok" and "error" are kept on disk."""
        step = case["steps"][number]
        folder = os.path.join(base, "steps", opening(case, number, self.fake))
        done = os.path.join(folder, "step.json")
        if os.path.exists(done) and (not self.redo or folder in self.redone):
            return dict(read(done), opening=os.path.basename(folder))
        calls_left, cost_left = self.left()
        if (calls_left is not None and calls_left <= 0) or (
            cost_left is not None and cost_left <= 0
        ):
            return {"status": "not_run", "why": "call or cost limit reached"}
        work = os.path.join(folder, "work")
        shutil.rmtree(
            work, ignore_errors=True
        )  # an unfinished step's folder; its paid replies stay beside it
        if os.path.exists(done):
            os.remove(done)
        already = len(paid.records(paid.folder_of(work)))
        if number:
            shutil.copytree(
                os.path.join(base, "steps", opening(case, number - 1, self.fake), "work"), work
            )
        else:
            os.makedirs(work)
        if self.fake:
            self.engine.answers(case, key, step["id"])
        request_id = scoring.request_ids(case).get(step["id"])
        told = Step(
            do=step["do"],
            cut=step["cut"],
            export_dir=export,
            workdir=work,
            run=run,
            model=self.model,
            request_id=request_id,
            text=step.get("text"),
            answer_shape=step.get("answer_shape"),
            calls_left=calls_left,
            cost_left=cost_left,
        )
        started = time.monotonic()
        try:
            try:
                output = self.engine.step(told)
            finally:  # also when the step fails or stops: what it paid for counts towards the limits
                new = paid.records(paid.folder_of(work))[already:]
                self.new += new
                self.calls += len(new)
                self.cost += paid.total(new)["cost_usd"]
        except LimitReached as reason:
            shutil.rmtree(work, ignore_errors=True)
            return {"status": "not_run", "why": "engine stopped at the limit: %s" % reason}
        except Exception as error:  # an engine may fail in any way; the failure is the result
            result = {
                "status": "error",
                "why": "%s: %s" % (type(error).__name__, error),
                "where": traceback.format_exc(limit=-3),
            }
            write(done, dict(result, code=self.code))
            self.redone.add(folder)
            return result
        bad = problems(output, step["do"])
        if not bad:
            output["usage"].setdefault("seconds", None)
            if output["usage"]["seconds"] is None:
                output["usage"]["seconds"] = round(time.monotonic() - started, 3)
        if (
            isinstance(output, dict)
            and isinstance(output.get("usage"), dict)
            and not os.path.isdir(paid.folder_of(work))
        ):
            self.calls += output["usage"].get("calls") or 0
            self.cost += output["usage"].get("cost_usd") or 0.0
        result = (
            {"status": "error", "why": "breaks the contract: " + "; ".join(bad), "output": output}
            if bad
            else {"status": "ok", "do": step["do"], "output": output}
        )
        write(done, dict(result, code=self.code))
        self.redone.add(folder)
        return dict(result, code=self.code, opening=os.path.basename(folder))

    def one_case(self, case: Json, run: int) -> Json:
        base = os.path.join(self.out, "run-%d" % run)
        os.makedirs(os.path.join(base, "results"), exist_ok=True)
        key = load_key(case["user"])
        about = {name: case[name] for name in ("bucket", "user", "part", "properties")}
        result: Json = {
            "case": case["id"],
            "run": run,
            "engine": self.engine.name,
            "model": self.model,
            **about,
        }
        outputs: Json = {}
        steps: Json = {}
        code: set[str] = set()  # the commits its steps ran on
        status, why = "ok", None
        try:
            export = export_for(case["user"])
        except DataMissing as missing:
            status, why = "not_run", str(missing)
        else:
            for number, step in enumerate(case["steps"]):
                got = self.one_step(case, key, number, run, base, export)
                code |= {got["code"]} if got.get("code") else set()
                if got["status"] != "ok":
                    status, why = got["status"], "%s: %s" % (step["id"], got["why"])
                    break
                outputs[step["id"]] = got["output"]
                steps[got["opening"]] = {"do": step["do"], "usage": got["output"]["usage"]}
        measures = scoring.score(case, key, outputs)
        result.update(
            status=status,
            why=why,
            steps=steps,
            code=sorted(code),
            measures={name: dict(counts) for name, counts in measures.items()},
        )
        write(os.path.join(base, "results", case["id"] + ".json"), result)
        return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--engine", required=True)
    parser.add_argument("--case", default="all", help="a case id, several with commas, or all")
    parser.add_argument("--runs", type=int, default=3, help="an engine without a model runs once")
    parser.add_argument(
        "--model",
        default="none",
        help="none, claude, claude:<haiku|sonnet> (the model of the two "
        "AI engines), or fake:<fixture>",
    )
    parser.add_argument(
        "--redo",
        action="store_true",
        help="work every step out again; unchanged questions stay free",
    )
    parser.add_argument(
        "--max-calls", type=int, help="stop when this command has made this many model calls"
    )
    parser.add_argument(
        "--max-cost", type=float, help="stop when this command has spent this many US dollars"
    )
    parser.add_argument("--only-run", type=int, help="this run alone, instead of 1 to --runs")
    parser.add_argument(
        "--out", default=os.path.join(os.path.dirname(HERE), "outputs", "benchmark")
    )
    args = parser.parse_args(argv)
    if args.model not in ("none", "claude") and not args.model.startswith(("fake:", "claude:")):
        parser.error("--model is none, claude, claude:<model> or fake:<fixture>")
    cases = load_all()
    if args.case != "all":
        wanted = args.case.split(",")
        missing = set(wanted) - {c["id"] for c in cases}
        if missing:
            parser.error("no such case: " + ", ".join(sorted(missing)))
        cases = [c for c in cases if c["id"] in wanted]
    engine = adapters.load(args.engine)
    model_folder = re.sub(r"[^A-Za-z0-9.-]+", "-", args.model)
    out = os.path.join(args.out, args.engine, model_folder)
    runner = Runner(engine, args.model, out, args.max_calls, args.max_cost, args.redo)
    if args.model.startswith("claude") and engine.uses_model:
        runner.code = frozen_code()
    runs = args.runs if engine.uses_model else 1
    results = []
    for run in [args.only_run] if args.only_run else range(1, runs + 1):
        for case in cases:
            result = runner.one_case(case, run)
            results.append(result)
            print(
                "run %d  %-38s %s%s"
                % (
                    run,
                    case["id"],
                    result["status"],
                    "  " + result["why"] if result["why"] else "",
                ),
                flush=True,
            )
    summary = report.summarise(results)
    write(os.path.join(out, "summary.json"), summary)
    print(report.text(summary))
    spent = paid.total(runner.new)
    if spent["calls"]:
        print(
            "\nthis command: %d model calls, US$%.4f, %.0f s in the model. %d of them timed out or were cut off and "
            "report no cost, so the cost is a floor."
            % (spent["calls"], spent["cost_usd"], spent["model_seconds"], spent["without_cost"])
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

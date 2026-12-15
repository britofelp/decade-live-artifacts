"""What a real run would take: every engine goes through all the cases with a stand-in model.

    BENCHMARK_DATA=... python3 benchmark/forecast.py

The prompts are the real ones, so the number of calls and the size of each question are counted.
Tokens out and dollars come from recorded calls (costs.py). No model is called. Two figures each:
every reply usable at once, and the retries seen so far (regenerate with a request in the prompt:
two tries, 1.45 times as long, in 3 of 3; code: a second try in 1 of 3, here always).

Designs: a = one run of every case; b = three runs; c = three runs of the invented users' months,
where accuracy is known, and one run of everything else (U1 to U3, and every request); d = only the
invented users' months, once: a check of the AI engines on the other model.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark import costs, paid, run  # noqa: E402
from benchmark.cases import load_all  # noqa: E402
from benchmark.data import provided_export  # noqa: E402

AI = {"regenerate": "regenerate", "ai_code": "code"}
ENGINES = (
    ("regenerate", "haiku"),
    ("regenerate", "sonnet"),
    ("ai_code", "haiku"),
    ("ai_code", "sonnet"),
)
ENGINES += (("resolve_once", ""), ("ours", ""))
Sum = list[float]  # calls, tokens in, tokens out, US$


def steps_of(base: str) -> dict[str, dict[str, Any]]:
    """Every step a full run really makes -> its user, what it was, and its calls."""
    found: dict[str, dict[str, Any]] = {}
    for case in load_all():
        for number, step in enumerate(case["steps"]):
            name = run.opening(case, number, False)
            asked = any(s["do"] == "request" for s in case["steps"][: number + 1])
            folder = os.path.join(base, "steps", name)
            with open(os.path.join(folder, "step.json"), encoding="utf-8") as handle:
                if json.load(handle)["status"] != "ok":
                    raise SystemExit("%s %s did not finish" % (case["id"], step["id"]))
            calls = paid.records(os.path.join(folder, "calls"))
            found[name] = {"user": case["user"], "asked": asked, "calls": calls}
    return found


def cost(engine: str, model: str, step: dict[str, Any], retries: bool) -> Sum:
    total: Sum = [0, 0, 0, 0]
    for call in step["calls"]:
        n, tokens_in, tokens_out = 1, call["tokens_in"], call["tokens_out"]
        usd = call["cost_usd"]
        if engine in AI:
            if retries and (engine == "ai_code" or step["asked"]):
                n, tokens_in = 2, 2 * tokens_in
                tokens_out = round(tokens_out * (2.9 if engine == "regenerate" else 2))
            usd = costs.dollars(AI[engine], model, tokens_in, tokens_out)
        for place, value in enumerate((n, tokens_in, tokens_out, usd)):
            total[place] += value
    return total


def main() -> int:
    provided_export("u1")  # says which setting is missing; without it half the cases are not run
    made: dict[str, dict[str, dict[str, Any]]] = {}
    for engine in dict.fromkeys(name for name, _ in ENGINES):
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
            run.main(["--engine", engine, "--runs", "1", "--model", "fake:good", "--out", out])
            made[engine] = steps_of(os.path.join(out, engine, "fake-good", "run-1"))
    # how often: the invented users' months, everything else
    for design, (invented, rest) in {"a": (1, 1), "b": (3, 3), "c": (3, 1), "d": (1, 0)}.items():
        print("design %s" % design)
        for engine, model in ENGINES:
            both = []
            for retries in (False, True):
                total: Sum = [0, 0, 0, 0]
                for step in made[engine].values():
                    times = rest if step["user"][0] == "u" or step["asked"] else invented
                    for place, value in enumerate(cost(engine, model, step, retries)):
                        total[place] += times * value
                both.append(
                    "%4d calls %5.2f M in %5.2f M out US$ %6.2f"
                    % (total[0], total[1] / 1e6, total[2] / 1e6, total[3])
                )
            line = both[0] if both[0] == both[1] else both[0] + "  |  with retries " + both[1]
            print("  %-12s %-7s %s" % (engine, model, line))
    return 0


if __name__ == "__main__":
    sys.exit(main())

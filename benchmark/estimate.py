"""How many model calls and tokens a full run needs, by type of engine, before any engine exists.

    BENCHMARK_DATA=... python3 benchmark/estimate.py

The number of steps, rows and payees is counted. Tokens per row and calls per request are assumptions, below.
"""

from __future__ import annotations

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from benchmark.authoring.second_route import Book, load
from benchmark.cases import load_all
from benchmark.data import export_for
from benchmark.run import opening

ROW_IN, ROW_OUT, PROMPT = (
    45,
    15,
    2000,
)  # tokens to show a row, to label it, and for instructions in each call
ROWS_A_CALL, PAYEES_A_CALL = 150, 40
CODE_IN, CODE_OUT = 10000, 5000  # tokens for one call that writes or repairs code


def steps() -> list[tuple[str, str, int, int]]:
    """Every step a full run really makes: (user, kind, rows counted at that point, payees not seen before)."""
    out, seen, books, data = [], set(), {}, {}
    for case in load_all():
        user = case["user"]
        known: set[tuple] = set()
        for number, step in enumerate(case["steps"]):
            if user not in data:
                data[user] = load(export_for(user))
            if (user, step["cut"]) not in books:
                rows = Book(data[user], step["cut"]).counted().values()
                books[user, step["cut"]] = (
                    len(rows),
                    {
                        (
                            r["raw"].get("transactionName"),
                            r["raw"].get("partieCnpjCpf"),
                            r["direction"],
                        )
                        for r in rows
                    },
                )
            rows_now, payees = books[user, step["cut"]]
            name = opening(case, number, False)
            if name not in seen:
                seen.add(name)
                out.append((user, step["do"], rows_now, len(payees - known)))
            known |= payees
    return out


def estimate(plan: list[tuple[str, str, int, int]]) -> dict[str, tuple[int, int, int]]:
    """Type of engine -> calls, tokens in, tokens out, for one run."""
    made: dict[str, list[int]] = {
        n: [0, 0, 0]
        for n in (
            "regenerates everything",
            "resolves each payee once",
            "model writes code",
            "rules only",
            "own pipeline",
        )
    }

    def add(name: str, calls: int, tokens_in: int, tokens_out: int) -> None:
        for place, value in enumerate((calls, tokens_in, tokens_out)):
            made[name][place] += value

    for _, do, rows, new in plan:
        calls = math.ceil(rows / ROWS_A_CALL)
        add("regenerates everything", calls, calls * PROMPT + rows * ROW_IN, rows * ROW_OUT)
        calls = math.ceil(new / PAYEES_A_CALL)
        add("resolves each payee once", calls, calls * PROMPT + new * ROW_IN, new * ROW_OUT)
        second = math.ceil(calls / 2)  # assume half the batches need a second look
        add(
            "own pipeline",
            calls + second,
            (calls + second) * PROMPT + int(new * 1.5) * ROW_IN,
            int(new * 1.5) * ROW_OUT,
        )
        if do == "request":
            add("resolves each payee once", 1, PROMPT, 300)
            add("own pipeline", 2, 2 * PROMPT, 600)
        if do in ("first_run", "request"):
            add("model writes code", 2, 2 * CODE_IN, 2 * CODE_OUT)
    return {name: (v[0], v[1], v[2]) for name, v in made.items()}


if __name__ == "__main__":
    plan = steps()
    kinds = [do for _, do, _, _ in plan]
    print(
        "steps in one full run: %d (%s)"
        % (len(plan), ", ".join("%s %d" % (k, kinds.count(k)) for k in dict.fromkeys(kinds)))
    )
    for name, (calls, tokens_in, tokens_out) in estimate(plan).items():
        runs = 1 if name == "rules only" else 3
        print(
            "%-26s %d run(s): %5d calls, %6.2f M tokens in, %5.2f M out"
            % (name, runs, calls * runs, tokens_in * runs / 1e6, tokens_out * runs / 1e6)
        )

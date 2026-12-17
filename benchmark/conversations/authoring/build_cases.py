"""Writes every case page and the answers files.

BENCHMARK_DATA=... python3 -m benchmark.conversations.authoring.build_cases
"""

from __future__ import annotations

import glob
import json
import os
from typing import Any

from benchmark.conversations.authoring import cheap, determined, flexible, later, provided, verified
from benchmark.conversations.authoring.talk import Talk
from benchmark.conversations.cases import HERE, PROPERTIES, Case, answers_of, page, parse


def write(cases: list[Case], first: int, second: int) -> None:
    """The first cases keep answers.json as it was locked. Each set of cases added later has a file of its own."""
    for prop in PROPERTIES:
        for old in glob.glob(os.path.join(HERE, prop, "[a-z][0-9]*.md")):
            os.remove(old)
    answers = {case.id: answers_of(case) for case in cases}
    for case in cases:
        text = page(case)
        assert parse(text, case.property, answers) == case, (
            case.id + " does not survive being read back"
        )
        with open(
            os.path.join(HERE, case.property, case.id + ".md"), "w", encoding="utf-8"
        ) as handle:
            handle.write(text)
    for name, part in (
        ("answers.json", cases[:first]),
        ("answers-2.json", cases[first:second]),
        ("answers-3.json", cases[second:]),
    ):
        save(name, {case.id: answers[case.id] for case in part})


def save(name: str, answers: dict[str, Any]) -> None:
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as handle:
        handle.write(
            "{\n"
            + ",\n".join(
                " %s: %s" % (json.dumps(k), json.dumps(v)) for k, v in sorted(answers.items()) if v
            )
            + "\n}\n"
        )


if __name__ == "__main__":
    for part in (determined, cheap, flexible, verified):
        part.cases()
    first = len(Talk.made)
    later.cases()
    second = len(Talk.made)
    provided.cases()
    write(Talk.made, first, second)
    print(len(Talk.made), "cases,", sum(len(c.turns) for c in Talk.made), "turns")

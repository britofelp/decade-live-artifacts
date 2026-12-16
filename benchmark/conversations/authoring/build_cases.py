"""Writes every case page and the answers files.

BENCHMARK_DATA=... python3 benchmark/conversations/authoring/build_cases.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
from typing import Any

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)
from benchmark.conversations.authoring import cheap, determined, flexible, later, verified
from benchmark.conversations.authoring.talk import Talk
from benchmark.conversations.cases import HERE, PROPERTIES, Case, answers_of, page, parse


def write(cases: list[Case], first: int) -> None:
    """The first cases keep answers.json as it was locked. Cases added later have a file of their own."""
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
    for name, part in (("answers.json", cases[:first]), ("answers-2.json", cases[first:])):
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
    write(Talk.made, first)
    print(len(Talk.made), "cases,", sum(len(c.turns) for c in Talk.made), "turns")

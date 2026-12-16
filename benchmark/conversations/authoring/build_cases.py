"""Writes every case page and answers.json.

BENCHMARK_DATA=... python3 benchmark/conversations/authoring/build_cases.py
"""

from __future__ import annotations

import glob
import json
import os
import sys

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)
from benchmark.conversations.authoring import cheap, determined, flexible, verified
from benchmark.conversations.authoring.talk import Talk
from benchmark.conversations.cases import HERE, PROPERTIES, Case, answers_of, page, parse


def write(cases: list[Case]) -> None:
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
    with open(os.path.join(HERE, "answers.json"), "w", encoding="utf-8") as handle:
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
    write(Talk.made)
    print(len(Talk.made), "cases,", sum(len(c.turns) for c in Talk.made), "turns")

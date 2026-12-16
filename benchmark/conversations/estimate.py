"""How much one run and three runs take. It calls nothing.

python3 benchmark/conversations/estimate.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from benchmark.conversations.cases import PROPERTIES, Case, load_all


def count(cases: list[Case]) -> dict[str, int]:
    turns = [t for c in cases for t in c.turns]
    openings = {
        (t.user, t.today)
        for c in cases
        for i, t in enumerate(c.turns)
        if t.user not in {u.user for u in c.turns[:i]}
    }
    return {
        "cases": len(cases),
        "messages": sum(t.do == "say" for t in turns),
        "confirmations": sum(t.do == "confirm" for t in turns),
        "months": sum(t.do == "month" for t in turns),
        "openings": len(openings),
    }


if __name__ == "__main__":
    everything = load_all()
    for part in (*PROPERTIES, "all"):
        found = count([c for c in everything if part in ("all", c.property)])
        print(
            part.ljust(14),
            "  ".join("%s %d" % pair for pair in found.items()),
            " three runs: %d messages" % (3 * found["messages"]),
        )

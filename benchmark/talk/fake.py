"""A stand-in model for the dry run and the tests: replies each engine can use, and what a real call
would report. It reads nothing in the question, so its answers mean nothing and are not scored.

FakeTalk({"unusable": [1], "timeouts": [3], "outage_at": 7}): numbers of calls, from 1.
"""

from __future__ import annotations

import json
import zlib
from typing import Any

from cashflow.chat import reuse
from cashflow.decide import corrections, judgment

from benchmark.adapters._fake_model import FakeModel
from benchmark.talk import ai, costs

REPLY = {
    "outcome": "answer",
    "text": "Your spending was R$ 1.00.",
    "figures": [{"cents": 100, "rows": ["r1"]}],
    "rows_changed": None,
}
CODE = """```python
# alone: yes
def answer(data):
    out = [r for r in data["rows"] if r["direction"] == "out"]
    total = sum(r["cents"] for r in out)
    return {"outcome": "answer", "text": "Your spending was %d cents." % total,
            "figures": [{"cents": total, "rows": [r["id"] for r in out]}], "rows_changed": None}
```"""
TEXTS = {
    "Portuguese": "O que você pediu está na lista que fica logo abaixo.",
    "English": "What you asked for is in the list that is just below.",
}


def plan(prompt: str) -> str:
    """A question read as a plan of its own: the same words give the same plan, other words another.
    Real wordings of one question may share a plan, so the fake asks rather too often than too
    seldom."""
    asked = reuse.same(str(json.loads(prompt)["request"]))
    least = "%.2f" % (1 + zlib.crc32(asked.encode()) % 10000 / 100)
    narrow = {"direction": "out", "min_amount": least}
    return json.dumps({"op": "ask", "filter": narrow, "facts": ["total", "by_month"]})


class FakeTalk(FakeModel):
    def __init__(self, plan: dict[str, Any] | None = None) -> None:
        super().__init__("good")
        self.plan = plan or {}

    def _send(self, model: str, system: str, prompt: str) -> Any:
        if system == judgment.SYSTEM:
            return super()._send(model, system, prompt)
        self.made += 1
        if self.made in self.plan.get("timeouts", []):
            return {"error": "timeout"}
        if self.made >= self.plan.get("outage_at", 10**9):
            return {"error": "is_error"}
        if system.startswith(ai.REGENERATE[:120]):
            kind, text = "regenerate", json.dumps(REPLY)
        elif system.startswith(ai.CODE[:120]):
            kind, text = "ai_code", CODE
        elif system.startswith(corrections.TEXT_SYSTEM):
            kind, text = "ours_read", plan(prompt)
        else:
            kind = "ours_write"
            text = next((t for name, t in TEXTS.items() if name in system), TEXTS["Portuguese"])
        self.kinds.append(kind)
        if self.made in self.plan.get("unusable", []):
            text = "not an answer"
        tokens_in, tokens_out, dollars, _ = costs.call(kind, len(system) + len(prompt))
        return {
            "ok": True,
            "text": text,
            "model_id": "fake-" + model,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": dollars,
        }

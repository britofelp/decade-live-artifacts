"""A stand-in model for tests and for the cost estimate: well-formed replies, no judgment, and the
tokens, dollars and seconds a real call would report (costs.py). It reads only the prompt. Its
answers mean nothing and are never scored.

--model fake:good, or fake:<file.json> with {"timeouts": [3], "outage_at": 7, "unusable": [1]}:
call numbers, from 1.
"""

from __future__ import annotations

import json
import re
import zlib
from typing import Any

from cashflow import llm
from cashflow.decide import corrections, judgment
from cashflow.engines import compare

from benchmark import costs

LABEL = {"in": "other_income", "out": "shopping"}
CODE = """
def analyse(rows):
    labels, months, both, changes = {}, {}, {}, {}
    for r in rows:
        label = "shopping" if r["direction"] == "out" else "other_income"
        labels[r["id"]] = label
        side = months.setdefault(r["month"], {"in": {}, "out": {}})[r["direction"]]
        side[label] = side.get(label, 0) + r["cents"]
        sums = both.setdefault(r["month"], {"in": 0, "out": 0})
        sums[r["direction"]] += r["cents"]
    money = [sum(m[d] for m in both.values()) for d in ("in", "out")]
    return {"labels": labels, "months": months, "month_totals": both, "insights": [],
            "tables": {}, "not_done": [],
            "totals": {"inflow": money[0], "outflow": money[1],
                       "inflow_without_internal_moves": money[0],
                       "outflow_without_internal_moves": money[1]},
            "row_changes": changes, "request_outcomes": OUTCOMES}
"""


def outcomes(prompt: str) -> dict[str, Any]:
    return {
        n: {"outcome": "refused", "message": "fake"}
        for n in re.findall(r"^(\d+)\. \(given on", prompt, re.M)
    }


def whole_analysis(prompt: str) -> tuple[str, int]:
    """Labels and right sums, read from the rows in the prompt -> (reply, number of rows)."""
    labels: dict[str, str] = {}
    months: dict[str, Any] = {}
    rows, side = 0, "in"
    for text in prompt.split("\n"):
        head = re.match(r"(K\d+) \| \S+ \| \S+ \| (in|out) \| ", text)
        line = re.match(r"(\d{4}-\d{2}): (\d\d .*)", text)
        if head:
            side = head.group(2)
            labels[head.group(1)] = LABEL[side]
        elif line:
            paid = [
                int(part.split(" ")[1].replace(".", "").replace(",", ""))
                for part in line.group(2).split(", ")
            ]
            rows += len(paid)
            both = months.setdefault(line.group(1), {"in": 0, "out": 0})
            both[side] += sum(paid)
    money = {d: sum(m[d] for m in months.values()) / 100 for d in ("in", "out")}
    return json.dumps(
        {
            "labels": labels,
            "months": {m: {d: {LABEL[d]: v[d] / 100} for d in v} for m, v in months.items()},
            "month_totals": {m: {d: v[d] / 100 for d in v} for m, v in months.items()},
            "totals": {
                "inflow": money["in"],
                "outflow": money["out"],
                "inflow_without_internal_moves": money["in"],
                "outflow_without_internal_moves": money["out"],
            },
            "insights": [],
            "exceptions": [],
            "tables": {},
            "not_done": [],
            "row_changes": [],
            "request_outcomes": outcomes(prompt),
        }
    ), rows


class FakeModel(llm.Client):
    def __init__(self, fixture: str) -> None:
        super().__init__()
        self.plan: dict[str, Any] = {}
        if fixture != "good":
            with open(fixture, encoding="utf-8") as handle:
                self.plan = json.load(handle)
        self.made = 0
        self.kinds: list[str] = []

    def _send(self, model: str, system: str, prompt: str) -> dict[str, Any]:
        self.made += 1
        if self.made in self.plan.get("timeouts", []):
            return {"error": "timeout"}
        if self.made >= self.plan.get("outage_at", 10**9):
            return {"error": "is_error"}
        size = 0
        if system.startswith(compare.REGENERATE[:60]):
            kind = "regenerate"
            text, size = whole_analysis(prompt)
        elif system.startswith(compare.AI_CODE[:60]):
            kind, text = (
                "code",
                "```python" + CODE.replace("OUTCOMES", repr(outcomes(prompt))) + "```",
            )
        elif system == judgment.SYSTEM:
            items = json.loads(prompt[prompt.index("[") :])
            kind, size = "labels_" + model, len(items)
            text = json.dumps(
                {
                    "items": [
                        {
                            "i": it["i"],
                            "label": LABEL[it["direction"]],
                            "reason": "fake",
                            "confidence": "low" if model == "haiku" and unsure(it) else "high",
                        }
                        for it in items
                    ]
                }
            )
        elif system.startswith(corrections.TEXT_SYSTEM):
            kind, text = "request", '{"op": "refuse", "reason": "fake"}'
        else:
            raise ValueError("a prompt the fake does not know")
        self.kinds.append(kind)
        if self.made in self.plan.get("unusable", []):
            text = "not an answer"
        tokens_in, tokens_out = costs.tokens(kind, len(system) + len(prompt), size)
        return {
            "ok": True,
            "text": text,
            "model_id": "fake-" + model,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": costs.dollars(kind, model, tokens_in, tokens_out),
        }


def unsure(item: dict[str, Any]) -> bool:
    """The recorded share of payees, always the same ones."""
    words = "%s %s" % (item.get("descriptor", ""), item.get("name_withheld", ""))
    return zlib.crc32(words.encode()) % 100 < 100 * costs.SENT_TO_SONNET

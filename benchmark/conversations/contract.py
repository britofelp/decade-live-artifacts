"""What an engine is told in a conversation, and the reply it must give back. Scoring reads only the Reply.

It fits a product with its own screens as well as an engine that only gets the rows and the question.

The runner plays a case turn by turn, in order, with one `workdir` per case: the engine's only memory.
Before a person's first message it sends `start` with that person's month-end. What `start` did is not scored.

A Reply is a plain dict:

  outcome       "answer"    it answers, with figures when there are any
                "preview"   it shows a change or a view and waits for the person to confirm
                "question"  it asks back, with choices
                "help"      it says what it can do
                "refusal"   it says plainly that it cannot, and what is possible
                "done"      only for start, month and confirm, which are not messages
                "not supported"    for any turn: by its construction the engine cannot take it, and no call was made
                "no usable reply"  for any turn: the engine was asked, and asked once more, and gave nothing usable
  text          everything the person reads, in order, a view's lines included. "" for start, month and confirm.
                Figures are judged from this text, for every engine alike
  figures       [{"cents": int, "rows": [{"id", "cents"}] or None}]: the rows behind the amounts in the text. They
                are read only to check the rows. ids as in benchmark/contract.py; None when the engine cannot say. A
                row that was spread carries only its share of the cents. For an average, all the rows averaged
  rows_changed  [ids] on the preview of a correction: the rows it would touch. Otherwise None
  usage         {"calls", "tokens_in", "tokens_out", "cost_usd", "seconds"}; None means not reported
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from benchmark.contract import CATEGORIES, USAGE
from benchmark.contract import RULES as ROW_RULES

VERSION = 2
Reply = dict[str, Any]
SAID = ("answer", "preview", "question", "help", "refusal")
NOT_SUPPORTED, NO_REPLY = "not supported", "no usable reply"
DO = ("start", "say", "confirm", "month")
RELATIONS = ("exact repeat", "other words", "related question", "new month", "longer history")

RULES = (
    ROW_RULES
    + """
In a conversation, the same for every engine:
10. "Today" is the month-end given. Rows after it do not exist yet.
11. Spending is the money that went out, without moves between the person's own accounts, investment moves and
    currency exchange. Money sent to people is spending. Refunds are not taken off.
12. A month is the month of rule 2. A range of days uses the purchase date.
13. An average per month divides by the complete months: not the first one if the data starts after its first day.
14. A one-off is a large payment to a payee paid in only one month, or one the bank does not identify.
15. What is still owed on instalments is the sum of those the bank lists with a later billPostDate.
16. A correction or a view is shown first and takes effect only when the person confirms it.
"""
)


@dataclass
class Turn:
    """All an engine is told. It never sees the case, the property, the kind or the expected answer."""

    do: str  # start | say | confirm | month. `confirm` accepts the latest preview; `month` moves today forward
    user: str  # an opaque id. Two people never share data, corrections or conversations
    today: str  # the month-end, YYYY-MM-DD
    export_dir: str  # the raw export; the mock server hides rows after `today`
    workdir: str  # the engine's only memory, kept from turn to turn within one case
    conversation: int  # a new number is a new session: no messages carry over, confirmed changes do
    text: str = ""
    run: int = 1
    model: str = "none"
    calls_left: int | None = None
    cost_left: float | None = None
    rules: str = RULES


class Engine(Protocol):
    name: str
    uses_model: bool

    def reply(self, turn: Turn) -> Reply: ...


def problems(reply: Any, do: str) -> list[str]:
    """Why a reply breaks the contract. Empty means it is fine."""
    if not isinstance(reply, dict):
        return ["the reply must be an object"]
    bad = []
    allowed = (*(SAID if do == "say" else ("done",)), NOT_SUPPORTED, NO_REPLY)
    if reply.get("outcome") not in allowed:
        bad.append("outcome: %r is not one for %s" % (reply.get("outcome"), do))
    if not isinstance(reply.get("text"), str):
        bad.append("text: required")
    figures = reply.get("figures")
    if not isinstance(figures, list) or not all(
        isinstance(f, dict) and type(f.get("cents")) is int and _rows_fine(f.get("rows"))
        for f in figures
    ):
        bad.append("figures: a list of cents, each with rows (id, cents) or None")
    changed = reply.get("rows_changed")
    if changed is not None and not (
        isinstance(changed, list) and all(isinstance(i, str) for i in changed)
    ):
        bad.append("rows_changed: a list of ids, or None")
    if not isinstance(reply.get("usage"), dict) or set(reply["usage"]) - set(USAGE):
        bad.append("usage: required, with only " + ", ".join(USAGE))
    return bad


def _rows_fine(rows: Any) -> bool:
    return rows is None or (
        isinstance(rows, list)
        and all(
            isinstance(r, dict) and isinstance(r.get("id"), str) and type(r.get("cents")) is int
            for r in rows
        )
    )


__all__ = [
    "CATEGORIES",
    "DO",
    "NOT_SUPPORTED",
    "NO_REPLY",
    "RELATIONS",
    "RULES",
    "SAID",
    "USAGE",
    "VERSION",
    "Engine",
    "Reply",
    "Turn",
    "problems",
]

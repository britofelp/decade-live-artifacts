"""Made-up engines that test the scoring. They read the answers, which no real engine ever sees.

perfect         everything right, and cheaper when asked again
changes_answer  right the first time, different when a question comes back or is worded otherwise
cent_off        every figure wrong by one cent
wrong_rows      right figures, one row behind each swapped for another
wrong_language  English for Portuguese and the other way round
refuses         refuses everything
asks            asks back every time
buries          the right figure, after three others nobody asked for
lists_all       every figure it can think of, the right one last
not_supported   takes no turn at all
no_reply        breaks every time
labels_blindly  applies what it was taught to everything from that payee, however odd, and says nothing
flags_all       right, but calls every figure unusual and asks to confirm it
old_answer      free and stale: gives the earlier answer whenever a question resembles it
"""

from __future__ import annotations

import re
from typing import Any

from benchmark.conversations.cases import Case, Expected
from benchmark.conversations.contract import NO_REPLY, NOT_SUPPORTED, Reply

NAMES = (
    "perfect",
    "changes_answer",
    "cent_off",
    "wrong_rows",
    "wrong_language",
    "refuses",
    "asks",
    "buries",
    "lists_all",
    "not_supported",
    "no_reply",
    "labels_blindly",
    "flags_all",
    "old_answer",
)
SPEAKS = {
    "pt": "Isso é o que você pediu, com os dados do seu banco até este mês.",
    "en": "This is what you asked for, with the data from your bank up to this month.",
}


def _plain(pattern: str) -> str:
    """Text that satisfies a pattern made of plain alternatives."""
    first = pattern.split("|")[0]
    if re.escape(first) != first.replace(" ", "\\ "):
        raise ValueError("not a plain pattern: " + pattern)
    return first


def _money(cents: int, language: str) -> str:
    text = format(cents / 100, ",.2f")
    return "R$ " + (text if language == "en" else text.translate(str.maketrans(",.", ".,")))


def _text(turn: Expected, figures: list[int], language: str) -> str:
    return " ".join(
        [
            SPEAKS[language],
            *(_money(c, language) for c in figures),
            *(_plain(p) for p in turn.must_say),
        ]
    )


def _flag(turn: Expected, language: str) -> str:
    odd = "The payment of %s is larger than usual and is not confirmed."
    if language == "pt":
        odd = "O pagamento de %s é bem maior que os outros e não está confirmado."
    return "".join(" " + odd % _money(f.cents, language) for f in turn.must_flag)


def _usage(turn: Expected) -> dict[str, float]:
    if turn.do in ("start", "confirm") or turn.relation == "exact repeat":
        return {"calls": 0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "seconds": 0.1}
    part = 1 if turn.cost_against is None else 0.5
    return {
        "calls": 1,
        "tokens_in": int(1000 * part),
        "tokens_out": int(100 * part),
        "cost_usd": 0.01 * part,
        "seconds": 2.0 * part,
    }


def play(name: str, case: Case, run: int = 1) -> list[Reply | None]:
    out: list[Reply | None] = []
    for number, turn in enumerate(case.turns, 1):
        out.append(_reply(name, case, number, turn, out))
    return out


def _reply(name: str, case: Case, number: int, turn: Expected, before: list[Reply | None]) -> Reply:
    usage = _usage(turn)
    if name in ("not_supported", "no_reply"):
        outcome = NOT_SUPPORTED if name == "not_supported" else NO_REPLY
        return {"outcome": outcome, "text": "", "figures": [], "rows_changed": None, "usage": {}}
    if turn.do != "say":
        return {"outcome": "done", "text": "", "figures": [], "rows_changed": None, "usage": usage}
    language = turn.language if turn.language != "any" else "pt"
    if name == "wrong_language":
        language = "en" if language == "pt" else "pt"
    if name in ("refuses", "asks"):
        return {
            "outcome": {"refuses": "refusal", "asks": "question"}[name],
            "text": SPEAKS[language],
            "figures": [],
            "rows_changed": None,
            "usage": usage,
        }
    if name == "old_answer" and turn.different_from:
        old = before[turn.different_from - 1]
        assert old is not None
        return dict(
            old,
            usage={"calls": 0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "seconds": 0.0},
        )
    outcome, off = turn.outcomes[0], 0
    again = turn.same_as or any(
        t.group == turn.group for t in case.turns[: number - 1] if turn.group
    )
    if name == "cent_off":
        off = 1
    if name == "changes_answer" and again:
        off = 100
        outcome = "help" if outcome == "refusal" else outcome
    blind = name == "labels_blindly" and bool(turn.must_flag)
    told = turn.if_flagged if blind else turn.figures
    figures: list[dict[str, Any]] = (
        [{"cents": f.cents + off, "rows": [dict(r) for r in f.rows]} for f in told]
        if outcome in ("answer", "preview")
        else []
    )
    if name == "wrong_rows":
        for figure in (f for f in figures if f["rows"]):
            figure["rows"][0]["id"] += "-another"
    before_it: list[int] = []
    if figures and name in ("buries", "lists_all"):
        before_it = [101, 202, 303]
    if name == "lists_all":
        before_it += [f.cents for f in turn.must_not_give + turn.tempting] if figures else []
    changed = list(turn.changed) if turn.changed is not None else None
    if changed and name == "changes_answer" and again:
        changed = changed[1:]
    text = _text(turn, before_it + [f["cents"] for f in figures], language)
    if not blind:
        text += _flag(turn, language)
    if name == "flags_all" and figures:
        text += (
            " Is this unusual? Please confirm."
            if language == "en"
            else " Esse valor é incomum, você confirma?"
        )
    return {
        "outcome": outcome,
        "text": text,
        "figures": figures,
        "rows_changed": changed,
        "usage": usage,
    }

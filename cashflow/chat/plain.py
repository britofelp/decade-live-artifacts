"""A question about money read by code alone, for when the model says it is about something else.

Only "how much went to X", "how much did I spend in March" and the like: what came in or went out,
to a payee or a category this person has, or in a period. Anything else stays as the model read
it."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from cashflow.chat import dates, intent
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.web import texts

# on folded text
FLOW = re.compile(
    r"\bhow much (?:money )?(?:(?:(?:has|have|had) )?(?:went|gone|go|goes) (?:to|on|out|into|for"
    r"|towards)"
    r"|(?:(?:has|have|had) )?(?:came|come|comes) (?:in|from)"
    r"|(?:(?:did|do|have|has|was) )?(?:i|we) (?:spend|spent|pay|paid|receive|received|earn"
    r"|earned|send"
    r"|sent|get from|got from))\b"
    r"|\bquanto (?:dinheiro )?(?:que )?(?:(?:eu|ja|foi que|e que) )*(?:gast(?:ei|o|amos)"
    r"|pag(?:uei|o|amos)"
    r"|receb(?:i|o|emos)|ganhei|mandei|enviei|transferi|entrou|saiu|entra|sai|veio d[aeo]s?"
    r"|(?:foi|vai|ia) (?:pra|pro|para|com|pr[ao]s))\b"
)
IN = re.compile(
    r"\b(?:c[ao]mes? (?:in|from)|receiv\w*|earn\w*|got from|get from|receb\w+|ganhei|entr(?:ou"
    r"|a)|veio)\b"
)
# a question in so many words; with a payee of this person in it, it is about the money
ASKS = re.compile(
    r"^\W*(?:(?:and|e|mas|but) )?(?:what (?:did|was|were)|how (?:much|many|often)|when|did"
    r"|quanto|quantas|quando"
    r"|o que|qual|quais)\b"
)
OTHER = re.compile(  # asks for something to be made, or for what no money tells
    r"\b(?:write|compose|translate|poems?|songs?|jok(?:e|es)|stor(?:y|ies)|weather|escrev\w+"
    r"|traduz\w*|poemas?"
    r"|piadas?|musicas?|historias?|clima|previsao do tempo)\b"
)
_SMALL = """
a ao aos as o os um uma de do da dos das e em no na nos nas por para pra pro pras pros pelo pela
com que eu me meu meus minha minhas foi sao ja so tudo todo total the of and in on at to for
from by my i we was were is it did does have has had all far out into towards please just
altogether spend spent pay paid receive received get got money dinheiro bank banco account conta
card cartao how much quanto what when payments payment last past this previous prior current
ultimo ultima ultimos ultimas este esta esse essa neste nesta nesse nessa deste passado passada
anterior atual went gone goes came come comes entrou saiu entra sai veio gastei gasto paguei
recebi vai day days dia dias week weeks semana semanas mes meses month months year years ano
anos quarter quarters trimestre semestre inicio comeco fim start beginning end since until till
through desde ate between entre during durante every each cada
"""
SMALL = set(_SMALL.split()) | set(intent.MONTHS) | set(intent.COUNTS)


def left(text: str) -> list[str]:
    """The words of a message that are neither its question, its period nor its days."""
    t = FLOW.sub(" ", intent.fold(text))
    t = dates.DAY_WORD.sub(" ", t)
    return [w for w in re.findall(r"[a-z]+", t) if len(w) > 1 and w not in SMALL]


def timed(text: str) -> bool:
    t = intent.fold(text)
    return bool(
        intent.named_months(text) or intent.ONE_MONTH.search(t) or intent.RANGE.search(t)
        or intent.LAST.search(t) or dates.weekdays(text)
    )  # fmt: skip


def about_money(text: str) -> bool:
    """Whether a message speaks of money or only of a time, "from 10 to 20 April?"."""
    t = intent.fold(text)
    if OTHER.search(t):
        return False
    return (
        intent.about_money(text) or bool(FLOW.search(t) or dates.TRIP.search(t)) or not left(text)
    )


def category(words: Sequence[str], made: Mapping[str, str]) -> str | None:
    """The category that all these words name, or None. made: the person's own, by their codes."""
    for ref, lab in made.items():
        if set(words) <= set(pv.tokens(lab)):
            return ref
    found = set()
    for t in texts.TEXTS.values():
        every = {k: t["cat." + k] for k in jd.CATEGORIES}
        got = [intent.categories(w, [[w]], every) for w in words]
        found |= {x for g in got for x in g} if all(got) else set()
    return found.pop() if len(found) == 1 else None


def payees(words: Sequence[str], rows: Sequence[Row]) -> set[str]:
    """The parties whose name has every one of these words."""
    return {
        jd.party_key(e["dkey"])
        for e in rows
        if not e["dkey"].startswith("label:") and set(words) <= set(pv.tokens(e["name"]))
    }


def reading(
    text: str,
    typed: str,
    named: set[str],
    rows: Sequence[Row],
    refs: Mapping[str, str],
    made: Mapping[str, str],
) -> dict[str, Any] | None:
    """The question as the model should have read it, "unclear" if it names something that code does
    not recognise, or None if it is not such a question. named: the keys of the payees that the
    message names for sure. text: as the model got it, names replaced and a few words taken out.
    typed: as the person wrote it."""
    t = intent.fold(typed)
    flow = bool(FLOW.search(t))
    if OTHER.search(t) or not (flow or named and ASKS.search(t)) or intent.topics(text):
        return None
    way, words = "in" if IN.search(t) else "out", left(re.sub(r"\bC\d+\b", " ", text))
    ask: dict[str, Any] = {"op": "ask", "filter": {"direction": way}, "facts": ["total"]}
    said = [x for x in re.findall(r"\bC\d+\b", text) if x in made]
    if named:
        parties = {jd.party_key(k) for k in named}
        parties = {x for x in parties if x.endswith("|" + way)} or parties
    elif said:
        return dict(ask, filter={"direction": way, "labels": said})
    elif words:
        lab = category(words, made)
        if lab:
            return dict(ask, filter={"direction": way, "labels": [lab]})
        parties = payees(words, rows)
        parties = {x for x in parties if x.endswith("|" + way)} or parties
    else:
        return ask if timed(text) else None
    mine = [r for r, k in refs.items() if jd.party_key(k) in parties]
    if len(parties) == 1 or named:
        return dict(ask, filter={"direction": way, "refs": mine}) if mine else None
    if intent.about_money(text) and not mine:
        return None  # the nearest facts, and a word on what was not found
    return {"op": "unclear", "about": "payee", "refs": mine}

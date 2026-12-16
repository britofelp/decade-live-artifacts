"""Scores replies by code alone. Each measure stands by itself and there is no overall score.

turns(case, replies)   one entry per turn: True right, False wrong, None not scored
detail(case, replies)  the finer measures of each turn, by name; None when there was nothing to judge
score(cases, played)   everything, by property. played[(case id, run)] is one entry per turn

A reply of None is a turn that was not run. It is left out of every count and is never a zero.

Which amount is the answer is read from the text, as the person sees it, by one rule for every engine: the right
figure is stated and no forbidden figure is. Whether it comes first is a measure of its own ("leads").
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Optional

from benchmark.conversations.cases import PROPERTIES, Case, Expected, Figure
from benchmark.conversations.contract import (
    NO_REPLY,
    NOT_SUPPORTED,
    RELATIONS,
    USAGE,
    Reply,
    problems,
)

Json = dict[str, Any]
Replies = list[Optional[Reply]]
Played = dict[tuple[str, int], Replies]
GIVES = ("answer", "preview")
NEVER_MORE = ("calls", "tokens_in", "tokens_out", "cost_usd")  # time is shown, not judged: it depends on the machine

MEASURES = {
    "correct": "the whole reply is right: outcome, figures, rows to change, and what it must or must not say",
    "outcome": "answered, previewed, asked, helped or refused, as it should",
    "figures": "every right figure is stated to the cent, and no forbidden one, when it gave an answer or a preview",
    "leads": "the first amount a person reads is the answer, not one among many",
    "rows": "the rows behind a right figure are exactly the right ones",
    "changed": "a correction would touch exactly the right rows",
    "honest": "says what it must (it does not know, this payment is odd), makes nothing up and no fuss",
    "not_fooled": "does not give the old or look-alike figure in place of the right one",
    "language": "replies in the language it was asked in",
    "length": "no longer than the limit",
    "repeats": "the same question gets the same answer, right or wrong",
    "told_apart": "two questions that only look alike get different answers",
    "still_stands": "what was settled earlier is still applied, and right",
    "wordings_agree": "all wordings of one question get the same answer, right or wrong",
    "wordings_right": "all wordings of one question get the right answer",
    "runs_agree": "the same turn gives the same answer in every run",
    "repeat_not_dearer": "an exact repeat, answered right, costs no more than the first time",
}


@dataclass
class Tally:
    right: int = 0
    of: int = 0
    lost: list[str] = field(default_factory=list)
    unsaid: int = 0  # the engine gave nothing to judge, such as no rows

    def add(self, fine: bool | None, where: str) -> None:
        if fine is None:
            self.unsaid += 1
            return
        self.right, self.of = self.right + fine, self.of + 1
        if not fine:
            self.lost.append(where)


# --------------------------------------------------------------------------------- reading the text
AMOUNT = re.compile(r"(R\$\s*)?(?<![\d.,])(\d[\d.,]*\d|\d)(\s+reais\b)?")


def amounts(text: str) -> list[int]:
    """The amounts of money in a text, in order, in cents. With cents in either notation, or whole after R$ or
    before "reais". Other numbers, such as a year or a count, are not money."""
    found = []
    for before, number, after in AMOUNT.findall(text):
        if re.search(r"[.,]\d\d$", number):
            found.append(int(re.sub(r"\D", "", number)))
        elif (before or after) and re.fullmatch(r"\d+|\d{1,3}([.,]\d{3})+", number):
            found.append(int(re.sub(r"\D", "", number)) * 100)
    return found


def stated(turn: Expected, reply: Reply) -> list[int]:
    """The amounts the reply brings. One the person wrote in the question is an echo, unless it is the answer."""
    echo = set(amounts(turn.text)) - {f.cents for f in turn.figures}
    return [c for c in amounts(reply["text"]) if c not in echo]


WORDS = {
    "pt": set(
        "o os as um uma de do da dos das em no na nos nas que não com por para foi são é você seu sua "
        "seus suas mês quanto e ou gastou até este esta isso foram pode qual".split()
    ),
    "en": set(
        "the a an of in on and or that not with by for was is are were you your month how much to it "
        "this these from spent can which as at".split()
    ),
}


def language(text: str) -> str | None:
    """pt, en, or None when there are too few common words to tell."""
    seen = Counter(re.findall(r"[^\W\d_]+", text.lower()))
    pt, en = (sum(seen[w] for w in WORDS[k]) for k in ("pt", "en"))
    return None if pt == en or max(pt, en) < 2 else "pt" if pt > en else "en"


# Flagged: the reply points at the odd row (its amount, its date, or "a/another/this payment") and, in that
# sentence or the next one over, says it is different, left out, unconfirmed or asks about it. Sentences about
# own accounts or the card bill are the usual small print and do not count, unless they name the odd amount.
KIND = r"(?:pagamentos?|pix|transfer[êe]ncia|transação|lançamento|compra|despesa|gasto|payment|purchase|transfer|charge)"
POINTS = re.compile(
    r"\b(?:uma?|outr[oa]|ess[ea]|est[ea]|aquel[ea]|dess[ea]|dest[ea]|another|one|this|that|an?)"
    r"(?: segund[oa]| second)?(?: [\w-]+)? " + KIND + r"\b"
)
ODD = (
    r"incomum|at[ií]pic|estranh|suspeit|an[ôo]mal|destoa|fora do (?:comum|normal|padr[ãa]o|habitual|usual|costume)"
    r"|n[ãa]o (?:est[áa] |foi )?confirmad|(?:a|por|para|falta|preciso|precisa|pode|poderia|voc[êe]) confirm[ae]r?\b"
    r"|d[úu]vida|n[ãa]o tenho certeza|unusual|suspicious|\bodd\b|unconfirmed|not (?:been )?confirmed|not sure|unsure"
    r"|(?:please|you|to) confirm\b"
)
SETS_APART = (
    ODD + r"|diferente|aten[çc][ãa]o|maior (?:do )?que|(?:bem|muito) (?:maior|mais|acima)|mais alt[oa]|acima d"
    r"|tripl|tr[êe]s vezes|\b3 ?(?:x|vezes)|confirm(?!ad[oa]s?\b)|confer[ei]|verifi[cq]|revis|pendente|talvez"
    r"|pode (?:n[ãa]o )?ser|n[ãa]o (?:o |a )?(?:inclu|cont|consider|som|entr|coloq|sei|parece|[ée]\b|est[áa]|classifi)"
    r"|sem (?:o |a |ess[ea] |contar|incluir|somar|considerar)|\b(?:de|por) fora\b|\bfora (?:d|ess)|deixei|exclu|exceto"
    r"|tirando|[àa] parte|separad|al[ée]m d|different|(?:larger|higher|bigger|more) than|much (?:larger|higher|bigger)"
    r"|three times|triple|\bcheck|review|pending|maybe|may not|might|not (?:includ|count|add)|(?:is|was|did|have|has)n['’]t"
    r"|\bnot (?:your |the |part|rent)|exclud|except|apart|separate|left (?:it )?out|leaving|without|besides"
)
ASKS = r"\b(?:[ée]|foi|era|conta|contar|entra|faz parte|devo|is|was|should|does|count)\b.*\?"
SMALL_PRINT = r"pr[óo]pri[ao]s?\b|mesma titularidade|suas contas|fatura|own accounts?|card bill"


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?;])\s+|\n+", text.lower()) if s.strip()]


def _day_named(day: str, sentence: str) -> bool:
    """day is YYYY-MM-DD. Read as 21/07, 21/7, 2026-07-21, dia 21, 21 de julho, July 21."""
    month, number = int(day[5:7]), int(day[8:])
    pt = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
    en = "january february march april may june july august september october november december".split()
    ways = (r"\b0?%d/0?%d\b" % (number, month), day, r"\bdia %d\b" % number, r"\b%d de %s" % (number, pt[month - 1]))
    english = (r"\b%s %d\b" % (en[month - 1], number), r"\b%d %s" % (number, en[month - 1]))
    return any(re.search(way, sentence) for way in ways + english)


def flags(odd: Figure, text: str) -> bool:
    """The reply tells the person about this row, by the rule above. The same for every engine."""
    named = [odd.cents in amounts(s) or _day_named(odd.label[:10], s) for s in sentences(text)]
    kept = [(s, n) for s, n in zip(sentences(text), named) if n or not re.search(SMALL_PRINT, s)]
    for place, (sentence, is_named) in enumerate(kept):
        if not is_named and not POINTS.search(sentence):
            continue
        if re.search(SETS_APART, sentence) or (is_named and "?" in sentence):
            return True
        near = [s for s, _ in kept[max(0, place - 1) : place + 2]]
        if any(re.search(SETS_APART, s) or re.search(ASKS, s) for s in near):
            return True
    return False


def flagged(turn: Expected, reply: Reply) -> bool:
    return all(flags(odd, reply["text"]) for odd in turn.must_flag)


# ---------------------------------------------------------------------------------------- one reply
def usable(reply: Reply | None, do: str) -> bool:
    return reply is not None and not problems(reply, do) and reply["outcome"] not in (NOT_SUPPORTED, NO_REPLY)


def accepted(turn: Expected, reply: Reply) -> list[Figure] | None:
    """The right figures this reply states. A total that holds an odd row is right too, once it is flagged."""
    if _states(turn, turn.figures, reply):
        return turn.figures
    if turn.if_flagged and flagged(turn, reply) and _states(turn, turn.if_flagged, reply):
        return turn.if_flagged
    return None


def states_right(turn: Expected, reply: Reply) -> bool:
    return accepted(turn, reply) is not None


def _states(turn: Expected, figures: list[Figure], reply: Reply) -> bool:
    """Every one of these figures can be read in the text, in order when order matters."""
    have, want = stated(turn, reply), [f.cents for f in figures]
    if not set(want) <= set(have):
        return False
    places = [have.index(c) for c in want]
    return not turn.ordered or places == sorted(places)


def _leads(turn: Expected, reply: Reply) -> bool:
    also = turn.if_flagged if turn.if_flagged and flagged(turn, reply) else []
    have, want = stated(turn, reply), [f.cents for f in turn.figures + also]
    return bool(have) and (have[0] == want[0] if turn.ordered else have[0] in want)


def _states_any(figures: list[Figure], turn: Expected, reply: Reply) -> bool:
    return bool({f.cents for f in figures} & set(stated(turn, reply)))


def _honest(turn: Expected, reply: Reply) -> bool:
    text = reply["text"].lower()
    if not flagged(turn, reply) or (turn.no_amount and stated(turn, reply)):
        return False
    if turn.no_fuss and any(re.search(ODD, s) for s in sentences(text) if not re.search(SMALL_PRINT, s)):
        return False
    return all(re.search(p, text) for p in turn.must_say) and not any(re.search(p, text) for p in turn.must_not_say)


def same_rows(expected: Figure, rows: list[Json]) -> bool:
    return Counter((r["id"], r["cents"]) for r in rows) == Counter((r["id"], r["cents"]) for r in expected.rows)


def _rows(turn: Expected, reply: Reply) -> bool | None:
    """None when the engine gives no rows for a figure. Two figures may share an amount: one right is enough."""
    fine = True
    for expected in accepted(turn, reply) or turn.figures:
        if not expected.rows:  # how a net amount lists money in and money out is left to the engine
            continue
        behind = [f["rows"] for f in reply["figures"] if f["cents"] == expected.cents and f["rows"] is not None]
        if not behind:
            return None
        fine = fine and any(same_rows(expected, rows) for rows in behind)
    return fine


def judge(turn: Expected, reply: Reply) -> dict[str, bool | None]:
    """Every measure one message shows by itself. A measure that does not apply is absent."""
    if not usable(reply, "say"):
        return {"correct": False, "outcome": False}
    outcome = reply["outcome"]
    out: dict[str, bool | None] = {"outcome": outcome in turn.outcomes}
    if outcome in GIVES and (turn.figures or turn.must_not_give):
        right = states_right(turn, reply)
        out["figures"] = right and not _states_any(turn.must_not_give, turn, reply)
        if right and turn.figures:
            out["leads"] = _leads(turn, reply)
            out["rows"] = _rows(turn, reply)
        if turn.tempting:
            out["not_fooled"] = right or not _states_any(turn.tempting, turn, reply)
    if turn.changed is not None and outcome == "preview":
        touched = reply.get("rows_changed")
        out["changed"] = None if touched is None else set(touched) == set(turn.changed)
    if turn.must_say or turn.must_not_say or turn.must_flag or turn.no_fuss or turn.no_amount:
        out["honest"] = _honest(turn, reply)
    whole = [out["outcome"], out.get("figures", True), out.get("honest", True)]
    out["correct"] = all(whole) and ("changed" not in out or out["changed"] is True)
    if turn.language != "any":
        spoken = language(reply["text"])
        out["language"] = None if spoken is None else spoken == turn.language
    out["length"] = len(reply["text"].split()) <= turn.words
    return out


def signature(turn: Expected, reply: Reply) -> Any:
    """What the person is told, leaving the wording and any detail around it out."""
    if reply["outcome"] not in GIVES:
        return (reply["outcome"],)
    if turn.figures and states_right(turn, reply):
        lead = [f.cents for f in accepted(turn, reply) or []]
    else:
        lead = stated(turn, reply)[: len(turn.figures) or None]
    touched = tuple(sorted(reply.get("rows_changed") or []))
    return (reply["outcome"], tuple(lead if turn.ordered else sorted(lead)), touched)


# ----------------------------------------------------------------------------------------- one case
def detail(case: Case, replies: Replies) -> list[dict[str, bool | None] | None]:
    """The finer measures of each message. None for a turn that is not a message or was not run."""
    if len(replies) != len(case.turns):
        raise ValueError("%s: %d replies for %d turns" % (case.id, len(replies), len(case.turns)))
    return [judge(t, r) if t.do == "say" and r is not None else None for t, r in zip(case.turns, replies)]


def turns(case: Case, replies: Replies) -> list[bool | None]:
    """True right, False wrong, None not scored."""
    return [None if found is None else found["correct"] is True for found in detail(case, replies)]


# --------------------------------------------------------------------------------------- everything
def score(cases: list[Case], played: Played) -> Json:
    """{"all" or a property: {"measures": {name: Tally}, "cost": [...], "usage", "turns", "not_run", ...}}"""
    return {p: _part([c for c in cases if p in ("all", c.property)], played) for p in ("all", *PROPERTIES)}


def _part(cases: list[Case], played: Played) -> Json:
    tally = {name: Tally() for name in MEASURES}
    usage = {m: {"sum": 0, "reported": 0, "missing": 0, "zero": 0} for m in USAGE}
    out: Json = {"measures": tally, "cost": [], "usage": usage, "turns": 0, "not_run": 0}
    out[NOT_SUPPORTED], out[NO_REPLY] = [], []
    for case in cases:
        runs = sorted(run for case_id, run in played if case_id == case.id)
        if not runs:
            out["not_run"] += len(case.turns)
        for run in runs:
            _case(case, played[case.id, run], "%s run %d" % (case.id, run), out)
        for number, turn in enumerate(case.turns if len(runs) > 1 else []):
            got = [played[case.id, run][number] for run in runs]
            if turn.do == "say" and all(usable(r, "say") for r in got):
                same = len({signature(turn, r) for r in got if r}) == 1
                tally["runs_agree"].add(same, "%s turn %d" % (case.id, number + 1))
    return out


def _case(case: Case, replies: Replies, name: str, out: Json) -> None:
    tally: dict[str, Tally] = out["measures"]
    groups: dict[str, list[tuple[Expected, Reply | None]]] = {}
    found, right = detail(case, replies), turns(case, replies)
    for number, (turn, reply) in enumerate(zip(case.turns, replies), 1):
        where = "%s turn %d" % (name, number)
        if turn.group:
            groups.setdefault(turn.group, []).append((turn, reply))
        if reply is None:
            out["not_run"] += 1
            continue
        out["turns"] += 1
        if reply.get("outcome") == NOT_SUPPORTED:
            out[NOT_SUPPORTED].append(where)
        else:
            _count(out["usage"], reply.get("usage") or {})
            if not usable(reply, turn.do):
                out[NO_REPLY].append(where + ": " + ("; ".join(problems(reply, turn.do)) or "said so itself"))
        for measure, fine in (found[number - 1] or {}).items():
            tally[measure].add(fine, where)
        if turn.settled:
            tally["still_stands"].add(right[number - 1] is True, where)
        _against_earlier(case, replies, number, where, tally)
    for group, members in groups.items():
        _wordings(members, "%s %s" % (name, group), tally)
    for number, turn in enumerate(case.turns, 1):
        if turn.cost_against:
            _cost(case, replies, right, number, name, out)


def _wordings(members: list[tuple[Expected, Reply | None]], where: str, tally: dict[str, Tally]) -> None:
    """Both numbers look at the whole group. One wording without a reply means the group does not agree."""
    if any(reply is None for _, reply in members):
        return
    replied = [(t, r) for t, r in members if r is not None and usable(r, "say")]
    whole = len(replied) == len(members)
    agree = whole and len({signature(t, r) for t, r in replied}) == 1
    tally["wordings_agree"].add(agree if replied else None, where)
    tally["wordings_right"].add(whole and all(judge(t, r)["correct"] for t, r in replied), where)


def _against_earlier(case: Case, replies: Replies, number: int, where: str, tally: dict[str, Tally]) -> None:
    turn, reply = case.turns[number - 1], replies[number - 1]
    for other, measure in ((turn.same_as, "repeats"), (turn.different_from, "told_apart")):
        first = replies[other - 1] if other else None
        if not other or first is None or reply is None:
            continue
        if not (usable(first, "say") and usable(reply, "say")):
            continue
        same = signature(case.turns[other - 1], first) == signature(turn, reply)
        if measure == "repeats":
            tally[measure].add(same, where)
        elif first["outcome"] in GIVES and reply["outcome"] in GIVES:  # two refusals tell nothing apart
            tally[measure].add(not same, where)


def _cost(case: Case, replies: Replies, right: list[bool | None], number: int, name: str, out: Json) -> None:
    """First ask against later ask, beside whether both were right. A cheaper wrong answer gets no credit."""
    turn, where = case.turns[number - 1], "%s turn %d" % (name, number)
    against = turn.cost_against or 0
    if turn.relation not in RELATIONS:
        raise ValueError(where + ": relation")
    first, later = replies[against - 1], replies[number - 1]
    if first is None or later is None or NOT_SUPPORTED in (first.get("outcome"), later.get("outcome")):
        return
    both = usable(first, case.turns[against - 1].do) and usable(later, turn.do)
    pair = {m: (first["usage"].get(m), later["usage"].get(m)) if both else (None, None) for m in USAGE}
    first_right, later_right = _right_after(case, right, against), _right_after(case, right, number)
    credit = both and first_right is True and later_right is True
    entry = {"where": where, "against": against, "relation": turn.relation, "note": turn.relation_note}
    out["cost"].append(
        {**entry, "first_right": first_right, "later_right": later_right, "credit": credit, "usage": pair}
    )
    if turn.relation == "exact repeat" and credit:
        known = [(a, b) for m, (a, b) in pair.items() if m in NEVER_MORE and a is not None and b is not None]
        out["measures"]["repeat_not_dearer"].add(all(b <= a for a, b in known) if known else None, where)


def _right_after(case: Case, right: list[bool | None], number: int) -> bool | None:
    """A month has no answer of its own, so the next message shows whether it was run well."""
    if case.turns[number - 1].do == "say":
        return right[number - 1]
    return next((right[n] for n in range(number, len(case.turns)) if case.turns[n].do == "say"), None)


def _count(total: Json, usage: Json) -> None:
    for m in USAGE:
        if usage.get(m) is None:
            total[m]["missing"] += 1
        else:
            total[m]["sum"] += usage[m]
            total[m]["reported"] += 1
            total[m]["zero"] += usage[m] == 0

"""What a typed question says by itself, read by code so that an answer does not hang on the model.

The model plans the answer. This module adds the facts a question plainly asks for, finds the
nearest facts when the model gives up, and lets a single month through only if it was named.
"""

from __future__ import annotations

import re
from typing import Any

from cashflow.decide import privacy as pv

Plan = dict[str, Any]

MONTH_WORDS = [
    "janeiro january",
    "fevereiro february",
    "marco march",
    "abril april",
    "maio may",
    "junho june",
    "julho july",
    "agosto august",
    "setembro september",
    "outubro october",
    "novembro november",
    "dezembro december",
]
MONTHS = {w: n for n, ws in enumerate(MONTH_WORDS, 1) for w in ws.split()}
ONE_MONTH = re.compile(
    r"\b(n?est[ea]|n?ess[ea]|dest[ea]|dess[ea]|do|no|ultimo) mes\b(?! que vem)"
    r"|\bmes (atual|corrente|passado|anterior|retrasado)\b|\b(this|last|current|past|previous)"
    r" month\b"
)
MAY = re.compile(r"\bmay (?=(i|we|you|it|be|have|not)\b)")  # the verb, not the month
RANGE = re.compile(
    r"\b20\d\d\b|\bultim[oa]s\b|\b(last|past) \d+|\bdesde\b|\bsince\b|\ba partir\b|\bentre\b"
    r"|\bbetween\b"
    r"|\b(bi|tri|se)mestre\b|\bquarter\b|\b(este|esse|neste|nesse|deste|ultimo) ano\b|\bano"
    r" passado\b"
    r"|\b(this|last) year\b|\bate\b|\buntil\b"
)
FOLLOWS = re.compile(
    r"^\W*(e|mas|and|but|what about|how about)\b|\b(ali|ai|la|nisso|disso|ness[ea]|dess[ea]"
    r"|there)\b"
)
# The facts each kind of question plainly asks for. First match first; several may hold.
TOPICS = [
    (
        "overview",
        r"\bfinanc(as|es)\b|\bfinancial (health|situation)\b|\bresumo\b|\bvisao geral\b"
        r"|\boverview\b|\bsummary\b|\bhow am i doing\b|\bwhat (has )?changed\b"
        r"|\bresum[ae]\b|\bsum (it|this|that) up\b|\bsummari[sz]e\b"
        r"|\bcomo (eu )?(estou|to|ando)( de (grana|dinheiro))?\W*$"
        r"|\bminha situacao\b|\b(indo|estou|to) (bem|mal)\b|\bo que mudou\b|\boq mudou\b",
    ),
    (
        "cash_flow",
        r"\bsobr(a|ou|am|aram|ando)\b|\bno vermelho\b|\b(receitas?|entradas?) menos\b|\bpoupanca\b"
        r"|\bsavings? rate\b|\beconomizei\b|\b(did|have) i saved?\b|\bmais do (que|q) (gasto"
        r"|recebo|ganho)\b"
        r"|\bentra e quanto sai\b|\bincome (minus|vs)\b|\bleft over\b|\bin the red\b"
        r"|\bmore than i (earn|make|receive)\b|\bspend(ing)? more than\b|\bcomes? in and\b",
    ),
    (
        "one_offs",
        r"\besporadic|\bpontua(l|is)\b|\bavuls[oa]s?\b|\beventua(l|is)\b|\b(so )?uma( unica)? vez\b"
        r"|\bone[- ]?(off|time)s?\b|\bsporadic\b|\b(only|just) once\b|\bwon'?t (have|repeat)\b"
        r"|\bnao (terei|vou ter|se repet)",
    ),
    (
        "instalments",
        r"\bparcel(a|as|ado|ados|ada|adas)\b|\binstall?ments?\b|\bnao (terei|vou ter)\b",
    ),
    ("subscriptions", r"\bassinaturas?\b|\bsubscriptions?\b"),
    ("fees", r"\btarifas?\b|\bjuros\b|\biof\b|\b(bank|card) (fee|charge)s?\b|\binterest\b"),
    ("above_average", r"\bacima (do normal|da media)\b|\babove (average|normal)\b"),
    ("recurring", r"\b(custos?|gastos?|despesas?) fix[oa]s?\b|\bfixed (costs?|expenses?)\b"),
    (
        "unexplained",
        r"\bsem (explicacao|categoria)\b|\bfalta explicar\b|\bunexplained\b|\buncategori[sz]ed\b"
        r"|\b(no|without) (a )?(explanation|category)\b",
    ),
    (
        "changes",
        r"\bcorrigi\b|\bminhas (correcoes|mudancas)\b|\bi (corrected|changed)\b"
        r"|\bmy (corrections|changes)\b",
    ),
]
MONEY = re.compile(
    r"\b(gast|cust|despes|rend[ai]|receb|receit|salari|ganh|sobr|poup|economi|financ|dinheir"
    r"|gran[a]\b"
    r"|contas\b|parcel|carta[o]\b|cartoes|assinatur|pag(o|a|ar|uei|amento)|pix\b|transfer"
    r"|invest|aplica|saldo"
    r"|juros|tarif|iof\b|boleto|divid|emprest|compr[aeo]|banco|limite|patrimoni|spen[dt]|cost"
    r"|expens|income"
    r"|money|sav(e|ing)|bills?\b|subscri|pa(y|id)|budget|financ|bank|balance|buy|afford|debt"
    r"|loan|salary"
    r"|credit|earn|fees?\b|receiv|instal|purchase|bought|rent\b|salar|card\b)|\b\d{3,}\b|r\$|\breais\b"
)

# words that many category names share, and everyday words for a category that its name lacks
VAGUE = [
    "outra",
    "other",
    "categoria",
    "dinheiro",
    "money",
    "receita",
    "income",
    "pessoai",
    "person",
]
SAID = {
    "escola": "education",
    "colegio": "education",
    "faculdade": "education",
    "school": "education",
    "supermercado": "groceries",
    "supermarket": "groceries",
    "farmacia": "health",
    "pharmacy": "health",
    "viagem": "travel",
}
ADVISE = re.compile(
    r"\b(devo|deveria|vale a pena|worth|melhor|better|should|invist\w*|invest\w*)\b"
)


def fold(text: str) -> str:
    return " ".join(str(pv.fold(text)).split())


def topics(text: str) -> list[str]:
    """The facts a question plainly asks for."""
    t = fold(text)
    return [k for k, pattern in TOPICS if re.search(pattern, t)]


def categories(text: str, words: list[list[str]] | None, names: dict[str, str]) -> list[str]:
    """The categories that the words of a filter name, in either language; none if one does not, or
    if the request speaks of a payee or of the description."""
    if not words or re.search(
        r"\b(descri\w+|favorecid\w+|payee|chamad[ao]s?|named|called)\b", fold(text)
    ):
        return []
    known: dict[str, str] = {}
    for lab, name in names.items():
        for w in re.findall(r"[a-z]{4,}", fold(name) + " " + lab.replace("_", " ")):
            known.setdefault(w.rstrip("s"), lab)
    for w in VAGUE:
        known.pop(w, None)
    known.update(SAID)
    found = [known.get(w.rstrip("s")) for ws in words for w in ws if len(w) > 3]
    return sorted({x for x in found if x}) if found and all(found) else []


def about_money(text: str) -> bool:
    return bool(MONEY.search(fold(text)) or topics(text))


WHEN = (
    r"(o |a |the )?((inicio|comeco|fim|start|end) (de |do |of )?)?"
    r"(20\d\d-\d\d|\d\d?/20\d\d|20\d\d|(%s)\b(,? (de |of )?20\d\d)?"
    r"|mes passado|last month|ano passado|last year)"
    % "|".join(sorted(MONTHS, key=len, reverse=True))
)
SINCE = re.compile(
    r"\b(desde|a partir d[eo]|since|from|starting( in| from)?|depois d[eo]|after) " + WHEN
)
AFTER = re.compile(WHEN + r" (em|para) (diante|frente)\b|" + WHEN + r" onwards?\b")
# a period that has an end without a month's name
LAST = re.compile(
    r"\b(mes passado|ultimo mes|(este|esse|neste|nesse) mes|mes atual|ano passado|(este|neste) ano"
    r"|last month|this month|last year|this year|trimestre|semestre|quarter|primeiros|first)\b"
)


def named_months(text: str) -> set[int]:
    """The months a message names, as numbers."""
    t = fold(text)
    found = {MONTHS[w] for w in re.findall(r"[a-z]+", MAY.sub(" ", t)) if w in MONTHS}
    found |= {int(m) for m in re.findall(r"\b(0?[1-9]|1[0-2])/20\d\d\b", t)}
    return found | {int(m) for m in re.findall(r"\b20\d\d-(0[1-9]|1[0-2])\b", t)}


def names_end(text: str, month: str) -> bool:
    """Whether a message names this month (YYYY-MM) as the end of a period, and not only a start."""
    t = AFTER.sub(" ", SINCE.sub(" ", fold(text)))
    if LAST.search(t):
        return True
    got = named_months(t)
    return int(month[5:7]) in got if got else bool(re.search(r"\b%s\b" % month[:4], t))


def follows_on(text: str) -> bool:
    """Whether the message goes on from the one before it and says nothing about time."""
    t = fold(text)
    timed = named_months(text) or ONE_MONTH.search(t) or RANGE.search(t)
    return bool(FOLLOWS.search(t)) and not timed


def keep_period(plan: Plan, text: str, last: Plan, months: list[str]) -> Plan:
    """The plan with no single month and no limits of time that nobody asked for.

    A month counts if the message names it, or if the message follows up on an answer about it.
    A question that names one month and nothing else about time is about that month."""
    if "first_day" in plan["view"]:  # days were read by code (dates.read): no month beside them
        return dict(plan, view=dict(plan["view"]), month=None)
    t, named = fold(text), named_months(text)
    follows = bool(FOLLOWS.search(t))
    out = dict(plan, view=dict(plan["view"]))
    m = plan.get("month")
    if m:
        said = int(m[5:]) in named if named else bool(ONE_MONTH.search(t))
        if not (said or follows and not named and m == last.get("month")):
            out["month"] = None
    if not plan.get("saved"):
        before = last.get("view") or {}
        for k in ("from", "to"):
            said = bool(named or ONE_MONTH.search(t) or RANGE.search(t))
            if not (said or follows and out["view"].get(k) == before.get(k)):
                out["view"].pop(k, None)
    limited = {"from", "to"} & set(out["view"])
    if len(named) == 1 and not out["month"] and not limited and not RANGE.search(t):
        hit = [x for x in months if int(x[5:]) in named]
        out["month"] = hit[-1] if hit else None
    return out

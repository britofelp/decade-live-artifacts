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
        r"|\bmore than i (earn|make|receive)\b|\bspend(ing)? more than\b|\bcomes? in and\b"
        r"|\blucr(o|os|ei)\b|\bprofits?\b",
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
    r"\b(gast|cust|despes|rend[ai]|receb|receit|salari|ganh|sobr(?!e\b)|poup|economi|financ|dinheir"
    r"|gran[a]\b"
    r"|contas\b|parcel|carta[o]\b|cartoes|assinatur|pag(o|a|ar|uei|amento)|pix\b|transfer"
    r"|invest|aplica|saldo"
    r"|juros|tarif|iof\b|boleto|divid|emprest|compr[aeo]|banco|limite|patrimoni|spen[dt]|cost"
    r"|expens|income"
    r"|money|sav(e|ing)|bills?\b|subscri|pa(y|id)|budget|financ|bank|balance|buy|afford|debt"
    r"|loan|salary"
    r"|credit|earn|fees?\b|receiv|instal|purchase|bought|rent\b|salar|card\b)|\b(?!(?:19|20)\d\d\b)\d{3,}\b|r\$|\breais\b"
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

# "why is this payee housing?", and not "why did I spend so much there?"
WHY = re.compile(
    r"\b(por ?que|pq|why|how come|what makes|o que faz|(who|quem) (decided|put|set|chose|decidiu"
    r"|colocou|classificou|escolheu))\b"
)
AMOUNT = re.compile(
    r"\b(pag\w+|gast\w+|spen\w+|pa(y|id)\w*|receb\w+|much|many|quant[oa]s?|tant[oa]s?|more|less"
    r"|mais|menos|higher?|lower|alt[oa]|subiu|caiu|aument\w+|rose|went|cost|custou)\b"
)
KIND = re.compile(r"\b(categor\w+|classif\w+|label\w*|marcad[oa]s?|tagged|filed|C\d+)\b", re.I)


def fold(text: str) -> str:
    return " ".join(str(pv.fold(text)).split())


def topics(text: str) -> list[str]:
    """The facts a question plainly asks for."""
    t = fold(text)
    return [k for k, pattern in TOPICS if re.search(pattern, t)]


# what no transaction holds (picture.MISSING), and the words that only say where it is kept
NOT_HERE = re.compile(
    r"\b(saldos?|balances?|limites?|limits?|net worth|patrimonio|invest\w*|aplicac\w+|acoes|shares"
    r"|stocks?|contas?|bancari[oa]s?|bancos?|banks?|accounts?|carta[o]|cartoes|cards?|credit[o]?"
    r"|dinheiro|grana|money|cash|tenho|have)\b"
)


ACCOUNT = re.compile(  # a balance or a limit, however the reading names it
    r"\b((bank|account) balances?|saldo (da|na|em) conta|saldo bancario|(credit|card) limit"
    r"|limite (do|no|de) (meu )?(cartao|credito)|net worth|patrimonio"
    r"|(have|got) in (the|my) (bank|account)|ten?ho (no banco|na conta))\b"
)


def only_not_here(text: str, cannot: list[str]) -> bool:
    """Whether all of a question is about what no transaction holds: a balance, a limit, an
    investment, or something that is not in a bank at all."""
    if set(cannot) & {"future", "calculation"}:
        return False
    if "balance" not in cannot:  # "where does my money go" is here, whatever the model said
        return "outside" in cannot and not about_money(text)
    return not topics(text) and not MONEY.search(NOT_HERE.sub(" ", fold(text)))


def why_there(text: str) -> bool:
    """Whether a question asks why something is in a category, if it names one; not why an amount is
    what it is."""
    t = fold(text)
    return bool(WHY.search(t)) and not AMOUNT.search(t)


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
ONWARDS = re.compile(r"\b(em diante|para frente|onwards?)\b")
UNTIL = re.compile(
    r"\b(ate|until|till|through|up to|before|antes d[eo]|than|do que|compared (to|with)|vs) " + WHEN
)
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


# calendar periods, by how many months they have
UNITS = {
    "mes": 1, "meses": 1, "month": 1, "months": 1, "trimestre": 3, "trimestres": 3, "quarter": 3,
    "quarters": 3, "semestre": 6, "semestres": 6, "ano": 12, "anos": 12, "year": 12, "years": 12,
}  # fmt: skip
COUNTS = {
    w: n
    for n, ws in enumerate(
        ["um", "dois two", "tres three", "quatro four", "cinco five", "seis six", "sete seven"]
        + ["oito eight", "nove nine", "dez ten", "onze eleven", "doze twelve"],
        1,
    )
    for w in ws.split()
}
# "the three biggest expenses", "top 3", "as 3 maiores", and one for "my biggest expense"
_N = r"(?P<n>\d{1,3}|duas|tres|%s)" % "|".join(sorted(COUNTS, key=len, reverse=True))
_BIG = (
    r"(?:biggest|largest|highest|greatest|main|most expensive|priciest|costliest|maior(?:es)?"
    r"|principa(?:l|is)|mais car[oa]s?|mais alt[oa]s?)"
)
_ITEM = (
    r"(?:expense|purchase|payment|transaction|category|payee|cost|transfer|gasto|despesa|compra"
    r"|pagamento|transacao|categoria|favorecido|custo|transferencia)"
)
_ITEMS = (
    _ITEM[:-1].replace("transacao", "transac(?:ao|oes)").replace("category", "categor(?:y|ies)")
)
_ITEMS += r")s?"
HOW_MANY = [
    re.compile(r"\btop %s\b" % _N),
    re.compile(
        r"\b%s (?:(?:single|my|meus|minhas) )?%s\b(?! d[eo]s? (?:%s))"
        % (_N, _BIG, "|".join(MONTHS))
    ),
    re.compile(r"\b(?:biggest|largest|highest|main|maiores|principais) %s\b" % _N),
    re.compile(r"\b%s %s\b[^.?!]{0,40}\b(?:most|mais|maiores|biggest|largest)\b" % (_N, _ITEMS)),
]
ONE = re.compile(
    r"\b%s (?:single )?%s\b(?! (?:categor|types?|group))|\b%s %s\b" % (_BIG, _ITEM, _ITEM, _BIG)
)


def how_many(text: str) -> int | None:
    """How many of the largest a question asks for, or None if it says no number."""
    t = fold(text)
    for form in HOW_MANY:
        m = form.search(t)
        if m:
            n = int(m["n"]) if m["n"].isdigit() else {"duas": 2}.get(m["n"]) or COUNTS[m["n"]]
            return n or None
    return 1 if ONE.search(t) else None


_UNIT = "(?P<unit>%s)" % "|".join(sorted(UNITS, key=len, reverse=True))
# what stands before a period: a start, an end, or the other side of a comparison
_LEAD = (
    r"(?P<lead>\b(?:desde|since|a partir d[eo]|starting|ate|until|till|through|up to|before"
    r"|antes d[eo]|than|do que|que|vs|versus|against|contra|to|with|com|per|por) )?"
    r"(?:\b(?:in|no|o|the|ao|a) )?"
)
_FROM = {"desde", "since", "a partir de", "a partir do", "starting"}
# (how many of them ago, and whether it is a number of months back from now)
PERIODS = [
    (0, r"(?:n?est[ea]|n?ess[ea]|dest[ea]|dess[ea]|this|(?:the )?current) %s\b(?! (?:que|passad))"),
    (0, r"(?:(?:inicio|comeco) (?:d[eo]|dest[ea]) |(?:start|beginning) of (?:the |this )?)%s\b"
        r"(?! (?:de|of|que|passad|retras|anterior)\b)"),
    (0, r"%s (?:atual|corrente|to date)\b"),
    (0, r"(?<!fim )(?<!final )(?<!mes )(?<!meses )\b[dn]o %s\b"
        r"(?! (?:de|d[eo]s|passad[oa]|retrasad[oa]|anterior|que|em|seguinte|atual)\b)"),
    (2, r"%s retrasado\b|\b(?:the )?(?P<unit2>month|year|quarter) before last\b"),
    (1, r"(?:last|previous|prior) %s\b|\b(?P<unit2>%s) (?:passado|anterior)\b"),
    (1, r"(?:past|ultimo) (?P<unit>mes|month|trimestre|quarter|semestre)\b"),
    (None, r"(?:past|ultimo) (?P<unit>ano|year)\b"),
    (None, r"(?:last|past|previous|ultim[oa]s) (?P<n>\d\d?|%s) %s\b"),
]  # fmt: skip
# parts of a year, or an end of one: the year beside them is not the period
PART = re.compile(
    r"\b(bi|tri|quadri|se)mestres?\b|\bquarters?\b|\bhalf\b|\bmetade\b"
    r"|\b(primeir[oa]s?|ultim[oa]s?|first|last) (\w+ )?"
    r"(mes(es)?|dias?|semanas?|months?|days?|weeks?)\b"
    r"|\b(start|end|inicio|comeco|fim|final) (of|de|d[eo]|dest[ea])\b(?! semana)"
)


def periods(t: str) -> list[tuple[int | None, int, int, str, tuple[int, int]]]:
    """(units ago, or None for a number of months back from now; months in a unit; how many; what
    stands before it; where it is) for each relative period of a folded text."""
    out: list[tuple[int | None, int, int, str, tuple[int, int]]] = []
    names = "|".join(sorted(UNITS, key=len, reverse=True))
    for ago, form in PERIODS:
        form = form.replace("(?P<unit2>%s)", "(?P<unit2>" + names + ")")
        if "(?P<n>" in form:
            form = form % ("|".join(COUNTS), _UNIT)
        elif "%s" in form:
            form = form % _UNIT
        for m in re.finditer(_LEAD + "(?:%s)" % form, t):
            g = m.groupdict()
            if any(a < m.end() and m.start() < b for *_, (a, b) in out):
                continue
            n = g.get("n") or "1"
            size = UNITS[g.get("unit") or g["unit2"]]
            many = int(n) if n.isdigit() else COUNTS[n]
            out.append((ago, size, many, (g["lead"] or "").strip(), m.span()))
    return out


_EATING = [
    "comer",
    "comendo",
    "comida",
    "comidas",
    "comi",
    "comemos",
    "jantar",
    "jantando",
    "jantei",
    "almocar",
    "almocando",
    "almocei",
    "refeicao",
    "refeicoes",
    "lanche",
    "lanches",
]
_OUT_OF = re.compile(
    r",? ?\(?\b(?:excluding|except(?: for)?|not counting|not including|without(?: counting)?"
    r"|leaving (?:out|aside)|other than|apart from|besides|minus|but not|exceto|menos(?! em\b)"
    r"|tirando|sem(?: contar| considerar| incluir)?"
    r"|%(eat)sfora(?! (?:em|no|na|de|do)\b)|excluindo|descontando|desconsiderando"
    r"|mas nao|nao contando|a nao ser|(?P<but>but))"
    r"(?: (?:em|in|for|o|os|the|month|mes|months|meses|de|of|do|no|on))*"
    r" (?:%(m)s)\b(?:(?:,? (?:e|and|ou|or|nor|nem)|,|&)(?: (?:em|in|de|of|the|o))* (?:%(m)s)\b)*"
    r"(?P<year>,?(?: (?:de|of|do))? 20\d\d\b)?\)?"
    % {
        "eat": "".join("(?<!%s )" % w for w in _EATING),  # "comendo fora" is eating out
        "m": "|".join(sorted(MONTHS, key=len, reverse=True))
        + r"|(?:this|last|current|past|previous|est[ea]|ess[ea]|ultimo) (?:month|year|mes|ano)"
        r"|(?:month|year|mes|ano) (?:passad[oa]|atual|anterior)|20\d\d",
    }
)


def left_out(text: str) -> tuple[str, bool]:
    """(the text without the months or years it wants left out of the sum, whether there are any):
    "this year excluding March" is about this year, and nothing here leaves March out of it."""
    t = fold(text)
    for m in _OUT_OF.finditer(t):
        before = t[: m.start()]
        if m["but"] and not re.search(r"\b(all|every\w*|any|whole|entire|year|months?)\b", before):
            continue
        rest = before + " " + t[m.end() :]
        if m["year"] and re.search(r"\b(ano|year)\b", rest) and not periods(rest):
            rest = before + m["year"] + t[m.end() :]
        return left_out(rest)[0], True
    return text, False


# words that set a month beside a year, instead of saying which March it is
_BESIDE = re.compile(
    r"\b(highest|lowest|higher|lower|more|less|most|least|best|worst|rest|compar\w*|than|mais|menos"
    r"|maior|menor|melhor|pior|resto|do que|versus|vs)\b"
)
_SAME = re.compile(
    r"\b(same|mesm[oa]) (month|mes|period\w*|time|quarter|trimestre|epoca)\b|\bthis time\b"
    r"|\bepoca do ano\b|\b(natal|christmas|carnaval|easter|pascoa|reveillon)\b"
)


def _month_of(t: str, a: int, b: int) -> bool:
    """Whether the one month a folded text names is of the year at [a:b]: "March this year", "last
    year in March", and not "in March, and how much this year?"."""
    at = [m for m in re.finditer(r"[a-z]+", MAY.sub(lambda x: "#" * len(x.group()), t))
          if m.group() in MONTHS]  # fmt: skip
    if len(at) != 1:
        return not at
    m = at[0]
    if m.end() <= a:
        return bool(re.fullmatch(r"\W*(?:(?:de|do|of|in|no|na|the|la) ?)*", t[m.end() : a]))
    between = t[b : m.start()]
    return not re.search(
        r"\b(and|e|but|mas|or|ou|from|to|until|ate|desde|since)\b|[;?!]", between
    ) and (len(between.split()) <= 2 or not _BESIDE.search(t))


def period(text: str, months: list[str], whole: str | None = None) -> tuple[str, str] | None:
    """The one period a message names from the month on screen ("this year", "últimos 3 meses"), or
    the one year it names, or a month of it, as (first month, last month). None when it names none,
    several, an end without a start, or something to compare with: then the months stand as they
    were read.

    months: those with data, oldest first; the last is the month on screen, and no period that
    started goes beyond it. "The last 3 months" end with it, whole or not. whole: the last complete
    month, which is what "o último mês" and "the last month" mean: not always the one before."""
    t, now = fold(text), months[-1]
    t = re.sub(r"\b(year to date|ytd|so far this year)\b", "this year", t)
    at = int(now[:4]) * 12 + int(now[5:]) - 1

    def name(n: int) -> str:
        return "%04d-%02d" % (n // 12, n % 12 + 1)

    found, named = periods(t), named_months(t)
    if len(found) > 1 or _SAME.search(t):
        return None
    if found:
        ((ago, size, many, lead, (a, b)),) = found
        rest = t[:a] + " " + t[b:]
        if ago is None:
            first, last = at - size * many + 1, at
        else:
            first = at - at % size - size * ago
            last = first + size - 1
        if re.search(r"\b20\d\d\b", rest):
            return None
    else:
        years = re.findall(r"(?<![\d/-])(?<!r\$ )(?<!r\$)\b(20\d\d)\b(?![\d/-])", t)
        if len(years) != 1 or years[0] not in {m[:4] for m in months}:
            return None
        lead = (re.findall(_LEAD + years[0], t) or [""])[0].strip()
        first, size = int(years[0]) * 12, 12
        last, rest = first + 11, t.replace(years[0], " ")
        a = t.index(years[0])
        b = a + 4
    if lead and lead not in _FROM:
        return None
    if size == 12 and PART.search(rest):
        return None
    if named:
        ends = SINCE.search(t) or AFTER.search(t) or UNTIL.search(t) or ONWARDS.search(t)
        if len(named) > 1 or size != 12 or ends or found and ago is None:
            return None
        if not _month_of(t, a, b):
            return None
        first = last = first + next(iter(named)) - 1
    if lead:
        last = at
    if whole and re.search(r"\b(ultimo mes|the last month|past month)\b", t):
        return whole, name(at) if lead else whole
    return name(first), name(min(last, at))


def follows_on(text: str) -> bool:
    """Whether the message goes on from the one before it and says nothing about time."""
    t = fold(text)
    timed = named_months(text) or ONE_MONTH.search(t) or RANGE.search(t)
    return bool(FOLLOWS.search(t)) and not timed


def keep_period(
    plan: Plan, text: str, last: Plan, months: list[str], whole: str | None = None
) -> Plan:
    """The plan with no single month and no limits of time that nobody asked for.

    A month counts if the message names it, or if the message follows up on an answer about it.
    A question that names one month and nothing else about time is about that month."""
    if "first_day" in plan["view"]:  # days were read by code (dates.read): no month beside them
        return dict(plan, view=dict(plan["view"]), month=None)
    text = left_out(text)[0]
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
            if not (said or follows and out["view"].get(k) in (before.get(k), last.get("month"))):
                out["view"].pop(k, None)
                if out.get("also"):
                    out["also"] = {x: y for x, y in out["also"].items() if x != k}
    limited = {"from", "to"} & set(out["view"])
    if len(named) == 1 and not out["month"] and not limited and not RANGE.search(t):
        hit = [x for x in months if int(x[5:]) in named]
        out["month"] = hit[-1] if hit else None
    asked = period(text, months, whole)
    ends = out["view"].get("from"), out["view"].get("to")
    if not asked and not plan.get("saved") and ends[0] and ends[0] == ends[1] in months:
        asked = (ends[0], ends[0])  # one month, written as a period
    if asked:  # what the model made of "this year" does not matter
        one = asked[0] == asked[1] and asked[0] in months
        limits = {} if one else dict(zip(("from", "to"), asked))
        out["month"] = asked[0] if one else None
        for k in ("view", "also"):
            if out.get(k):
                kept = {x: y for x, y in out[k].items() if x not in ("from", "to")}
                out[k] = dict(kept, **limits)
    return out

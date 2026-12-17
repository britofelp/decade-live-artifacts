"""Checks on the sentences the model writes: numbers, advice, and what it says the data lacks."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from decimal import Decimal
from typing import Any

from cashflow.analyse import report
from cashflow.chat import intent, scope
from cashflow.util import echoes
from cashflow.web import texts
from cashflow.web import ui_data as ud

# the month names of each language; in English the short ones too
NAMES = {lang: t["format.months"].lower().split() for lang, t in texts.TEXTS.items()}
MONTHS = {
    "pt": "|".join(NAMES["pt"]),
    "en": "|".join("%s|%s" % (n, n[:3]) for n in NAMES["en"]) + "|sept",
}
ADVICE = re.compile(
    r"\b(recomend|aconselh|sugiro|sugest|invista|investir|vale a pena|dever?ia|you should"
    r"|cort(ar|e|es|ando)\b|reduzi(r|ndo)\b|reduza|economi(zar|ze)\b|evit(ar|e)\b|cancel(ar|e)\b"
    r"|troque\b"
    r"|recommend|advis(e|able)\b|advice\b|suggest|should\b|consider \w+ing\b|worth (it|\w+ing)\b"
    r"|cut(s|ting)?\b|reduc(e|ing)\b|save\b|saving (money|on)\b|avoid(ing)?\b"
    r"|cancel(l?ing)?\b|spend less\b|invest(ing)?( in)?\b|switch to\b|try to\b"
    r"|you (could|might|may want)\b|you'd better\b|good idea\b)",
    re.I,
)
# the period is always among the facts, so this is false
NO_PERIOD = re.compile(
    r"\b(não|nao|sem|not|doesn't|don't)\b[^.]{0,30}?\b(inform|indic|diz|especific|mostr|traz"
    r"|sei|sab"
    r"|conhec|say|state|specif|give|show|know)\w*\s+(?:(?!no\b|in\b)\w+\s+){0,4}(per[ií]odo"
    r"|period)\b"
    r"|per[ií]odo[^.]{0,20}(desconhecid|não (é |foi )?(informad|indicad|conhecid))"
    r"|\bperiod[^.]{0,20}(unknown|unclear|not (known|given|stated|shown|specified))"
    r"|\b(unknown|unclear|unspecified) period\b|\bno period (is |was )?(given|stated|specified)",
    re.I,
)
VARIES = re.compile(
    r"(vari|diferen|oscil|\bvary|differ|fluctuat)[^.;]{0,50}?\b%d(?:[.,]0+)?\s?%%"
    r"|\bwithin %d(?:[.,]0+)?\s?%% of (each other|one another)" % (ud.TOLERANCE, ud.TOLERANCE),
    re.I,
)
REASON = re.compile(
    r"motivo|finalidade|prop[óo]sito|purpose|reason|para que |what (it|they|this|these) \w+ for",
    re.I,
)

# "Os dados não cobrem ...": a sentence that says something is missing. Read on folded text.
NOT = r"\b(nao|nem|sem|nenhum|nenhuma|faltam?|not|no|without|lacks?|missing|\w+n't|cannot)\b"
PASSIVE = (
    r"\b(est(a|ao)|apare\w+|consta|constam|disponive\w+|informad\w+|inclui?d[oa]s?|cobert[oa]s?|available|shown"
    r"|listed|given|included|recorded|stated|covered|present|found|in the (data|statements?))\b"
)
ACTIVE = (
    r"\b(dados?|extratos?|informac\w+|inform(a|am|ar)|cobr(e|em|ir)|inclu(i|em|ir)|mostr(a|am|ar)"
    r"|traz|trazem|contem|diz|dizem|indic(a|am|ar)|registr\w+|fornec\w+|data|information|cover|include|show"
    r"|contain|provide|records?|(cover|include|show|contain|provide|state|report|list)s"
    r"|(say|tell|give|state|report|list)s?)\b"
)
LACKS = re.compile(
    r"%s[^.]{0,80}?(%s|%s)|\b(data|statements?) (lacks?|is missing|misses)\b"
    % (NOT, PASSIVE, ACTIVE)
)
# Everything the data really lacks (picture.MISSING), in the words people use for it.
# What every total leaves out (questions.facts, "left_out"), two or more of them in one list.
APART = (
    r"(?:(?:\w+ )?(?:movimentos?|transferencias?|moves?|transfers?) (?:entre|between) "
    r"(?:(?:as|suas|your|their) )*(?:contas(?: proprias)?|own accounts)"
    r"|(?:seus |your )?(?:investimentos?|aplicacoes|investments?)|cambio|currency exchange)"
)
TRULY = [
    r"\b%s(?:(?:,? (?:e|and|ou|or|nem|nor) |, )%s)+\b" % (APART, APART),
    r"\bsaldos?( (atua(l|is)|bancarios?|em conta|d[ea]s? contas?( \w+)?|no banco))?(?! d[oe]"
    r" mes)\b",
    r"\b(account|bank|current) balances?\b|\bbalances?\b(?! (of|for) the month)",
    r"\blimites?( (de credito|do cartao|de cartao))?\b|\bcredit limits?\b",
    r"\b(valor(es)? (d[eoa]s? |em |investidos? (em )?)?)?(seus )?investimentos?\b|\bpatrimonio\b",
    r"\b(the )?(current |market )?values? of (the |your )?investments?\b",
    r"\binvestment( values?| balances?)?s?\b|\bnet worth\b",
    r"\b(depois|apos|a partir|alem) d[eo]\b.*|\bfutur[oa]s?\b|\bprevis(ao|oes)\b|\bforecasts?\b"
    r"|\bproximos? mes(es)?\b|\bmes que vem\b|\b(after|beyond)\b.*|\bfuture\b|\bnext months?\b",
    r"\btodos os dias\b|\b(o )?(restante|resto) do mes\b|\bmes (inteiro|completo)\b|\b(all"
    r"|every) days?\b"
    r"|\b(full|whole|complete) months?\b|\brest of the month\b",
    r"\b(movimentos?|transferencias?) entre (as )?(suas )?contas( proprias)?\b"
    r"|\b((moves?|transfers?) )?between (your |their )?own accounts\b",
    # why the person did something, and what a purchase was of: the bank never knows
    r"\b(why|por que|porque) (you|voce) (have |had |ja )?"
    r"(chose|choose|chosen|picked|decided|made|gave|give|given|set|put|label+ed|changed|paid|sent|spent|bought|did"
    r"|escolheu|decidiu|deu|colocou|classificou|marcou|mudou|pagou|enviou|mandou|gastou|comprou"
    r"|fez)\b( (it|this|that|these|those|them|there|so|in|to|the|a|o|as|os|is[st]o|ess[ea]s?"
    r"|est[ea]s?|ali|la|assim|category|categoria|label|choice|payment|pagamento|transactions?"
    r"|transac\w+)\b)*",
    r"\bwhat (was|were|you) (bought|purchased)\b|\bo que (foi comprado|voce comprou)\b"
    r"|\b(items?|products?) (bought|purchased)\b|\b(itens|produtos) comprados\b",
    r"\bsuficientes?( para projetar)?\b|\bprojet\w+\b|\benough\b( to project)?",
]
PURPOSE = re.compile(
    r"\b(motivos?|motives?|razao|razoes|finalidade|proposito|purposes?|reasons?)\b"
    r"|\bwhat (it|they|these|this|that"
    r"|(the|this|that|these|those) (payments?|transfers?|money|purchases?))"
    r" (was|were|is|are) for\b|\bpara que (serv\w+|fo(i|ram)|sao)\b"
)
# "(o banco não informa o motivo)" after a payment: true of each one, whatever follows it
IN_BRACKETS = re.compile(
    r"(?i)((o )?banco n[ãa]o (informa|informou|diz|d[áa]|indica) (o |a )?(motivo|finalidade)"
    r"|(motivo|finalidade) n[ãa]o informad[oa]( pelo banco)?|sem motivo informado"
    r"|((the )?bank (gives|gave|states) )?no (purpose|reason)( (is )?given)?( by the bank)?"
    r"|(purpose|reason) not given( by the bank)?)\)"
)
OF_PURPOSE = re.compile(
    r"\b(transferencias?|envios?|nenhuma?|remessas?|pessoas?|pagamentos?|lancamentos?|transac\w+|categorias?|enviad\w+"
    r"|recebid\w+"
    r"|dinheiro|gastos?|pessoais|transfers?|people|payments?|money|sent|received|category"
    r"|choices?|decisions?|escolhas?|decis(ao|oes)"
    r"|valor(es)?|transactions?|entries|uncategori[sz]ed|categories|spending|personal|amounts?)\b"
)
WORDS = """
a ao aos as o os um uma uns umas de do da dos das e ou nem em no na nos nas por para pelo pela
que com sobre seu sua seus suas se ja ainda tambem so cada esse essa esses essas este esta estes
estas isso ele ela eles elas qual quais quanto mas porem porque entao ate nao sem dado dados
banco banks bancos bank extrato extratos informacao informacoes ser foi sao estao ha ter tem
existe the of and or nor in on at about your you for any this that these those it is are does
not they by to valor valores desse dessa desses dessas deste desta destes destas disso nesse
nessa neste nesta nisso esses data information statement statements facts here nada mais
nothing more have has had been was were be which what who there their them we can could no so
only also but however though yet still each every here into as than other its how when where while
if out between with saber possivel consigo dizer ultimos primeiros dias
"""
FILLER = set(WORDS.split())


def plain(text: str, names: Sequence[str]) -> str:
    """The text as the report's check reads numbers: names out, amounts with a point, YYYY-MM."""

    lang = texts.now()
    names_of_months = MONTHS[lang]

    def number(word: str) -> int:
        return next(n for n, x in enumerate(NAMES[lang], 1) if x[:3] == word.lower()[:3])

    codes = re.findall(r"\bMCC (\d{4})\b", " ".join(names))
    for n in sorted(set(names), key=len, reverse=True):
        text = text.replace(n, " ")
    for code in codes:  # part of a payee's name, said without the rest of it
        text = re.sub(r"\bMCC:? %s\b" % code, " ", text)
    text = re.sub(r"\bC\d+\b", " ", text)
    if lang == "en":  # 15 August 2026 and August 15, 2026, then R$1,234.56
        text = re.sub("[–—]", ";", text)
        for order in (
            r"(?<![\d.,])(?P<d>\d{1,2})(?:st|nd|rd|th)?(?: of)? (?P<m>%s)\.?,? (?P<y>\d{4})\b",
            r"\b(?P<m>%s)\.? (?P<d>\d{1,2})(?:st|nd|rd|th)?,? (?P<y>\d{4})\b",
        ):
            text = re.sub(
                order % names_of_months,
                lambda m: "%s-%02d-%02d" % (m.group("y"), number(m.group("m")), int(m.group("d"))),
                text,
                flags=re.I,
            )
        text = re.sub(
            r"\b(%s)\.?(?: of|,)? (\d{4})\b" % names_of_months,
            lambda m: "%s-%02d" % (m.group(2), number(m.group(1))),
            text,
            flags=re.I,
        )
        text = re.sub(
            r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?![\d,])", lambda m: m.group().replace(",", ""), text
        )
        return re.sub(r"(?<=\s)-(?=\s)", ";", text)
    text = re.sub(
        r"(?<![\d.,])(\d{1,2})(?:º)? de (%s) de (\d{4})\b" % names_of_months,
        lambda m: "%s-%02d-%02d" % (m.group(3), number(m.group(2)), int(m.group(1))),
        text,
        flags=re.I,
    )
    text = re.sub(r"\b(\d{2})/(\d{2})/(\d{4})\b", r"\3-\2-\1", text)
    text = re.sub(
        r"\b(%s)(?: de |/| )(\d{4})\b" % names_of_months,
        lambda m: "%s-%02d" % (m.group(2), number(m.group(1))),
        text,
        flags=re.I,
    )
    text = re.sub(
        r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d{1,2}\b(?!\.\d)",
        lambda m: m.group().replace(".", "").replace(",", "."),
        text,
    )
    return re.sub(r"(?<=\s)[-–—](?=\s)", ";", text)


def with_year(text: str, facts: Any) -> str:
    """The text with the year added to each day that has none, "up to 10 August", if it is a date of
    the facts. Any other day stays as it is, a number the facts do not have."""
    days = {x[5:]: x for x in re.findall(r"\b\d{4}-\d\d-\d\d\b", str(facts))}
    names = MONTHS[texts.now()]

    def put(m: re.Match[str]) -> str:
        g = m.groupdict()
        month = g.get("n") or next(
            n for n, x in enumerate(NAMES[texts.now()], 1) if x[:3] == g["m"].lower()[:3]
        )
        return str(days.get("%02d-%02d" % (int(month), int(g["d"])), m.group()))

    no_year = r"(?![\w/]|[.,]\d|,? (?:de |of )?\d{4})"
    forms = [r"(?<![\d.,/-])(?P<d>\d\d?)(?:st|nd|rd|th|º)? (?:de |of )?(?P<m>%s)\b" % names]
    if texts.now() == "en":
        forms.append(r"\b(?P<m>%s)\.? (?P<d>\d\d?)(?:st|nd|rd|th)?" % names)
    else:
        forms.append(r"(?<![\d.,/-])(?P<d>\d\d?)/(?P<n>0?[1-9]|1[0-2])")
    for form in forms:
        text = re.sub(form + no_year, put, text, flags=re.I)
    return text


def flat(text: str, names: Sequence[str]) -> str:
    """The text folded, with amounts and months as the facts write them, names of payees kept."""
    return intent.fold(plain(NAMED.sub(" ", IN_BRACKETS.sub(")", text)), []))


def month_words(t: str) -> str:
    """A folded text with its months in words again, as `false_lack` reads them."""
    every = [intent.fold(x) for x in NAMES[texts.now()]]
    return re.sub(r"\b\d{4}-(0[1-9]|1[0-2])(?!\d)", lambda m: every[int(m[1]) - 1], t)


ASIDE = re.compile(r"\(([^()]*)\)")
# "agosto não está coberto por inteiro" is true of a month that misses days, and of no other
IN_PART = re.compile(
    r"\b(por inteiro|por completo|totalmente|inteiramente|completamente|fully|entirely|completely"
    r"|in full)\b"
)


def apart(text: str) -> str:
    """The text with each aside that holds a figure, or a claim of its own, as its own sentence.

    "A (R$ 10,00, sem finalidade informada) e B": what is said of A is not said of B."""
    found: list[str] = []

    def take(m: re.Match[str]) -> str:
        if not re.search(r"\d", m.group(1)) and not LACKS.search(intent.fold(m.group(1))):
            return m.group()
        found.append(m.group(1))
        return " "

    return ". ".join([ASIDE.sub(take, text)] + found)


# what there may be none of, by the count in the facts that says so
NONE_OF = {
    (
        "changes",
        "other_changes",
    ): r"\b(other |outras? )(changes?|corrections?|mudancas?|corre\w+)\b",
    ("changes", "answers"): r"\b(answers?|respostas?)\b",
    ("open_instalments", "purchases"): r"\b(open |card )*(instal+ments?)( (plans?|purchases?))?"
    r"( open)?\b|\b(compras? )?parcel\w+( em aberto| abertas?)?\b",
}


def nothing_of(known: dict[str, Any]) -> list[str]:
    """Patterns of the things the facts count as none: saying there are none is true."""
    return [p for (a, b), p in NONE_OF.items() if (known.get(a) or {}).get(b) == 0]


# the name of a category in a list, not a claim: "No category (R$ 10.00) and Travel"
NAMED = re.compile(r"\b(No category|Sem categoria)\b(?=\s*([(,;.]|and\b|or\b|e\b|ou\b|$))")


def false_lack(text: str, short: Iterable[str] = (), none: Sequence[str] = ()) -> str | None:
    """The part of a sentence that says the data lacks something it has, or None.

    Whatever is left of the claim once the things truly missing are taken out must be nothing.
    short: the months that miss days, "2026-08". none: what the facts count as none (nothing_of)."""
    lang, text = texts.now(), apart(IN_BRACKETS.sub(")", text))
    missing_days = [intent.fold(NAMES[lang][int(m[5:]) - 1]) for m in short]
    text = re.sub(
        r"(?i)\bwith(out)? no category\b|\bwithout (a )?category\b", "uncategorised", text
    )
    text = NAMED.sub(" ", text)
    for sentence in re.split(r"(?<=[^\d])[.;:!?](?:\s|$)|\b(?:mas|porem|but)\b", intent.fold(text)):
        for m in LACKS.finditer(sentence):
            start = m.start()
            if re.search(
                PASSIVE, m.group()
            ):  # "a renda não está nos dados": the object comes first
                start = max(sentence.rfind(", ", 0, start), 0)
            claim = sentence[start:]
            claim = re.sub(NOT, " ", claim, count=1)  # what stands between "não" and "dados" counts
            if PURPOSE.search(claim):
                # the bank gives no purpose for anything; what follows only says of what
                claim = re.split(r"\b(?:que|del[ea]s?|which|them)\b", claim)[0]
                claim = OF_PURPOSE.sub(" ", PURPOSE.sub(" ", claim))
            if IN_PART.search(claim):
                claim = IN_PART.sub(" ", claim)
                for month in missing_days:
                    claim = claim.replace(month, " ")
            for pattern in [*TRULY, *none]:
                claim = re.sub(pattern, " ", claim)
            claim = re.sub(ACTIVE, " ", re.sub(PASSIVE, " ", claim))
            extra = [w for w in re.findall(r"[a-z]+", claim) if len(w) > 1 and w not in FILLER]
            if extra:
                return " ".join(extra)
    return None


SUM = re.compile(
    r"\b(som(a|am|ou|aram|ando)|tota(l|is|liz\w+)|add(s|ed|ing)? up|sums?|altogether"
    r"|in all)\b",
    re.I,
)
MEAN = re.compile(
    r"\b(m[ée]di[ao]s?|mensa(l|is)|(por|ao|cada|a) m[êe]s|t[íi]pic\w+|average|typical|monthly"
    r"|on average|(per|a|each|every) month)\b",
    re.I,
)


WHOLE = re.compile(
    r"(?<!não de )(?<!não para )(?<!não são )(?<!not )(?<!not for )"
    r"(?:\btod[ao]s? (as|os|a|o) (suas? |seus? )?(sa[íi]das?|despesas?|gastos?)\b"
    r"|\ball (of )?(your |the )?(spending|expenses|money out)\b"
    r"|\b(total|overall|entire) (spending|expenses)\b)",
    re.I,
)
ALL_MONEY = re.compile(
    r"\b(tod[oa] (o )?(seu )?dinheiro|tudo( o| aquilo)?) que (ja )?(saiu|entrou|sai|entra)\b"
    r"|\b(all (of )?(the |your )?money|everything)( that| which)?( has| have)? "
    r"(left|went out|goes out|gone out|came in|comes in|come in)\b"
)
DENIED = re.compile(r"\b(nao|nem|not|never|isn't)\b[^.,;]{0,25}$")


def not_all(text: str, known: dict[str, Any]) -> bool:
    """Whether the text calls a total all the money that left or came in. Moves between own
    accounts are never in it. Of one payee it can be true, so there nothing is said."""
    if not {"left_out", "figures_are_only_of_categories"} & set(known):
        return False
    t = intent.fold(text)
    return any(not DENIED.search(t[: m.start()]) for m in ALL_MONEY.finditer(t))


def said_of_all(text: str, known: dict[str, Any]) -> bool:
    """Whether the figures of some categories are said to be of all the spending. "Not all your
    spending" and "all your spending on groceries" are true of the groceries."""
    asked = [x["category"] for x in known.get("figures_are_only_of_categories") or ()]
    of = r"\s+(on|in|with|com|em|n[oa]s?|d[eao]s?)\s+(the\s+|category\s+|categoria\s+)*(%s)\b" % (
        "|".join(re.escape(x) for x in asked)
    )
    return bool(asked) and any(
        not scope.DENIED.search(intent.fold(text[: m.start()]) + " ")
        or re.search(
            r"(?i)\b(not|não)\s+(only|just|só|apenas|somente)\b[^.,;]*$", text[: m.start()]
        )
        for m in WHOLE.finditer(text)
        if not re.match(of, text[m.end() :], re.I)
    )


MEDIAN = re.compile(r"\bm[ée]di[ao]s?\b|\baverage\b", re.I)


def amounts(facts: Any, key: str = "") -> tuple[set[Decimal], set[Decimal]]:
    """(monthly amounts, sums) among the facts, told apart by the names of their keys."""
    mean: set[Decimal] = set()
    total: set[Decimal] = set()
    if isinstance(facts, dict):
        for k, x in facts.items():
            unit = "mean" if "per_month" in k or "average" in k else "sum" if "sum_" in k else ""
            a, b = amounts(x, unit or key)
            mean, total = mean | a, total | b
    elif isinstance(facts, list):
        for x in facts:
            a, b = amounts(x, key)
            mean, total = mean | a, total | b
    elif isinstance(facts, str) and re.fullmatch(r"-?\d+\.\d\d", facts):
        (mean if key == "mean" else total if key == "sum" else set()).add(abs(Decimal(facts)))
    return mean, total


def wrong_unit(text: str, known: dict[str, Any], names: Sequence[str]) -> str | None:
    """A monthly average called a total, or a total called an average: the figure, or None."""
    mean, total = amounts(known)
    for sentence in re.split(r"(?<=[^\d])[.!?](?:\s|$)|(?<=\d)[.!?](?:\s|$)", plain(text, names)):
        hits = list(re.finditer(r"\d+\.\d\d\b", sentence))
        for n, m in enumerate(hits):
            x = Decimal(m.group())
            before = sentence[hits[n - 1].end() if n else 0 : m.start()]
            after = sentence[m.end() : hits[n + 1].start() if n + 1 < len(hits) else len(sentence)]
            right_after = re.split(r"[,;]", after)[0]
            if x in mean - total and SUM.search(before) and not MEAN.search(before + after):
                return m.group() + " is an amount per month, not a sum"
            by_month = MEDIAN.search(re.split(r"[,;:(]", before)[-1]) or MEAN.match(
                right_after.strip()
            )
            if x in total - mean and by_month and not SUM.search(before):
                return m.group() + " is a sum, not an amount per month"
    return None


USUAL = re.compile(
    r"\b(recorrent\w*|fix[oa]s?|recurring|fixed|regular(ly|es|mente)?|habitua(l|is|lmente)|usual(ly)?"
    r"|rotineir[oa]s?|routine)\b",
    re.I,
)
TYPICAL = re.compile(
    r"\bt[íi]pic[oa]s?\b|\btipicamente\b|\btypical(ly)?\b"
    r"|\b(m[êe]s|gastos?|despesas?) (norma(l|is)|comu(m|ns)|habitua(l|is))\b|\bnormalmente\b"
    r"|\b(normal|usual|ordinary) (month|spending|expenses)\b|\bnormally\b",
    re.I,
)
BREAK = r"[,;:()]|\b(?:of which|dos quais|das quais|sendo|com|e|and|with|includ\w+|inclu\w+)\b"


def of_everything(facts: Any, inside: bool = False) -> set[Decimal]:
    """The averages of all spending among the facts: the one-offs are in them."""
    out: set[Decimal] = set()
    if isinstance(facts, dict):
        for k, x in facts.items():
            mine = k.startswith("average_of_all_spending") or inside and k.startswith("average_")
            if mine and isinstance(x, str) and re.fullmatch(r"\d+\.\d\d", x):
                out.add(Decimal(x))
            elif k == "cash_flow":
                means = [y for z, y in x.items() if z.startswith("average_per_month")]
                out |= {Decimal(y["spending"]) for y in means if "spending" in y}
            else:
                out |= of_everything(x, k == "spending")
    return out


def called_usual(text: str, known: dict[str, Any], names: Sequence[str]) -> str | None:
    """An average of all spending called recurring, fixed or typical: the figure, or None."""
    means = of_everything(known)
    for sentence in re.split(r"(?<=[^\d])[.!?](?:\s|$)|(?<=\d)[.!?](?:\s|$)", plain(text, names)):
        hits = list(re.finditer(r"(?<![\d.-])\d+\.\d\d\b", sentence))
        for n, m in enumerate(hits):
            if Decimal(m.group()) not in means:
                continue
            start = hits[n - 1].end() if n else 0
            end = hits[n + 1].start() if n + 1 < len(hits) else len(sentence)
            near = re.split(BREAK, sentence[start : m.start()], flags=re.I)[-1]
            after = re.split(BREAK, sentence[m.end() : end], flags=re.I)[0]
            if USUAL.search(near) or USUAL.search(after) or TYPICAL.search(sentence):
                return (
                    m.group()
                    + " is the average of all spending, one-offs included, not a usual amount"
                )
    return None


MOVED = re.compile(
    r"\b(mov|chang|shift|alter|mud|afet|affect|updat|atualiz|restat|revis|differ)\w*"
)
ROSE = re.compile(
    r"\b(rais\w+|rose|went (up|down)|increas\w+|decreas\w+|reduc\w+|reduz\w+|lower\w*|aument\w+"
    r"|diminu\w+|subi\w*|cai\w*)\b"
)
THEIRS = re.compile(  # a change the person made, but not "and not because of your change"
    r"(?<!not )(?<!nao )(?<!not because of )(?<!nao por causa d[ae] )(?<!not by )(?<!rather than )"
    r"\b(your|su?as?) (own )?(changes?|corrections?|answers?|choices?|labels?|mudancas?|corre\w+"
    r"|respostas?|escolhas?)\b"
)
BANK = re.compile(
    r"\b(banks?|bancos?|(new|novos) (data|dados)|dados novos|statements?|extratos?)\b"
)
BY_PERSON = re.compile(
    r"(?<!not )(?<!nao )"
    r"\b(because of|because you|due to|caused by|by|por causa d\w+|porque voce|devido a\w*)\b"
    r"( (your|the|those|these|su?as?|[dn]?ess[ea]s?|[dn]?est[ea]s?))* ?"
    r"(changes?|corrections?|answers?|choices?|mudancas?|corre\w+|respostas?|escolhas?)?"
)


def wrong_cause(text: str, known: dict[str, Any], names: Sequence[str]) -> str | None:
    """A closed month said to have moved by anything but new data from the bank, or None. What the
    person says changes no total of money in or out."""
    moved = ((known.get("changes") or {}).get("closed_months_moved_by_new_bank_data") or {}).get(
        "months"
    )
    if not moved:
        return None
    for sentence in re.split(r"(?<=[^\d])[.;!?](?:\s|$)|(?<=\d)[.;!?](?:\s|$)", plain(text, names)):
        t = intent.fold(sentence)
        moves, theirs = MOVED.search(t), THEIRS.search(t)
        if not (moves or theirs and ROSE.search(t)) or not (
            any(m in t for m in moved) or re.search(r"\bclosed month|\bmes(es)? (ja )?fechad", t)
        ):
            continue
        by = BY_PERSON.search(t)
        if not BANK.search(t) or theirs or by and (by.group(3) or by[0].endswith(("you", "voce"))):
            return "closed months moved because of new data from the bank, not what the person said"
    return None


OWN = re.compile(r"_from_(\d{4}-\d\d)_to_(\d{4}-\d\d)$")
DAY = r"(\d{4}-\d\d)(?:-\d\d)?(?![\d-])"
TIMES = re.compile(
    r"%s\s+(?:a|ate|até|to|until|till|through)\s+(?:the end of\s+)?%s"
    r"|\b(?:entre|between)\s+%s\s+(?:e|and)\s+%s|(?<![\d-])%s" % ((DAY,) * 5),
    re.I,
)
Span = tuple[str, str]


def periods(facts: Any, own: Span | None = None, whole: Span | None = None) -> dict[Any, set[Any]]:
    """{amount: the periods it is the figure of}; a period of None means that the facts do not say.

    An average has its months in its name (picture.dated); the rest have them beside them."""
    out: dict[Any, set[Any]] = {}
    if isinstance(facts, dict):
        ends = [facts.get(k) for k in ("from", "to")]
        p = facts.get("period")
        if isinstance(p, dict) and p.get("from"):
            whole = (p["from"][:7], p["to"][:7])
        if all(isinstance(x, str) for x in ends):
            own = (str(ends[0])[:7], str(ends[1])[:7])
        elif isinstance(facts.get("month"), str):
            own = (facts["month"], facts["month"])
        for k, x in facts.items():
            m = OWN.search(k)
            mine: Span | None = own
            if m:
                mine = (m.group(1), m.group(2))
            elif k == "sum_of_period" and (own is None or own[0] == own[1]):
                mine = whole
            elif "average" in k and own and own[0] == own[1]:
                mine = None
            for amount, found in periods(x, mine, whole).items():
                out.setdefault(amount, set()).update(found)
    elif isinstance(facts, list):
        for x in facts:
            for amount, found in periods(x, own, whole).items():
                out.setdefault(amount, set()).update(found)
    elif isinstance(facts, str) and re.fullmatch(r"-?\d+\.\d\d", facts):
        out[abs(Decimal(facts))] = {own}
    return out


def wrong_period(text: str, known: dict[str, Any], names: Sequence[str]) -> str | None:
    """A figure said of months it is not the figure of, or None.

    The months of a figure are those named last before it in the sentence, or first after it and
    before the next figure. One of the two must fit."""
    of, text = periods(known), plain(text, names)

    def with_year(m: re.Match[str]) -> str:  # "de abril a 2026-07"
        n = next(i for i, x in enumerate(NAMES[texts.now()], 1) if x[:3] == m.group(1).lower()[:3])
        year = int(m.group(3)) - (n > int(m.group(4)))
        return "%d-%02d %s %s-%s" % (year, n, m.group(2), m.group(3), m.group(4))

    text = re.sub(
        r"\b(%s)\s+(a|e|até|to|and|through|until)\s+(\d{4})-(\d\d)" % MONTHS[texts.now()],
        with_year,
        text,
        flags=re.I,
    )
    for sentence in re.split(r"(?<=[^\d])[.!?](?:\s|$)|(?<=\d)[.!?](?:\s|$)", text):
        times = []
        for m in TIMES.finditer(sentence):
            got = [x for x in m.groups() if x]
            times.append((m.start(), m.end(), (got[0], got[-1])))
        hits = list(re.finditer(r"(?<![\d.-])\d+\.\d\d\b", sentence))
        for n, m in enumerate(hits):
            allowed = of.get(Decimal(m.group()), {None})
            if None in allowed or not times:
                continue
            until = hits[n + 1].start() if n + 1 < len(hits) else len(sentence)
            near = [t for a, b, t in times if b <= m.start()][-1:]
            near += [t for a, b, t in times if m.end() <= a < until][:1]
            if all(a == b for a, b in allowed):  # a month's own figure
                said = [t for _, _, t in times] if all(a == b for _, _, (a, b) in times) else []
            else:
                said = [t for t in near if t[0] != t[1]]
            if said and not set(said) & allowed:
                a, b = sorted(allowed)[0]
                right = a if a == b else "%s to %s" % (a, b)
                return "%s is the figure of %s, not of %s" % (
                    m.group(), right, " to ".join(dict.fromkeys(said[0])))  # fmt: skip
    return None


LANGUAGES = {"pt": "Brazilian Portuguese", "en": "English"}


def foreign(text: str, names: Sequence[str]) -> bool:
    """Whether a sentence is in the other language. Names of payees are left out of the count."""
    for n in sorted(set(names), key=len, reverse=True):
        text = text.replace(n, " ")
    found = (texts.language_of(x, 2) for x in re.split(r"(?<=[^\d])[.;:!?]\s", text))
    return any(x not in (None, texts.now()) for x in found)


END_OF_ONE = r"(?<=[^\d\s][.!?])\s+|(?<=\d[.!?])\s+(?=[A-ZÀ-Ý])"


def sentences(text: str) -> int:
    return len([x for x in re.split(END_OF_ONE, text) if x.strip()])


END = {"from": "first", "to": "last"}


# an amount written the way of the other language
OTHER_WAY = {
    "pt": re.compile(r"R\$\s?\d{1,3}(,\d{3})*\.\d{2}(?![\d.,]*\d)"),
    "en": re.compile(r"R\$\s?\d{1,3}(\.\d{3})*,\d{2}(?![\d.,]*\d)"),
}


def rejected(
    text: str,
    known: dict[str, Any],
    names: Sequence[str],
    full: Any = (),
    most: int = 4,
    lead: Any = (),
) -> str | None:
    """Every reason why a text may not be shown, or None.

    full: the amounts of a ranking, all needed. most: the sentences allowed. lead: of an overview,
    the figures the first sentence needs one of, and the averages the text needs one of."""
    if not text:
        return "empty"
    text, why = text.replace("’", "'"), []
    if foreign(text, names):
        why.append("not every sentence is in " + LANGUAGES[texts.now()])
    if len(text) >= 1500 or sentences(text) > most:
        why.append("too long: at most %d sentences" % most)
    spread = (known.get("stable") or {}).get("spread_percent")
    if spread and Decimal(spread) != ud.TOLERANCE and VARIES.search(text):
        why.append("the rule of %d%% given as how much the months vary" % ud.TOLERANCE)
    if NO_PERIOD.search(text):
        why.append("it says the period is unknown")
    if OTHER_WAY[texts.now()].search(text):
        why.append("amounts are written as %s" % ud.brl_pt(123456))
    p = known.get("period") or {}
    short = [p[k] for k in ("from", "to") if p.get(END[k] + "_month_complete") is False]
    advice = ADVICE.search(text)
    rest, covers = scope.read(flat(text, names), known, names, FILLER)
    if covers:
        why.append(covers)
    day = scope.of_days(flat(text, names), known, names)
    if day:
        why.append(day)
    sign = scope.wrong_sign(flat(text, names), known)
    if sign:
        why.append(sign)
    lack = false_lack(month_words(rest), short, nothing_of(known))
    if advice:
        why.append("a word of advice: " + advice.group())
    if lack:
        why.append("it says the data lacks something it has: " + lack)
    numbers = plain(with_year(text, known), names)
    if not report.numbers_ok(numbers, known):
        why.append("a number or month not in the facts: " + strange(numbers, known))
    if not report.keys_absent(text, known):
        why.append("a field name")
    if echoes(text):
        why.append("it repeats part of the instructions")
    if any(not carries(text, [x], names) for x in full):
        why.append("the list is not complete: give all its entries, each with its amount")
    if "share" not in known and said_of_all(text, known):
        why.append("the figures are of the category asked about, not of all the spending")
    if not_all(text, known):
        why.append(
            "not all the money that left or came in: moves between own accounts, investments and "
            "currency exchange are left out"
        )
    if lead and not carries(re.split(END_OF_ONE, text)[0], lead[0], names):
        why.append("the first sentence must be about the last complete month")
    if lead and not carries(text, lead[1], names):
        why.append("it does not compare the month with the average")
    unit = wrong_unit(text, known, names)
    if unit:
        why.append(unit)
    cause = wrong_cause(text, known, names)
    if cause:
        why.append(cause)
    usual = called_usual(text, known, names)
    if usual:
        why.append(usual)
    period = wrong_period(text, known, names)
    if period:
        why.append(period)
    return "; ".join(why) or None


def strange(text: str, known: dict[str, Any]) -> str:
    """The numbers of a text that are not in the facts, for the record and for the second try."""
    found = re.findall(r"[-+−]?\d[\d.,-]*\d|[-+−]?\d", text)
    return ", ".join(dict.fromkeys(x for x in found if not report.numbers_ok(x, known)))[:80]


def said_ok(text: str, known: dict[str, Any], names: Sequence[str]) -> bool:
    return rejected(text, known, names) is None


def carries(text: str, main: list[str], names: Sequence[str]) -> bool:
    """Whether the text has at least one of the main figures of a part of the answer."""
    got = {Decimal(x) for x in re.findall(r"\d+(?:\.\d+)?", plain(text, names))}
    return not main or any(abs(Decimal(x)) in got for x in main)

"""Checks on the sentences the model writes: numbers, advice, and what it says the data lacks."""

from __future__ import annotations

import re
from decimal import Decimal
from typing import Any

import intent
import report
import ui_data as ud

NAMES = [ud.month_pt("2000-%02d" % m).split()[0] for m in range(1, 13)]
MONTHS = "|".join(NAMES)
ADVICE = re.compile(
    r"\b(recomend|aconselh|sugiro|sugest|invista|investir|vale a pena|dever?ia|you should"
    r"|cort(ar|e|es|ando)\b|reduzi(r|ndo)\b|reduza|economi(zar|ze)\b|evit(ar|e)\b|cancel(ar|e)\b"
    r"|troque\b)",
    re.I,
)
# the period is always among the facts, so this is false
NO_PERIOD = re.compile(
    r"\b(não|nao|sem|not|doesn't|don't)\b[^.]{0,30}?\b(inform|indic|diz|especific|mostr|traz"
    r"|sei|sab"
    r"|conhec|say|state|specif|give|show|know)\w*\s+(?:(?!no\b|in\b)\w+\s+){0,4}(per[ií]odo"
    r"|period)\b"
    r"|per[ií]odo[^.]{0,20}(desconhecid|não (é |foi )?(informad|indicad|conhecid))",
    re.I,
)
VARIES = re.compile(r"(vari|diferen|oscil)[^.;]{0,50}?\b%d(?:[.,]0+)?\s?%%" % ud.TOLERANCE, re.I)
REASON = re.compile(r"motivo|finalidade|prop[óo]sito|purpose|para que ", re.I)

# "Os dados não cobrem ...": a sentence that says something is missing. Read on folded text.
NOT = r"\b(nao|nem|sem|nenhum|nenhuma|faltam?|not|no|without|lacks?|missing|\w+n't|cannot)\b"
PASSIVE = (
    r"\b(est(a|ao)|apare\w+|consta|constam|disponive\w+|informad\w+|inclui?d\w+|available|shown)\b"
)
ACTIVE = (
    r"\b(dados?|extratos?|informac\w+|inform(a|am|ar)|cobr(e|em|ir)|inclu(i|em|ir)|mostr(a|am|ar)"
    r"|traz|trazem|contem|indic(a|am|ar)|registr\w+|fornec\w+|data|information|cover|include|show"
    r"|contain|provide|records?)\b"
)
LACKS = re.compile("%s[^.]{0,80}?(%s|%s)" % (NOT, PASSIVE, ACTIVE))
# Everything the data really lacks (picture.MISSING), in the words people use for it.
TRULY = [
    r"\bsaldos?( (atua(l|is)|bancarios?|em conta|d[ea]s? contas?( \w+)?|no banco))?(?! d[oe]"
    r" mes)\b",
    r"\b(account|bank|current) balances?\b|\bbalances?\b",
    r"\blimites?( (de credito|do cartao|de cartao))?\b|\bcredit limits?\b",
    r"\b(valor(es)? (d[eoa]s? |em |investidos? (em )?)?)?(seus )?investimentos?\b|\bpatrimonio\b",
    r"\binvestment( values?| balances?)?s?\b|\bnet worth\b",
    r"\b(depois|apos|a partir|alem) d[eo]\b.*|\bfutur[oa]s?\b|\bprevis(ao|oes)\b|\bforecasts?\b"
    r"|\bproximos? mes(es)?\b|\bmes que vem\b|\b(after|beyond)\b.*|\bfuture\b|\bnext months?\b",
    r"\btodos os dias\b|\b(o )?(restante|resto) do mes\b|\bmes (inteiro|completo)\b|\b(all"
    r"|every) days?\b"
    r"|\bfull months?\b|\brest of the month\b",
    r"\b(movimentos?|transferencias?) entre (as )?(suas )?contas( proprias)?\b|\bbetween own"
    r" accounts\b",
    r"\bsuficientes?( para projetar)?\b|\bprojet\w+\b|\benough\b",
]
PURPOSE = re.compile(
    r"\b(motivos?|finalidade|proposito|purposes?|reasons?)\b|\bpara que (serv\w+|fo(i|ram)|sao)\b"
)
OF_PURPOSE = re.compile(
    r"\b(transferencias?|pessoas?|pagamentos?|lancamentos?|transac\w+|categorias?|enviad\w+"
    r"|recebid\w+"
    r"|dinheiro|gastos?|pessoais|transfers?|people|payments?|money|sent|received|category"
    r"|valor(es)?)\b"
)
WORDS = """
a ao aos as o os um uma uns umas de do da dos das e ou nem em no na nos nas por para pelo pela
que com sobre seu sua seus suas se ja ainda tambem so cada esse essa esses essas este esta estes
estas isso ele ela eles elas qual quais quanto mas porem porque entao ate nao sem dado dados
banco banks bancos bank extrato extratos informacao informacoes ser foi sao estao ha ter tem
existe the of and or nor in on at about your you for any this that these those it is are does
not they by to valor valores desse dessa desses dessas deste desta destes destas disso nesse
nessa neste nesta nisso esses data information statement statements facts here nada mais
nothing more saber possivel consigo dizer ultimos primeiros dias
"""
FILLER = set(WORDS.split())


def plain(text: str, names: list[str]) -> str:
    """The text as the report's check reads numbers: names out, amounts with a point, YYYY-MM."""

    def number(word: str) -> int:
        return NAMES.index(word.lower()) + 1

    for n in sorted(set(names), key=len, reverse=True):
        text = text.replace(n, " ")
    text = re.sub(r"\bC\d+\b", " ", text)
    text = re.sub(
        r"(?<![\d.,])(\d{1,2})(?:º)? de (%s) de (\d{4})\b" % MONTHS,
        lambda m: "%s-%02d-%02d" % (m.group(3), number(m.group(2)), int(m.group(1))),
        text,
        flags=re.I,
    )
    text = re.sub(r"\b(\d{2})/(\d{2})/(\d{4})\b", r"\3-\2-\1", text)
    text = re.sub(
        r"\b(%s)(?: de |/| )(\d{4})\b" % MONTHS,
        lambda m: "%s-%02d" % (m.group(2), number(m.group(1))),
        text,
        flags=re.I,
    )
    text = re.sub(
        r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d{1,2}\b(?!\.)",
        lambda m: m.group().replace(".", "").replace(",", "."),
        text,
    )
    return re.sub(r"(?<=\s)[-–—](?=\s)", ";", text)


def false_lack(text: str) -> str | None:
    """The part of a sentence that says the data lacks something it has, or None.

    Whatever is left of the claim once the things truly missing are taken out must be nothing."""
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
            for pattern in TRULY:
                claim = re.sub(pattern, " ", claim)
            claim = re.sub(ACTIVE, " ", re.sub(PASSIVE, " ", claim))
            extra = [w for w in re.findall(r"[a-z]+", claim) if len(w) > 1 and w not in FILLER]
            if extra:
                return " ".join(extra)
    return None


SUM = re.compile(
    r"\b(som(a|am|ou|aram|ando)|tota(l|is|liz\w+)|add(s|ed)? up|sums?|altogether)\b", re.I
)
MEAN = re.compile(
    r"\b(m[ée]di[ao]s?|mensa(l|is)|(por|ao|cada|a) m[êe]s|t[íi]pic\w+|average|typical|monthly"
    r"|(per|a|each|every) month)\b",
    re.I,
)


WHOLE = re.compile(
    r"(?<!não de )(?<!não para )(?<!não são )(?<!not )(?<!not for )"
    r"(?:\btod[ao]s? (as|os|a|o) (suas? |seus? )?(sa[íi]das?|despesas?|gastos?)\b"
    r"|\ball (your |the )?(spending|expenses|money out)\b)",
    re.I,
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


def wrong_unit(text: str, known: dict[str, Any], names: list[str]) -> str | None:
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


def sentences(text: str) -> int:
    return len(
        [
            x
            for x in re.split(r"(?<=[^\d\s][.!?])\s+|(?<=\d[.!?])\s+(?=[A-ZÀ-Ý])", text)
            if x.strip()
        ]
    )


def rejected(
    text: str, known: dict[str, Any], names: list[str], full: Any = (), most: int = 4
) -> str | None:
    """Every reason why a text may not be shown, or None.

    full: the amounts of a ranking, all needed. most: the sentences allowed."""
    if not text:
        return "empty"
    why = []
    if len(text) >= 1500 or sentences(text) > most:
        why.append("too long: at most %d sentences" % most)
    spread = (known.get("stable") or {}).get("spread_percent")
    if spread and Decimal(spread) != ud.TOLERANCE and VARIES.search(text):
        why.append("the rule of %d%% given as how much the months vary" % ud.TOLERANCE)
    if NO_PERIOD.search(text):
        why.append("it says the period is unknown")
    advice, lack = ADVICE.search(text), false_lack(text)
    if advice:
        why.append("a word of advice: " + advice.group())
    if lack:
        why.append("it says the data lacks something it has: " + lack)
    if not report.numbers_ok(plain(text, names), known):
        why.append("a number or month not in the facts: " + strange(plain(text, names), known))
    if not report.keys_absent(text, known):
        why.append("a field name")
    if any(not carries(text, [x], names) for x in full):
        why.append("the list is not complete: give all its entries, each with its amount")
    if known.get("figures_are_only_of_categories") and "share" not in known and WHOLE.search(text):
        why.append("the figures are of the category asked about, not of all the spending")
    unit = wrong_unit(text, known, names)
    if unit:
        why.append(unit)
    return "; ".join(why) or None


def strange(text: str, known: dict[str, Any]) -> str:
    """The numbers of a text that are not in the facts, for the record and for the second try."""
    found = re.findall(r"[-+−]?\d[\d.,-]*\d|[-+−]?\d", text)
    return ", ".join(dict.fromkeys(x for x in found if not report.numbers_ok(x, known)))[:80]


def said_ok(text: str, known: dict[str, Any], names: list[str]) -> bool:
    return rejected(text, known, names) is None


def carries(text: str, main: list[str], names: list[str]) -> bool:
    """Whether the text has at least one of the main figures of a part of the answer."""
    got = {Decimal(x) for x in re.findall(r"\d+(?:\.\d+)?", plain(text, names))}
    return not main or any(abs(Decimal(x)) in got for x in main)

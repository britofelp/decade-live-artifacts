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
LACKS = re.compile("%s[^.]{0,40}?(%s|%s)" % (NOT, PASSIVE, ACTIVE))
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
not they by to data information statement statements facts here nada mais nothing more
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
        r"\b(\d{1,2})(?:º)? de (%s) de (\d{4})\b" % MONTHS,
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
            claim = re.sub(LACKS, " ", claim, count=1)
            if PURPOSE.search(claim):
                claim = OF_PURPOSE.sub(" ", PURPOSE.sub(" ", claim))
            for pattern in TRULY:
                claim = re.sub(pattern, " ", claim)
            claim = re.sub(ACTIVE, " ", re.sub(PASSIVE, " ", claim))
            extra = [w for w in re.findall(r"[a-z]+", claim) if len(w) > 1 and w not in FILLER]
            if extra:
                return " ".join(extra)
    return None


def said_ok(text: str, known: dict[str, Any], names: list[str]) -> bool:
    spread = (known.get("stable") or {}).get("spread_percent")
    if spread and Decimal(spread) != ud.TOLERANCE and VARIES.search(text):
        return False
    if NO_PERIOD.search(text) or ADVICE.search(text) or false_lack(text):
        return False
    return bool(report.numbers_ok(plain(text, names), known) and report.keys_absent(text, known))


def carries(text: str, main: list[str], names: list[str]) -> bool:
    """Whether the text has at least one of the main figures of a part of the answer."""
    got = {Decimal(x) for x in re.findall(r"\d+(?:\.\d+)?", plain(text, names))}
    return not main or any(abs(Decimal(x)) in got for x in main)

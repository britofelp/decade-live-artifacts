"""What the pages say, in two languages, and how they write money, shares and dates.

Every sentence is in texts/pt.json and texts/en.json, under the same keys. A {name} in a sentence is
filled in by the caller. page.js has the same t() and the same formats;
tests/integration/test_pages_in_two_languages.py runs both and compares them. Only the
wording and the formats change with the language, never a figure.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
from collections.abc import Iterator, Sequence
from contextvars import ContextVar
from decimal import Decimal
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = ("en", "pt")  # the first is the one a new visitor sees
NBSP = " "


def load() -> dict[str, dict[str, str]]:
    out = {}
    for lang in LANGS:
        with open(os.path.join(HERE, "texts", lang + ".json"), encoding="utf-8") as f:
            out[lang] = json.load(f)
    return out


TEXTS = load()


def t(lang: str, key: str, **values: Any) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]), TEXTS[lang][key])


def number(lang: str, v: float | Decimal, digits: int = 0) -> str:
    """Half up, with the minus sign and the separators of the language."""
    units = int(round(abs(float(v)) * 10**digits, 6) + 0.5)
    s = "{:,.{}f}".format(units / 10**digits, digits)
    if lang == "pt":
        s = s.translate({ord(","): ".", ord("."): ","})
    return ("−" if v < 0 and units else "") + s


def coin(lang: str, symbol: str) -> str:
    return symbol + (NBSP if lang == "pt" else "")


def money(lang: str, cents: int) -> str:
    """R$ 1.986,05 and R$1,986.05"""
    return ("−" if cents < 0 else "") + coin(lang, "R$") + number(lang, abs(cents) / 100, 2)


def usd(lang: str, v: float, digits: int = 3) -> str:
    """A cost above zero is never written as zero."""
    least = 10.0**-digits
    if 0 < v < least:
        return t(lang, "format.under", x=coin(lang, "US$") + number(lang, least, digits))
    return coin(lang, "US$") + number(lang, v, digits if v else 0)


def axis(lang: str, cents: int) -> str:
    v, unit, digits = abs(cents) / 100, "", 0
    for size, key in ((1e6, "format.million"), (1e3, "format.thousand")):
        if v >= size:
            v, unit = v / size, NBSP + t(lang, key) if lang == "pt" else t(lang, key)
            digits = 0 if number(lang, v, 1).endswith("0") else 1
            break
    return ("−" if cents < 0 else "") + coin(lang, "R$") + number(lang, v, digits) + unit


def pct(lang: str, share: float | Decimal) -> str:
    return number(lang, 100 * share, 1) + "%"


def pct0(lang: str, share: float) -> str:
    return "<1%" if 0 < share < 0.01 else number(lang, 100 * share) + "%"


def month_name(lang: str, month: str) -> str:
    """Ago and Aug. A month is written 2026-08."""
    return t(lang, "format.months").split()[int(month[5:7]) - 1][:3].capitalize()


def month_long(lang: str, month: str) -> str:
    """agosto de 2026 and August 2026"""
    name = t(lang, "format.months").split()[int(month[5:7]) - 1]
    return name + (" de " if lang == "pt" else " ") + month[:4]


def month_short(lang: str, month: str) -> str:
    """ago/2026 and Aug 2026"""
    name = month_name(lang, month)
    return name.lower() + "/" + month[:4] if lang == "pt" else name + " " + month[:4]


def date(lang: str, day: str) -> str:
    """31/01/2026 and 31 Jan 2026"""
    if lang == "pt":
        return "/".join(reversed(day[:10].split("-")))
    return "%d %s %s" % (int(day[8:10]), month_name(lang, day), day[:4])


def day(lang: str, day: str) -> str:
    """31 jan and 31 Jan"""
    name = month_name(lang, day)
    return "%d %s" % (int(day[8:10]), name.lower() if lang == "pt" else name)


def day_month(lang: str, day: str) -> str:
    """31/01 and 31 Jan"""
    if lang == "pt":
        return "%s/%s" % (day[8:10], day[5:7])
    return "%d %s" % (int(day[8:10]), month_name(lang, day))


def seconds(lang: str, v: float) -> str:
    return t(lang, "format.seconds", n=number(lang, v)).replace(" ", NBSP)


# ---------------------------------------------------------------- the language of the moment
# The server sets it for each request, from the page's selector; the chat sets it for one reply,
# from the question. Outside both, text is in Portuguese, like all that was stored before.
_now: ContextVar[str] = ContextVar("lang", default="pt")


def now() -> str:
    return _now.get()


@contextlib.contextmanager
def use(lang: str | None) -> Iterator[None]:
    token = _now.set(lang if lang in LANGS else LANGS[0])
    try:
        yield
    finally:
        _now.reset(token)


def say(key: str, **values: Any) -> str:
    return t(now(), key, **values)


def many(key: str, n: int, **values: Any) -> str:
    """The sentence for one, or for any other number: key.one and key.other, with {n} filled in."""
    return say(key + (".one" if n == 1 else ".other"), **{"n": number(now(), n), **values})


def join(xs: Sequence[str], word: str) -> str:
    """a, b e c: word is "word.and" or "word.or"."""
    last = " %s " % say(word)
    return last.join(x for x in (", ".join(xs[:-1]), xs[-1]) if x) if xs else ""


# ---------------------------------------------------------------- which language is this in
WORDS = {
    "pt": "a o os as um uma de do da dos das em no na nos nas e é para pra por com que qual "
    "quais quanto quanta "
    "quantos quando como onde quem meu minha meus minhas eu me foi foram gastei gasto gastos "
    "recebi paguei "
    "pago mês mes ano mais menos não nao se isso esse essa este esta tenho tem posso vou devo "
    "quero mostre "
    "mostra são sao sobre entre até ate desde último ultimo últimos ultimos média media "
    "dinheiro conta contas "
    "cartão cartao fatura aluguel mercado salário salario receita despesa poupança poupanca "
    "ele ela arruma arrume arrumar corrige corrija corrigir muda mude mudar troca troque trocar "
    "altera altere divide divida aquele aquela aqueles aquelas aquilo essas esses estas estes isto "
    "disso disto dessa desse nisso ta tá errado errada pagamento pagamentos transferencia "
    "transferencias compra compras categoria categorias coisa tudo",
    "en": "the a an of in on at to for from by with and or is are was were be what which who "
    "when where how much "
    "many my i me you did do does can could should will would have has had spend spent "
    "spending earn earned "
    "income pay paid month months year last this that these those than more less not if it "
    "show money account "
    "accounts card bill rent groceries salary savings average between since until about over "
    "next per tell give list fix change wrong payment payments transfer transfers purchase "
    "category categories something everything them",
}
_WORDS = {lang: set(ws.split()) for lang, ws in WORDS.items()}

PT_END = re.compile(r"\w{3}(cao|coes|encias?)$")  # typed without its accents


def language_of(text: str, margin: int = 1) -> str | None:
    """The language a text is written in, from its small words, or None when that is not clear: the
    words of one language must outnumber the other's by the margin."""
    words = re.findall(r"[^\W\d_]+", text.lower())
    score = {lang: sum(w in _WORDS[lang] for w in words) for lang in LANGS}
    score["pt"] += sum(bool(re.search(r"[ãõçáâàéêíóôú]", w)) for w in words)
    score["pt"] += sum(w not in _WORDS["pt"] and bool(PT_END.search(w)) for w in words)
    best, other = sorted(LANGS, key=lambda lang: -score[lang])
    return best if score[best] - score[other] >= margin else None

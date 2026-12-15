"""What the pages say, in two languages, and how they write money, shares and dates.

Every sentence is in texts/pt.json and texts/en.json, under the same keys. A {name} in a sentence is
filled in by the caller. page.js has the same t() and the same formats; tests/test_texts.py runs
both and compares them. Only the wording and the formats change with the language, never a figure.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = ("pt", "en")  # the first is the one a new visitor sees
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


def number(lang: str, v: float, digits: int = 0) -> str:
    """Half up, with the minus sign and the separators of the language."""
    units = int(round(abs(v) * 10**digits, 6) + 0.5)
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


def pct(lang: str, share: float) -> str:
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


def seconds(lang: str, v: float) -> str:
    return t(lang, "format.seconds", n=number(lang, v)).replace(" ", NBSP)

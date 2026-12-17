"""Small shared helpers: integer cents, ISO dates, canonical JSON. Stdlib only (Python 3.9)."""

from __future__ import annotations

import datetime
import json
import os
import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, overload

Json = dict[str, Any]  # an object exactly as the bank sent it: its fields vary by bank and product

SENTINEL_YEAR = 1  # 0001-01-01 placeholder dates in the exports


@overload
def cents(s: None) -> None: ...
@overload
def cents(s: str) -> int: ...
def cents(s: str | None) -> int | None:
    """Decimal string ("12.3400") -> int cents, half away from zero. None -> None."""
    if s is None:
        return None
    return int((Decimal(str(s).strip()) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def money(obj: Json | None) -> tuple[int | None, str | None]:
    """{'amount': str, 'currency': str} -> (cents, currency); missing -> (None, None)."""
    if not obj or obj.get("amount") is None:
        return None, None
    return cents(obj["amount"]), obj.get("currency")


def amount(c: int) -> str:
    """int cents -> '1,234.56', for a person to read."""
    return "%s%s.%02d" % ("-" if c < 0 else "", format(abs(c) // 100, ","), abs(c) % 100)


ECHO = re.compile(
    r"\((?:also |exactly |or )?(?:written|copied|shown|given|stated|expressed)\b[^)]*\)"
    r"|\b(?:as|exactly as) (?:written|instructed|requested|it appears)\b"
    r"|\b(?:the|your) (?:json|prompt|instructions?|field names?)\b"
    r"|(?<![\d.,])(\d[\d.,]*\d)\s*\([^()\d]*-?(?:R\$\s?)?-?\1\)",
    re.I,
)


def echoes(text: str) -> bool:
    """The text repeats part of what the model was told, as in "-5.00 (written as -5.00)"."""
    return bool(ECHO.search(text))


def brl(c: int) -> str:
    """int cents -> '1234.56' (no thousands separator, deterministic)."""
    s = "-" if c < 0 else ""
    c = abs(c)
    return "%s%d.%02d" % (s, c // 100, c % 100)


def date_of(s: str | None) -> datetime.date | None:
    """ISO date/datetime string -> datetime.date; None, '' and 0001-01-01 -> None."""
    if not s:
        return None
    d = datetime.date.fromisoformat(str(s)[:10])
    return None if d.year == SENTINEL_YEAR else d


def is_sentinel(s: str | None) -> bool:
    return bool(s) and str(s)[:4] == "0001"


def parse_day(s: str) -> datetime.date:
    return datetime.date.fromisoformat(s)


def month_end(d: datetime.date) -> datetime.date:
    nxt = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return nxt - datetime.timedelta(days=1)


def month_ends(first: datetime.date, last: datetime.date) -> list[datetime.date]:
    """Month-end dates from first's month to last's month, inclusive."""
    out, d = [], month_end(first)
    while d <= month_end(last):
        out.append(d)
        d = month_end(d + datetime.timedelta(days=1))
    return out


def canonical(obj: object) -> bytes:
    """Canonical JSON bytes: sorted keys, fixed separators, UTF-8, trailing newline."""
    return (
        json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1, separators=(",", ": ")) + "\n"
    ).encode("utf-8")


def schema(section: str) -> str:
    """One section of schema.sql: what follows the line that starts with "-- [section]"."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
    with open(path, encoding="utf-8") as f:
        _, _, rest = f.read().partition("-- [%s]" % section)
    return rest.split("\n-- [")[0].partition("\n")[2]

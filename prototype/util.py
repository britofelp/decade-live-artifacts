"""Small shared helpers: money as integer cents, ISO dates, canonical JSON. Stdlib only (Python 3.9)."""

import datetime
import json
from decimal import Decimal, ROUND_HALF_UP

SENTINEL_YEAR = 1  # 0001-01-01 placeholder dates in the exports


def cents(s):
    """Decimal string ("12.3400") -> int cents, half away from zero. None -> None."""
    if s is None:
        return None
    return int((Decimal(str(s).strip()) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def money(obj):
    """{'amount': str, 'currency': str} -> (cents, currency); missing -> (None, None)."""
    if not obj or obj.get("amount") is None:
        return None, None
    return cents(obj["amount"]), obj.get("currency")


def brl(c):
    """int cents -> '1234.56' (no thousands separator, deterministic)."""
    s = "-" if c < 0 else ""
    c = abs(c)
    return "%s%d.%02d" % (s, c // 100, c % 100)


def date_of(s):
    """ISO date/datetime string -> datetime.date; None, '' and 0001-01-01 -> None."""
    if not s:
        return None
    d = datetime.date.fromisoformat(str(s)[:10])
    return None if d.year == SENTINEL_YEAR else d


def is_sentinel(s):
    return bool(s) and str(s)[:4] == "0001"


def parse_day(s):
    return datetime.date.fromisoformat(s)


def month_end(d):
    nxt = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return nxt - datetime.timedelta(days=1)


def month_ends(first, last):
    """Month-end dates from first's month to last's month, inclusive."""
    out, d = [], month_end(first)
    while d <= month_end(last):
        out.append(d)
        d = month_end(d + datetime.timedelta(days=1))
    return out


def canonical(obj):
    """Canonical JSON bytes: sorted keys, fixed separators, UTF-8, trailing newline."""
    return (
        json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1, separators=(",", ": ")) + "\n"
    ).encode("utf-8")

"""Ranges of days as people write them, in Portuguese and English. Code reads and checks them; the
model's own dates are never used."""

from __future__ import annotations

import datetime
import re
from typing import Any, NamedTuple, Optional

from cashflow.chat import intent


class Span(NamedTuple):
    first: str  # YYYY-MM-DD
    last: str
    guessed: bool  # the year, or the month, was not written: the latest one in the data


class BadDate(ValueError):
    """A range was written, and it cannot be. Holds the sentence key and its values."""

    def __init__(self, key: str, **values: str) -> None:
        super().__init__(key)
        self.key, self.values = key, values


Part = tuple[int, Optional[int], Optional[int]]  # day, month, year, as far as they were written

_MON = r"(?:%s)\b\.?" % "|".join(sorted(intent.MONTHS, key=len, reverse=True))
_DAY = r"\d{1,2}(?:º|o|st|nd|rd|th)?"
_YEAR = r"(?:,? (?:(?:de|do|of) )?(20\d\d)\b)?"
_FORMS = (
    r"(20\d\d)-(\d\d?)-(\d\d?)",
    r"(\d\d?)/(\d\d?)(?:/(20\d\d|\d\d))?",
    r"(%s) (?:(?:de|of) )?(%s)%s" % (_DAY, _MON, _YEAR),
    r"(%s) (?:the )?(%s)(?![\d/])%s" % (_MON, _DAY, _YEAR),
    r"(%s)(?![\d/.,]\d)" % _DAY,
)
_ANY = "(?:%s)" % "|".join(re.sub(r"\((?!\?)", "(?:", f) for f in _FORMS)
_THE = r"(?:(?:o|no|do|ao|the|on) )?(?:dias? )?(?:the )?"
_RANGE = re.compile(
    r"(?<![\w/,.-])(?P<lead>(?:(?:de|do|desde|entre|between|from) )?%s)(?P<a>%s)"
    r"(?P<sep> ?[-–—] ?| (?:a|ao|ate|e|to|until|till|through|thru|and) )"
    r"(?P<the>%s)(?P<b>%s)(?![\w/]|[.,]\d)" % (_THE, _ANY, _THE, _ANY)
)


def _part(text: str, month_first: bool) -> Part:
    for n, form in enumerate(_FORMS):
        m = re.fullmatch(form, text.strip())
        if not m:
            continue
        g = [re.sub(r"(?<=\d)(º|o|st|nd|rd|th)$", "", x or "") for x in m.groups()]
        if n == 0:
            return int(g[2]), int(g[1]), int(g[0])
        if n == 1:
            day, month = int(g[0]), int(g[1])
            if month_first:
                day, month = month, day
            return day, month, int(g[2]) + (2000 if len(g[2]) == 2 else 0) if g[2] else None
        if n == 4:
            return int(g[0]), None, None
        day_, month_ = (g[0], g[1]) if n == 2 else (g[1], g[0])
        return int(day_), intent.MONTHS[month_.rstrip(".")], int(g[2]) if g[2] else None
    raise ValueError(text)


def _date(y: int, m: int, d: int) -> datetime.date:
    try:
        return datetime.date(y, m, d)
    except ValueError:
        raise BadDate("days.impossible", day="%02d/%02d/%d" % (d, m, y)) from None


def _written(t: str) -> tuple[Part, Part] | None:
    """The first range of days of a folded text, or None. Two bare numbers are days only if the text
    calls them so: "10 a 20" may be money."""
    for m in _RANGE.finditer(t):
        both = re.findall(r"(?<!\d)(\d\d?)/(\d\d?)", m["a"] + " " + m["b"])
        # 4/10 to 4/20: only the American order makes sense
        month_first = any(int(y) > 12 for _, y in both) and all(int(x) <= 12 for x, _ in both)
        a, b = _part(m["a"], month_first), _part(m["b"], month_first)
        if m["sep"] in (" e ", " and ") and not re.match(r"(entre|between) ", m["lead"]):
            continue
        if a[1] is None and b[1] is None:
            said = "dia" in m["lead"] or "dia" in m["the"]
            said = said or bool(re.search(r"\d(st|nd|rd|th|º)", m["a"] + m["b"]))
            if not said:
                continue
            named = intent.named_months(t)
            year = re.search(r"\b(20\d\d)\b", t)
            if len(named) == 1:
                b = (b[0], next(iter(named)), int(year[1]) if year else None)
        return a, b
    return None


def read(text: str, last_day: str) -> Span | None:
    """The range of days a message names, or None. last_day: the last day with data."""
    got = _written(intent.fold(text))
    if not got:
        return None
    (d1, m1, y1), (d2, m2, y2) = got
    guessed = not (y1 or y2) or not (m1 or m2)
    end = datetime.date.fromisoformat(last_day)
    if not m1 and not m2:  # "from the 10th to the 20th": the latest month that has the first day
        m1, y1 = end.month, end.year
        if d1 > end.day or d2 < d1:
            m1, y1 = (m1 - 1, y1) if m1 > 1 else (12, y1 - 1)
        m2, y2 = (m1, y1) if d2 >= d1 else (m1 % 12 + 1, y1 + m1 // 12)
    elif not m1 and m2:  # "from the 25th to May 5th" starts the month before
        m1 = m2 if d1 <= d2 else (m2 - 2) % 12 + 1
    elif m1 and not m2:
        m2 = m1 if d1 <= d2 else m1 % 12 + 1
    m1, m2 = m1 or 1, m2 or 1
    turns = m2 < m1  # over the end of a year
    if y1 and y2:
        pass
    elif y2:
        y1 = y2 - turns
    elif y1:
        y2 = y1 + turns
    else:
        leap = (2, 29) in ((m1, d1), (m2, d2))
        for y in range(end.year, end.year - (5 if leap else 1), -1):
            try:
                first = _date(y, m1, d1)
                _date(y + turns, m2, d2)
            except BadDate:
                if y > end.year - 4 and leap:
                    continue
                raise
            break
        y1 = first.year - (first > end)
        y2 = y1 + turns
    a, b = _date(int(y1), m1, d1), _date(int(y2 or y1), m2, d2)
    if b < a:
        raise BadDate("days.backwards")
    return Span(a.isoformat(), b.isoformat(), guessed)


# parts of a week: no range of days says which days of it are meant
WEEK = re.compile(
    r"\b(fi(m|ns) de semana|sabados?|domingos?|feriados?|dias? (uteis|util)|weekends?|weekdays?"
    r"|saturdays?|sundays?|holidays?|(segundas?|tercas?|quartas?|quintas?|sextas?)-feiras?)\b"
)


# "my trip, April 10 to 20": the days say what the trip was, not the category called travel
TRIP = re.compile(
    r"\b(minha|nossa|essa|esta|aquela|a|da|na|my|our|the|that|this) (\w+ )?"
    r"(viagem|ferias|lua de mel|trip|vacation|holidays?|honeymoon)\b"
)


def put(prop: dict[str, Any], span: Span, text: str = "") -> dict[str, Any]:
    """A view or question of the model with the days the person wrote. A reply that gave up because
    of the days becomes the plain question: how much, and on what."""
    out = dict(prop)
    if out.get("op") not in ("view", "ask"):
        facts = ["total", "categories", "transactions"]
        out = {"op": "ask", "filter": {"direction": "out"}, "facts": facts}
    f = out.get("filter")
    if isinstance(f, dict) and "saved" not in f:
        keep = {k: x for k, x in f.items() if k not in ("from", "to", "first_day", "last_day")}
        if TRIP.search(intent.fold(text)) and keep.get("labels", ["travel"]) == ["travel"]:
            keep = {k: x for k, x in keep.items() if k not in ("labels", "words")}
        out["filter"] = dict(keep, first_day=span.first, last_day=span.last)
    out.pop("month", None)
    if out["op"] == "view":
        out.pop("display", None)
    return out

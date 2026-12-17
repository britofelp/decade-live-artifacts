"""Ranges of days and days of the week as people write them, in Portuguese and English. Code reads
and checks them; the model's own dates are never used."""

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
        return _latest(intent.fold(text), last_day)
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


# days no calendar here knows, so a range of days would count too much
HOLIDAYS = re.compile(r"\b(feriados?|holidays?)\b")
EVERY_DAY = re.compile(
    r"\b(total|no geral|ao todo|overall|in all|todos os dias|(all|every) days?|semana toda)\b"
)
# The days of the week, Monday first. Without "-feira" the first five are also "second" to "sixth".
_PT = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo")
_EN = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
WEEKEND, WORKDAYS = [5, 6], [0, 1, 2, 3, 4]
_WEEKEND = r"(?:fi(?:m|ns)|fina(?:l|is)) de semana|fds|week[- ]?ends?"
_WORK = (
    r"week[- ]?days?|(?:work(?:ing)?|business) days?|dias? (?:uteis|util)|dias? de semana"
    r"|durante a semana(?! (?:passada|de|do|que|em))|during the week(?! (?:of|before))"
)
_SURE = r"(?:%s)s?[- ]feiras?|sabados?|domingos?|(?<!black )(?<!good )(?<!cyber )(?:%s)s?" % (
    "|".join(_PT[:5]),
    "|".join(_EN),
)
_BARE = r"(?:%s)s?" % "|".join(_PT[:5])
DAY_WORD = re.compile(
    r"\b(?:(?P<weekend>%s)|(?P<work>%s)|(?P<sure>%s)|(?P<bare>%s))\b"
    % (_WEEKEND, _WORK, _SURE, _BARE)
)
_AND = re.compile(
    r" ?(?:,|/|&)? ?(?:(?:e|ou|and|or) )?(?:(?:as|aos?|nas?|nos?|on|a|o|the) )?(?:toda |every )?"
)
_TO = re.compile(r" ?(?:-|–|a|ate|to|through|thru|till|until) (?:(?:a|o) )?| ?[-–] ?")
# "na segunda" is Monday and "na segunda parcela" is the second: what stands around it tells
_BEFORE = re.compile(r"\b(?:as|nas|das|na|todas?|cada|numa|n?esta|n?essa|ultima|de) $")
_AFTER = re.compile(
    r"\W*$|[?.!;:)]|(?<=s), |,? (?:em|no|na|nos|nas|com|por|entre|ate|desde|durante|n?est[ea]"
    r"|n?ess[ea]"
    r"|dest[ea]|dess[ea]|quanto|quais|qual|eu|a (?:noite|tarde)|de manha|passadas?|on|in"
    r"|d[eo] (?:%s|20\d\d|mes|ano|cada))\b" % "|".join(intent.MONTHS)
)
_NOT = re.compile(
    r"\b(?:exceto|tirando|excluindo|sem(?: contar)?|fora|(?:tudo|todos os dias) menos|menos os"
    r"|nao(?: contando)?|except(?: for)?|excluding|without(?: counting)?|not(?: counting)?"
    r"|leaving out|other than|apart from|besides|(?:all|every|any)(?: \w+)? but|other \w+ than"
    r"|que nao (?:seja|sejam)|a nao ser)(?: (?:em|os?|as?|nos?|nas?|aos?|d[oa]s?|on|the))* $"
)
# "dias uteis menos sexta" takes a day out of those before it; "gasto menos as sextas" does not
_LESS = re.compile(r",? (?:menos|mas nao|but|minus)(?: (?:os?|as?|aos?|nas?|nos?|on|the))* ")
# one weekend or day, the latest: a range of days
_ONE = re.compile(
    r"\b(?:ultim[oa]|n?est[ea]|n?ess[ea]|last|this|past|previous) (?P<a>%s|%s|%s)\b"
    r"|\b(?P<b>%s|%s|%s) (?:passad[oa]|anterior)\b" % ((_WEEKEND, _SURE, _BARE) * 2)
)


# "a ultima sexta e sabado": what goes on from it is a day, so it is one
_AND_DAY = re.compile(r"(?:,| e| a| ate)(?: o| a)? (?:%s)\b" % _SURE)


def _number(word: str) -> int:
    """0 for Monday, in either language."""
    return next(n for n in range(7) if word.startswith((_PT[n], _EN[n])))


def _one(t: str) -> re.Match[str] | None:
    """Where a folded text names one weekend or one day, "last Friday", and not many."""
    for m in _ONE.finditer(t):
        word = m["a"] or m["b"]
        many = re.fullmatch(r"fins.*|finais.*|.*[^f]ds|.*s", word)
        if not many and (
            m["b"]
            or not re.fullmatch(_BARE, word)
            or _AFTER.match(t, m.end())
            or _AND_DAY.match(t, m.end())
        ):
            return m
    return None


def _run(t: str) -> tuple[int, int, list[int], bool] | None:
    """(start, end, the days in the order said, whether all between them count too) of the one
    weekend or day named, with the single days that go on from it: "last Friday and Saturday",
    "last Friday to Sunday"."""
    m = _one(t)
    if not m:
        return None
    word, end = m["a"] or m["b"], m.end()
    if re.fullmatch(_WEEKEND, word):
        return m.start(), end, WEEKEND, True
    days, through = [_number(word)], False
    while not through:
        to = _TO.match(t, end)
        go = to or _AND.match(t, end)
        more = re.compile(
            r"(?:(?:n?[oa]|the|on) )?(?:(?:last|ultim[oa]|this|n?est[ea]) )?(?P<day>%s|%s)\b"
            % (_SURE, _BARE)
        ).match(t, go.end() if go else end)
        if not go or not go.group().strip() or not more:
            break
        day = more["day"]
        many = day.endswith("s") or re.search(r"\b(ou|or)\b", go.group())
        if many or re.fullmatch(_BARE, day) and not _AFTER.match(t, more.end()):
            break
        days, end, through = days + [_number(day)], more.end(), bool(to)
    return m.start(), end, days, through


def _latest(t: str, last_day: str) -> Span | None:
    """The latest whole weekend, or the latest of that day, with data; inside the month or year
    named, if there is one. Of several days, the last one said is the latest."""
    run = _run(t)
    if not run:
        return None
    end, named = datetime.date.fromisoformat(last_day), intent.named_months(t)
    if len(named) == 1:
        month = next(iter(named))
        year = re.search(r"\b(20\d\d)\b", t)
        y = int(year[1]) if year else end.year - (month > end.month)
        after = datetime.date(y + month // 12, month % 12 + 1, 1)
        end = min(end, after - datetime.timedelta(days=1))
    elif re.search(r"\b20\d\d\b", t):
        years = re.findall(r"\b20\d\d\b", t)
        end = min(end, datetime.date(int(years[0]), 12, 31))
    days = run[2]
    last = end - datetime.timedelta(days=(end.weekday() - days[-1]) % 7)
    first = last
    for a, b in zip(days[-2::-1], days[:0:-1]):
        first -= datetime.timedelta(days=(b - a) % 7)
    return Span(first.isoformat(), last.isoformat(), True)


def _gaps(t: str) -> list[int] | None:
    """The days to count inside the range of "last Friday and Sunday", where a day is between."""
    run = _run(t)
    if not run or run[3]:
        return None
    days = run[2]
    return sorted({*days}) if any((b - a) % 7 != 1 for a, b in zip(days, days[1:])) else None


_COMPARES = re.compile(
    r"\b(mais|menos|more|less|maior(es)?|menor(es)?|higher|lower|when|quando|which|qual|quais"
    r"|compar\w*|differen\w*|diferenca)\b"
)
_EITHER = re.compile(r"\b(compar\w*|differen\w*|diferenca)\b")


def day_sets(text: str, apart: bool = False) -> list[tuple[int, list[int]]]:
    """(where, the days of the week) for each group of days a text names: "Saturdays and Sundays"
    is one group, "weekends or weekdays" is two. One date ("last Friday") is no day of the week.
    apart: "more on Fridays or Saturdays?" is two groups to compare."""
    t = intent.fold(text)
    one = _run(t)
    if one:
        t = t[: one[0]] + "#" * (one[1] - one[0]) + t[one[1] :]
    either = apart and bool(_EITHER.search(t))
    split = either or apart and bool(_COMPARES.search(t) and re.search(r"\b(or|ou)\b", t))
    words = list(DAY_WORD.finditer(t))

    def day(m: re.Match[str]) -> list[int]:
        word = m.group()
        return WEEKEND if m["weekend"] else WORKDAYS if m["work"] else [_number(word)]

    def joined(n: int, by: re.Pattern[str]) -> bool:
        """Whether the word after this one goes on from it."""
        return n + 1 < len(words) and bool(by.fullmatch(t[words[n].end() : words[n + 1].start()]))

    def ends(n: int) -> bool:
        """Whether what follows leaves this word a day, and not "second"."""
        if not words[n]["bare"]:
            return True
        more = joined(n, _AND) or joined(n, _TO)
        return ends(n + 1) if more else bool(_AFTER.match(t, words[n].end()))

    out: list[tuple[int, list[int]]] = []
    n, linked = 0, False  # linked: the word before was a day, and this one goes on from it
    without = False  # the group before is what is left without some days
    while n < len(words):
        m, before = words[n], t[: words[n].start()]
        less = bool(out) and bool(_LESS.fullmatch(t[words[n - 1].end() : m.start()]))
        fine = ends(n) and (not m["bare"] or linked or less or bool(_BEFORE.search(before)))
        if m.group() == "domingos" and re.search(r"\b(o|do|ao|pro|para|pra|to|com) $", before):
            fine = False  # a person's name
        if not fine:
            n, linked = n + 1, False
            continue
        days, last = day(m), n
        if len(days) == 1 and joined(n, _TO) and len(day(words[n + 1])) == 1:
            last = n + 1
            b = day(words[last])[0]
            days = [(days[0] + i) % 7 for i in range((b - days[0]) % 7 + 1)]
        days = sorted(days)
        no = less or bool(_NOT.search(before))
        if out and (no and {*days} < {*out[-1][1]} or linked and without and {*days} < {*range(7)}):
            kept = [x for x in out[-1][1] if x not in days]  # "weekdays except Friday"
            out[-1], without = (out[-1][0], kept), True
            linked, n = joined(last, _AND), last + 1
            continue
        if no:
            days = [x for x in range(7) if x not in days]
        both = sorted({*out[-1][1], *days}) if linked and out and not split else []
        if both and len(both) < 7:
            out[-1] = (out[-1][0], both)
        elif len(days) < 7:
            out.append((m.start(), days))
        without = no
        linked, n = joined(last, _AND), last + 1
    return out


def weekdays(text: str) -> list[int] | None:
    """The days of the week a message limits itself to, Monday as 0, or None. Of two groups, the
    first: the other is what it is compared with."""
    found = day_sets(text, apart=True)
    return found[0][1] if found else _gaps(intent.fold(text))


def compared(text: str) -> list[list[int]]:
    """The groups of days a message sets against each other, or nothing."""
    found = [days for _, days in day_sets(text, apart=True)]
    return found if len(found) > 1 else []


_N = r"(?:\d{1,3}|%s|few|couple of|poucos?)" % "|".join(intent.COUNTS)
_ORDER = (
    r"(?:first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|primeir[oa]s?|segund[oa]|terceir[oa]"
    r"|quart[oa]|quint[oa]|penultim[oa])"
)
_LAST = r"(?:last|past|previous|ultim[oa]s)"
_MONTH = r"(?:%s|months?|mes(?:es)?)" % "|".join(sorted(intent.MONTHS, key=len, reverse=True))
_EACH = re.compile(
    r"\b(?:cada|each|every|todos? os?|todo|any) (?:mes(?:es)?|months?|ano|year)\b|\bper month\b"
    r"|\bpor mes\b|\bmonthly\b"
)
# days that a question names in a way that no range or day of the week here stands for
_UNSURE = re.compile(
    r"\b{o} (?:{w}|{s}|{b}(?= (?:de|d[oa]|of|in|em)\b))\b"  # the first Saturday of April
    r"|\b(?:{l} {n} |{n} {l} )(?:{w}|{s}|{b})\b|\b{l} (?:fins de semana|weekends"
    r"|(?:{pt})s(?:[- ]feiras)?|sabados|domingos|(?:{en})s)\b"
    r"|\b(?:{w}|{one}) (?:before last|retrasad[oa]|before|seguinte)\b"
    r"|\b(?:except|menos|exceto|but|sem|tirando|excluding)(?: for)?(?: [oa]| the)?"
    r" (?:last|ultim[oa]|first|primeir[oa])\b(?! (?:month|year|mes|ano))"
    # part of a month, or days counted back from now
    r"|\b(?:{o}|last|ultima) (?:weeks?|semanas?|fortnight|quinzena|half|metade)"
    r"(?: (?:of|de|d[oa]|in|em|n[oa]|dest[ea]|dess[ea]))+ (?:the |this |last )*{m}\b"
    r"|\b(?:half|metade) (?:of|de|do|dest[ea])(?: the| this| last)? {m}\b"
    r"|\b(?:{o}|{l}|first|{l} os) {n} (?:days|weeks|dias|semanas)\b"
    r"|\b{n} (?:{l}|first|primeir[oa]s) (?:days|weeks|dias|semanas)\b"
    r"|\b(?:last|this|past|previous|current|n?est[ae]|[nd]?ess[ae]|ultima|dest[ae])"
    r" (?:week|semana)\b(?!-)"
    r"|\bsemana (?:passada|retrasada|atual)\b|\b(?:yesterday|ontem|anteontem)\b"
    r"|\b(?:spent|did i (?:spend|pay|buy|get)|gastei|compr(?:ei|as)|bought|paid|paguei|recebi)\b"
    r"[^?.!]*(?<!ate )(?<!until )(?<!to )(?<!till )\b(?:today|hoje)\b"
    # days this page has no calendar for
    r"|\b(?:no|on|at|over|during|durante o) (?:the )?(?:natal|christmas|carnaval|reveillon|ano novo"
    r"|new year'?s?|easter|thanksgiving|black friday"
    r"|dia d[aeo]s? (?:maes|pais|namorados|criancas|mulheres))\b(?! (?:gifts?|presents?))"
    r"|\b(?:na|durante a) (?:pascoa|black friday|semana santa)\b".format(
        o=_ORDER, w="(?:%s)" % _WEEKEND, s="(?:%s)" % _SURE, b=_BARE, l=_LAST, n=_N, m=_MONTH,
        pt="|".join(_PT[:5]), en="|".join(_EN), one="(?:%s|%s)" % ("|".join(_EN), "sabado|domingo"),
    )
)  # fmt: skip
_LEADS = (
    r"(?P<lead>desde|since|from|a partir d[eo]|after|depois d[eo]|before|antes d[eo]|until|till"
    r"|through|up to|ate|by)"
)
_SINCE = re.compile(r"desde|since|from|a partir d[eo]")
_DATE = re.compile(
    r"(?<![\w/,.-])(?:%s )?(?P<prep>(?:(?:on|o|no|ao|em|de|do|the|in|at) )*)"
    r"(?P<dia>dias? )?(?:the )?"
    r"(?P<d>%s)(?![\w/]|[.,]\d|-\d)" % (_LEADS, _ANY)
)


def _dates(t: str) -> list[tuple[re.Match[str], Part]]:
    """The single dates of a folded text. "Os 3 de abril", "em março 3 compras" and "3/12" of an
    instalment are none."""
    out = []
    for m in _DATE.finditer(t):
        d, after = m["d"], t[m.end() :]
        said = bool(
            m["dia"] or re.search(r"\bon\b", m["prep"]) or re.search(r"\d(st|nd|rd|th|º)\b", d)
        )
        closed = said or bool(re.match(r"\W*$|\W*[,.?!;]|,? ?20\d\d\b| (?:and|e) \d", after))
        if re.fullmatch(_FORMS[1], d):
            a, b = (int(x) for x in d.split("/")[:2])
            said = said or d.count("/") == 2 or m["prep"] == "em " or bool(m["lead"])
            if not said or re.match(r" (parcel|instal|d[eo]s? )", after) or max(a, b) > 31:
                continue
            if b > 12 and (a > 12 or not re.search(r"\bon\b", m["prep"] + (m["lead"] or ""))):
                continue
            out.append((m, _part(d, b > 12)))
            continue
        if re.fullmatch(_FORMS[4], d):
            sure = bool(m["dia"] or re.search(r"\bon the\b", m["prep"]) and said)
        else:
            sure = bool(closed or m["lead"] or re.search(r"20\d\d$|\d\S* (de|of) |^20", d))
        if not sure or re.search(
            r"\b(top|as|os|maiores|biggest|largest|r\$) ?$", t[: m.start("d")]
        ):
            continue
        out.append((m, _part(d, False)))
    return out


def ask(text: str, last_day: str) -> tuple[Span | None, list[int] | None]:
    """As `read` and `weekdays` together, for a question: one date is a range of one day, and a
    dated weekend its two days. BadDate if the days named are not among what is counted here: then
    the person is asked for the first and the last."""
    t = intent.fold(text)
    span, week = read(text, last_day), weekdays(text)
    which = BadDate("days.which")
    if (
        _UNSURE.search(t)
        or (_one(t) or DAY_WORD.search(t) and re.search(_ORDER, t))
        and _EACH.search(t)
    ):
        raise which
    run = _run(t)
    if run:
        rest = t[: run[0]] + "#" + t[run[1] :]
        if day_sets(rest) or intent.periods(rest):
            raise which
    if span:
        return span, week
    found = _dates(t)
    if not found:
        return None, week
    m, (day, month, year) = found[0]
    before = t[: m.end("prep")]
    if (  # several dates, or the same day of every month
        len(found) > 1
        or re.search(r"(?<!\d)\d\d?(st|nd|rd|th)?( (e|and|&|ou|or)|,) $", before)
        or re.match(r" ?(e|and|&|ou|or) (the )?\d", t[m.end() :])
        or _EACH.search(t)
        or re.search(r"\b(todo|cada|every|each) $", before)
    ):
        raise which
    end = datetime.date.fromisoformat(last_day)
    named = intent.named_months(t)
    years = re.findall(r"\b20\d\d\b", t)
    if not month and len(named) == 1:
        month = next(iter(named))
    year = year or (int(years[0]) if len(years) == 1 and month else None)
    guessed = not (month and year)
    if not month:
        month, year = end.month, end.year
        if day > end.day:
            month, year = (month - 1, year) if month > 1 else (12, year - 1)
    if not year:
        year = end.year - ((month, day) > (end.month, end.day))
        while (month, day) == (2, 29) and year % 4:
            year -= 1
    one = _date(year, month, day)
    if m["lead"]:
        if not _SINCE.fullmatch(m["lead"]) or one > end:
            raise which
        return Span(one.isoformat(), last_day, guessed), week
    if re.search(_WEEKEND, t):
        if one.weekday() not in WEEKEND:
            raise which
        first = one - datetime.timedelta(days=one.weekday() - 5)
        return Span(
            first.isoformat(), (first + datetime.timedelta(days=1)).isoformat(), guessed
        ), None
    if week and week != [one.weekday()]:
        raise which
    return Span(one.isoformat(), one.isoformat(), guessed), None


# "my trip, April 10 to 20": the days say what the trip was, not the category called travel
TRIP = re.compile(
    r"\b(minha|nossa|essa|esta|aquela|a|da|na|my|our|the|that|this) (\w+ )?"
    r"(viagem|ferias|lua de mel|trip|vacation|holidays?|honeymoon)\b"
)


# another thing this page does not work out, beside the days: their groups are still missing
ADDED = re.compile(
    r"\b(sem contar|tirando|exceto|excluding|except|without|leaving out|dias? da semana"
    r"|days? of the week|feriados?|holidays?)\b"
)


def put(
    prop: dict[str, Any], span: Span | None, text: str = "", week: list[int] | None = None
) -> dict[str, Any]:
    """A view or question of the model with the days the person wrote: a range of them, days of the
    week, or both. A reply that gave up because of the days becomes the plain question: how much,
    and on what."""
    out = dict(prop)
    if out.get("op") not in ("view", "ask"):
        facts = ["total", "categories", "transactions"]
        out = {"op": "ask", "filter": {"direction": "out"}, "facts": facts}
    f = out.get("filter")
    if isinstance(f, dict) and "saved" not in f:
        theirs = ("first_day", "last_day", "weekdays") + (("from", "to") if span else ())
        keep = {k: x for k, x in f.items() if k not in theirs}
        if week and isinstance(keep.get("words"), list):  # the days are no words of a description
            keep["words"] = [w for w in keep["words"] if not DAY_WORD.search(intent.fold(str(w)))]
            if not keep["words"]:
                keep.pop("words")
        if span and TRIP.search(intent.fold(text)) and keep.get("labels", ["travel"]) == ["travel"]:
            keep = {k: x for k, x in keep.items() if k not in ("labels", "words")}
        if span:
            keep.update(first_day=span.first, last_day=span.last)
        if week:
            keep["weekdays"] = week
            if isinstance(out.get("cannot"), list) and not ADDED.search(intent.fold(text)):
                out["cannot"] = [x for x in out["cannot"] if x != "calculation"]
        out["filter"] = keep
    if span:
        out.pop("month", None)
    if out["op"] == "view":
        out.pop("display", None)
    return out

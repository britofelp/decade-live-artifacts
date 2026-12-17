"""The first page of an analysis: what stands out, and what is still open.

Every sentence is written by code from the same figures the page shows (ui_data.View), in English,
each with a note that says how to trace it. No advice: it says what is, never what to do.
"""

from __future__ import annotations

import re
import sqlite3
import statistics
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any

from cashflow.analyse import unsure
from cashflow.analyse.analysis import _add_months
from cashflow.decide import judgment as jd
from cashflow.util import amount
from cashflow.web import texts

if TYPE_CHECKING:
    from cashflow.analyse.report import Report
    from cashflow.decide.judgment import Row

MOST = 8  # sentences at the top
SPIKE = 1.5  # a month's salary this many times the usual one
REGULAR = 0.75  # of the complete months a payee must pay in to be a regular inflow
SOON = 3  # months ahead in which an instalment plan is said to end
Said = list[tuple[str, str]]  # a sentence, and the note of its trace


def money(cents: float) -> str:
    c = round(cents)
    return ("-R$" if c < 0 else "R$") + amount(abs(c))


def months_of(ms: Sequence[str]) -> str:
    return "%d complete month%s (%s to %s)" % (len(ms), "" if len(ms) == 1 else "s", ms[0], ms[-1])


def by_party(rows: Sequence[Row]) -> dict[str, list[Row]]:
    out: dict[str, list[Row]] = {}
    for e in rows:
        if not e["dkey"].startswith(("row:", "label:")):
            out.setdefault(jd.party_key(e["dkey"]), []).append(e)
    return out


def per_month(rows: Sequence[Row], window: Sequence[str]) -> list[int]:
    return [sum(e["cents"] for e in rows if e["month"] == m) for m in window]


def found(v: Any, cmd: Callable[..., str]) -> Said:
    """-> the sentences, the most useful first, with their traces. v: a ui_data.View, in English."""
    from cashflow.web import ui_data as ud

    def name(g: Sequence[Row]) -> str:
        return str(ud.name_pt(ud.shown_name(g), g[0]["dkey"]))

    def trace(label: str) -> str:
        return cmd("--cut", v.cut, "--trace --label", label)

    out: Said = []
    window = list(v.window if v.complete else [])
    inn, spent = v.series("in"), v.series("out")
    si, so = sum(inn[m] for m in window), sum(spent[m] for m in window)
    if window and si > 0:
        less = sum(1 for m in window if spent[m] > inn[m])
        kept = (
            "%.1f%% of what came in was left" % (100 * (si - so) / si)
            if si >= so
            else "%.1f%% more went out than came in" % (100 * (so - si) / si)
        )
        out.append(
            (
                "**Savings rate:** over %s, %s: %s in, %s out. In %d of them more went out than "
                "came in. Moves between own accounts are left out."
                % (months_of(window), kept, money(si), money(so), less),
                "the rows of those months in the headline table; its two columns that leave out "
                "internal moves",
            )
        )

    guesses = [x for x in by_party([e for e in v.rows if "likely" in e]).values()]
    guesses.sort(key=lambda g: (-sum(e["cents"] for e in g), g[0]["dkey"]))
    u = ud.unexplained(v)
    if u["cents"]:
        text = "**Not explained:** %.1f%% of the money (%s of %s): %.1f%% has no category, " % (
            100 * u["both"],
            money(u["cents"]),
            money(u["total"]),
            100 * u["unknown"],
        ) + "%.1f%% moved to or from people, whose purpose the bank does not give" % (
            100 * u["people"]
        )
        text += (
            " and %.1f%% has a likely category nobody confirmed." % (100 * u["guessed"])
            if guesses
            else "."
        )
        out.append((text, trace("unknown") + " and the same with " + ", ".join(jd.OPEN[1:])))
    if guesses:
        top = []
        for g in guesses[:3]:
            other = unsure.other_rows(v.rows, jd.party_key(g[0]["dkey"]))
            pays = bool(other) and g[0]["direction"] == "out"
            pays = pays and any(e["label"] == "salary" for e in other)
            top.append(
                "%s %s %s (likely %s%s)"
                % (
                    money(sum(e["cents"] for e in g)),
                    "from" if g[0]["direction"] == "in" else "to",
                    name(g),
                    v.label(ud.likely_label(g)),
                    "; the same bank id also pays the salary" if pays else "",
                )
            )
        out.append(
            (
                "**Largest amounts not confirmed:** %s." % "; ".join(top),
                " and ".join(trace(x) for x in (jd.NOT_CONFIRMED, jd.MOVE_NOT_CONFIRMED)),
            )
        )

    pay = [e for e in v.live if e["label"] == "salary"]
    got = per_month(pay, window)
    paid = [c for c in got if c]
    if paid and len(paid) < 3:
        out.append(
            (
                "**Salary:** %s, in %d of the %d complete months: too few to say what is usual."
                % (money(sum(paid)), len(paid), len(window)),
                trace("salary"),
            )
        )
    elif paid:
        base = statistics.median(paid)
        high = [(m, c) for m, c in zip(window, got) if c >= SPIKE * base]
        text = "**Salary:** %s in a usual month (the middle one of %d with salary)." % (
            money(base),
            len(paid),
        )
        if high:
            text += " Far above that: %s; together %s over the usual amount." % (
                ", ".join("%s in %s" % (money(c), m) for m, c in high),
                money(sum(c - base for _, c in high)),
            )
        else:
            text += " No month is %.1f times that or more." % SPIKE
        out.append((text, trace("salary")))

    steady = []
    skip = (*jd.INTERNAL, "salary", "transfer_person", "investment_yield", "refund_cashback")
    for g in by_party([e for e in v.live if e["direction"] == "in"]).values():
        if any((e.get("likely") or e["label"]) in skip for e in g):
            continue
        cents = [c for c in per_month(g, window) if c]
        if len(cents) >= 3 and len(cents) >= REGULAR * len(window):
            steady.append((statistics.median(cents), len(cents), g))
    steady.sort(key=lambda x: (-x[0], x[2][0]["dkey"]))
    if steady:
        c, n, g = steady[0]
        more = len(steady) - 1
        out.append(
            (
                "**Regular money in:** %s paid in %d of the %d complete months, %s in a usual one "
                "(%s)%s."
                % (
                    name(g),
                    n,
                    len(window),
                    money(c),
                    "likely %s, not confirmed" % v.label(g[0]["likely"])
                    if "likely" in g[0]
                    else v.label(g[0]["label"]),
                    "; %d more payee%s paid as often" % (more, "" if more == 1 else "s")
                    if more
                    else "",
                ),
                trace(g[0]["label"]),
            )
        )

    per: dict[str, int] = {}
    for e, m, c in v.parts:
        if e["direction"] == "out" and e["label"] not in jd.OPEN and m in window:
            per[e["label"]] = per.get(e["label"], 0) + c
    if per and so > 0:
        k = min(per, key=lambda k: (-per[k], k))
        out.append(
            (
                "**Largest settled spending:** %s, %s over those months, %.1f%% of what went out."
                % (v.label(k), money(per[k]), 100 * per[k] / so),
                trace(k),
            )
        )
    if v.plans:
        left = sum((t - i) * e["cents"] for i, t, e in v.plans)
        ending = [(i, t, e) for i, t, e in v.plans if t - i <= SOON]
        text = "**Card instalments:** %d open plan%s, %s a month and %s still to pay." % (
            len(v.plans),
            "" if len(v.plans) == 1 else "s",
            money(sum(e["cents"] for _, _, e in v.plans)),
            money(left),
        )
        if ending:
            text += " %d of them, %s a month, end%s by %s." % (
                len(ending),
                money(sum(e["cents"] for _, _, e in ending)),
                "s" if len(ending) == 1 else "",
                _add_months(v.cm, max(t - i for i, t, _ in ending)),
            )
        out.append((text, "the instalment table under Recurring commitments"))
    fees = per.get("taxes_fees", 0)
    if fees:
        out.append(
            (
                "**Taxes, fees and interest:** %s over those months, about %s a month."
                % (money(fees), money(fees / len(window))),
                trace("taxes_fees"),
            )
        )
    return out[:MOST]


def asked(v: Any, rows: Sequence[Row], R: Report) -> Said:
    """The open questions of the page, each with the command that answers it."""
    from cashflow.web import ui_data as ud

    by = {"ask:" + ud.ref(k): g for k, g in by_party(rows).items()}
    for e in rows:
        by.setdefault("ask:" + ud.ref(jd.party_key(e["dkey"])), [e])
        by.setdefault("key:" + ud.ref(e["dkey"]), [x for x in rows if x["dkey"] == e["dkey"]])
    out = []
    for q in ud.questions(v)["open"]:
        if "beyond" in q:
            g = [e for e in v.rows if v.scope(q["scope"])[2](e)]
            theme = "only the page asks about a theme" if q.get("same") else ""
            out.append(
                (
                    "%s. %s" % (q["title"].rstrip("?."), q["why"]),
                    theme or unsure.how_to_confirm(g, R, v.cut),
                )
            )
            continue
        g = by[q["scope"]]
        if q["scope"].startswith("ask:"):
            g = [e for e in g if e["label"] in jd.OPEN and "beyond" not in e] or g
        lab = g[0].get("likely") or (g[0]["label"] if q.get("review") else "LABEL")
        keys = sorted({e["dkey"] for e in g})
        how = "; ".join(
            unsure.how_to_answer([e for e in g if e["dkey"] == k], lab, R, v.cut) for k in keys[:3]
        )
        out.append(("%s. %s" % (q["title"].rstrip("?."), q["why"]), how))
    return out


def lines(base: sqlite3.Connection, rows: Sequence[Row], R: Report) -> tuple[Said, Said]:
    """-> (what stands out, the open questions)."""
    from cashflow.web import ui_data as ud

    with texts.use("en"):
        v = ud.View(base, "U%d" % R.n, R.cut)
        # the page's word for the account holder inside a payee's name; the analysis says Holder
        both = found(v, R.cmd), asked(v, rows, R)
        stands, open_ = ([(re.sub(r"\b[Tt]itular\b", "Holder", t), n) for t, n in x] for x in both)
        return stands, open_

"""What the page knows about the person as a whole, as facts for the conversation.

Each block calls the functions that fill the page (ui_data), so an answer and the page cannot
disagree. A block gives the facts for the model, the lines listed under the answer, and one sentence
by code with the main figures, used when the model's text leaves them out. Nothing says what to do.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from cashflow.analyse import report
from cashflow.analyse.analysis import _add_months
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.util import brl
from cashflow.web import texts
from cashflow.web import ui_data as ud
from cashflow.web.texts import many, say

Facts = dict[str, Any]
Label = Callable[[str], str]

ABOVE, AT_LEAST = 20, 10000  # "well above": 20% and R$ 100.00 above the category's own average
TOP = 5
ALL = "average_of_all_spending"  # how the name of that fact starts
BANK_COSTS = ("bank_and_card_fees", "interest", "iof", "likely_iof_by_its_size")
# What the data really lacks. A reply may name these as missing, and nothing else.
MISSING = [
    "account balances and credit limits",
    "investment values and net worth",
    "the purpose of money sent to or received from people, and of rows with no category",
    "anything after the last day of data",
]


@dataclass
class Block:
    """One part of an answer. main: the figures of which the text must carry at least one."""

    known: Facts
    say: str
    main: list[str]
    show: list[tuple[str, str]] = field(default_factory=list)
    names: list[str] = field(default_factory=list)


def purpose(lab: str) -> Facts:
    """What to say beside a category or payee whose purpose the bank does not give."""
    if lab in (jd.NOT_CONFIRMED, jd.MOVE_NOT_CONFIRMED):
        return {"purpose": "only guessed, not confirmed by the person"}
    return {"purpose": "not given by the bank"} if lab in ud.OPEN else {}


def against(now: int, avg: int) -> Facts:
    """A figure beside its average."""
    d = now - avg
    out = {
        "sum_of_month": brl(now),
        "average_per_month": brl(avg),
        "difference": brl(abs(d)),
        "is": "above" if d > 0 else "below" if d < 0 else "equal",
    }
    if avg > 0:
        out["difference_percent"] = report.pct(Decimal(abs(d)) / avg)
    return out


def over(months: list[str]) -> str:
    """The months an average covers, in words."""
    ends = {"a": ud.month_pt(months[0]), "b": ud.month_pt(months[-1])}
    return many("fact.over", len(months), **ends)


def dated(known: Any, months: list[str]) -> Any:
    """The facts with the months of each average in its name, not to be taken for another."""
    if isinstance(known, list):
        return [dated(x, months) for x in known]
    if not isinstance(known, dict) or not months:
        return known
    end = "_from_%s_to_%s" % (months[0], months[-1])
    is_mean = re.compile(r"average_.*|.*_per_month")
    return {k + end if is_mean.fullmatch(k) else k: dated(x, months) for k, x in known.items()}


def covers(months: list[str]) -> Facts:
    return {"from": months[0], "to": months[-1], "complete_months": len(months)} if months else {}


def left(cents: int) -> str:
    return say("said.left" if cents >= 0 else "said.short", value=ud.brl_pt(abs(cents)))


def left_fact(cents: int) -> Facts:
    return {"value": brl(abs(cents)), "is": "left over" if cents >= 0 else "short"}


def changes_by_category(v: ud.View) -> list[tuple[int, str, str, int, int]]:
    """(size, direction, category, month's value, average of the months before), largest first."""
    out = []
    for d, lab in sorted({(e["direction"], e["label"]) for e, _, _ in v.parts}):
        ser = v.series("label:%s:%s" % (d, lab))
        now, avg = ser[v.ref_month], v.avg(ser, v.earlier)
        if now != avg:
            out.append((abs(now - avg), d, lab, now, avg))
    return sorted(out, key=lambda x: (-x[0], x[1], x[2]))


def overview(v: ud.View, label: Label) -> Block:
    """The cards of the page: the last complete month against the complete months before it."""
    inn, out, net, rate = ud.cards(v)
    month, u = ud.month_pt(v.ref_month), ud.unexplained(v)
    known: Facts = {
        "month": v.ref_month,
        "month_complete": v.ref_month in v.complete,
        "averages_cover": covers(v.earlier),
    }
    show = []
    when = over(v.earlier) if v.earlier else ""
    for k, c in (("income", inn), ("spending", out)):
        known[k] = {"sum_of_month": brl(c["value"])}
        if c["avg"] is not None:
            known[k] = against(c["value"], c["avg"])
        show.append(
            (
                say("fact.in_month", what=c["title"], month=month),
                ud.brl_pt(c["value"]) + average(c["avg"], when),
            )
        )
    known["income_minus_spending"] = left_fact(net["value"])
    if net["avg"] is not None:
        known["income_minus_spending"]["average_per_month"] = left_fact(net["avg"])
    show.append(
        (say("fact.balance", month=month), ud.brl_pt(net["value"]) + average(net["avg"], when))
    )
    if rate["value"] is not None:
        known["savings_rate"] = {"percent": report.pct(rate["value"])}
        text = ud.pct_pt(rate["value"])
        if rate["avg"] is not None:
            known["savings_rate"]["average_percent"] = report.pct(rate["avg"])
            text += say("fact.average", value=ud.pct_pt(rate["avg"]), when=when)
        show.append((say("fact.savings_rate", month=month), text))
    if v.earlier:
        moved = changes_by_category(v)[:3]
        known["biggest_changes"] = [
            dict(
                against(now, avg),
                category=label(lab),
                direction="money in" if d == "in" else "money out",
                **purpose(lab),
            )
            for _, d, lab, now, avg in moved
        ]
        for _, d, lab, now, avg in moved:
            name = say("fact.change", label=v.label(lab), way=say("filter." + d))
            show.append((name, ud.brl_pt(now) + average(avg, when)))
    known["unexplained_percent"] = report.pct(u["both"])
    show.append((say("fact.unexplained_all"), ud.pct_pt(u["both"])))
    main = [known["income"]["sum_of_month"], known["spending"]["sum_of_month"]]
    return Block(
        dated(known, v.earlier), ud.lead(v).replace(" " + say("lead.apart"), ""), main, show
    )


def lead(known: Facts) -> tuple[list[str], list[str]]:
    """The figures an overview starts with, and those of which the comparison needs one."""
    both = [known["income"], known["spending"]]
    means = [x for one in both for k, x in one.items() if k.startswith("average_")]
    return [x["sum_of_month"] for x in both], means


def average(avg: int | None, when: str) -> str:
    return "" if avg is None else say("fact.average", value=ud.brl_pt(avg), when=when)


def cash_flow(v: ud.View, label: Label, span: tuple[str, str] | None = None) -> Block:
    """Income, spending and the difference, month by month. span: the first and the last month asked
    about; then their sums come first, and no figure is of another month."""
    inn, out, net = v.series("in"), v.series("out"), v.series("net")
    every = [m for m in v.months if not span or span[0] <= m <= span[1]]
    months = [m for m in v.complete if m in every] or every
    short = [m for m in months if net[m] < 0]
    a_in, a_out, a_net = (v.avg(s, months) for s in (inn, out, net))
    known: Facts = {
        "months": [
            {
                "month": m,
                "complete": m not in v.partial,
                "income": brl(inn[m]),
                "spending": brl(out[m]),
                "income_minus_spending": left_fact(net[m]),
            }
            for m in every
        ],
        "averages_cover": covers(months),
        "average_per_month": {
            "of_months": len(months),
            "income": brl(a_in),
            "spending": brl(a_out),
            "income_minus_spending": left_fact(a_net),
        },
        "months_with_more_spending_than_income": {"count": len(short), "months": short},
    }
    n = many("word.months", len(months))

    def flow(i: int, o: int, rest: int) -> str:
        return say("said.flow", inn=ud.brl_pt(i), out=ud.brl_pt(o), left=left(rest))

    show = [
        (say("fact.average_of", months=n) + ", " + over(months), flow(a_in, a_out, a_net)),
        (say("fact.short_months"), say("word.of", a=len(short), b=len(months))),
    ]
    total = sum(inn[m] for m in months)
    if total > 0:
        rate = Decimal(sum(net[m] for m in months)) / total
        known["average_per_month"]["savings_rate_percent"] = report.pct(rate)
        show.append((say("fact.savings_rate_of") + ", " + over(months), ud.pct_pt(rate)))
    for m in every:
        name = ud.cap(ud.month_pt(m)) + ("*" if m in v.partial else "")
        show.append((name, flow(inn[m], out[m], net[m])))
    if span:
        i, o, rest = (sum(s[m] for m in every) for s in (inn, out, net))
        sums = {"income": brl(i), "spending": brl(o), "income_minus_spending": left_fact(rest)}
        if len(months) < 2:  # one month has no average and no count of months
            known, show = {"months": known["months"]}, show[-len(every) :]
        known = {"from": every[0], "to": every[-1], "sum_of_period": sums, **dated(known, months)}
        a, b = ud.month_pt(every[0]), ud.month_pt(every[-1])
        when = say("said.when", month=a) if a == b else say("said.span", a=a, b=b)
        line = say(
            "said.flow_period",
            when=ud.cap(when.strip()),
            inn=ud.brl_pt(i),
            out=ud.brl_pt(o),
            left=left(rest),
        )
        if a != b:
            show.insert(0, (ud.cap(when.strip()), flow(i, o, rest)))
        return Block(known, line, [brl(abs(rest))], show)
    line = say(
        "said.cash_flow", months=n, flow=flow(a_in, a_out, a_net), x=len(short), y=len(months)
    )
    main = [brl(abs(net[m])) for m in v.months] + [brl(abs(a_net)), brl(a_in), brl(a_out)]
    return Block(dated(known, months), line, main, show)


def one_offs(v: ud.View, label: Label) -> Block:
    """The page's one-off spending: a large row whose payee was paid in one month only.

    The page also counts large rows whose payee the bank does not identify: they are said apart."""
    ser = v.series("one")
    parts: dict[str, list[Any]] = {}
    for e, m, c in v.parts_of("one"):
        g = parts.setdefault(e["key"], [0, m, e])
        g[0] += c
    top = sorted(parts.values(), key=lambda g: (-g[0], g[2]["key"]))
    total, avg = sum(ser.values()), {k: v.avg(v.series(k), v.window) for k in ("fix", "var", "one")}
    vague = [g for g in top if g[2]["dkey"].startswith(("row:", "label:"))]
    newest = [g for g in top if g[1] >= _add_months(v.cm, -1)]
    without = v.avg(v.series("out"), v.window) - avg["one"]
    known: Facts = {
        "definition": {
            "payee_paid_in_months": 1,
            "of_months_covered": len(v.months),
            "or_payee_not_identified_by_the_bank": len(vague),
            "minimum_value": brl(v.threshold),
            "minimum_percent_of_an_average_month": int(100 * ud.ONE_OFF),
        },
        "payments": len(top),
        "sum_of_period": brl(total),
        "seen_only_in_the_last_two_months_so_may_be_new": len(newest),
        "averages_cover": covers(v.window),
        "average_per_month": {
            "one_off": brl(avg["one"]),
            "fixed": brl(avg["fix"]),
            "variable": brl(avg["var"]),
            "all_but_one_off": brl(without),
            "months": len(v.window),
        },
        "largest": [],
    }
    rule = say("said.one_off_rule", n=len(v.months), value=ud.brl_pt(v.threshold))
    when = ", " + over(v.window) if v.window else ""
    show = [
        (say("fact.one_off_rule"), rule),
        (say("fact.one_offs"), say("fact.count_total", n=len(top), value=ud.brl_pt(total))),
        (say("fact.one_offs_vague"), str(len(vague))),
        (say("fact.one_offs_new"), str(len(newest))),
        (say("fact.one_month") + when, ud.brl_pt(avg["one"])),
        (say("fact.fix_month") + when, ud.brl_pt(avg["fix"])),
        (say("fact.var_month") + when, ud.brl_pt(avg["var"])),
        (say("fact.without_one_offs") + when, ud.brl_pt(without)),
    ]
    names = []
    for c, m, e in top[:TOP]:
        name = ud.name_pt(e["name"], e["dkey"])
        names.append(name)
        row = {"name": name, "month": m, "value": brl(c), "category": label(e["label"])}
        known["largest"].append(dict(row, **purpose(e["label"])))
        show.append((say("fact.one_off", name=name, month=ud.month_pt(m)), ud.brl_pt(c)))
    line = say("said.no_one_off")
    if top:
        said = []
        for c, m, e in top[:TOP]:
            key = "said.one_off_item" + (".open" if e["label"] in ud.OPEN else "")
            name = ud.name_pt(e["name"], e["dkey"])
            said.append(say(key, name=name, month=ud.month_pt(m), value=ud.brl_pt(c)))
        many_more = "said.one_offs_top" if len(top) > TOP else "said.one_offs_all"
        line = many(many_more, len(said), list="; ".join(said)) + " "
        line += many(
            "said.one_offs",
            len(top),
            total=ud.brl_pt(total),
            rest=ud.brl_pt(without),
        )
    main = [brl(total), brl(without)] + [x["value"] for x in known["largest"][:1]]
    return Block(dated(known, v.window), line, main, show, names)


def subscriptions(v: ud.View, label: Label) -> Block:
    """The page's "Assinaturas" list."""
    s = ud.subscriptions(v)
    top = s["items"][:TOP]
    known = {
        "total_per_month": brl(s["total"]),
        "items": len(s["items"]),
        "largest": [
            {"name": i["name"], "per_month": brl(i["cents"]), "months_paid": i["months"]}
            for i in top
        ],
    }
    n = len(s["items"])
    show = [(say("fact.subscriptions"), say("fact.in_n", value=ud.brl_pt(s["total"]), n=n))]
    show += [(say("fact.per_month", name=i["name"]), ud.brl_pt(i["cents"])) for i in top]
    line = many("said.subscriptions", n, value=ud.brl_pt(s["total"]))
    return Block(known, line, [brl(s["total"])], show, [i["name"] for i in top])


def recurring(v: ud.View, label: Label) -> Block:
    """The average of all spending by category, and how much is fixed, variable and one-off.

    The page calls it recurring; with the one-offs in it, a text may not (wording.called_usual)."""
    r = ud.recurring(v)
    avg = {k: v.avg(v.series(k), v.window) for k in ("fix", "var")}
    known: Facts = {
        ALL + "_one_offs_included_per_month": brl(r["total"]),
        "months": r["n"],
        "from": r["from"],
        "to": r["to"],
        "fixed_part_per_month": brl(avg["fix"]),
        "variable_part_per_month": brl(avg["var"]),
        "one_off_part_per_month": brl(r["one"]),
        "largest": [],
    }
    when = {"a": ud.month_pt(r["from"]), "b": ud.month_pt(r["to"])}
    span = ", " + over(v.window) if v.window else ""
    show = [
        (say("fact.recurring", months=many("word.months", r["n"]), **when), ud.brl_pt(r["total"])),
        (say("fact.fixed_part") + span, ud.brl_pt(avg["fix"])),
        (say("fact.variable_part") + span, ud.brl_pt(avg["var"])),
        (say("fact.one_off_part") + span, ud.brl_pt(r["one"])),
    ]
    for i in r["items"][:TOP]:
        lab = i["scope"].split(":")[2]
        row = {"category": label(lab), "average_per_month": brl(i["cents"])}
        known["largest"].append(dict(row, **purpose(lab)))
        show.append((say("fact.average_month", name=i["name"]) + span, ud.brl_pt(i["cents"])))
    line = say("said.recurring", value=ud.brl_pt(r["total"]), fixed=ud.brl_pt(avg["fix"]))
    return Block(dated(known, v.window), line, [brl(r["total"])], show)


def rises(v: ud.View) -> list[tuple[str, int, int]]:
    """(category, last complete month, average before) of spending well above its average."""
    return [
        (lab, now, avg)
        for _, d, lab, now, avg in changes_by_category(v)
        if d == "out" and lab not in ud.OPEN and avg > 0
        if now - avg >= AT_LEAST and 100 * now >= (100 + ABOVE) * avg
    ]


def rose(v: ud.View) -> list[str]:
    """Those categories, or none if there are too few months to tell."""
    return sorted(x[0] for x in rises(v)) if len(v.earlier) >= ud.ENOUGH else []


def above_average(v: ud.View, label: Label) -> Block:
    """Spending categories well above their own average in the last complete month."""
    month = ud.month_pt(v.ref_month)
    if len(v.earlier) < ud.ENOUGH:
        known = {"withheld": "too few complete months", "needs_months": ud.ENOUGH}
        return Block(known, say("said.few_months"), [])
    up = rises(v)
    known = {
        "month": v.ref_month,
        "averages_cover": covers(v.earlier),
        "listed_from_percent": ABOVE,
        "listed_from_value": brl(AT_LEAST),
        "count": len(up),
        "categories": [dict(against(n, a), category=label(lab)) for lab, n, a in up[:TOP]],
    }
    rule = say("said.above_rule", percent=ABOVE, value=ud.brl_pt(AT_LEAST))
    show = [(say("fact.above", month=month, rule=rule), str(len(up)))]
    for lab, now, avg in up[:TOP]:
        text = many(
            "fact.above_by",
            len(v.earlier),
            value=ud.brl_pt(now),
            gap=ud.brl_pt(now - avg),
            percent=ud.pct_pt(Decimal(now - avg) / avg),
            average=ud.brl_pt(avg),
        )
        show.append((say("fact.in_month", what=v.label(lab), month=month), text))
    if not up:
        line = say("said.none_above", month=month, rule=rule)
        return Block(dated(known, v.earlier), line, [], show)
    first = [say("said.above_one", label=v.label(x), gap=ud.brl_pt(n - a)) for x, n, a in up[:2]]
    key = "said.above" if len(up) <= 2 else "said.above_of"
    line = say(key, month=month, names=texts.join(first, "word.and"), n=len(up))
    top = up[0]
    return Block(dated(known, v.earlier), line, [brl(top[1]), brl(top[1] - top[2])], show)


def charge(e: jd.Row, descriptor: str) -> str | None:
    """Which bank cost a row is, or None: a tax such as IPTU is not one."""
    words, kind = set(pv.tokens(descriptor)), e["tx_type"] or ""
    if "iof" in words:
        return "iof"
    if words & {"juros", "encargos", "multa"} or "JUROS" in kind:
        return "interest"
    if kind.startswith("TARIFA") or words & {"anuidade", "tarifa"}:
        return "bank_and_card_fees"
    return "likely_iof_by_its_size" if e.get("fx_check") == "tax_sized" else None


def fees(v: ud.View, label: Label) -> Block:
    """Bank fees, interest and IOF over the whole period."""
    raw = dict(v.conn.execute("SELECT key, descriptor FROM ledger_entries"))
    got = {k: [0, 0] for k in BANK_COSTS}
    for e, _, c in v.parts:
        if e["direction"] == "out" and e["label"] == "taxes_fees":
            k = charge(e, raw.get(e["key"]) or "")
            if k:
                got[k][0] += c
                got[k][1] += 1
    total = sum(c for c, _ in got.values())
    known: Facts = {"from": v.months[0], "to": v.cm, "sum_of_period": brl(total)}
    show = [(say("fact.fees"), ud.brl_pt(total))]
    for k in BANK_COSTS:
        known[k] = {"sum_of_period": brl(got[k][0]), "transactions": got[k][1]}
        if got[k][1] or k != "likely_iof_by_its_size":
            n = many("word.rows", got[k][1])
            show.append((say("cost." + k), say("fact.in_n", value=ud.brl_pt(got[k][0]), n=n)))
    line = say("said.fees", value=ud.brl_pt(total))
    return Block(known, line, [brl(total), brl(max(c for c, _ in got.values()))], show)


def unexplained(v: ud.View, label: Label) -> Block:
    """Money with no category, or exchanged with people for a reason the bank does not give."""
    u = ud.unexplained(v)
    known: Facts = {
        "sum_of_period": brl(u["cents"]),
        "percent_of_all_money": report.pct(u["both"]),
        "no_category_percent": report.pct(u["unknown"]),
        "people_percent": report.pct(u["people"]),
        "guessed_not_confirmed_percent": report.pct(u["guessed"]),
    }
    show = [
        (say("fact.unexplained"), "%s, %s" % (ud.brl_pt(u["cents"]), ud.pct_pt(u["both"]))),
        (say("app.gap.none"), ud.pct_pt(u["unknown"])),
        (say("fact.people"), ud.pct_pt(u["people"])),
        (say("app.gap.guessed"), ud.pct_pt(u["guessed"])),
    ]
    names = []
    groups = ud.asks(v)
    known["open_questions"] = sum(len(g) for g in groups)
    for k, title, group in zip(
        ("no_category", "people", "not_confirmed"),
        (say("app.gap.none"), say("fact.person"), say("app.gap.guessed")),
        groups,
    ):
        known["largest_" + k] = []
        for _, g in group[:3]:
            name, c = ud.name_pt(ud.shown_name(g), g[0]["dkey"]), sum(e["cents"] for e in g)
            way = "money in" if g[0]["direction"] == "in" else "money out"
            names.append(name)
            one = {"name": name, "sum_of_period": brl(c), "direction": way}
            if k == "not_confirmed":
                one["likely"] = label(ud.likely_label(g))
            known["largest_" + k].append(one)
            d = say("filter." + g[0]["direction"])
            show.append(("%s, %s (%s)" % (title, name, d), ud.brl_pt(c)))
    line = say(
        "said.unexplained",
        share=ud.pct_pt(u["both"]),
        value=ud.brl_pt(u["cents"]),
        unknown=ud.pct_pt(u["unknown"]),
        people=ud.pct_pt(u["people"]),
    )
    if u["guessed"]:
        line += " " + say("insight.open.guessed", share=ud.pct_pt(u["guessed"]))
    return Block(known, line, [brl(u["cents"]), known["percent_of_all_money"]], show, names)


def changes(v: ud.View, label: Label) -> Block:
    """The answers the person gave, as the page lists them, and closed months that moved."""
    done = ud.questions(v)["answered"]
    codes = {c["id"]: c["params"]["label"] for c in v.cors if c["kind"] == "reclassify"}
    others = len(ud.requests(v)["others"])
    moved = v.led["restated_closed_months"]
    known: Facts = {
        "answers": len(done),
        "other_changes": others,
        "latest": [
            {"name": a["name"], "category": label(codes[a["id"]]), "transactions": a["rows"]}
            for a in done[:TOP]
        ],
    }
    if moved:  # beside the person's changes it was taken for their effect
        known["closed_months_moved_by_new_bank_data"] = {
            "months": [r["month"] for r in moved],
            "cause": "new data from the bank, not the person's changes",
        }
    show = [(say("fact.answers"), str(len(done))), (say("fact.others"), str(others))]
    for a in done[:TOP]:
        n = many("word.rows", a["rows"])
        show.append((a["name"], "%s, %s" % (a["label"], n)))
    show += [(say("fact.restated"), ud.month_pt(r["month"])) for r in moved]
    line = many("said.answers", len(done))
    return Block(known, line, [], show, [a["name"] for a in done[:TOP]])


BLOCKS: dict[str, Callable[[ud.View, Label], Block]] = {
    "overview": overview,
    "cash_flow": cash_flow,
    "one_offs": one_offs,
    "subscriptions": subscriptions,
    "recurring": recurring,
    "above_average": above_average,
    "fees": fees,
    "unexplained": unexplained,
    "changes": changes,
}
SENT_AS = {"recurring": "all_spending"}  # the name of a block in the facts, where it is not its own
COSTS = ("subscriptions", "recurring", "above_average", "fees")  # what "costs" stands for
TITLES = (*BLOCKS, "instalments")  # each has a name, title.<block>


def wanted(facts: list[str]) -> list[str]:
    """The blocks behind a plan's facts, in the order of BLOCKS."""
    names = set(facts) | (set(COSTS) if "costs" in facts else set())
    return [k for k in BLOCKS if k in names]


def ending(v: ud.View) -> list[tuple[str, int, int]]:
    """(last month, purchases, what they cost a month) for the open instalment plans."""
    by: dict[str, list[int]] = {}
    for i, total, e in v.plans:
        g = by.setdefault(_add_months(e["month"], total - i), [0, 0])
        g[0] += 1
        g[1] += e["cents"]
    return [(m, n, c) for m, (n, c) in sorted(by.items())]

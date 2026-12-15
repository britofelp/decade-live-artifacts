"""What the page knows about the person as a whole, as facts for the conversation.

Each block calls the functions that fill the page (ui_data), so an answer and the page cannot
disagree. A block gives the facts for the model, the lines listed under the answer, and one sentence
by code with the main figures, used when the model's text leaves them out. Nothing says what to do.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

import privacy as pv
import report
import ui_data as ud
from analysis import _add_months
from util import brl

Facts = dict[str, Any]
Label = Callable[[str], str]

ABOVE, AT_LEAST = 20, 10000  # "well above": 20% and R$ 100.00 above the category's own average
TOP = 5
BANK_COSTS = {
    "bank_and_card_fees": "Tarifas do banco e do cartão",
    "interest": "Juros, multas e encargos",
    "iof": "IOF",
    "likely_iof_by_its_size": "Provável IOF, reconhecido só pelo tamanho do valor",
}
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


def left(cents: int) -> str:
    return "%s %s" % ("sobraram" if cents >= 0 else "faltaram", ud.brl_pt(abs(cents)))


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
        "compared_with_months": len(v.earlier),
    }
    show = []
    for k, c in (("income", inn), ("spending", out)):
        known[k] = {"sum_of_month": brl(c["value"])}
        if c["avg"] is not None:
            known[k] = against(c["value"], c["avg"])
        show.append(("%s em %s" % (c["title"], month), ud.brl_pt(c["value"]) + average(c["avg"])))
    known["income_minus_spending"] = left_fact(net["value"])
    if net["avg"] is not None:
        known["income_minus_spending"]["average_per_month"] = left_fact(net["avg"])
    show.append(("Saldo do mês, " + month, ud.brl_pt(net["value"]) + average(net["avg"])))
    if rate["value"] is not None:
        known["savings_rate"] = {"percent": report.pct(rate["value"])}
        text = ud.pct_pt(rate["value"])
        if rate["avg"] is not None:
            known["savings_rate"]["average_percent"] = report.pct(rate["avg"])
            text += ", média " + ud.pct_pt(rate["avg"])
        show.append(("Taxa de poupança em " + month, text))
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
            way = "entradas" if d == "in" else "saídas"
            name = "Mudança, %s (%s)" % (v.label(lab), way)
            show.append((name, ud.brl_pt(now) + average(avg)))
    known["unexplained_percent"] = report.pct(u["both"])
    show.append(("Dinheiro sem explicação, em todo o período", ud.pct_pt(u["both"])))
    main = [known["income"]["sum_of_month"], known["spending"]["sum_of_month"]]
    return Block(known, ud.lead(v).split(" Movimentos")[0], main, show)


def average(avg: int | None) -> str:
    return "" if avg is None else ", média " + ud.brl_pt(avg)


def cash_flow(v: ud.View, label: Label) -> Block:
    """Income, spending and the difference, month by month."""
    inn, out, net = v.series("in"), v.series("out"), v.series("net")
    months = v.complete or v.months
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
            for m in v.months
        ],
        "average_per_month": {
            "of_months": len(months),
            "income": brl(a_in),
            "spending": brl(a_out),
            "income_minus_spending": left_fact(a_net),
        },
        "months_with_more_spending_than_income": {"count": len(short), "months": short},
    }
    n = ud.plural(len(months), "mês", "meses")
    flow = "entraram %s, saíram %s, %s"
    show = [
        ("Média de " + n, flow % (ud.brl_pt(a_in), ud.brl_pt(a_out), left(a_net))),
        ("Meses com mais saída que entrada", "%d de %d" % (len(short), len(months))),
    ]
    total = sum(inn[m] for m in months)
    if total > 0:
        rate = Decimal(sum(net[m] for m in months)) / total
        known["average_per_month"]["savings_rate_percent"] = report.pct(rate)
        show.append(("Taxa de poupança desses meses", ud.pct_pt(rate)))
    for m in v.months:
        name = ud.month_pt(m).capitalize() + ("*" if m in v.partial else "")
        show.append((name, flow % (ud.brl_pt(inn[m]), ud.brl_pt(out[m]), left(net[m]))))
    say = "Na média de %s, %s. A saída passou da entrada em %d de %d." % (
        n,
        flow % (ud.brl_pt(a_in), ud.brl_pt(a_out), left(a_net)),
        len(short),
        len(months),
    )
    main = [brl(abs(net[m])) for m in v.months] + [brl(abs(a_net)), brl(a_in), brl(a_out)]
    return Block(known, say, main, show)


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
        "average_per_month": {
            "one_off": brl(avg["one"]),
            "fixed": brl(avg["fix"]),
            "variable": brl(avg["var"]),
            "all_but_one_off": brl(without),
            "months": len(v.window),
        },
        "largest": [],
    }
    rule = (
        "favorecido pago em um só dos %d meses, ou não identificado, com valor a partir de %s"
        % (
            len(v.months),
            ud.brl_pt(v.threshold),
        )
    )
    show = [
        ("O que conta como pontual", rule),
        ("Pagamentos pontuais", "%d, somando %s" % (len(top), ud.brl_pt(total))),
        ("Desses, sem favorecido identificado", str(len(vague))),
        ("Desses, vistos só nos dois últimos meses (podem ser novos)", str(len(newest))),
        ("Pontuais, média por mês", ud.brl_pt(avg["one"])),
        ("Fixas, média por mês", ud.brl_pt(avg["fix"])),
        ("Variáveis, média por mês", ud.brl_pt(avg["var"])),
        ("Despesa média por mês sem os pontuais", ud.brl_pt(without)),
    ]
    names = []
    for c, m, e in top[:TOP]:
        name = ud.name_pt(e["name"], e["dkey"])
        names.append(name)
        row = {"name": name, "month": m, "value": brl(c), "category": label(e["label"])}
        known["largest"].append(dict(row, **purpose(e["label"])))
        show.append(("Pontual, %s, %s" % (name, ud.month_pt(m)), ud.brl_pt(c)))
    say = "Nenhum pagamento foi pontual (%s)." % rule
    if top:
        say = "%s (%s), somando %s; sem eles, a despesa média é de %s por mês." % (
            ud.plural(len(top), "pagamento foi pontual", "pagamentos foram pontuais").capitalize(),
            rule,
            ud.brl_pt(total),
            ud.brl_pt(without),
        )
    main = [brl(total), brl(without)] + [x["value"] for x in known["largest"][:1]]
    return Block(known, say, main, show, names)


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
    show = [("Assinaturas e débitos fixos, por mês", "%s em %d" % (ud.brl_pt(s["total"]), n))]
    show += [("Por mês, " + i["name"], ud.brl_pt(i["cents"])) for i in top]
    say = "Assinaturas e débitos fixos somam %s por mês, em %s." % (
        ud.brl_pt(s["total"]),
        ud.plural(n, "item", "itens"),
    )
    return Block(known, say, [brl(s["total"])], show, [i["name"] for i in top])


def recurring(v: ud.View, label: Label) -> Block:
    """The average month by category, and how much of it is fixed, variable and one-off."""
    r = ud.recurring(v)
    avg = {k: v.avg(v.series(k), v.window) for k in ("fix", "var")}
    known: Facts = {
        "average_spending_per_month": brl(r["total"]),
        "months": r["n"],
        "from": r["from"],
        "to": r["to"],
        "fixed_part_per_month": brl(avg["fix"]),
        "variable_part_per_month": brl(avg["var"]),
        "one_off_part_per_month": brl(r["one"]),
        "largest": [],
    }
    n = ud.plural(r["n"], "mês", "meses")
    when = "de %s a %s (%s)" % (ud.month_pt(r["from"]), ud.month_pt(r["to"]), n)
    show = [
        ("Despesa média por mês, " + when, ud.brl_pt(r["total"])),
        ("Parte fixa da média", ud.brl_pt(avg["fix"])),
        ("Parte variável da média", ud.brl_pt(avg["var"])),
        ("Parte pontual da média", ud.brl_pt(r["one"])),
    ]
    for i in r["items"][:TOP]:
        lab = i["scope"].split(":")[2]
        row = {"category": label(lab), "average_per_month": brl(i["cents"])}
        known["largest"].append(dict(row, **purpose(lab)))
        show.append(("Média por mês, " + i["name"], ud.brl_pt(i["cents"])))
    say = "A despesa média é de %s por mês, com %s de parte fixa." % (
        ud.brl_pt(r["total"]),
        ud.brl_pt(avg["fix"]),
    )
    return Block(known, say, [brl(r["total"])], show)


def above_average(v: ud.View, label: Label) -> Block:
    """Spending categories well above their own average in the last complete month."""
    month = ud.month_pt(v.ref_month)
    if len(v.earlier) < ud.ENOUGH:
        known = {"withheld": "too few complete months", "needs_months": ud.ENOUGH}
        return Block(known, "Há poucos meses completos para comparar cada categoria.", [])
    up = [
        (lab, now, avg)
        for _, d, lab, now, avg in changes_by_category(v)
        if d == "out" and lab not in ud.OPEN and avg > 0
        if now - avg >= AT_LEAST and 100 * now >= (100 + ABOVE) * avg
    ]
    known = {
        "month": v.ref_month,
        "compared_with_months": len(v.earlier),
        "listed_from_percent": ABOVE,
        "listed_from_value": brl(AT_LEAST),
        "count": len(up),
        "categories": [dict(against(n, a), category=label(lab)) for lab, n, a in up[:TOP]],
    }
    rule = "a partir de %d%% e %s" % (ABOVE, ud.brl_pt(AT_LEAST))
    show = [("Categorias acima da própria média em %s (%s)" % (month, rule), str(len(up)))]
    for lab, now, avg in up[:TOP]:
        more = "%s (%s)" % (ud.brl_pt(now - avg), ud.pct_pt(Decimal(now - avg) / avg))
        text = "%s, %s acima da média de %s dos %d meses completos anteriores" % (
            ud.brl_pt(now),
            more,
            ud.brl_pt(avg),
            len(v.earlier),
        )
        show.append(("%s em %s" % (v.label(lab), month), text))
    if not up:
        say = "Em %s nenhuma categoria ficou bem acima da própria média (%s)." % (month, rule)
        return Block(known, say, [], show)
    first = ["%s (%s acima)" % (v.label(lab), ud.brl_pt(n - a)) for lab, n, a in up[:2]]
    say = "Em %s ficaram acima da própria média: %s." % (month, " e ".join(first))
    if len(up) > 2:
        say = say[:-1] + ", entre %d categorias." % len(up)
    top = up[0]
    return Block(known, say, [brl(top[1]), brl(top[1] - top[2])], show)


def charge(e: Facts, descriptor: str) -> str | None:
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
    show = [("Tarifas, juros e IOF em todo o período", ud.brl_pt(total))]
    for k, name in BANK_COSTS.items():
        known[k] = {"sum_of_period": brl(got[k][0]), "transactions": got[k][1]}
        if got[k][1] or k != "likely_iof_by_its_size":
            n = ud.plural(got[k][1], "transação", "transações")
            show.append((name, "%s em %s" % (ud.brl_pt(got[k][0]), n)))
    say = "Tarifas, juros e IOF somaram %s no período." % ud.brl_pt(total)
    return Block(known, say, [brl(total), brl(max(c for c, _ in got.values()))], show)


def unexplained(v: ud.View, label: Label) -> Block:
    """Money with no category, or exchanged with people for a reason the bank does not give."""
    u = ud.unexplained(v)
    known: Facts = {
        "sum_of_period": brl(u["cents"]),
        "percent_of_all_money": report.pct(u["both"]),
        "no_category_percent": report.pct(u["unknown"]),
        "people_percent": report.pct(u["people"]),
    }
    show = [
        ("Dinheiro sem explicação", "%s, %s" % (ud.brl_pt(u["cents"]), ud.pct_pt(u["both"]))),
        ("Sem categoria", ud.pct_pt(u["unknown"])),
        ("Com pessoas, sem motivo informado", ud.pct_pt(u["people"])),
    ]
    names = []
    groups = ud.asks(v)
    known["open_questions"] = sum(len(g) for g in groups)
    for k, title, group in zip(("no_category", "people"), ("Sem categoria", "Pessoa"), groups):
        known["largest_" + k] = []
        for _, g in group[:3]:
            name, c = ud.name_pt(ud.shown_name(g), g[0]["dkey"]), sum(e["cents"] for e in g)
            way = "money in" if g[0]["direction"] == "in" else "money out"
            names.append(name)
            known["largest_" + k].append({"name": name, "sum_of_period": brl(c), "direction": way})
            d = "entrada" if way == "money in" else "saída"
            show.append(("%s, %s (%s)" % (title, name, d), ud.brl_pt(c)))
    say = "%s do dinheiro (%s) ainda não tem explicação: %s sem categoria e %s com pessoas." % (
        ud.pct_pt(u["both"]),
        ud.brl_pt(u["cents"]),
        ud.pct_pt(u["unknown"]),
        ud.pct_pt(u["people"]),
    )
    return Block(known, say, [brl(u["cents"]), known["percent_of_all_money"]], show, names)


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
        "closed_months_whose_totals_moved": [r["month"] for r in moved],
    }
    show = [("Respostas suas em vigor", str(len(done))), ("Outras mudanças suas", str(others))]
    for a in done[:TOP]:
        n = ud.plural(a["rows"], "transação", "transações")
        show.append((a["name"], "%s, %s" % (a["label"], n)))
    show += [("Mês fechado que mudou neste corte", ud.month_pt(r["month"])) for r in moved]
    say = "Você deu %s até aqui." % ud.plural(len(done), "resposta", "respostas")
    return Block(known, say, [], show, [a["name"] for a in done[:TOP]])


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
COSTS = ("subscriptions", "recurring", "above_average", "fees")  # what "costs" stands for
TITLES = {
    "overview": "visão geral",
    "cash_flow": "entradas menos saídas, mês a mês",
    "one_offs": "gastos pontuais",
    "subscriptions": "assinaturas e débitos fixos",
    "recurring": "despesa média por mês",
    "above_average": "categorias acima da própria média",
    "fees": "tarifas, juros e IOF",
    "unexplained": "dinheiro sem explicação",
    "changes": "suas mudanças",
    "instalments": "parcelas em aberto",
}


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

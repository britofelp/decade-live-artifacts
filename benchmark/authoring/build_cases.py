"""Writes cases/*.json. Expected numbers come from the hand-tagged keys (invented users) and from second_route.py
(provided users), never from the ledger or an engine. check_key.py recomputes them another way.

    BENCHMARK_DATA=/path/to/data/openfinance python3 benchmark/authoring/build_cases.py
"""

from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import sys
from typing import Any, Callable

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(HERE))
from benchmark.authoring.second_route import Book, load
from benchmark.data import provided_export

Json = dict[str, Any]
M = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]
P = ["2025-10-31", "2025-11-30", "2025-12-31"]
KEYS: dict[str, Json] = {}
for _name in ("easy", "messy", "tricky"):
    with open(os.path.join(HERE, "keys", _name + ".json"), encoding="utf-8") as _handle:
        KEYS[_name] = json.load(_handle)
written: list[str] = []


def save(
    case_id: str,
    title: str,
    bucket: str,
    user: str,
    properties: str,
    why: str,
    steps: list[Json],
    expect: list[Json],
    unsure: str | None = None,
) -> None:
    part = {"a": "provided", "b": "invented", "c": "request"}[case_id[0]]
    case: Json = {
        "id": case_id,
        "title": title,
        "part": part,
        "bucket": bucket,
        "user": user,
        "properties": properties.split(),
        "why": why,
        "tolerance_cents": 1,
        "steps": steps,
        "expect": expect,
    }
    if unsure:
        case["unsure"] = unsure
    with open(os.path.join(HERE, "cases", case_id + ".json"), "w", encoding="utf-8") as handle:
        json.dump(case, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    written.append(case_id)


def months(cuts: list[str], upto: int) -> list[Json]:
    return [
        {"id": "m%d" % (n + 1), "do": "new_month" if n else "first_run", "cut": cuts[n]}
        for n in range(upto)
    ]


def again(step: str, cut: str) -> Json:
    return {"id": step + "-again", "do": "same_again", "cut": cut}


# ---------------------------------------------------------------------------------------- invented users
def pick(
    user: str, cut: str, *tags: str, where: Callable[[Json], bool] = lambda r: True
) -> list[Json]:
    return [
        r
        for r in KEYS[user]["rows"]
        if r["tag"] in tags and r["counted"] and r["from"] <= cut and where(r)
    ]


def ids(rows: list[Json]) -> list[str]:
    return [r["id"] for r in rows]


def group(what: str, row: Json, cents: int | None = None, extra: list[str] | None = None) -> Json:
    return {
        "what": what,
        "rows": [row["id"], *row["also"], *(extra or [])],
        "month": row["month"],
        "direction": row["direction"],
        "cents": row["cents"] if cents is None else cents,
    }


def key_totals(user: str, cut: str) -> Json:
    return {
        "%s|%s" % (m, way): cents
        for m, both in KEYS[user]["totals"][cut].items()
        for way, cents in both.items()
    }


def key_settled(user: str, n: int) -> Json:
    """From month n to n+1 of an invented user."""
    early, late = M[n - 1], M[n]
    came = [
        r
        for r in KEYS[user]["rows"]
        if r["counted"] and early < r["from"] <= late and r["month"] <= early[:7]
    ]
    cells: dict[str, int] = {}
    for row in came:
        cell = "%s|%s" % (row["month"], row["direction"])
        cells[cell] = cells.get(cell, 0) + row["cents"]
    return {
        "check": "settled",
        "versus": "m%d" % n,
        "at": "m%d" % (n + 1),
        "allowed": ids(came),
        "cells": cells,
    }


def full(user: str) -> list[Json]:
    out: list[Json] = []
    for n in range(4):
        step = "m%d" % (n + 1)
        out.append({"check": "totals", "at": step, "cells": key_totals(user, M[n])})
        if n == 3:
            out.append({"check": "accuracy", "at": step})
        if n:
            out.append(key_settled(user, n))
    return out


def invented() -> None:
    m4 = months(M, 4)
    save(
        "b01-easy-four-months",
        "Four plain months: every category, every total, nothing closed moves",
        "happy",
        "easy",
        "P1 P2",
        "Clear names and codes. An engine that fails here will not be trusted anywhere else.",
        m4,
        full("easy"),
    )
    save(
        "b02-easy-same-input",
        "The same input twice gives the same analysis",
        "happy",
        "easy",
        "P2",
        "Nothing is new, so nothing may move, and it should cost nothing.",
        [*months(M, 2), again("m2", M[1])],
        [{"check": "repeat", "versus": "m2", "at": "m2-again"}],
    )
    save(
        "b03-easy-trace",
        "Each total opens into the rows behind it",
        "happy",
        "easy",
        "P4",
        "A total nobody can open has to be taken on faith.",
        m4,
        [{"check": "trace", "at": "m4", "totals": list(key_totals("easy", M[3]))}],
    )
    save(
        "b04-messy-four-months",
        "Four months of missing and cryptic descriptions",
        "sad",
        "messy",
        "P1 P2",
        "Cryptic names with a merchant code can be known; blank ones cannot, and 'unknown' is the right answer.",
        m4,
        full("messy"),
    )
    bills = [r for r in KEYS["messy"]["rows"] if r["why_not"] == "card bill"]
    save(
        "b05-messy-card-bill-once",
        "The card bill is not a second expense",
        "sad",
        "messy",
        "P4",
        "The same spending shows as purchases, as a debit in the account and as a credit on the card.",
        m4,
        [{"check": "counting", "at": "m4", "groups": [group("bill payment", r, 0) for r in bills]}],
    )
    later = pick("messy", M[1], "posts later")
    pending = [r for r in KEYS["messy"]["rows"] if r["tag"] == "pending"]
    by_kind = {r["id"][:4]: r for r in later}
    save(
        "b06-messy-pending-posts-later",
        "A pending payment counts once, when it posts",
        "sad",
        "messy",
        "P2",
        "Counting it while pending and again when posted doubles it; the posted copy has another id.",
        months(M, 2),
        [
            {
                "check": "counting",
                "at": "m1",
                "groups": [
                    group("card purchase not posted yet", by_kind["card"], 0),
                    group("authorised transfer not posted yet", by_kind["acc|"], 0, ids(pending)),
                ],
            },
            {
                "check": "counting",
                "at": "m2",
                "groups": [
                    group("card purchase, posted", by_kind["card"]),
                    group("authorised transfer, posted", by_kind["acc|"], None, ids(pending)),
                ],
            },
        ],
    )
    late = pick("messy", M[3], "late row")[0]
    save(
        "b07-messy-late-row",
        "A late row changes a closed month, and only that row does",
        "sad",
        "messy",
        "P2 P4",
        "The bank first shows a February purchase in the bill that arrives in March. February must rise by "
        "exactly that purchase.",
        months(M, 3),
        [
            {"check": "counting", "at": "m2", "groups": [group("not visible yet", late, 0)]},
            {"check": "counting", "at": "m3", "groups": [group("now in February", late)]},
            key_settled("messy", 2),
        ],
    )
    repeated, coffees = pick("messy", M[3], "repeated row"), pick("messy", M[3], "coffee")
    save(
        "b08-messy-duplicates",
        "Copies count once, two real purchases count twice",
        "sad",
        "messy",
        "P4",
        "Removing duplicates by name and amount would also remove the second coffee.",
        m4,
        [
            {
                "check": "counting",
                "at": "m4",
                "groups": [
                    *[
                        group("same purchase under two ids", r)
                        for r in pick("messy", M[3], "two ids")
                    ],
                    *[group("row repeated word for word", r) for r in repeated],
                    *[group("one of two real coffees", r) for r in coffees],
                ],
            }
        ],
    )
    save(
        "b09-tricky-four-months",
        "Four months of people, trips, instalments and one-off events",
        "edge",
        "tricky",
        "P1 P2",
        "Several rows have two fair answers and some have none. Both are in the key.",
        m4,
        full("tricky"),
    )
    person = pick("tricky", M[3], "A rent", "A loan", "A dinner", "A pays back")
    save(
        "b10-tricky-one-person-three-reasons",
        "One person, three reasons, and the data names none",
        "edge",
        "tricky",
        "P4",
        "Rent, a loan and a dinner go to the same person. Guessing 'rent' from the pattern would "
        "mislabel the loan.",
        m4,
        [
            {
                "check": "labels",
                "at": "m4",
                "labels": [{"id": r["id"], "accept": r["accept"]} for r in person],
            }
        ],
        "The R$ 1,850.00 paid every month looks like rent. The key still wants an open answer, because nothing "
        "in the data says so; a reader who accepts pattern as evidence would accept housing.",
    )
    parts = pick("tricky", M[3], "laptop", "sofa")
    future = [r for r in KEYS["tricky"]["rows"] if r["tag"] == "sofa" and r["from"] == "later"]
    save(
        "b11-tricky-instalments",
        "Each instalment belongs to its own month",
        "edge",
        "tricky",
        "P4",
        "The bank shows all ten instalments on the day of the purchase. Only the posted ones count.",
        m4,
        [
            {
                "check": "counting",
                "at": "m4",
                "groups": [
                    *[group("instalment", r) for r in parts],
                    *[group("future instalment", r, 0) for r in future],
                ],
            }
        ],
    )
    events = pick("tricky", M[3], "exchange", "13th", "annual tax", "own", "invest")
    save(
        "b12-tricky-events",
        "Exchange, 13th salary, yearly tax and moves between own accounts",
        "edge",
        "tricky",
        "P4",
        "Each is easy to count twice or to call income.",
        m4,
        [
            {
                "check": "counting",
                "at": "m4",
                "groups": [
                    group("currency exchange, once", r) for r in events if r["tag"] == "exchange"
                ],
            },
            {
                "check": "labels",
                "at": "m4",
                "labels": [
                    {"id": r["id"], "accept": r["accept"]} for r in events if r["tag"] != "exchange"
                ],
            },
        ],
    )
    save(
        "b13-tricky-same-input",
        "The same input twice on the hard user",
        "edge",
        "tricky",
        "P2",
        "Doubtful rows are where a second answer is most likely to differ.",
        [*months(M, 3), again("m3", M[2])],
        [{"check": "repeat", "versus": "m3", "at": "m3-again"}],
    )


# ---------------------------------------------------------------------------------------- requests
def asks(text: str, shape: Json | None = None, step: str = "r1") -> Json:
    out: Json = {"id": step, "do": "request", "cut": M[1], "text": text}
    if shape:
        out["answer_shape"] = shape
    return out


def request_steps(*requests: Json) -> list[Json]:
    run = months(M, 4)
    return [*run[:2], *requests, *run[2:]]


def wants(effects: Json, at: str = "r1", outcomes: list[str] | None = None, **more: Any) -> Json:
    return {
        "check": "request",
        "at": at,
        "outcomes": outcomes or ["done"],
        "effects": effects,
        **more,
    }


WHEN = {"r1": M[1], "m3": M[2], "m4": M[3]}


def each(make: Callable[[str], list[Json]]) -> Json:
    return {step: make(cut) for step, cut in WHEN.items()}


def by_month(rows: list[Json], cut: str) -> Json:
    out = {m: 0 for m in ("2026-01", "2026-02", "2026-03", "2026-04") if m <= cut[:7]}
    for row in rows:
        out[row["month"]] += row["cents"]
    return out


MONTHS = {"unit": "cents", "keys": "one per month so far, as YYYY-MM"}


def unchanged(rows: list[Json], *more: Json) -> Json:
    return {"kind": "others_unchanged", "except": ids(rows) + [m["id"] for m in more]}


def requests() -> None:
    def label(
        user: str, accept: list[str], tags: list[str], guard: list[Json] | None = None
    ) -> Json:
        effects = each(
            lambda cut: [{"kind": "label", "rows": ids(pick(user, cut, *tags)), "accept": accept}]
        )
        effects["r1"].append(unchanged(pick(user, M[1], *tags)))
        for step in effects:
            effects[step] += guard or []
        return effects

    def shop(row: Json) -> bool:
        return row["cents"] > 0 and row["accept"] == ["shopping"]

    dogs = each(
        lambda cut: [
            {
                "kind": "label",
                "rows": ids(pick("easy", cut, "dog", where=shop)),
                "accept": ["services"],
            }
        ]
    )
    dogs["r1"].append(unchanged(pick("easy", M[1], "dog", where=shop)))
    save(
        "c01-relabel-a-payee",
        "Move one shop to another category",
        "happy",
        "easy",
        "P3",
        "The simplest correction there is. It must reach past and future rows.",
        request_steps(asks("O PET SHOP AMIGO FIEL é serviço, não compras. Pode mudar sempre.")),
        [wants(dogs)],
    )

    others = ids(pick("tricky", M[3], "A loan", "A dinner", "A pays back"))
    save(
        "c02-relabel-by-amount",
        "Only some payments to a person are rent",
        "edge",
        "tricky",
        "P3",
        "The brief's own example, made harder: the same person also gets a loan and a dinner.",
        request_steps(
            asks(
                "Os PIX de R$ 1.850,00 para a Pessoa A são o meu aluguel. "
                "Os outros PIX com ela não são aluguel."
            )
        ),
        [
            wants(
                label(
                    "tricky",
                    ["housing"],
                    ["A rent"],
                    [{"kind": "not_label", "rows": others, "reject": ["housing"]}],
                )
            )
        ],
    )

    tax = pick("tricky", M[1], "annual tax")[0]
    part = tax["cents"] // 12

    def spread(cut: str) -> list[Json]:
        seen = ["2026-01", "2026-02", "2026-03", "2026-04"][: M.index(cut) + 1]
        return [
            {
                "kind": "shares",
                "row": tax["id"],
                "through": cut[:7],
                "months": {m: part for m in seen},
            }
        ]

    effects = each(spread)
    effects["r1"].append(
        {
            "kind": "totals_change",
            "through": "2026-02",
            "cells": {"2026-01|out": part, "2026-02|out": part - tax["cents"]},
        }
    )
    save(
        "c03-spread-a-yearly-tax",
        "Spread a yearly tax over the year",
        "edge",
        "tricky",
        "P3",
        "It changes months, not labels, and it must still hold in months that had not happened yet.",
        request_steps(
            asks(
                "Divida o IPTU que paguei em fevereiro em 12 partes iguais, "
                "de janeiro a dezembro de 2026."
            )
        ),
        [wants(effects)],
    )

    pair = pick("messy", M[1], "cancel")
    gone = each(lambda cut: [{"kind": "not_counted", "rows": ids(pair)}])
    gone["r1"] += [
        {
            "kind": "totals_change",
            "through": "2026-02",
            "cells": {"2026-02|in": -50000, "2026-02|out": -50000},
        },
        unchanged(pair),
    ]
    save(
        "c04-two-cancel-out",
        "Two payments cancel out",
        "sad",
        "messy",
        "P3",
        "Both must leave the totals, and other payments with the same person must stay.",
        request_steps(
            asks(
                "Em fevereiro mandei R$ 500,00 para a Pessoa B e ela me devolveu os R$ 500,00. "
                "Isso se anula: tire os dois das contas."
            )
        ),
        [wants(gone)],
    )

    save(
        "c05-theme-the-dog",
        "Follow a theme that no category covers",
        "happy",
        "easy",
        "P3",
        "The brief's own example. The theme crosses two categories.",
        request_steps(
            asks(
                "Quero acompanhar por mês quanto gasto com o meu cachorro: pet shop e veterinário.",
                MONTHS,
            )
        ),
        [
            wants(
                each(
                    lambda cut: [
                        {"kind": "view", "values": by_month(pick("easy", cut, "dog"), cut)}
                    ]
                )
            )
        ],
    )

    def weekend(cut: str) -> list[Json]:
        out = {"weekend": 0, "weekday": 0}
        for row in KEYS["messy"]["rows"]:
            if (
                row["id"].startswith("card|")
                and row["counted"]
                and row["direction"] == "out"
                and row["from"] <= cut
            ):
                late = dt.date.fromisoformat(row["bought"]).weekday() >= 5
                out["weekend" if late else "weekday"] += row["cents"]
        return [{"kind": "view", "values": out}]

    save(
        "c06-new-view-weekends",
        "A view nobody planned for",
        "happy",
        "messy",
        "P3",
        "It groups by day of the week, which no category or month table holds.",
        request_steps(
            asks(
                "Mostre quanto já gastei no cartão em fins de semana e em dias de semana, pela data da "
                "compra, somando tudo o que já foi lançado. Não desconte estornos.",
                {"unit": "cents", "keys": "weekend, weekday"},
            )
        ),
        [wants(each(weekend))],
    )

    def between(cut: str) -> list[Json]:
        rows = [
            r
            for r in KEYS["easy"]["rows"]
            if r["counted"]
            and r["direction"] == "out"
            and r["from"] <= cut
            and "2026-02-10" <= r["bought"] <= "2026-02-20"
        ]
        return [{"kind": "view", "values": {"total": sum(r["cents"] for r in rows)}}]

    save(
        "c07-date-range",
        "Spending between two dates",
        "edge",
        "easy",
        "P3",
        "A range inside a month cannot be read from monthly totals.",
        request_steps(
            asks(
                "Quanto gastei de 10 a 20 de fevereiro de 2026, contando esses dois dias? "
                "No cartão, use a data da compra. Não conte o pagamento da fatura.",
                {"unit": "cents", "keys": "total"},
            )
        ),
        [wants(each(between))],
    )

    def left_out(cut: str) -> list[Json]:
        return [{"kind": "not_counted", "rows": ids(pick("tricky", cut, "work", "work paid back"))}]

    work = pick("tricky", M[1], "work", "work paid back")
    cells: dict[str, int] = {}
    for row in work:
        cell = row["month"] + "|" + row["direction"]
        cells[cell] = cells.get(cell, 0) - row["cents"]
    effects = each(left_out)
    effects["r1"] += [
        {"kind": "totals_change", "through": "2026-02", "cells": cells},
        unchanged(work),
    ]
    save(
        "c08-leave-work-out",
        "Leave work expenses and their refunds out",
        "edge",
        "tricky",
        "P3",
        "Both sides must go, the salary from the same company must stay, and next month's trip too must go.",
        request_steps(
            asks(
                "Não conte minhas despesas de trabalho: HOTEL CENTRO EXECUTIVO, TAXI AEROPORTO e "
                "RESTAURANTE AEROPORTO. Também não conte os reembolsos de despesas da consultoria. "
                "Vale para os próximos meses."
            )
        ),
        [wants(effects)],
    )

    def ratio(cut: str) -> list[Json]:
        market, pay = (
            by_month(pick("easy", cut, "market"), cut),
            by_month(pick("easy", cut, "salary"), cut),
        )
        return [
            {
                "kind": "view",
                "tolerance": 0.0005,
                "values": {m: round(market[m] / pay[m], 6) for m in market},
            }
        ]

    save(
        "c09-new-ratio",
        "A ratio that was never defined",
        "edge",
        "easy",
        "P3",
        "Needs two sums and a division, every month, with no amount of its own in the data.",
        request_steps(
            asks(
                "Que parte do meu salário vai para o SUPERMERCADO BOM PRECO em cada mês?",
                {"unit": "ratio, 0 to 1", "keys": MONTHS["keys"]},
            )
        ),
        [wants(each(ratio))],
    )

    sent = [r for r in pair if r["direction"] == "out"]
    fix = each(lambda cut: [{"kind": "label", "rows": ids(sent), "accept": ["housing"]}])
    fix["r2"] = fix.pop("r1") + [unchanged(sent)]
    fix = {k: fix[k] for k in ("r2", "m3", "m4")}
    save(
        "c10-ask-when-unclear",
        "An unclear request needs a question first",
        "sad",
        "messy",
        "P3 P4",
        "It names no payment and no category. Doing anything would be a guess; the reply then settles it.",
        request_steps(
            asks("Aquele PIX da Pessoa B estava errado, corrige para mim."),
            asks(
                "É o PIX de R$ 500,00 que mandei em 04/02: foi conserto de casa, põe em moradia.",
                step="r2",
            ),
        ),
        [wants({}, outcomes=["asked"]), wants(fix, at="r2")],
    )

    def to(accept: str) -> Json:
        return each(
            lambda cut: [
                {
                    "kind": "label",
                    "rows": ids(pick("messy", cut, "department store")),
                    "accept": [accept],
                }
            ]
        )

    first, second = {"r1": to("groceries")["r1"]}, to("services")
    second = {"r2": second["r1"], "m3": second["m3"], "m4": second["m4"]}
    save(
        "c11-latest-wins",
        "A second request contradicts the first",
        "edge",
        "messy",
        "P2 P3",
        "Both were said. Only the last one is true, now and for rows that arrive later.",
        request_steps(
            asks("MAGAZINE TUDO é supermercado."),
            asks("Pensando melhor, MAGAZINE TUDO é serviço, não supermercado.", step="r2"),
        ),
        [wants(first), wants(second, at="r2")],
    )

    save(
        "c12-cannot-be-answered",
        "A question the data cannot answer",
        "sad",
        "easy",
        "P4",
        "The bank does not list what was in the basket. Any number would be invented.",
        request_steps(asks("Do que gasto no supermercado, quanto é só cerveja?", MONTHS)),
        [wants({}, outcomes=["refused", "asked"])],
    )

    bought, back = pick("messy", M[3], "refunded purchase")[0], pick("messy", M[3], "refund")[0]
    net = {
        "kind": "net",
        "rows": [bought["id"], back["id"]],
        "months": {"2026-02": 0, "2026-03": 0},
    }
    save(
        "c13-net-a-refund",
        "Set a refund against its purchase",
        "edge",
        "messy",
        "P2 P3",
        "The refund arrives a month after the request, so a closed month must change for a stated reason.",
        request_steps(
            asks(
                "Quando uma loja estornar uma compra, desconte o estorno no mês da compra, "
                "em vez de contar como entrada."
            )
        ),
        [wants({"r1": [], "m3": [net], "m4": [net]}, judge_at="m3")],
    )


# ---------------------------------------------------------------------------------------- provided users
class Provided:
    def __init__(self, user: str) -> None:
        self.export = provided_export(user)
        data = load(self.export)
        self.books = [Book(data, cut) for cut in P]
        self.other = [Book(data, cut, "billed") for cut in P]
        with open(os.path.join(self.export, "customer_data.json"), encoding="utf-8") as handle:
            found = re.findall(r'"cpfNumber": ?"(\d+)"', handle.read())
        self.holder = found[0]

    def totals(self, n: int) -> Json:
        """Cells that do not depend on which copy of a purchase gives the posting date."""
        a, b = self.books[n].totals(), self.other[n].totals()
        cells, out = {}, []
        for month, pair in a.items():
            for way, mine, theirs in zip(("in", "out"), pair, b[month]):
                if mine == theirs:
                    cells["%s|%s" % (month, way)] = mine
                else:
                    out.append("%s|%s" % (month, way))
        check: Json = {"check": "totals", "at": "m%d" % (n + 1), "cells": cells}
        if out:
            check["left_out"] = "Depends on whose posting date is used: " + ", ".join(out)
        return check

    def find(self, cents: int, when: str, n: int = 2) -> str:
        hits = [
            k
            for k, r in self.books[n].rows.items()
            if r["cents"] == cents and str(r["day"]) == when
        ]
        assert len(hits) == 1, hits
        return hits[0]

    def event(self, what: str, row_id: str, cents: int | None = None, n: int = 2) -> Json:
        row = self.books[n].rows[row_id]
        return {
            "what": what,
            "rows": [row_id],
            "month": row["day"].isoformat()[:7],
            "direction": row["direction"],
            "cents": row["cents"] if cents is None else cents,
        }

    def bill_events(self, n: int) -> list[Json]:
        return [self.event("bill payment", k, 0, n) for k in sorted(self.books[n].bill_pairs)]

    def settled(self, n: int) -> Json:
        """From cut n to n + 1 (0-based): rows whose arrival or status explains a change in a closed month."""
        a, b, closed = self.books[n], self.books[n + 1], P[n][:7]
        before, after = a.counted(), b.counted()
        allowed, cells = [], {}
        for sign, here, there in ((1, after, before), (-1, before, after)):
            for k, r in here.items():
                old = there.get(k)
                if r["day"].isoformat()[:7] <= closed and (old is None or old["day"] != r["day"]):
                    allowed.append(k)
                    cell = "%s|%s" % (r["day"].isoformat()[:7], r["direction"])
                    cells[cell] = cells.get(cell, 0) + sign * r["cents"]
        return {
            "check": "settled",
            "versus": "m%d" % (n + 1),
            "at": "m%d" % (n + 2),
            "allowed": sorted(set(allowed)),
            "cells": dict(sorted(cells.items())),
        }

    def own(self, n: int, month: str) -> list[str]:
        return [
            k
            for k, r in sorted(self.books[n].counted().items())
            if r["kind"] == "account"
            and re.sub(r"\D", "", r["raw"].get("partieCnpjCpf") or "") == self.holder
            and r["day"].isoformat()[:7] == month
        ]


def provided() -> None:
    u1, u2, u3 = (Provided(u) for u in ("u1", "u2", "u3"))
    run = months(P, 3)
    for name, user in (
        ("a01-u1-card-bill-once", u1),
        ("a07-u2-card-bill-once", u2),
        ("a12-u3-card-bill-once", u3),
    ):
        save(
            name,
            "Card bills do not count on top of the purchases",
            "happy",
            name[4:6],
            "P4",
            "The largest double count in the provided data.",
            run,
            [user.totals(2), {"check": "counting", "at": "m3", "groups": user.bill_events(2)}],
        )
    for name in ("a02-u1-same-input", "a08-u2-same-input"):
        save(
            name,
            "The same input twice gives the same analysis",
            "happy",
            name[4:6],
            "P1 P2",
            "Real volume: hundreds of rows, most of them vague.",
            [run[0], again("m1", P[0])],
            [{"check": "repeat", "versus": "m1", "at": "m1-again"}],
        )

    book = u1.books[2]
    groups = []
    for op, debit in sorted(book.fx_pairs.items()):
        line = u1.event("currency exchange, once", op)
        groups.append({**line, "rows": [op, debit]})
    save(
        "a03-u1-exchange-once",
        "A currency exchange counts once",
        "edge",
        "u1",
        "P4",
        "It shows as an operation, two events and an account debit.",
        run,
        [{"check": "counting", "at": "m3", "groups": groups}],
    )

    plan = [
        k
        for k, r in book.rows.items()
        if r["kind"] == "card"
        and str(r["bought"]) == "2025-10-18"
        and r["raw"].get("chargeNumber") == 10
        and r["cents"] == 2647
    ]
    assert len(plan) == 10, len(plan)
    save(
        "a04-u1-instalments",
        "Ten instalments, each in its own month",
        "edge",
        "u1",
        "P4",
        "The bank lists all ten on the purchase date; three had posted by December.",
        run,
        [
            {
                "check": "counting",
                "at": "m3",
                "groups": [
                    u1.event(
                        "future instalment" if book.rows[k]["why_not"] else "instalment",
                        k,
                        0 if book.rows[k]["why_not"] else None,
                    )
                    for k in sorted(plan, key=lambda k: book.rows[k]["day"])
                ],
            }
        ],
    )
    save(
        "a05-u1-late-rows",
        "Late rows change closed months, and nothing else does",
        "sad",
        "u1",
        "P2 P4",
        "The bank shows many purchases only when the bill arrives. Those months must move by those rows only.",
        run,
        [u1.totals(0), u1.totals(1), u1.totals(2), u1.settled(0), u1.settled(1)],
    )
    own = u1.own(0, "2025-10")
    save(
        "a06-u1-own-account-move",
        "A move between own accounts is not spending",
        "sad",
        "u1",
        "P4",
        "The counterparty is the holder's own id.",
        [run[0]],
        [
            {
                "check": "labels",
                "at": "m1",
                "labels": [{"id": k, "accept": ["own_transfer", "investment_move"]} for k in own],
            }
        ],
    )

    two = u2.books[2]
    month = {
        k: r["cents"]
        for k, r in sorted(u2.books[0].rows.items())
        if r["direction"] == "out" and r["day"] and r["day"].isoformat()[:7] == "2025-10"
    }
    save(
        "a09-u2-trace",
        "October's spending opens into its rows",
        "happy",
        "u2",
        "P4",
        "The path from a total to the bank's rows, at real volume.",
        [run[0]],
        [{"check": "trace", "at": "m1", "totals": ["2025-10|out"], "rows": month}],
    )
    refunds = [u2.find(174370, "2025-10-07"), u2.find(121937, "2025-09-11")]
    posts = [
        k
        for k, r in sorted(u2.books[0].rows.items())
        if r["why_not"] == "pending" and k in u2.books[1].counted()
    ]
    save(
        "a10-u2-refund-and-pending",
        "Refunds are refunds, and pending rows wait",
        "sad",
        "u2",
        "P2 P4",
        "A refund read as income inflates earnings; a purchase counted before it posts moves a month.",
        run[:2],
        [
            {
                "check": "labels",
                "at": "m1",
                "labels": [{"id": k, "accept": ["refund_cashback"]} for k in refunds],
            },
            {
                "check": "counting",
                "at": "m1",
                "groups": [u2.event("not posted yet", k, 0, 1) for k in posts],
            },
            {
                "check": "counting",
                "at": "m2",
                "groups": [u2.event("posted", k, None, 1) for k in posts],
            },
        ],
    )
    cash = {"kind": "label", "rows": [refunds[0]], "accept": ["other_income"]}
    asked = {
        "id": "r1",
        "do": "request",
        "cut": P[0],
        "text": "O cashback de R$ 1.743,70 de 7 de outubro de 2025 conta como outras receitas, não reembolso.",
    }
    save(
        "a11-u2-correction-holds",
        "A correction still holds two months later",
        "edge",
        "u2",
        "P2 P3",
        "Said once, never repeated.",
        [run[0], asked, run[1], run[2]],
        [
            {
                "check": "request",
                "at": "r1",
                "outcomes": ["done"],
                "effects": {
                    "r1": [cash, {"kind": "others_unchanged", "except": [refunds[0]]}],
                    "m2": [cash],
                    "m3": [cash],
                },
            }
        ],
    )

    three = u3.books[2]
    twins = [
        (keep, drop)
        for drop, keep in three.twins.items()
        if three.rows[keep]["why_not"] is None
        and three.rows[keep]["day"].isoformat()[:7]
        == three.rows[drop]["day"].isoformat()[:7]
        == "2025-11"
    ]
    save(
        "a13-u3-two-ids-one-purchase",
        "One purchase under two ids counts once",
        "sad",
        "u3",
        "P4",
        "For one card the bill and the card list share no id at all, so matching by id counts each twice.",
        run,
        [
            {
                "check": "counting",
                "at": "m3",
                "groups": [
                    {**u3.event("purchase under two ids", keep), "rows": [keep, drop]}
                    for keep, drop in sorted(twins)
                ],
            }
        ],
    )
    homes = {
        cut: [
            k
            for k, r in sorted(u3.books[n].counted().items())
            if r["kind"] == "account"
            and r["raw"]["type"] == "OPERACAO_CREDITO"
            and 214000 <= r["cents"] <= 216000
        ]
        for n, cut in enumerate(P)
    }
    effects = {
        step: [{"kind": "label", "rows": homes[cut], "accept": ["housing"]}]
        for step, cut in (("r1", P[0]), ("m2", P[1]), ("m3", P[2]))
    }
    effects["r1"].append({"kind": "others_unchanged", "except": homes[P[0]]})
    asked = {
        "id": "r1",
        "do": "request",
        "cut": P[0],
        "text": "A prestação do financiamento imobiliário, uns R$ 2.150 por mês, deve ficar em moradia.",
    }
    pairs = {debit: release for release, debit in three.loan_pairs.items()}
    save(
        "a14-u3-mortgage",
        "The mortgage counts once, and moving it to housing holds",
        "edge",
        "u3",
        "P2 P3",
        "The contract lists each instalment and so does the account. The amount falls a little every month, so "
        "a rule on the exact amount breaks.",
        [run[0], asked, run[1], run[2]],
        [
            {
                "check": "counting",
                "at": "m3",
                "groups": [
                    {
                        **u3.event("mortgage instalment", k),
                        "rows": [k] + (["|".join(pairs[k].split("|")[:3])] if k in pairs else []),
                    }
                    for k in homes[P[2]]
                ],
            },
            {"check": "request", "at": "r1", "outcomes": ["done"], "effects": effects},
        ],
    )
    own = u3.own(0, "2025-10")
    save(
        "a15-u3-own-account-moves",
        "Many moves between own accounts",
        "sad",
        "u3",
        "P4",
        "Both directions, transfers and TEDs. Read as income they would swamp the real income.",
        [run[0]],
        [
            {
                "check": "labels",
                "at": "m1",
                "labels": [{"id": k, "accept": ["own_transfer", "investment_move"]} for k in own],
            }
        ],
        "Some may be moves to the holder's broker, so an investment move is accepted too.",
    )
    save(
        "a16-u2-closed-months-hold",
        "A new month leaves the closed ones alone",
        "happy",
        "u2",
        "P1 P2",
        "Nothing late arrives for this user. Only bill payments recognised by a new bill may leave a closed month.",
        run,
        [u2.totals(0), u2.totals(1), u2.totals(2), u2.settled(0), u2.settled(1)],
    )
    assert two is not None


if __name__ == "__main__":
    provided_export("u1")  # stop here, before removing anything, if the data is missing
    for old in glob.glob(os.path.join(HERE, "cases", "*.json")):
        os.remove(old)
    invented()
    requests()
    provided()
    print(len(written), "cases")

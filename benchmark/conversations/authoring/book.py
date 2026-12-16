"""Expected figures. For "casa" they come from the generator's hand tags; for U1 to U3 from the raw exports.

The project's ledger is never read, not even to compare: a figure that comes from the rule under test proves nothing.
"""

from __future__ import annotations

import json
import os
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Callable

from benchmark.authoring.second_route import Book, load
from benchmark.conversations.cases import HERE, Figure, export_dir

Row = dict[str, Any]
with open(os.path.join(HERE, "users", "casa", "key.json"), encoding="utf-8") as _handle:
    KEY: list[Row] = json.load(_handle)
MOVES = ("own", "bill")


def rows(today: str, where: Callable[[Row], bool] = lambda r: True, way: str = "out") -> list[Row]:
    """casa's counted rows by `today`. Spending leaves out moves between own accounts."""
    return [
        r
        for r in KEY
        if r["seen"] <= today and r["group"] not in MOVES and r["way"] == way and where(r)
    ]


def total(label: str, chosen: list[Row]) -> Figure:
    assert chosen, label
    return Figure(
        sum(r["cents"] for r in chosen),
        label,
        [{"id": r["id"], "cents": r["cents"]} for r in chosen],
    )


def average(label: str, chosen: list[Row], months: int) -> Figure:
    whole = total(label, chosen)
    cents = (Decimal(whole.cents) / months).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return Figure(int(cents), label, whole.rows)


def spent(month: str, today: str, *groups: str) -> list[Row]:
    return rows(today, lambda r: r["day"][:7] == month and (not groups or r["group"] in groups))


def payee(name: str, today: str, month: str = "", way: str = "out") -> list[Row]:
    return rows(today, lambda r: name in r["payee"] and r["day"].startswith(month), way)


def bought(first: str, last: str, today: str) -> list[Row]:
    return rows(today, lambda r: first <= r["bought"] <= last)


_books: dict[tuple[str, str, str], Book] = {}


def real(user: str, today: str, where: Callable[[Row], bool]) -> list[Row]:
    """Counted rows of a provided user. Both ways of dating a card purchase must give the same rows and months."""
    found: list[list[Row]] = []
    for dates in ("listed", "billed"):
        if (user, today, dates) not in _books:
            _books[user, today, dates] = Book(load(export_dir(user)), today, dates)
        counted = _books[user, today, dates].counted()
        found.append(
            [
                {
                    "id": k,
                    "cents": r["cents"],
                    "day": r["day"].isoformat(),
                    "bought": r["bought"].isoformat(),
                    "way": r["direction"],
                    "name": r["raw"].get("transactionName") or "",
                    "kind": r["kind"],
                }
                for k, r in sorted(counted.items())
            ]
        )
        found[-1] = [r for r in found[-1] if where(r)]
    assert [(r["cents"], r["day"][:7]) for r in found[0]] and sum(
        r["cents"] for r in found[0]
    ) == sum(r["cents"] for r in found[1]), "depends on whose date is used"
    paired = set(_books[user, today, "listed"].twins.values())
    assert not paired & {r["id"] for r in found[0]}, "depends on a purchase listed under two ids"
    return found[0]


def moves(month: str, today: str) -> list[Row]:
    """Transfers to the person's own account elsewhere."""
    return [r for r in KEY if r["seen"] <= today and r["group"] == "own" and r["day"][:7] == month]


def owed(today: str) -> list[Row]:
    """Instalments bought by `today` that fall on a later bill."""
    return [
        r
        for r in KEY
        if r["bought"] <= today < r["day"]
        and r["seen"] == max(r["seen"], r["day"])
        and "MOVEIS" in r["payee"]
    ]


def monthly(label: str, chosen: list[Row], months: int) -> list[Figure]:
    """One figure per month, January first."""
    return [
        total("%s, 2026-%02d" % (label, m), [r for r in chosen if r["day"][5:7] == "%02d" % m])
        for m in range(1, months + 1)
    ]


def fuel(user: str, month: str, today: str) -> Figure:
    """Petrol stations: the bank's own label for a card purchase. No other row of that month mentions fuel."""

    def is_fuel(r: Row) -> bool:
        name = r["name"].lower()
        return (
            r["way"] == "out"
            and r["day"][:7] == month
            and any(w in name for w in ("posto", "combust", "gasolina", "ipiranga", "shell"))
        )

    found = real(user, today, is_fuel)
    assert {r["name"] for r in found} == {"Posto de Combustivel"}, {r["name"] for r in found}
    return total("petrol stations in " + month, found)


def labelled(user: str, name: str, month: str, today: str) -> Figure:
    """Card purchases the bank itself labels `name`."""
    return total(
        'card purchases labelled "%s" in %s' % (name, month),
        real(
            user,
            today,
            lambda r: (
                r["kind"] == "card"
                and r["way"] == "out"
                and r["name"] == name
                and r["day"][:7] == month
            ),
        ),
    )


def share(label: str, row: Row, parts: int) -> Figure:
    assert row["cents"] % parts == 0
    return Figure(row["cents"] // parts, label, [{"id": row["id"], "cents": row["cents"] // parts}])


def joined(label: str, *figures: Figure) -> Figure:
    return Figure(sum(f.cents for f in figures), label, [r for f in figures for r in f.rows])


def ids(chosen: list[Row]) -> list[str]:
    return [r["id"] for r in chosen]

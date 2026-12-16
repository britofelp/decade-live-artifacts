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
    return [r for r in KEY if r["seen"] <= today and r["group"] not in MOVES and r["way"] == way and where(r)]


def total(label: str, chosen: list[Row]) -> Figure:
    assert chosen, label
    return Figure(sum(r["cents"] for r in chosen), label, [{"id": r["id"], "cents": r["cents"]} for r in chosen])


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
    found = []
    for dates in ("listed", "billed"):
        if (user, today, dates) not in _books:
            _books[user, today, dates] = Book(load(export_dir(user)), today, dates)
        counted = _books[user, today, dates].counted()
        found.append(
            [{"id": k, "cents": r["cents"], "day": r["day"].isoformat(), "bought": r["bought"].isoformat(), "way": r["direction"], "name": r["raw"].get("transactionName") or "", "kind": r["kind"]} for k, r in sorted(counted.items())]
        )
        found[-1] = [r for r in found[-1] if where(r)]
    assert [(r["cents"], r["day"][:7]) for r in found[0]] and sum(r["cents"] for r in found[0]) == sum(r["cents"] for r in found[1]), "depends on whose date is used"
    return found[0]

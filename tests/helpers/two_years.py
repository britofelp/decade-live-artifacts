"""The person of conversation.py with two more months of the year before, and the last month cut short:
the bank was asked on 13 May 2026."""

from __future__ import annotations

from contextlib import contextmanager

from tests.helpers import conversation as tc
from tests.helpers.world import CUTS, acc, card


def export(base=tc.export):
    """Income and spending from 1 November 2025 to 12 May 2026."""
    tx, cards = base()
    tx.append(acc("old-a", "2025-11-01", "Salario", "7000.00", direction="CREDITO"))
    tx.append(acc("old-b", "2025-12-02", "Salario", "7000.00", direction="CREDITO"))
    cards.append(card("old-c", "2025-11-20", "Restaurante", "5812", "310.00"))
    cards.append(card("old-d", "2025-12-20", "Restaurante", "5812", "320.00"))
    for n, c in enumerate(CUTS):
        tx.append(acc("pay-%d" % n, c[:7] + "-02", "Salario", "9000.00", direction="CREDITO"))

    def seen(row):
        return row["transactionDateTime"] < "2026-05-13"

    return [x for x in tx if seen(x)], [x for x in cards if seen(x)]


@contextmanager
def chat():
    """The page over that export, its months run."""
    c, real = tc.Chat(), tc.export
    c.fetched = "2026-05-13"  # its data runs through the 12th
    tc.export = export
    try:
        c.setUp()
        yield c
        c.tearDown()
    finally:
        tc.export = real

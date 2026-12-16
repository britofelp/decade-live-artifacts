"""Pairs of rows that are the same money: each row is used once."""

import datetime

from cashflow.ingest.ledger import greedy


def row(key, cents, day):
    return {"key": key, "cents": cents, "date": datetime.date(2026, 1, day)}


def pairs(left, right):
    return [(x["key"], y["key"]) for x, y, _, _ in greedy(left, right, lambda x, y: True, day)]


def day(e):
    return e["date"]


def test_one_bill_payment_explains_one_debit_only():
    """Two debits of the same amount and one bill payment: the other debit is spending, and stays counted."""
    debits = [row("debit-1", 10000, 12), row("debit-2", 10000, 10)]
    assert pairs(debits, [row("payment", 10000, 10)]) == [("debit-2", "payment")]


def test_one_debit_explains_one_bill_payment_only():
    payments = [row("payment-1", 10000, 10), row("payment-2", 10000, 11)]
    assert pairs([row("debit", 10000, 10)], payments) == [("debit", "payment-1")]


def test_the_nearest_amount_comes_before_the_nearest_day():
    debits = [row("a-cent-off", 10001, 10), row("exact", 10000, 14)]
    assert pairs(debits, [row("payment", 10000, 10)]) == [("exact", "payment")]

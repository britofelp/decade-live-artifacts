"""Money is whole cents: how the bank's text becomes cents, and how cents are split."""

import pytest

from cashflow.analyse.analysis import placed, spread_parts
from cashflow.util import cents


@pytest.mark.parametrize(
    "text, want",
    [
        ("12.34", 1234),
        ("1.005", 101),  # half a cent goes away from zero, up or down
        ("-1.005", -101),
        ("1.0049", 100),
        ("0.0000", 0),
        (None, None),
    ],
)
def test_the_bank_s_text_becomes_whole_cents(text, want):
    assert cents(text) == want


def test_the_parts_of_a_spread_add_up_and_start_in_its_month():
    parts = spread_parts(10000, "2026-11", 3)
    assert parts == [("2026-11", 3334), ("2026-12", 3333), ("2027-01", 3333)]


def test_of_two_spreads_of_a_payment_the_last_one_given_counts():
    row = {"key": "acc|A|tax", "month": "2026-01", "cents": 1200}
    given = [
        {
            "id": n,
            "cut": "2026-01-31",
            "kind": "spread",
            "params": {"tx": ["acc|A|tax"], "months": m},
        }
        for n, m in ((1, 12), (2, 3))
    ]
    months = [("2026-01", 400), ("2026-02", 400), ("2026-03", 400)]
    assert placed(row, given) == (months, 2)

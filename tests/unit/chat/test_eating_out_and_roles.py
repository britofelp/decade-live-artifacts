"""Two readings the second review found wrong: "comendo fora em março", and an amount before a colon."""

import pytest

from cashflow.chat import intent, questions


@pytest.mark.parametrize(
    "text",
    [
        "quanto gastei comendo fora em março?",
        "quanto gastei com comida fora em março?",
        "quanto gastei para jantar fora março passado?",
        "quanto gastei fora em março?",
        "quanto gastei fora de março a maio?",
        "how much did I spend eating out in March?",
    ],
)
def test_eating_out_leaves_no_month_out(text):
    assert not intent.left_out(intent.fold(text))[1]


@pytest.mark.parametrize(
    "text",
    [
        "quanto gastei este ano, fora março?",
        "quanto gastei em 2026 tirando março?",
        "this year excluding March",
    ],
)
def test_a_month_to_leave_out_is_still_seen(text):
    assert intent.left_out(intent.fold(text))[1]


def test_the_difference_before_a_colon_does_not_take_the_next_word():
    t = "seu lucro foi de r$ 1210.00: entraram r$ 9000.00 e sairam r$ 7790.00"
    assert questions.roles(t) == [("1210.00", None), ("9000.00", "in"), ("7790.00", "out")]


def test_swapped_amounts_after_a_colon_are_still_seen():
    t = "seu lucro foi de r$ 1210.00: entraram r$ 7790.00 e sairam r$ 9000.00"
    assert questions.roles(t)[1:] == [("7790.00", "in"), ("9000.00", "out")]

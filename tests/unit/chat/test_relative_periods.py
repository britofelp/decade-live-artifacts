"""Periods said from the month on screen, read by code."""

import pytest

from cashflow.chat import intent

MONTHS = ["2025-%02d" % n for n in range(8, 13)] + ["2026-%02d" % n for n in range(1, 9)]


@pytest.mark.parametrize(
    "text, want",
    [
        ("How much did I spend on housing this year?", ("2026-01", "2026-08")),
        ("quanto gastei com moradia este ano?", ("2026-01", "2026-08")),
        ("quanto gastei com moradia esse ano", ("2026-01", "2026-08")),
        ("quanto já gastei no ano?", ("2026-01", "2026-08")),
        ("quanto gastei desde o início do ano?", ("2026-01", "2026-08")),
        ("spending year to date", ("2026-01", "2026-08")),
        ("spending last year", ("2025-01", "2025-12")),
        ("gastos do ano passado", ("2025-01", "2025-12")),
        ("gastos do ano anterior", ("2025-01", "2025-12")),
        ("spending in 2025", ("2025-01", "2025-12")),
        ("quanto gastei desde 2025?", ("2025-01", "2026-08")),
        ("quanto recebi em 2026?", ("2026-01", "2026-08")),
        ("this month", ("2026-08", "2026-08")),
        ("mês passado", ("2026-07", "2026-07")),
        ("no último mês", ("2026-07", "2026-07")),
        ("mês retrasado", ("2026-06", "2026-06")),
        ("since last month", ("2026-07", "2026-08")),
        ("last 3 months", ("2026-06", "2026-08")),
        ("in the past two months", ("2026-07", "2026-08")),
        ("últimos 12 meses", ("2025-09", "2026-08")),
        ("in March this year", ("2026-03", "2026-03")),
        ("em outubro do ano passado", ("2025-10", "2025-10")),
        ("my expenses from last month", ("2026-07", "2026-07")),
        ("gastos nos fins de semana deste ano", ("2026-01", "2026-08")),
        ("gastos no fim de semana este ano", ("2026-01", "2026-08")),
        ("a maior compra do ano", ("2026-01", "2026-08")),
        ("quanto gastei em março de 2026?", ("2026-03", "2026-03")),
        ("how much did I spend in October 2025", ("2025-10", "2025-10")),
        ("last quarter", ("2026-04", "2026-06")),
        ("neste trimestre", ("2026-07", "2026-08")),
    ],
)
def test_a_period_is_counted_from_the_month_on_screen(text, want):
    assert intent.period(text, MONTHS) == want


def test_o_ultimo_mes_is_the_last_complete_one():
    assert intent.period("no último mês", MONTHS, "2026-08") == ("2026-08", "2026-08")
    assert intent.period("no último mês", MONTHS, "2026-07") == ("2026-07", "2026-07")
    assert intent.period("in the last month", MONTHS, "2026-08") == ("2026-08", "2026-08")
    assert intent.period("last month", MONTHS, "2026-08") == ("2026-07", "2026-07")
    assert intent.period("no mês passado", MONTHS, "2026-08") == ("2026-07", "2026-07")


@pytest.mark.parametrize(
    "text",
    [
        "how much did I spend?",
        "quanto gastei em junho?",
        "quanto vou gastar no ano que vem?",
        "how much will I spend next year?",
        "gastei mais este ano do que no ano passado?",  # two periods
        "did I spend more than last month?",  # compared with it, not about it
        "quanto gastei até o mês passado?",
        "first quarter of 2026",
        "no segundo semestre de 2025",
        "the first three months of this year",
        "at the end of last year",
        "since March 2026",
        "até março de 2026",
        "de janeiro a março de 2026",
        "between 2025 and 2026",
        "payments above R$ 2026",
        "spending in 2019",  # no such year in the data: the model's months stand
        "quanto gastei por mês?",
        "em que mês do ano gasto mais?",
    ],
)
def test_what_is_no_single_relative_period_is_left_alone(text):
    assert intent.period(text, MONTHS) is None

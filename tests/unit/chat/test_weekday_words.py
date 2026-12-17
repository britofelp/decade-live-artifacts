"""Weekends and days of the week as people write them, read by code."""

import pytest

from cashflow.chat import dates

WEEKEND, WORK = [5, 6], [0, 1, 2, 3, 4]


@pytest.mark.parametrize(
    "text, want",
    [
        ("How much did I spend on weekends in June?", WEEKEND),
        ("do I spend more at the weekend?", WEEKEND),
        ("quanto gastei nos fins de semana de junho?", WEEKEND),
        ("gasto mais no fim de semana?", WEEKEND),
        ("gastos nos finais de semana", WEEKEND),
        ("quanto gastei no fds", WEEKEND),
        ("sábados e domingos", WEEKEND),
        ("on Saturdays and Sundays", WEEKEND),
        ("spending on weekdays", WORK),
        ("quanto gasto em dias úteis?", WORK),
        ("quanto gasto de segunda a sexta com mercado?", WORK),
        ("from Monday to Friday", WORK),
        ("de segunda-feira até quinta-feira", [0, 1, 2, 3]),
        ("from Friday to Sunday", [4, 5, 6]),
        ("how much do I spend on Fridays?", [4]),
        ("quanto gastei às sextas?", [4]),
        ("quanto gasto às sextas com restaurante?", [4]),
        ("toda segunda eu gasto quanto?", [0]),
        ("quanto gastei nas segundas-feiras?", [0]),
        ("quanto gasto na segunda?", [0]),
        ("gastos às terças e quintas em maio", [1, 3]),
        ("every Tuesday and Thursday", [1, 3]),
        ("aos domingos", [6]),
        ("gasto menos às sextas?", [4]),  # "less", not "leaving out"
        ("quanto gastei sem contar os fins de semana?", WORK),
        ("spending excluding weekends", WORK),
        ("weekends or weekdays, when do I spend more?", WEEKEND),  # the first one; the rest is beside
    ],
)  # fmt: skip
def test_the_days_meant_are_read(text, want):
    assert dates.weekdays(text) == want


@pytest.mark.parametrize(
    "text",
    [
        "quanto paguei na segunda parcela?",
        "qual a segunda maior despesa?",
        "a segunda compra de junho",
        "na segunda quinzena de junho",
        "na segunda semana de junho",
        "a terça parte do que gastei",
        "gastei mais pela quinta vez",
        "na sexta e última parcela",
        "na segunda e na terceira parcela",
        "the second payment of June",
        "how much did I spend on Black Friday?",
        "quanto paguei para o Domingos?",
        "em que dia da semana gasto mais?",
        "which day of the week do I spend most?",
        "quanto gastei esta semana?",
        "quanto gastei de 10 a 20 de abril?",
        "quanto gastei nos feriados?",
    ],
)
def test_ordinals_names_and_weeks_are_not_days(text):
    assert dates.weekdays(text) is None


@pytest.mark.parametrize(
    "text, first, last",
    [
        ("how much did I spend last weekend?", "2026-08-08", "2026-08-09"),
        ("quanto gastei no último fim de semana?", "2026-08-08", "2026-08-09"),
        ("quanto gastei no fim de semana passado?", "2026-08-08", "2026-08-09"),
        ("what did I buy last Friday?", "2026-08-07", "2026-08-07"),
        ("o que comprei na sexta passada?", "2026-08-07", "2026-08-07"),
        ("quanto gastei na última sexta-feira de junho?", "2026-06-26", "2026-06-26"),
    ],
)
def test_one_weekend_or_day_is_a_range_of_days(text, first, last):
    assert dates.read(text, "2026-08-10") == (first, last, True)  # 10 August 2026 is a Monday
    assert dates.weekdays(text) is None


def test_last_before_an_ordinal_is_no_day():
    assert dates.read("quanto paguei na última quinta parcela?", "2026-08-10") is None

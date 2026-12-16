"""Ranges of days in two languages. Invented sentences."""

import pytest

from cashflow.chat import dates

LAST = "2026-08-27"


@pytest.mark.parametrize(
    "text, first, last, guessed",
    [
        ("soma minha viagem de 10 a 20 de abril", "2026-04-10", "2026-04-20", True),
        ("some a viagem, 10/04 a 20/04", "2026-04-10", "2026-04-20", True),
        ("gastos entre 10/04/2026 e 20/04/2026", "2026-04-10", "2026-04-20", False),
        ("add up my trip, April 10 to 20", "2026-04-10", "2026-04-20", True),
        ("April 10-20", "2026-04-10", "2026-04-20", True),
        ("between April 10 and April 20, 2026", "2026-04-10", "2026-04-20", False),
        ("from 10 April to 2 May", "2026-04-10", "2026-05-02", True),
        ("from the 10th to the 20th", "2026-08-10", "2026-08-20", True),
        ("from the 28th to the 30th", "2026-07-28", "2026-07-30", True),
        ("in March, from the 10th to the 20th", "2026-03-10", "2026-03-20", True),
        ("do dia 10 ao dia 20", "2026-08-10", "2026-08-20", True),
        ("do dia 10 ao 20 de março", "2026-03-10", "2026-03-20", True),
        ("de 28 de abril até 3 de maio", "2026-04-28", "2026-05-03", True),
        ("de 20 de dezembro a 5 de janeiro", "2025-12-20", "2026-01-05", True),
        ("de 20/12/2025 a 05/01/2026", "2025-12-20", "2026-01-05", False),
        ("December 20 to January 5", "2025-12-20", "2026-01-05", True),
        ("de 10 a 20 de outubro", "2025-10-10", "2025-10-20", True),
        ("de 20 de agosto a 10 de setembro", "2026-08-20", "2026-09-10", True),
        ("2026-04-10 a 2026-04-20", "2026-04-10", "2026-04-20", False),
        ("de 1º a 15 de maio", "2026-05-01", "2026-05-15", True),
        ("do dia 20 ao dia 10", "2026-07-20", "2026-08-10", True),
        ("de 25 a 5 de maio", "2026-04-25", "2026-05-05", True),
        ("de 28 a 3 de janeiro", "2025-12-28", "2026-01-03", True),
        ("my trip 4/10 to 4/20", "2026-04-10", "2026-04-20", True),
        ("de 1/4/26 a 9/4/26", "2026-04-01", "2026-04-09", False),
    ],
)
def test_a_range_is_read(text, first, last, guessed):
    assert dates.read(text, LAST) == (first, last, guessed)


@pytest.mark.parametrize(
    "text",
    [
        "compras de 10 a 20 reais",
        "gastos de 10 a 20 reais em abril",
        "purchases from 100 to 200",
        "quanto gastei em abril?",
        "de março a maio",
        "parcelas de 3/12 e 4/12",
        "vai continuar 5200 de escola?",
        "de 1.200,00 a 1.500,00",
        "um pagamento em 10 de abril",
        "nos últimos 3 meses",
    ],
)
def test_other_numbers_are_not_days(text):
    assert dates.read(text, LAST) is None


@pytest.mark.parametrize(
    "text, key",
    [
        ("de 25 a 31 de abril", "days.impossible"),
        ("from February 20 to 30", "days.impossible"),
        ("10/13 a 20/14", "days.impossible"),
        ("de 20/04/2026 a 10/04/2026", "days.backwards"),
        ("de 20 de abril a 10 de abril", "days.backwards"),
    ],
)
def test_an_impossible_range_is_refused(text, key):
    with pytest.raises(dates.BadDate) as e:
        dates.read(text, LAST)
    assert e.value.key == key

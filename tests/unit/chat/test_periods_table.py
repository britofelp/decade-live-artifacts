"""Periods and days as people write them, each with what exactly must be counted. 20 August 2026, a
Thursday, is the last day of data. Where the words cannot be counted for certain, the person is
asked for the days, or the months that the model read stand."""

import pytest

from cashflow.chat import dates, intent

LAST = "2026-08-20"
MONTHS = ["2025-%02d" % n for n in range(8, 13)] + ["2026-%02d" % n for n in range(1, 9)]
ASK, ALL = "asked which days", (None, None)
SAT, SUN = [5], [6]
WEEKEND, WORK = [5, 6], [0, 1, 2, 3, 4]


def counted(text, first=None, last=None):
    """(first month, last month) of the answer, where the model read (first, last)."""
    view = {k: x for k, x in (("from", first), ("to", last)) if x}
    out = intent.keep_period(
        {"month": None, "view": dict(view, direction="out")}, text, {}, MONTHS, "2026-07"
    )
    if out["month"]:
        return out["month"], out["month"]
    return out["view"].get("from"), out["view"].get("to")


# text, what the model read, what must be counted
@pytest.mark.parametrize("text, read, want", [
    ("restaurants since March this year", ("2026-03",), ("2026-03", None)),
    ("restaurantes desde março deste ano", ("2026-03",), ("2026-03", None)),
    ("a partir de março deste ano", ("2026-03", "2026-08"), ("2026-03", "2026-08")),
    ("desde outubro do ano passado", ("2025-10",), ("2025-10", None)),
    ("until March this year", ("2026-01", "2026-03"), ("2026-01", "2026-03")),
    ("até março deste ano", ("2026-01", "2026-03"), ("2026-01", "2026-03")),
    ("from October last year until now", ("2025-10", "2026-08"), ("2025-10", "2026-08")),
    ("before March this year", ("2026-01", "2026-02"), ("2026-01", "2026-02")),
    ("de março deste ano em diante", ("2026-03",), ("2026-03", None)),
    ("in March, and how much this year?", ("2026-01", "2026-08"), ("2026-01", "2026-08")),
    ("em março e no ano?", ("2026-01", "2026-08"), ("2026-01", "2026-08")),
    ("was March the highest month this year?", ("2026-01", "2026-08"), ("2026-01", "2026-08")),
    ("foi em março que mais gastei este ano?", ("2026-01", "2026-08"), ("2026-01", "2026-08")),
    ("this year excluding March", ("2026-01", "2026-08"), ("2026-01", "2026-08")),
    ("this year excluding March", ("2026-03", "2026-03"), ("2026-01", "2026-08")),
    ("este ano sem contar março", ("2026-01", "2026-08"), ("2026-01", "2026-08")),
    ("except March, how much did I spend this year?", (), ("2026-01", "2026-08")),
    ("o ano todo menos março de 2026", (), ("2026-01", "2026-08")),
    ("in 2025, not counting November and December", (), ("2025-01", "2025-12")),
    ("how much did I spend excluding March 2026?", ("2026-03", "2026-03"), ALL),
    ("quanto gastei no total tirando o mês passado?", ("2026-07", "2026-07"), ALL),
    ("all months but March", (), ALL),
    ("same month last year", ("2025-08", "2025-08"), ("2025-08", "2025-08")),
    ("no mesmo mês do ano passado", ("2025-08", "2025-08"), ("2025-08", "2025-08")),
    ("this time last year", ("2025-08", "2025-08"), ("2025-08", "2025-08")),
    ("in March this year", (), ("2026-03", "2026-03")),
    ("em março deste ano", (), ("2026-03", "2026-03")),
    ("last year in October", (), ("2025-10", "2025-10")),
    ("no ano passado, em outubro", (), ("2025-10", "2025-10")),
    ("in 2025, how much did I spend in October?", (), ("2025-10", "2025-10")),
    ("October 2025", (), ("2025-10", "2025-10")),
    ("gastei menos em março deste ano?", (), ("2026-03", "2026-03")),
    ("this year", (), ("2026-01", "2026-08")),
    ("no ano passado", (), ("2025-01", "2025-12")),
    ("last 3 months", (), ("2026-06", "2026-08")),
    ("nos últimos 3 meses", (), ("2026-06", "2026-08")),
    ("in March", (), ("2026-03", "2026-03")),
])  # fmt: skip
def test_the_months_counted(text, read, want):
    assert counted(text, *read) == want


@pytest.mark.parametrize("text, without", [
    ("this year excluding March", True), ("este ano sem contar março", True), ("tudo menos março", True),
    ("all months but March", True), ("this year except last month", True),
    ("gastei menos em março?", False), ("but March was higher?", False), ("sem juros em março", False),
    ("how much less in March?", False), ("mas em março?", False),
])  # fmt: skip
def test_a_month_left_out_is_noticed(text, without):
    assert intent.left_out(text)[1] is without


# text, first and last day, days of the week
@pytest.mark.parametrize("text, days, week", [
    ("how much did I spend last Saturday and Sunday?", ("2026-08-15", "2026-08-16"), None),
    ("last Friday and Saturday", ("2026-08-14", "2026-08-15"), None),
    ("na última sexta e sábado", ("2026-08-14", "2026-08-15"), None),
    ("last Saturday and last Sunday", ("2026-08-15", "2026-08-16"), None),
    ("last Friday, Saturday and Sunday", ("2026-08-14", "2026-08-16"), None),
    ("last Friday to Sunday", ("2026-08-14", "2026-08-16"), None),
    ("last Friday and Sunday", ("2026-08-14", "2026-08-16"), [4, 6]),
    ("last weekend", ("2026-08-15", "2026-08-16"), None),
    ("na sexta passada", ("2026-08-14", "2026-08-14"), None),
    ("last Friday in 2025", ("2025-12-26", "2025-12-26"), None),
    ("na última sexta de junho", ("2026-06-26", "2026-06-26"), None),
    ("weekdays except Friday", None, [0, 1, 2, 3]),
    ("dias úteis menos sexta", None, [0, 1, 2, 3]),
    ("weekends but not Sundays", None, SAT),
    ("any other day than Sunday", None, [0, 1, 2, 3, 4, 5]),
    ("any day but Sunday", None, [0, 1, 2, 3, 4, 5]),
    ("todos os dias menos domingo", None, [0, 1, 2, 3, 4, 5]),
    ("em qualquer dia que não seja domingo", None, [0, 1, 2, 3, 4, 5]),
    ("every day except Saturdays and Sundays", None, WORK),
    ("gasto menos às sextas?", None, [4]),
    ("gasto menos aos domingos do que aos sábados?", None, SUN),
    ("more on Fridays or Saturdays?", None, [4]),
    ("gasto mais às sextas ou aos sábados?", None, [4]),
    ("compare Saturdays and Sundays", None, SAT),
    ("on Fridays or Saturdays", None, [4, 5]),
    ("on Saturdays and Sundays", None, WEEKEND),
    ("de segunda a quinta", None, [0, 1, 2, 3]),
    ("how much did I spend on Saturday?", None, SAT),
    ("fim de semana do dia 11/04", ("2026-04-11", "2026-04-12"), None),
    ("the weekend of April 12", ("2026-04-11", "2026-04-12"), None),
    ("how much did I spend on May 3 2026?", ("2026-05-03", "2026-05-03"), None),
    ("quanto gastei no dia 3 de maio?", ("2026-05-03", "2026-05-03"), None),
    ("quanto gastei em 3/5?", ("2026-05-03", "2026-05-03"), None),
    ("quanto gastei no dia 10?", ("2026-08-10", "2026-08-10"), None),
    ("how much did I spend on December 24?", ("2025-12-24", "2025-12-24"), None),
    ("on Sunday, 3 May 2026", ("2026-05-03", "2026-05-03"), None),
    ("since May 3", ("2026-05-03", LAST), None),
    ("a partir de 10/04 nos fins de semana", ("2026-04-10", LAST), WEEKEND),
    ("weekends from 10 to 30 April", ("2026-04-10", "2026-04-30"), WEEKEND),
])  # fmt: skip
def test_the_days_counted(text, days, week):
    span, got = dates.ask(text, LAST)
    assert (span and span[:2], got) == (days, week)


@pytest.mark.parametrize("text", [
    "last Friday of each month", "na última sexta de cada mês", "on the last weekend of every month",
    "nos últimos dois fins de semana", "last two weekends", "nas últimas 3 sextas", "the weekend before last",
    "first Saturday of April", "no primeiro domingo de abril", "every Friday except the last",
    "last weekend compared to the weekend before", "last Friday or Saturday", "last Friday of last month",
    "fim de semana do dia 14/04", "weekend of April 11 and 12", "on Friday, 3 May 2026", "until May 3",
    "on May 3 and May 5", "todo dia 10", "in the first week of this month", "na segunda quinzena de junho",
    "how much did I spend yesterday?", "quanto gastei esta semana?", "quanto gastei hoje?", "in the last 30 days",
    "nos últimos 7 dias", "quanto gastei no natal?", "how much did I spend on Black Friday?",
    "how much did I spend on April 31?",
])  # fmt: skip
def test_days_that_are_not_certain_are_asked_for(text):
    with pytest.raises(dates.BadDate):
        dates.ask(text, LAST)


@pytest.mark.parametrize("text", [
    "quanto gastei em abril?", "as 3 maiores compras de abril", "in March 3 biggest expenses?", "parcela 3/12",
    "em 3/12 do ano", "quanto gastei em 10/2025?", "quanto tenho hoje?", "posso gastar 500 hoje?", "how much can I spend today?", "até hoje", "in the last 3 months",
    "paguei a segunda parcela", "quanto paguei para o Domingos?", "24/7 gym", "may 3 people", "R$ 10 de abril",
    "presentes de natal", "quanto gastei por mês?", "the second payment of June", "1/3 do meu salário",
])  # fmt: skip
def test_what_names_no_day_is_left_alone(text):
    assert dates.ask(text, LAST) == (None, None)


@pytest.mark.parametrize("text, groups", [
    ("more on Fridays or Saturdays?", [[4], SAT]), ("mais aos sábados ou aos domingos?", [SAT, SUN]),
    ("more on Saturdays than on Sundays?", [SAT, SUN]), ("compare weekends and weekdays", [WEEKEND, WORK]),
    ("more on Mondays, Wednesdays or Fridays?", [[0], [2], [4]]), ("on Fridays or Saturdays", []),
    ("more on weekends?", []),
])  # fmt: skip
def test_days_set_against_each_other(text, groups):
    assert dates.compared(text) == groups

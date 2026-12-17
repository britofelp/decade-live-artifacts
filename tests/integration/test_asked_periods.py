"""The period a question names is the period of its figures. Invented rows, a scripted model."""

import pytest

from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers import two_years
from tests.helpers.world import CUTS

EATING = {
    "op": "ask",
    "filter": {"direction": "out", "labels": ["restaurants"]},
    "facts": ["total"],
}


@pytest.fixture(scope="module")
def chat():
    with two_years.chat() as c:
        c.claude.words = ["x 1"]  # turned down: the text is the code's
        yield c


def view(chat):
    return chat.app.views[(7, CUTS[4])]


def spent(chat, months, label="restaurants"):
    rows = view(chat).parts
    return sum(c for e, m, c in rows if m in months and e["label"] == label)


YEAR = ["2026-%02d" % n for n in range(1, 6)]


@pytest.mark.parametrize(
    "text, months",
    [
        ("How much did I spend on restaurants this year?", YEAR),
        ("quanto gastei com restaurantes este ano?", YEAR),
        ("quanto gastei com restaurantes neste ano?", YEAR),
        ("quanto gastei com restaurantes em 2026?", YEAR),
        ("How much did I spend on restaurants last year?", ["2025-11", "2025-12"]),
        ("quanto gastei com restaurantes no ano passado?", ["2025-11", "2025-12"]),
        ("How much did I spend on restaurants this month?", YEAR[4:]),
        ("quanto gastei com restaurantes esse mês?", YEAR[4:]),
        ("How much did I spend on restaurants last month?", YEAR[3:4]),
        ("quanto gastei com restaurantes no mês passado?", YEAR[3:4]),
        ("How much did I spend on restaurants in the last 3 months?", YEAR[2:]),
        ("quanto gastei com restaurantes nos últimos três meses?", YEAR[2:]),
        ("quanto gastei com restaurantes em março deste ano?", YEAR[2:3]),
        ("how much have I spent on restaurants since last year?", ["2025-11", "2025-12", *YEAR]),
    ],
)
@pytest.mark.parametrize("wrong", [{}, {"from": "2025-11", "to": "2026-05"}, {"from": "2026-04"}])
def test_code_reads_the_period_whatever_the_model_sent(chat, text, months, wrong):
    chat.claude.plan = dict(EATING, filter=dict(EATING["filter"], **wrong))
    m = chat.say(text)
    cents = spent(chat, months)
    assert m["status"] == "answer" and cents
    with texts.use(m["lang"]):
        assert ud.brl_pt(cents) in m["text"], m["text"]
    assert sum(c for _, _, c in view(chat).parts_of(m["scope"])) == cents

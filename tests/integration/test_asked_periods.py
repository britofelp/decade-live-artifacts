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


FLOW = {"op": "ask", "filter": {"direction": "both"}, "facts": ["total", "cash_flow"]}
SUMMARY = {"op": "ask", "filter": {"direction": "both"}, "facts": ["overview"]}


def flow(chat, months):
    """(money in, money out, the difference) of those months, from the rows."""
    got = [sum(c for e, m, c in view(chat).parts if m in months and e["direction"] == d)
           for d in ("in", "out")]  # fmt: skip
    return [*got, abs(got[0] - got[1])]


@pytest.mark.parametrize(
    "text, plan",
    [
        ("quanto eu tive de entrada, saida e lucro em 2026?", FLOW),
        ("quanto eu tive de entrada, saida e lucro em 2026?", dict(FLOW, facts=["total"])),
        ("how much came in, went out and what was the profit this year?", FLOW),
        ("em 2026, quanto entrou, quanto saiu e quanto sobrou?", dict(
            FLOW, facts=["total", "by_month", "average", "cash_flow"])),
        ("qual o resumo geral do meu cashflow em 2026?", SUMMARY),
        ("give me an overall summary of my cashflow this year", SUMMARY),
        ("qual o resumo geral do meu cashflow em 2026?", dict(
            SUMMARY, facts=["overview", "cash_flow", "total"])),
    ],
)  # fmt: skip
def test_a_period_gets_in_out_and_the_difference(chat, text, plan):
    chat.claude.plan = plan
    m = chat.say(text)
    with texts.use(m["lang"]):
        for cents in flow(chat, YEAR):
            assert ud.brl_pt(cents) in m["text"], m["text"]
        partial = ud.say("said.incomplete", month=ud.cap(ud.month_pt("2026-05")),
                         days=view(chat).partial["2026-05"])  # fmt: skip
        assert partial in m["text"]
        for month in ("2025-11", "2025-12"):  # nothing of the year before, in the list neither
            assert ud.month_pt(month) not in str(m["numbers"]) + m["text"] + m["filter"]
        assert ud.month_pt("2026-01") in m["filter"]
    known = chat.claude.facts[-1]["facts"]
    assert "2025-" not in str(known), known
    assert known["cash_flow"]["sum_of_period"]["income_minus_spending"]["is"] == "left over"
    assert m["rows"] == len({e["key"] for e, mo, _ in view(chat).parts if mo in YEAR})


def test_an_average_beside_it_is_of_that_period(chat):
    chat.claude.plan = FLOW
    chat.say("quanto entrou, saiu e sobrou em 2026?")
    known = chat.claude.facts[-1]["facts"]["cash_flow"]
    (name,) = [k for k in known if k.startswith("average_per_month")]
    assert name == "average_per_month_from_2026-01_to_2026-04" and known[name]["of_months"] == 4
    chat.say("quanto entrou, saiu e sobrou em março de 2026?")
    assert not [k for k in chat.claude.facts[-1]["facts"]["cash_flow"] if "average" in k]


def test_one_month_gets_the_figures_of_that_month(chat):
    for text, plan in (("resumo de março", SUMMARY), ("how much did I have left in March?", FLOW)):
        chat.claude.plan = dict(plan, month="2026-03")
        m = chat.say(text)
        with texts.use(m["lang"]):
            for cents in flow(chat, ["2026-03"]):
                assert ud.brl_pt(cents) in m["text"], m["text"]


@pytest.mark.parametrize("text", ["como estão minhas finanças?", "resumo de abril de 2026"])
def test_with_no_period_or_the_last_complete_month_the_summary_is_as_before(chat, text):
    chat.claude.plan = SUMMARY
    chat.say(text)
    assert chat.claude.facts[-1]["facts"]["overview"]["month"] == "2026-04"


GOOD = (
    "De janeiro a maio de 2026 entraram %s e saíram %s, então sobraram %s. "
    "Maio de 2026 está incompleto."
)


@pytest.mark.parametrize("n", range(4))
def test_the_text_needs_the_three_figures_of_the_period(chat, n):
    chat.claude.plan = FLOW
    chat.app.clear(7)
    with texts.use("pt"):
        said = [ud.brl_pt(c) for c in flow(chat, YEAR)]
        if n < 3:  # one of them is the figure of one month
            said[n] = ud.brl_pt(flow(chat, ["2026-02"])[n])
    chat.claude.words = [GOOD % tuple(said)]
    m = chat.say("quanto tive de entrada, saída e lucro em 2026? (%d)" % n)
    chat.claude.words = ["x 1"]
    assert m["by"] == ("model" if n == 3 else "code"), chat.stored(
        "SELECT error FROM llm_calls ORDER BY id DESC LIMIT 1"
    )


def test_a_year_without_data_is_not_answered_with_another(chat):
    for text in ("how much did I spend the year before last?", "me dá um resumo do ano retrasado"):
        chat.claude.plan = dict(EATING, filter={"direction": "out"}, facts=["overview"])
        m = chat.say(text)
        assert not m["numbers"] and "R$" not in m["text"], m["text"]

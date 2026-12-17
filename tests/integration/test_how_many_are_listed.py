"""A number asked for decides how many are listed: to the model, in the table and in the text by code."""

import pytest

from cashflow.chat import intent
from cashflow.web import texts
from tests.helpers import two_years


def ask(*facts, **more):
    return {"op": "ask", "filter": dict({"direction": "out"}, **more), "facts": list(facts)}


@pytest.fixture(scope="module")
def chat():
    with two_years.chat() as c:
        c.claude.words = ["x 1"]
        yield c


@pytest.mark.parametrize("text, n", [
    ("What were my three biggest expenses this year?", 3), ("top 3 expenses", 3), ("my 2 largest payments", 2),
    ("what are the 10 most expensive purchases?", 10), ("biggest expense this year?", 1),
    ("what was my single largest purchase?", 1), ("the biggest three payments in March", 3),
    ("which 4 categories did I spend the most on?", 4),
    ("quais as 3 maiores despesas do ano?", 3), ("meus três maiores gastos", 3), ("maior gasto do ano?", 1),
    ("qual foi a compra mais cara em março?", 1), ("as duas maiores compras", 2), ("top 4 gastos", 4),
    ("as 3 categorias em que mais gastei", 3), ("os 6 principais favorecidos", 6),
    ("what were my biggest expenses?", None), ("quais foram os maiores gastos?", None),
    ("biggest expenses in the last 3 months", None), ("maiores gastos dos últimos 3 meses", None),
    ("what did I spend the most on in 2026?", None), ("my biggest expense categories", None),
    ("was it one of my biggest expenses?", None), ("maiores gastos de 2026", None),
    ("maiores gastos em 3 de maio", None), ("biggest expenses on 3 May", None),
])  # fmt: skip
def test_the_number_is_read_by_code(text, n):
    assert intent.how_many(text) == n


@pytest.mark.parametrize("text, n", [
    ("What were my three biggest expenses this year?", 3), ("quais foram as 3 maiores despesas do ano?", 3),
    ("what was my biggest expense this year?", 1), ("qual foi meu maior gasto do ano?", 1),
    ("top 7 expenses of this year", 7), ("os 7 maiores gastos do ano", 7),
    ("what were my biggest expenses this year?", 5), ("quais foram meus maiores gastos do ano?", 5),
])  # fmt: skip
@pytest.mark.parametrize(
    "fact, key", [("payees", "largest_payees"), ("transactions", "largest_transactions")]
)
def test_that_many_everywhere(chat, text, n, fact, key):
    chat.claude.plan = ask(fact)
    m = chat.say(text)
    v = (
        len({e["party"] for e, _, _ in next(iter(chat.app.views.values())).parts_of("out")})
        if fact == "payees"
        else 99
    )
    n = min(n, v)
    assert len(chat.claude.facts[-1]["facts"][key]) == n
    with texts.use(m["lang"]):
        rank = texts.say("fact.rank." + key, when="", i="#", name="").split("#")[0]
    assert len([x for x in m["numbers"] if x["name"].startswith(rank)]) == n
    amounts = [x.get("value", x.get("sum_of_period")) for x in chat.claude.facts[-1]["facts"][key]]
    if intent.how_many(text):  # no second list beside the one asked for
        assert "payments_that_repeat" not in chat.claude.facts[-1]["facts"]
    assert m["text"].count("R$") == len(amounts)


@pytest.mark.parametrize(
    "text", ["the 8 biggest categories in March 2026", "as 8 maiores categorias de março de 2026"]
)
def test_fewer_than_asked_is_said(chat, text):
    chat.claude.plan = ask("categories")
    m = chat.say(text)
    n = len(chat.claude.facts[-1]["facts"]["largest_categories"])
    with texts.use(m["lang"]):
        assert 1 < n < 8 and texts.many("said.fewer", n) in m["text"]


@pytest.mark.parametrize(
    "text", ["my 50 biggest payments this year", "os 50 maiores pagamentos do ano"]
)
def test_a_very_long_list_is_cut_and_said(chat, text):
    chat.claude.plan = ask("transactions")
    m = chat.say(text)
    assert len(chat.claude.facts[-1]["facts"]["largest_transactions"]) == 10
    with texts.use(m["lang"]):
        assert texts.say("said.capped", n=10) in m["text"]

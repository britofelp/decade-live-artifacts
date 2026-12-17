"""A question with no answer here: that comes first, with the true reason. Invented rows, a scripted model."""

import pytest

from cashflow.chat import intent
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers import two_years
from tests.helpers.world import CUTS

BALANCE = {
    "op": "ask",
    "filter": {"direction": "both"},
    "facts": ["overview"],
    "cannot": ["balance"],
}


@pytest.fixture(scope="module")
def chat():
    with two_years.chat() as c:
        c.claude.words = ["x 1"]
        yield c


def refusal(why, key="said.cannot_all"):
    return texts.say(key, why=texts.say("cannot." + why))


@pytest.mark.parametrize("text", [
    "What is my bank balance?", "qual é o meu saldo?", "how much money do I have in the bank?",
    "quanto eu tenho na conta?", "what's my credit card limit?", "qual o limite do meu cartão?",
    "what is my net worth?", "quanto valem meus investimentos?",
])  # fmt: skip
@pytest.mark.parametrize("plan", [
    BALANCE, dict(BALANCE, facts=["overview", "cash_flow", "total"]), {"op": "no_answer", "why": "balance"},
])  # fmt: skip
def test_the_refusal_comes_first_then_one_short_fact(chat, text, plan):
    chat.claude.plan, sent = plan, len(chat.claude.facts)
    m = chat.say(text)
    assert m["status"] == "answer" and m["suggest"] is None
    v = chat.app.views[(7, CUTS[4])]
    with texts.use(m["lang"]):
        first = refusal("balance")
        assert m["text"].startswith(first), m["text"]
        rest = m["text"][len(first) :].strip()
        left = v.series("net")["2026-04"]
        assert ud.brl_pt(abs(left)) in rest and rest.count(". ") == 0, rest
        assert ud.month_pt("2026-04") in m["filter"]
    assert len(chat.claude.facts) == sent  # nothing to word


def test_the_reason_blames_the_page_and_not_the_data(chat):
    """The bank's export has a balance; this page does not read it."""
    for t in texts.TEXTS.values():
        for key in ("said.cannot", "said.cannot_all"):
            assert not {"data", "dados"} & set(intent.fold(t[key]).split())
        assert not {"data", "dados"} & set(intent.fold(t["cannot.balance"]).split())
        assert not {"data", "dados"} & set(intent.fold(t["cannot.calculation"]).split())


@pytest.mark.parametrize("text", [
    "quanto gastei com restaurantes e qual meu saldo na conta?",
    "how much did I spend on restaurants and what is my account balance?",
])  # fmt: skip
def test_a_part_that_has_an_answer_still_comes_first(chat, text):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out", "labels": ["restaurants"]},
                        "facts": ["total"], "cannot": ["balance"]}  # fmt: skip
    m = chat.say(text)
    with texts.use(m["lang"]):
        assert m["text"].endswith(refusal("balance", "said.cannot"))
        assert m["text"].index("R$") < m["text"].index(refusal("balance", "said.cannot"))


@pytest.mark.parametrize("text", [
    "quanto gastei em abril sem contar o aluguel?", "how much did I spend in April leaving rent out?",
])  # fmt: skip
def test_a_figure_that_is_not_the_one_asked_for_never_comes_first(chat, text):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"],
                        "month": "2026-04", "cannot": ["calculation"]}  # fmt: skip
    m = chat.say(text)
    with texts.use(m["lang"]):
        assert m["text"].startswith(refusal("calculation", "said.cannot")), m["text"]
    assert m["suggest"] is None


def test_a_balance_called_something_else_by_the_model_gets_the_same_reason(chat):
    chat.claude.plan = {"op": "no_answer", "why": "outside"}
    m = chat.say("how much do I have in the bank right now?")
    with texts.use(m["lang"]):
        assert m["text"].startswith(refusal("balance"))


def test_a_question_that_only_names_the_account_keeps_its_answer(chat):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["payees"],
                        "cannot": ["balance"]}  # fmt: skip
    m = chat.say("who did I send money to from my account?")
    assert "payees" in str(chat.claude.facts[-1]) and m["filter"].startswith("money out")


def test_what_is_in_no_transaction_gets_no_figure(chat):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "both"}, "facts": ["overview"],
                        "cannot": ["outside"]}  # fmt: skip
    m = chat.say("what is the dollar exchange rate today?")
    assert "R$" not in (m.get("text") or m["reason"]) and not m.get("numbers")
    with texts.use(m["lang"]):
        assert (m.get("text") or m["reason"]).startswith(refusal("outside"))

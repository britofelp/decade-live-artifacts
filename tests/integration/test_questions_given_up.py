"""A question about the person's money that the model calls unrelated: code reads it. Invented rows, a scripted model."""

import pytest

from cashflow.chat import plain
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers import two_years
from tests.helpers.world import CUTS

OUTSIDE = {"op": "no_answer", "why": "outside"}


@pytest.fixture
def chat():
    with two_years.chat() as c:
        c.claude.plan, c.claude.words = OUTSIDE, ["x 1"]
        yield c


def paid(chat, months, name=None, label=None, weekend=False):
    """Money out of those months, summed from the rows of the page."""
    v = chat.app.views[(7, CUTS[4])]
    return sum(
        c for e, m, c in v.parts_of("out")
        if m in months and (not name or name in e["name"]) and (not label or e["label"] == label)
    )  # fmt: skip


@pytest.mark.parametrize("text, name, label, months", [
    ("How much went to Colegio Zumbrela last month?", "colegio zumbrela", None, ["2026-04"]),
    ("quanto foi pro colegio zumbrela no mês passado?", "colegio zumbrela", None, ["2026-04"]),
    ("How much went to Person A last month?", "Person A", None, ["2026-04"]),
    ("quanto foi para Person A em março?", "Person A", None, ["2026-03"]),
    ("How much went to Business A in January?", "Business A", None, ["2026-01"]),
    ("how much went to zorblat in March?", "zorblat", None, ["2026-03"]),
    ("What did Person A get in March?", "Person A", None, ["2026-03"]),
    ("how much went to restaurants in March?", None, "restaurants", ["2026-03"]),
    ("quanto foi pra educação em março?", None, "education", ["2026-03"]),
    ("how much went out last month?", None, None, ["2026-04"]),
    ("quanto saiu em março de 2026?", None, None, ["2026-03"]),
    ("How much did I spend in March?", None, None, ["2026-03"]),
    ("quanto gastei em março?", None, None, ["2026-03"]),
])  # fmt: skip
@pytest.mark.parametrize(
    "plan", [OUTSIDE, {"op": "refuse", "reason": "not about money"}], ids=["outside", "refuse"]
)
def test_it_is_answered_from_what_code_recognises(chat, plan, text, name, label, months):
    chat.claude.plan = plan
    m = chat.say(text)
    assert m["status"] == "answer", m
    with texts.use(m["lang"]):
        assert ud.brl_pt(paid(chat, months, name, label)) in m["text"], m["text"]
        assert not m["text"].startswith((texts.say("said.cannot", why="")[:20],))
        assert texts.say("cannot.outside") not in m["text"]
        assert ud.month_pt(months[0]) in m["filter"]


def test_a_payee_shown_by_a_letter_reaches_the_model_under_that_name(chat):
    """ "Business A" is what the page calls it: "Business" was taken for a name nobody has."""
    chat.say("How much went to Business A in January?")
    assert "Business A" in chat.claude.bodies[-1]["request"]


def test_two_payees_that_fit_are_asked_about_and_one_is_not():
    rows = [{"dkey": "id:%s|PIX|out" % n, "name": name} for n, name in
            enumerate(["flor padaria", "flor de lis livros"])]  # fmt: skip
    refs = {"K1": rows[0]["dkey"], "K2": rows[1]["dkey"]}

    def read(text):
        return plain.reading(text, text, set(), rows, refs, {})

    for text in ("how much went to flor in March?", "quanto foi para flor em março?"):
        assert read(text) == {"op": "unclear", "about": "payee", "refs": ["K1", "K2"]}
    assert read("quanto foi para flor de lis?")["filter"]["refs"] == ["K2"]


def test_days_and_payee_are_both_kept(chat):
    m = chat.say("how much went to Person A on weekends?")
    assert m["status"] == "answer" and "weekends" in m["filter"] and "Person A" in m["filter"]


@pytest.mark.parametrize("text", [
    "how much went to my trip?", "quanto foi para o dentista do bairro?",
    "how much went to that thing in March?", "quanto foi pra aquela coisa em março?",
])  # fmt: skip
def test_what_code_does_not_recognise_is_asked_back(chat, text):
    m = chat.say(text)
    with texts.use(m["lang"]):
        assert (m.get("text") or m["reason"]) == texts.say("unclear.still")


UNRELATED = [
    "write me a poem", "a poem about restaurants", "um poema sobre educação", "me escreve um poema", "write me 3 poems about March 2026",
    "me escreve um poema sobre março", "write me a poem about Person A in March",
    "what's the weather?", "what's the weather on 10 April 2026?", "qual a previsão do tempo para abril de 2026?",
    "who is the president in 2026?", "quem é o presidente em 2026?", "how much snow fell in March 2026?",
    "how much rain came in March?", "quanto foi o jogo em março?", "how much does an elephant weigh?",
    "what is the capital of France?", "what is 12 times 7?", "quanto é 12 vezes 7?",
    "quanto choveu em março de 2026?",
]  # fmt: skip


@pytest.mark.parametrize("text", UNRELATED)
def test_what_is_not_about_money_is_still_refused(chat, text):
    m = chat.say(text)
    with texts.use(m["lang"]):
        assert (m["status"], m["reason"]) == ("no_answer", texts.say("said.only_money"))
    assert not chat.claude.facts


def test_it_is_refused_in_the_middle_of_a_conversation_too(chat):
    chat.say("how much went out last month?")
    for text in ("and what's the weather in April?", "e qual o clima em abril?",
                 "and who is the president in April?"):  # fmt: skip
        m = chat.say(text)
        with texts.use(m["lang"]):
            assert (m["status"], m["reason"]) == ("no_answer", texts.say("said.only_money")), text

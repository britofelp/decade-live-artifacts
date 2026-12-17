"""Why a payee is in a category: the answer says who decided it. Invented rows, a scripted model."""

import pytest

from cashflow.web import texts
from tests.helpers import conversation as tc
from tests.helpers.world import CUTS

WHY_EN, WHY_PT = (
    "Why is Colegio Zumbrela education?",
    "por que o colegio zumbrela está em educação?",
)


def plan(b):
    ref = next(x["ref"] for x in b["refs"] if "olegio" in x["name"])
    return {"op": "ask", "filter": {"direction": "out", "refs": [ref]}, "facts": ["changes"]}


@pytest.fixture
def chat():
    c = tc.Chat()
    c.setUp()
    c.claude.plan, c.claude.words = plan, ["x 1"]
    yield c
    c.tearDown()


def teach(chat, label):
    """The person gives every payment to the school a category, and confirms."""
    chat.claude.plan = lambda b: {
        "op": "reclassify",
        "ref": plan(b)["filter"]["refs"][0],
        "label": label,
    }
    m = chat.say("colegio zumbrela é %s" % {"housing": "moradia", "balé": "balé"}.get(label, label))
    assert m["status"] == "proposed", m
    chat.app.decide(7, m["id"], m["token"], True)
    chat.claude.plan, chat.claude.facts = plan, []


def last(chat):
    return chat.claude.facts[-1]["facts"]


@pytest.mark.parametrize("text", [WHY_EN, WHY_PT])
def test_without_a_correction_the_rule_or_claude_is_named(chat, text):
    m = chat.say(text)
    assert m["status"] == "answer" and m["by"] == "code"
    assert m["suggest"] is None and "so far" not in m["text"]
    with texts.use(m["lang"]):
        ((got,),) = [last(chat)["category_decided_by"]]
        assert got["transactions"] == 5 and got["decided_by"] == "a rule in the code"
        assert got["merchant_code"] == "8211"
        assert texts.say("cat.education") in m["text"] and "8211" in m["text"], m["text"]
        assert texts.many("word.rows", 5) in m["text"]


@pytest.mark.parametrize(
    "text", ["Why is Colegio Zumbrela housing?", "por que o colegio zumbrela é moradia?"]
)
def test_after_a_correction_the_person_is_named(chat, text):
    teach(chat, "housing")
    m = chat.say(text)
    with texts.use(m["lang"]):
        assert last(chat)["category_decided_by"] == [
            {"category": texts.say("cat.housing"), "transactions": 5, "decided_by": "the person"}
        ]
        assert texts.say("cat.housing") in m["text"] and texts.many("word.rows", 5) in m["text"]
        assert {"en": "you", "pt": "você"}[m["lang"]] in m["text"]
    assert "changes" not in last(chat)


def test_a_category_it_is_not_in_gets_the_one_it_is_in(chat):
    m = chat.say("por que o colegio zumbrela é moradia?")
    assert "Educação" in m["text"] and "Moradia" not in m["text"]


@pytest.mark.parametrize("words, by", [
    ("Colegio Zumbrela está em Moradia porque você deu essa categoria às 5 transações.", "model"),
    ("Você colocou o Colegio Zumbrela em Moradia. Os dados não dizem por que você escolheu isso.", "model"),
    ("Colegio Zumbrela está em Moradia porque uma regra colocou.", "code"),  # it was the person
    ("Colegio Zumbrela está em Moradia.", "code"),  # does not say why
    ("Colegio Zumbrela está em Educação porque você deu essa categoria.", "code"),
    ("Colegio Zumbrela está em Moradia porque você colocou, e isso mudou o total de abril de 2026.", "code"),
    ("Colegio Zumbrela está em Moradia porque você deu essa categoria às 9 transações.", "code"),
])  # fmt: skip
def test_the_text_names_who_decided_and_nobody_else(chat, words, by):
    teach(chat, "housing")
    chat.claude.words = [words]
    m = chat.say("por que o colegio zumbrela é moradia?")
    assert m["by"] == by, chat.stored("SELECT error FROM llm_calls ORDER BY id DESC LIMIT 1")


def test_a_question_about_the_amount_is_not_about_the_category(chat):
    chat.claude.plan = lambda b: dict(plan(b), facts=["total", "change"])
    m = chat.say("por que gastei tanto com o colegio zumbrela em educação?")
    assert "category_decided_by" not in last(chat) and "R$" in m["text"]


def test_what_moved_a_closed_month_is_said_to_be_the_bank(chat):
    v = chat.app.page(7, CUTS[4]) and chat.app.views[(7, CUTS[4])]
    v.led["restated_closed_months"] = [{"month": "2026-04"}]
    from cashflow.chat import picture

    known = picture.changes(v, v.label).known
    assert known["closed_months_moved_by_new_bank_data"]["months"] == ["2026-04"]

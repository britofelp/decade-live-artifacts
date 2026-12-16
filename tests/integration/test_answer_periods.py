"""Which months a figure is said of, what an overview says, and claims turned down by mistake.

The replies are the real model's of 2026-12-15, with other names for the payees."""

import pytest
from tests.helpers import question_page as tq
from tests.helpers.conversation import chat  # noqa: F401
from tests.helpers.question_page import MONEY, put

from cashflow.chat import wording
from cashflow.web import texts

ASKED = ["como estao minhas financas?", "how are my finances?"]


@pytest.mark.parametrize("text", ASKED)
@pytest.mark.parametrize("extra", [[], ["cash_flow", "one_offs", "fees"]])
def test_an_overview_has_at_most_four_sentences(chat, text, extra):  # noqa: F811
    item = next(x for x in MONEY if x["text"] == text)
    plan = dict(tq.the_plan(item))
    plan["facts"] = ["overview"] + extra
    m = put(chat, item, "pt", plan)
    assert m["status"] == "answer"
    assert wording.sentences(m["text"]) <= 4
    last = texts.TEXTS[m["lang"]]["said.unexplained"].split("{unknown}")[0].split("({value})")[1]
    assert last in m["text"].split(". ")[-1]
    told = chat.claude.facts[-1]["facts"]
    assert not set(told) & {"cash_flow", "one_offs", "subscriptions", "fees", "unexplained"}
    assert not extra or len(m["numbers"]) > 20  # the rest is in the list


@pytest.mark.parametrize("item", MONEY, ids=lambda x: ascii(x["text"])[1:45])
def test_what_code_writes_says_each_figure_of_its_own_months(chat, item):  # noqa: F811
    chat.claude.words = ["."]  # turned down twice: code writes the answer
    m = put(chat, item, "pt")
    if chat.claude.facts:
        with texts.use(m["lang"]):
            assert wording.wrong_period(m["text"], chat.claude.facts[-1]["facts"], []) is None

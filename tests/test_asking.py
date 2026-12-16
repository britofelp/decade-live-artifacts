"""Asking back once when a request fits several things. Invented rows and sentences, a scripted model."""

import json

import pytest
import test_chat as tc
from test_ui import CUTS

from cashflow.chat import asking
from cashflow.decide import corrections
from cashflow.web import server as ui
from cashflow.web import texts
from cashflow.web import ui_data as ud


@pytest.fixture
def chat():
    c = tc.Chat("thread")
    c.setUp()
    c.claude.words = ["x 1"]  # turned down: the text is the code's
    yield c
    c.tearDown()
    c.doCleanups()


def two(b):
    """The refs of two payees the bank identifies, or the one picked."""
    got = [i["ref"] for i in b["refs"] if i["ref"] in ("K1", "K8")]
    return [b["chosen"]["ref"]] if "chosen" in b else got[:2]


def payees(op):
    """Unclear between two payees until one is picked; then `op` about that one."""

    def plan(b):
        if "chosen" in b:
            return op(b["chosen"]["ref"])
        return {"op": "unclear", "about": "payee", "refs": two(b)}

    return plan


def reclassify(ref):
    return {"op": "reclassify", "ref": ref, "label": "housing"}


def pick(chat, m, n=0):
    return chat.app.chat(7, CUTS[4], None, m["n"], m["candidates"][n]["choice"])["chat"][-1]


@pytest.mark.parametrize("text", ["a da escola é moradia", "the school one is housing"])
def test_one_question_with_real_choices_and_then_the_normal_preview(chat, text):
    chat.claude.plan = payees(reclassify)
    m = chat.say(text)
    t = texts.TEXTS[m["lang"]]
    assert (m["status"], m["question"], m["sent"]) == ("which_one", t["unclear.payee"], True)
    assert [c["choice"] for c in m["candidates"]] == ["=1", "=2", asking.OTHER]
    assert m["candidates"][-1]["name"] == t["unclear.something_else"]
    assert all(c["facts"] for c in m["candidates"][:2])
    assert "|" not in json.dumps(m["candidates"]), "no ledger key on the page"
    got = pick(chat, m, 1)
    assert got["status"] == "proposed" and got["state"] == "proposed"
    assert got["rows_total"] > 1
    body = chat.claude.bodies[-1]
    assert body["request"] == chat.claude.bodies[0]["request"]
    assert asking.CHOSEN in chat.claude.systems[-1] and asking.PROMPT not in chat.claude.systems[-1]
    assert chat.app.page(7, CUTS[4])["changes"] == 0
    chat.app.decide(7, got["id"], got["token"], True)
    assert chat.app.page(7, CUTS[4])["changes"] == 1


def test_the_choice_holds_whatever_the_model_then_says(chat):
    chat.claude.plan = lambda b: (
        {"op": "unclear", "about": "payee", "refs": two(b)}
        if "chosen" not in b
        else reclassify(next(i["ref"] for i in b["refs"] if i["ref"] != b["chosen"]["ref"] and i["ref"] in ("K1", "K8")))
    )
    m = pick(chat, chat.say("a da escola é moradia"))
    assert m["status"] == "refused"


def test_a_single_payment_can_be_picked(chat):
    def plan(b):
        if "chosen" in b:
            return {"op": "spread", "ref": b["chosen"]["ref"], "months": 3}
        ref = next(i["ref"] for i in b["refs"] if i["rows"] == 6)
        return {"op": "unclear", "about": "payment", "refs": [ref]}

    chat.claude.plan = plan
    m = chat.say("divide aquele pagamento em 3 meses")
    assert len(m["candidates"]) == 5 and "R$" in m["candidates"][0]["name"]
    assert pick(chat, m)["rows_total"] == 1
    chat.app.clear(7)
    assert pick(chat, chat.say("divide aquele pagamento em 3 meses"), 3)["rows_total"] == 6


def test_a_category_and_a_meaning(chat):
    def plan(b):
        f = {"direction": "out"}
        if "chosen" in b:
            return {"op": "ask", "filter": f, "facts": ["total"]}
        return {"op": "unclear", "about": "category", "labels": ["education", "restaurants", "no_such"]}

    chat.claude.plan = plan
    m = chat.say("quanto foi aquilo tudo?")
    assert [c["name"] for c in m["candidates"]][:2] == ["Educação", "Restaurantes"]
    assert "Educação" in pick(chat, m)["filter"]
    chat.claude.plan = lambda b: {"op": "unclear", "about": "meaning", "facts": ["payees", "cash_flow"]}
    m = chat.say("e o movimento todo?")
    assert m["question"] == "O que você quer saber?"
    got = pick(chat, m, 0)
    assert got["status"] == "answer" and chat.claude.facts[-1]["facts"]["largest_payees"]


@pytest.mark.parametrize("text", ["e aquilo?", "what about that thing?"])
def test_it_never_asks_twice_in_a_row(chat, text):
    chat.claude.plan = lambda b: {"op": "unclear", "about": "payee", "refs": two(b)[:1] * 2 + [
        i["ref"] for i in b["refs"] if i["ref"] in ("K1", "K8")]}
    first = chat.say(text)
    assert first["status"] == "which_one"
    still = {t["unclear.still"] for t in texts.TEXTS.values()}
    assert chat.say(text)["reason"] in still  # said again instead of picking
    again = chat.say(text)
    assert again["status"] == "which_one"  # a later request may be asked about
    assert pick(chat, again)["reason"] in still
    other = pick(chat, chat.say(text), -1)
    assert other["reason"] in {t["unclear.other"] for t in texts.TEXTS.values()}
    assert chat.say(text)["reason"] in still


def test_a_clear_request_is_not_asked_about(chat):
    chat.claude.plan = {"op": "unclear", "about": "meaning", "facts": ["overview", "fees"]}
    assert chat.say("quais assinaturas eu pago?")["status"] == "answer"  # it names its topic
    chat.app.clear(7)
    chat.claude.plan = {"op": "unclear", "about": "payee", "refs": ["K1", "K999"]}
    m = chat.say("aquele ali é moradia")
    assert m["status"] == "no_answer", "one real choice is no choice"


def test_the_question_is_not_part_of_the_conversation_sent_later(chat):
    chat.claude.plan = payees(reclassify)
    chat.say("a da escola é moradia")
    chat.claude.plan = tc.ASK
    chat.say("quanto foi a educação?")
    assert "earlier" not in chat.claude.bodies[-1]


def test_every_fact_can_be_offered_in_both_languages():
    for t in texts.TEXTS.values():
        assert {k[10:] for k in t if k.startswith("help.fact.")} == set(corrections.FACTS)


def test_the_page_says_nothing_was_sent_only_when_it_was_not():
    with open(ui.PAGE if hasattr(ui, "PAGE") else ud.__file__.replace("ui_data.py", "ui.html"), encoding="utf-8") as f:
        assert '!m.picked && !m.sent && h("p"' in f.read()


def test_two_refs_of_one_payee_are_not_asked_about(chat):
    """The same payee by two means of payment is one choice, so there is nothing to ask."""
    refs = {"K1": "desc:zum|PIX|out", "K2": "desc:zum|BOLETO|out", "K3": "desc:gnarl|PIX|out"}
    prop = {"about": "payee", "refs": ["K1", "K2"]}
    assert asking.options(prop, refs, [], None, (), ()) == [{"key": refs["K1"]}]
    prop["refs"].append("K3")
    assert asking.options(prop, refs, [], None, (), ()) == [{"key": refs["K1"]}, {"key": refs["K3"]}]
    with pytest.MonkeyPatch.context() as m:
        m.setattr(asking, "options", lambda *a: [{"key": a[1]["K8"]}])
        chat.claude.plan = payees(reclassify)
        got = chat.say("a da escola é moradia")
    assert got["status"] == "proposed" and len(chat.claude.bodies) == 2

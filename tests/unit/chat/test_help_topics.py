"""The topics of what the chat can do: complete, and read without a call."""

from __future__ import annotations

import pytest

from cashflow.chat import helping
from cashflow.decide import corrections
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers import question_page as tq


def keys(prefix):
    return {k[len(prefix) :] for k in texts.TEXTS["pt"] if k.startswith(prefix)}


def test_every_operation_filter_and_fact_has_a_help_entry():
    """Adding one to what requests are checked against fails here until the help says it."""
    assert set(helping.CHANGES) == keys("help.op.")
    assert set(corrections.OP_FIELDS) == set(helping.CHANGES) | {"view", "ask"}
    assert set(helping.FILTER) == set(corrections.VIEW_FILTER)
    assert set(helping.FILTER.values()) == keys("help.filter.")
    assert set(corrections.GROUPS) == keys("help.group.")
    assert set(corrections.MEASURES) == keys("help.measure.")
    assert set(corrections.FACTS) == keys("help.fact.")
    assert set(helping.CANNOT) == keys("help.cannot.")
    assert set(helping.CANNOT) | {"other"} == keys("refuse.")


@pytest.mark.parametrize("lang", texts.LANGS)
def test_the_topics_say_all_of_it(lang):
    with texts.use(lang):
        views = " ".join(sum(([a, *b] for a, b in [helping.text("views")]), []))
        asks = " ".join(helping.text("questions")[1])
        for k in keys("help.filter."):
            assert ud.say("help.filter." + k) in views and ud.say("help.filter." + k) in asks
        for k in keys("help.fact."):
            assert ud.say("help.fact." + k) in asks
        for topic in helping.ABOUT:
            first, more = helping.text(topic)
            assert first and (more or topic == "advice")
            if topic in ("views", "changes", "questions", "general"):
                assert all(ud.say("help.cannot." + k) in more[-1] for k in helping.CANNOT)


@pytest.mark.parametrize(
    "text, topic",
    [
        ("quais visoes voce pode fazer pra mim?", "views"),
        ("que tipo de visão você consegue montar?", "views"),
        ("what views can you make?", "views"),
        ("o que você sabe fazer?", "general"),
        ("oq vc faz", "general"),
        ("what can you do?", "general"),
        ("o que é isso?", "general"),
        ("what is this?", "general"),
        ("what's this", "general"),
        ("ajuda", "general"),
        ("que mudanças você pode fazer?", "changes"),
        ("que perguntas posso fazer?", None),
        ("quais perguntas você responde?", None),
        ("oi", "hello"),
        ("Oi, tudo bem?", "hello"),
        ("hello!", "hello"),
        ("obrigado", "thanks"),
        ("valeu!!", "thanks"),
        ("thank you so much", "thanks"),
        ("de onde vêm esses números?", "figures"),
        ("where do these numbers come from?", "figures"),
        ("você pode me dar conselho de investimento?", "advice"),
        ("can you give me investment advice?", "advice"),
        ("meus dados estão seguros?", "data"),
        ("is my data safe?", "data"),
        ("de onde vem minha renda?", None),
        ("where does my money go", None),
        ("oi, quanto gastei?", None),
        ("o que você pode me dizer sobre mercado?", None),
        ("quanto gastei com mercado", None),
        ("Thanks! Anything else?", None),
    ],
)
def test_the_topic_is_read_without_a_call(text, topic):
    assert helping.topic_of(text) == topic


def test_no_question_of_the_set_is_taken_for_help():
    for item in tq.cq.QUESTIONS:
        if "help" not in item:
            assert helping.topic_of(item["text"]) is None, item["text"]


def test_an_example_only_fills_the_box():
    with open(ud.__file__.replace("ui_data.py", "ui.html"), encoding="utf-8") as f:
        page = f.read()
    offer = next(x for x in page.split("\n") if "const offer" in x)
    fill = next(x for x in page.split("\n") if "const fill" in x)
    assert "fill(x)" in offer and "send(" not in offer + fill and "post(" not in fill

"""What the chat says it can do, and what it says when it does nothing. A scripted model."""

import itertools
import json
import re

import pytest
import test_chat_questions as tq
from test_judgment import CUTS

from cashflow.chat import helping, intent
from cashflow.decide import corrections
from cashflow.web import texts
from cashflow.web import ui_data as ud

talk, chat = tq.talk, tq.chat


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


@pytest.mark.parametrize("text", ["quais visoes voce pode fazer pra mim?", "what can you do?", "oi", "obrigado"])
def test_help_is_a_reply_with_examples_and_costs_no_call(chat, text):
    m = chat.say(text)
    assert m["status"] == "help" and chat.claude.bodies == [] and chat.claude.facts == []
    assert 3 <= len(m["examples"]) <= 5
    assert len(set(m["examples"])) == len(m["examples"])


def test_the_model_can_say_it_is_about_the_chat(chat):
    chat.claude.plan = {"op": "help", "topic": "views"}
    m = chat.say("me conta que tabelinhas rolam nesse trem")
    assert (m["status"], m["topic"]) == ("help", "views")
    chat.claude.plan = {"op": "help", "topic": "nothing_known"}
    assert chat.say("e o trem todo, rola o que?")["text"] == texts.TEXTS["pt"]["help.general"]
    chat.claude.plan = tq.the_plan(tq.cq.QUESTIONS[0])
    chat.say("como estao minhas financas?")
    assert "earlier" not in chat.claude.bodies[-1]


@pytest.mark.parametrize("lang", texts.LANGS)
def test_every_example_offered_is_accepted(chat, lang):
    """Each example is typed as offered; the model's part is the operation it stands for."""
    v = chat.app.views[(7, CUTS[4])] if (7, CUTS[4]) in chat.app.views else None
    if v is None:
        chat.say("oi")
        v = chat.app.views[(7, CUTS[4])]
    with texts.use(lang):
        offered = helping.every_example(v)
        shown = {x for t in helping.TOPICS for x in helping.chips(v, t)}
    assert shown <= {x["text"] for x in offered.values()}
    assert {"category_view", "payee_view", "one_off_view", "days", "spread", "reclassify", "track"} <= set(offered)
    for key, x in offered.items():
        chat.app.clear(7)

        def plan(b, op=x["op"]):
            refs = {"@" + i["name"]: i["ref"] for i in b["refs"] if i["direction"] == "out"}
            return json.loads(
                re.sub(r'"(@[^"]+)"', lambda m: '"%s"' % refs[json.loads(m[0])], json.dumps(op))
            )

        chat.claude.plan = plan
        m = chat.say(x["text"])
        assert m["status"] in ("answer", "proposed"), (key, m)
        assert m["status"] == "proposed" or x["op"]["op"] == "ask"
        assert m["lang"] == lang, x["text"]


REPLIES = [
    {"op": "refuse", "reason": "O modelo disse uma coisa interna."},
    {"op": "refuse", "reason": "Pedido sobre filtro de visão.."},
    {"op": "refuse", "why": "exclusion"},
    {"op": "refuse", "why": "other"},
    {"op": "nothing_like_this"},
    {"op": "view", "title": "x", "filter": {"direction": "out", "strange": 1}},
    {"op": "reclassify", "ref": "K9999", "label": "housing"},
    {"op": "spread", "ref": "K1", "months": 1},
    {"op": "no_answer", "why": "outside"},
    {"op": "no_answer"},
    {"op": "unclear", "about": "payee", "refs": ["K1"]},
    {"op": "unclear"},
    "not an object",
]
INTERNAL = re.compile(
    r"modelo|operaç|filtro|JSON|\bref\b|campo|coisa interna|model|operation|filter|field|None|\{", re.I
)


@pytest.mark.parametrize("reply", REPLIES, ids=lambda r: json.dumps(r)[:40])
@pytest.mark.parametrize("text", ["muda a cor da página", "qual é daquele negócio ali?", "change the colour of the page"])
def test_a_refusal_says_what_to_do_next_and_nothing_internal(chat, text, reply):
    chat.claude.plan = reply
    m = chat.say(text)
    if m["status"] == "answer":
        return
    assert m["status"] in ("refused", "no_answer"), m
    said = m["reason"] + " " + m["next"]
    assert not INTERNAL.search(said), said
    assert ".." not in said and said.endswith(".") and m["reason"].endswith(".")
    assert m["examples"] and m["next"]


@pytest.mark.parametrize(
    "text, why",
    [
        ("cria uma visão só dos fins de semana", "weekend"),
        ("make a view of 30% of my salary", "one_income"),
        ("liga o reembolso com a compra", "refund"),
        ("cria uma visão de tudo menos o mercado", "exclusion"),
    ],
)
def test_what_is_not_done_is_named(chat, text, why):
    chat.claude.plan = {"op": "refuse", "reason": "x"}
    m = chat.say(text)
    assert m["reason"] == ud.sentence(texts.t(m["lang"], "refuse." + why))


def test_what_is_not_about_money_gets_one_sentence(chat):
    chat.claude.plan = {"op": "no_answer", "why": "outside"}
    m = chat.say("qual a capital da frança?")
    assert m["status"] == "no_answer" and m["reason"].count(".") == 1 and m["examples"]


def test_an_example_only_fills_the_box():
    with open(ud.__file__.replace("ui_data.py", "ui.html"), encoding="utf-8") as f:
        page = f.read()
    offer = next(x for x in page.split("\n") if "const offer" in x)
    fill = next(x for x in page.split("\n") if "const fill" in x)
    assert "fill(x)" in offer and "send(" not in offer + fill and "post(" not in fill


def test_no_example_names_a_person(chat):
    chat.say("oi")
    v = chat.app.views[(7, CUTS[4])]
    for x in itertools.chain(*(helping.chips(v, t) for t in helping.TOPICS)):
        assert "ana" not in intent.fold(x).split() and "Pessoa" not in x

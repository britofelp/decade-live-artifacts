"""A view from the answer before it, and how one-off payments are told. A scripted model."""

import pytest
import test_chat_questions as tq
from test_judgment import CUTS

from cashflow.chat import followup
from cashflow.web import texts
from cashflow.web import ui_data as ud

talk, chat = tq.talk, tq.chat
SPORADIC = "custos esporadicos? que nao terei nos prox meses?"


def ask(chat, text, facts, **f):
    chat.claude.plan = {"op": "ask", "filter": dict({"direction": "out"}, **f), "facts": facts}
    m = chat.say(text)
    assert m["status"] == "answer", m
    return m


def view(chat):
    return chat.app.views[(7, CUTS[4])]


@pytest.mark.parametrize(
    "text",
    [
        "consegue montar uma visao pra isso?",
        "salva isso",
        "transforma isso em uma visão",
        "cria uma visão dessa resposta",
        "faz uma visão",
        "turn it into a view",
        "can you make a view of that?",
        "save that",
    ],
)
def test_it_reads_a_request_for_a_view_of_the_answer(text):
    assert followup.wanted(text)


@pytest.mark.parametrize(
    "text",
    [
        "cria uma visão de mercado por mês",
        "cria uma visão desse mês",
        "isso está certo?",
        "monta uma visão disso em abril",
        "is that a lot?",
        "quero ver restaurantes por mês",
    ],
)
def test_other_requests_go_on_as_before(text):
    assert not followup.wanted(text)


def test_the_view_of_the_one_off_payments_has_the_same_total_and_payments(chat):
    ask(chat, SPORADIC, ["one_offs", "instalments"])
    calls, v = len(chat.claude.bodies), view(chat)
    total = sum(v.series("one").values())
    for text in ("turn it into a view", "consegue montar uma visao pra isso?"):
        chat.app.clear(7)
        a = ask(chat, SPORADIC, ["one_offs", "instalments"])
        assert a["rows"] == len(v.once)
        calls = len(chat.claude.bodies)
        m = chat.say(text)
        assert m["status"] == "proposed" and len(chat.claude.bodies) == calls, "no model call"
        assert m["block"]["total"] == total > 0 and m["rows_total"] == len(v.once)
        assert texts.t(m["lang"], "view.one_off") in m["text"]  # it can shrink
        assert "asked" not in m  # a view was asked for, so it was no misreading
    chat.app.decide(7, m["id"], m["token"], True)
    b = chat.app.page(7, CUTS[4])["requests"]["views"][-1]
    assert b["total"] == total and texts.t("pt", "view.one_off") in b["notes"]
    chat.app.clear(7)


@pytest.mark.parametrize(
    "facts, near",
    [
        (["one_offs"], None),
        (["recurring"], None),
        (["above_average"], None),
        (["subscriptions"], None),
        (["unexplained"], "both"),
        (["overview"], "overview"),
        (["cash_flow"], "cash_flow"),
        (["instalments"], "instalments"),
        (["fees"], "fees"),
        (["changes"], "changes"),
    ],
    ids=lambda x: x[0] if isinstance(x, list) else str(x),
)
def test_every_kind_of_answer_gives_a_view_or_the_nearest_one(chat, facts, near):
    ask(chat, "me fala disso tudo, quanto deu", facts)
    m = chat.say("consegue montar uma visao pra isso?")
    if m["status"] == "no_answer":  # kept before
        assert m["reason"].startswith("Você já guarda")
        return
    assert m["status"] == "proposed", m
    said = {texts.t("pt", "follow.near.none")} | ({texts.t("pt", "follow.near." + near)} if near else set())
    assert m.get("intro") in said | (set() if near else {None})
    assert m["block"]["rows"] if "rows" in m["block"] else m["rows_total"]


def test_a_category_a_period_and_days_are_kept(chat):
    a = ask(chat, "quanto gastei com restaurante?", ["total"], labels=["restaurants"])
    m = chat.say("salva isso")
    assert m["status"] == "proposed" and m["rows_total"] == a["rows"]
    chat.app.clear(7)
    a = ask(chat, "quanto gastei de 1 a 10 de abril?", ["total"])
    m = chat.say("salva isso")
    assert m["status"] == "proposed" and m["rows_total"] == a["rows"]
    v = view(chat)
    assert m["block"]["total"] == sum(c for _, _, c in v.parts_of(a["scope"]))


def test_without_an_answer_before_it_says_what_to_do(chat):
    m = chat.say("salva isso")
    assert m["status"] == "help" and m["text"] == texts.t("pt", "follow.nothing")
    ask(chat, SPORADIC, ["one_offs"])
    assert chat.say("salva isso")["status"] in ("proposed", "no_answer")


def test_a_one_off_payee_paid_again_leaves_the_view(chat):
    ask(chat, SPORADIC, ["one_offs"])
    v = view(chat)
    key = max(v.once)
    p = {"title": "x", "direction": "out", "one_off": True, "group_by": "payee", "measure": "sum"}
    before = set(v.view(p)["rows"])
    assert key in before
    v.once.discard(key)
    assert set(v.view(p)["rows"]) == before - {key}
    v.once.add(key)


# ------------------------------------------------------------------ the sporadic answer


def test_the_code_names_the_payments_first(chat):
    chat.claude.words = ["Foram só uns 12345."]
    m = ask(chat, SPORADIC, ["one_offs", "instalments"])
    assert m["by"] == "code"
    v = view(chat)
    top = sorted(v.once)
    for e in v.rows:
        if e["key"] in top[:5] and len(top) <= 5:
            assert ud.brl_pt(e["cents"]) in m["text"]
    total = ud.brl_pt(sum(v.series("one").values()))
    first = m["text"].index("R$")
    assert len(top) == 1 or first < m["text"].index(total)
    assert m["text"].count("5%") == 0 and "identificado" not in m["text"]  # the rule is under the numbers
    assert any("um só" in x["value"] for x in m["numbers"])
    assert tq.wording.sentences(m["text"]) <= 4


def test_a_text_without_the_payments_is_not_used(chat):
    v_total = None
    ask(chat, SPORADIC, ["one_offs", "instalments"])
    one = tq.known(chat)["one_offs"]
    v_total = one["sum_of_period"]
    with texts.use("pt"):
        total = ud.brl_pt(tq.cents(v_total))
        pays = [(x["name"], ud.brl_pt(tq.cents(x["value"])), ud.month_pt(x["month"])) for x in one["largest"]]
    listed = ", ".join("%s (%s, %s, o banco não informa o motivo)" % (n, m, c) for n, c, m in pays)
    good = "Foram %s. Ao todo, %s." % (listed, total)
    for words, by in ((["Ao todo foram %s em gastos pontuais." % total], "code"), ([good], "model")):
        chat.app.clear(7)
        chat.claude.words, chat.claude.facts = words, []
        m = ask(chat, SPORADIC, ["one_offs"])
        assert m["by"] == by, (m["text"], chat.stored("SELECT error FROM llm_calls ORDER BY id DESC LIMIT 2"))

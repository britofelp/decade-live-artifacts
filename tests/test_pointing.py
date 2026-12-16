"""A change that does not say which payment or what it should be. Invented rows, a scripted model."""

import pytest
import test_chat as tc
import test_chat_questions as tq
from test_judgment import CUTS

from cashflow.chat import asking, intent, pointing
from cashflow.decide import judgment as jd
from cashflow.web import texts
from cashflow.web import ui_data as ud

talk, chat = tq.talk, tq.chat
OUT = {"direction": "out"}
REFUSE = {"op": "refuse", "reason": "x"}
VAGUE = [
    ("pt", "arruma aquela transferencia"),
    ("pt", "muda a categoria disso"),
    ("pt", "corrige esse pagamento"),
    ("pt", "isso ta errado"),
    ("pt", "essa categoria está errada"),
    ("pt", "quero corrigir uma coisa"),
    ("pt", "arruma os desconhecidos"),
    ("pt", "classifica as transferencias"),
    ("pt", "vc consegue arrumar esse pix pra mim?"),
    ("pt", "troca a categoria da ultima compra"),
    ("pt", "arruma tudo q ta sem categoria"),
    ("en", "that payment is wrong"),
    ("en", "fix that transfer"),
    ("en", "change the category of this"),
    ("en", "that category isn’t right"),
    ("en", "i want to fix something"),
    ("en", "fix the unknown ones"),
    ("en", "categorize my transfers"),
    ("en", "can you correct that payment for me?"),
    ("en", "change the category of the last purchase"),
    ("en", "it's wrong"),
    ("en", "undo that"),
]


def pick(chat, m, n=0):
    return chat.app.chat(7, CUTS[4], None, m["n"], m["candidates"][n]["choice"])["chat"][-1]


def rows(chat):
    return chat.app.views[(7, CUTS[4])]


@pytest.mark.parametrize("lang, text", VAGUE)
@pytest.mark.parametrize("page", texts.LANGS)
def test_it_asks_which_one_and_then_what_it_should_be(chat, lang, text, page):
    chat.claude.plan = REFUSE
    with texts.use(page):
        m = chat.say(text)
    t = texts.TEXTS[lang]
    assert (m["status"], m["lang"], m.get("question")) == ("which_one", lang, t["unclear.row"]), m
    assert 3 <= len(m["candidates"]) <= 5 and m["candidates"][-1]["choice"] == asking.OTHER
    assert all("R$" in c["name"] and c["facts"] for c in m["candidates"][:-1])
    assert not m["sent"] and not chat.claude.bodies, "code asks: no model call"
    two = pick(chat, m)
    assert two["status"] == "which_one" and two["question"] != m["question"], two
    assert m["candidates"][0]["name"].split(", R$")[0] in two["question"]
    got = pick(chat, two)
    assert (got["status"], got["rows_total"], got["lang"]) == ("proposed", 1, lang), got
    assert not chat.claude.bodies and chat.app.page(7, CUTS[4])["changes"] == 0


def test_nothing_changes_until_it_is_confirmed():
    c = tc.Chat("thread")
    c.setUp()
    try:
        got = pick(c, pick(c, c.say("arruma aquela transferencia")))
        assert c.app.page(7, CUTS[4])["changes"] == 0
        c.app.decide(7, got["id"], got["token"], True)
        assert c.app.page(7, CUTS[4])["changes"] == 1
        assert c.say("arruma aquela transferencia")["status"] == "which_one"
    finally:
        c.tearDown()
        c.doCleanups()


def test_a_category_for_money_out_is_not_offered_for_money_in(chat):
    m = chat.say("muda aquela transferencia para moradia")
    assert all(c["facts"].startswith("enviado") for c in m["candidates"][:-1])


def test_the_choices_are_the_largest_payments_nobody_explained_one_of_each_payee_first(chat):
    m = chat.say("arruma aquela transferencia")
    by = {}
    for e in rows(chat).live:
        if e["label"] in jd.OPEN and e["tx_type"] in jd.TRANSFER_TYPES:
            by.setdefault(e["party"], []).append(e["cents"])
    want = sorted((max(x) for x in by.values()), reverse=True)[:4]
    got = [c["name"].split(", ", 1)[1] for c in m["candidates"][:-1]]
    assert got[: len(want)] == [ud.brl_pt(c) for c in want] and len(want) > 1


def test_the_rows_of_the_answer_before_come_first(chat):
    chat.claude.plan = {"op": "ask", "filter": dict(OUT, labels=["restaurants"]), "facts": ["total"]}
    assert chat.say("quanto gastei em restaurantes?")["status"] == "answer"
    m = chat.say("corrige esse pagamento")
    assert m["status"] == "which_one"
    labels = {e["label"] for e in rows(chat).live if e["key"] in {x["tx"] for x in options(chat, m)}}
    assert labels == {"restaurants"}


def options(chat, m):
    import json
    import sqlite3

    store = chat.app._store(chat.app._user(7))
    assert isinstance(store, sqlite3.Connection)
    got = store.execute("SELECT args FROM correction_proposals ORDER BY id DESC LIMIT 1").fetchone()
    store.close()
    return json.loads(got[0])["options"]


def test_a_category_already_given_is_not_asked_for(chat):
    m = chat.say("muda aquela transferencia para moradia")
    assert m["status"] == "which_one"
    got = pick(chat, m)
    assert got["status"] == "proposed" and "Moradia" in got["text"] + got["title"]
    assert not chat.claude.bodies


def test_a_new_category_goes_to_the_model_with_the_payment_picked(chat):
    chat.claude.plan = lambda b: {"op": "reclassify", "ref": b["chosen"]["ref"], "label": "gym"}
    got = pick(chat, chat.say("muda aquela transferencia para academia"))
    assert (got["status"], got["rows_total"], got["new"]) == ("proposed", 1, True)
    assert len(chat.claude.bodies) == 1


@pytest.mark.parametrize("click", [False, True])
def test_the_category_can_be_typed_instead_of_picked(chat, click):
    m = chat.say("arruma aquela transferencia")
    sent = next(n for n, c in enumerate(m["candidates"]) if c["facts"].startswith("enviado"))
    two = pick(chat, m, sent)
    if click:
        assert pick(chat, two, -1)["reason"] == texts.TEXTS["pt"]["unclear.other_becomes"]
    got = chat.say("é educação")
    assert (got["status"], got["rows_total"]) == ("proposed", 1), got
    assert not chat.claude.bodies


def test_an_amount_typed_under_the_first_question_finds_the_payment(chat):
    m = chat.say("arruma aquela transferencia")
    v = rows(chat)
    shown = {x["tx"] for x in options(chat, m)}
    once = [e for e in v.live if e["tx_type"] == "PIX" and e["key"] not in shown]
    one = next(e for e in once if sum(x["cents"] == e["cents"] for x in v.live) == 1)
    got = chat.say("a de %s" % ud.brl_pt(one["cents"]))
    assert got["status"] == "which_one" and got["question"].startswith("Qual é")
    assert options(chat, got)[0]["tx"] == one["key"]


def test_the_same_question_is_never_asked_twice_in_a_row(chat):
    assert chat.say("arruma aquela transferencia")["status"] == "which_one"
    assert chat.say("arruma aquela transferencia")["reason"] == texts.TEXTS["pt"]["unclear.still"]
    two = pick(chat, chat.say("arruma aquela transferencia"))
    assert two["question"].startswith("Qual é")
    other = pick(chat, two, -1)
    assert other["status"] == "no_answer"


def test_another_message_after_the_question_is_read_on_its_own(chat):
    chat.say("arruma aquela transferencia")
    chat.claude.plan = {"op": "ask", "filter": dict(OUT, labels=["education"]), "facts": ["total"]}
    assert chat.say("quanto gastei com educação?")["status"] == "answer"
    assert chat.claude.bodies[-1]["request"] == "quanto gastei com educação?"
    chat.say("arruma aquela transferencia")
    assert chat.say("o que você sabe fazer?")["status"] == "help"


@pytest.mark.parametrize(
    "text",
    [
        "muda colegio zumbrela para lazer",
        "quanto mudou esse mês?",
        "isso está errado?",
        "is that correct?",
        "o que mudou?",
        "divide aquele pagamento em 3 meses",
        "aquele pagamento é muito alto",
        "that payment is too high",
        "isso é um absurdo",
        "organiza meus gastos",
        "quanto foi aquela transferencia?",
        "salva isso",
        "cria uma visao dos gastos fixos",
        "como está tudo?",
        "show me that payment",
        "set aside some money",
    ],
)
def test_other_messages_are_left_to_the_model(text):
    r = pointing.read(text)
    assert r is None or r.rest, r


def test_a_payee_named_with_nothing_said_about_it_is_asked_about(chat):
    m = chat.say("arruma o colegio zumbrela")
    assert m["status"] == "which_one" and "olegio" in m["question"].lower() + m["question"]
    got = pick(chat, m)
    assert got["status"] == "proposed" and got["rows_total"] > 1, "the payee, not one payment"


# requests with no change in them that the model turns down: the nearest figures, or help
LOOSE = [
    ("resume ai", "answer"),
    ("como eu to de grana", "answer"),
    ("fala da minha vida financeira", "answer"),
    ("nao entendi", "help"),
    ("me mostra meus gastos ai", "answer"),
    ("sum it up", "answer"),
    ("talk to me about my money", "answer"),
    ("i don't understand", "help"),
    ("show me my spending", "answer"),
    ("tell me about my bills", "answer"),
]


@pytest.mark.parametrize("text, status", LOOSE)
def test_a_vague_request_the_model_turns_down_still_gets_something(chat, text, status):
    chat.claude.plan = REFUSE
    m = chat.say(text)
    assert m["status"] == status, m


@pytest.mark.parametrize(
    "text, why",
    [("separa os fins de semana", "weekend"), ("cria uma visão sem contar o aluguel", "exclusion")],
)
def test_what_is_not_done_is_still_said_to_be_so(chat, text, why):
    chat.claude.plan = dict(REFUSE, why=why)
    m = chat.say(text)
    assert m["status"] == "refused" and texts.TEXTS["pt"]["refuse." + why] in m["reason"].lower()


@pytest.mark.parametrize("text", ["aquela transferencia é educação", "that transfer was for education"])
def test_saying_what_it_is_also_asks_which_one(chat, text):
    m = chat.say(text)
    assert m["status"] == "which_one" and m["about"] == "row"
    assert pick(chat, m)["status"] == "proposed" and not chat.claude.bodies


def test_new_words_for_the_payee_of_the_answer_before_go_to_the_model(chat):
    chat.claude.plan = {"op": "ask", "filter": dict(OUT, words=["colegio"]), "facts": ["total"]}
    assert chat.say("quanto paguei pro colegio zumbrela?")["status"] == "answer"
    chat.claude.plan = lambda b: {"op": "reclassify", "ref": b["chosen"]["ref"], "label": "ballet"}
    m = chat.say("muda isso para balé")
    assert m["status"] == "proposed" and m["rows_total"] > 1


@pytest.mark.parametrize("text", ["clean up my categories", "organiza minhas categorias"])
def test_tidying_up_is_read_by_the_model_first(chat, text):
    chat.claude.plan = REFUSE
    m = chat.say(text)
    assert m["status"] == "which_one" and len(chat.claude.bodies) == 1


def test_the_model_turning_down_a_vague_change_leads_to_the_question(chat):
    chat.claude.plan = REFUSE
    m = chat.say("mexe naquele pix esquisito lá")
    assert m["status"] == "which_one" and len(chat.claude.bodies) == 1
    m = chat.say("muda a cor da página")
    assert m["status"] == "refused"


@pytest.mark.parametrize(
    "lang, text",
    [
        ("pt", "arruma aquela transferencia"),
        ("pt", "corrige esse pagamento"),
        ("pt", "muda a categoria disso"),
        ("pt", "troca a categoria"),
        ("pt", "isso ta errado"),
        ("pt", "divide a anuidade"),
        ("pt", "classificacao"),
        ("en", "fix that transfer"),
        ("en", "that payment is wrong"),
        ("en", "change the category"),
        (None, "pix"),
        (None, "iof?"),
    ],
)
def test_the_language_of_a_short_message(lang, text):
    assert texts.language_of(text) == lang


def test_amounts_written_either_way():
    for s, c in (("1.234,56", 123456), ("1,234.56", 123456), ("500", 50000), ("1.234", 123400), ("12,5", 1250)):
        assert pointing.cents(s) == {c}


def test_read_finds_amounts_months_and_what_it_becomes():
    r = pointing.read("muda aquela transferência de R$ 1.200,00 de junho para presente")
    assert (r.amounts, r.months, r.into, r.rest) == ({120000}, {6}, "presente", [])
    r = pointing.read("change that payment to rent")
    assert (r.into, r.rest) == ("rent", [])
    assert intent.fold(r.into) == "rent"

"""A range of days in views and in questions. Invented rows and sentences, a scripted model."""

import json

import pytest
import test_chat as tc
from test_judgment import acc, card
from test_ui import CUTS

from cashflow.chat import wording
from cashflow.web import texts
from cashflow.web import ui_data as ud

PT, EN = "soma a minha viagem, de 10 a 20 de abril", "add up my trip, April 10 to 20"
ASK = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total", "categories"]}
VIEW = {
    "op": "view", "title": "Viagem", "filter": {"direction": "out"},
    "group_by": "category", "measure": "sum",
}  # fmt: skip


def bought(tid, day, posted, amount):
    row = card(tid, posted, "HOTEL BRUMA", "7011", amount)
    return dict(row, transactionDateTime=day + "T00:00:00Z")


@pytest.fixture
def chat():
    c = tc.Chat("thread")
    real = tc.export

    def more():
        tx, cards = real()
        cards += [
            bought("in-1", "2026-04-12", "2026-05-05", "700.00"),  # posted in the next month
            bought("in-2", "2026-04-20", "2026-04-25", "81.50"),
            bought("out-1", "2026-04-21", "2026-04-22", "999.00"),
        ]
        return [*tx, acc("trip-a", "2026-04-10", "TAXI BRUMA", "60.00")], cards

    tc.export, c.keep = more, real
    c.setUp()
    c.claude.words = ["x 1"]  # turned down: the text is the code's
    yield c
    c.tearDown()
    c.doCleanups()
    tc.export = real


def want(chat, a="2026-04-10", b="2026-04-20"):
    v = chat.app.views[(7, CUTS[4])]
    live = [e for e in v.live if e["direction"] == "out" and e["label"] not in ud.jd.INTERNAL]
    return sum(e["cents"] for e in live if a <= e["day"] <= b)


@pytest.mark.parametrize("text", [PT, EN])
@pytest.mark.parametrize(
    "reply",
    [
        ASK,
        {"op": "refuse", "reason": "days"},
        {"op": "no_answer", "why": "calculation"},
        dict(ASK, month="2026-04", filter={"direction": "out", "from": "2026-04", "to": "2026-04"}),
        dict(ASK, filter={"direction": "out", "first_day": "2026-01-01", "last_day": "2026-01-02"}),
    ],
    ids=["plain", "refused", "no_answer", "month", "other_days"],
)
def test_a_question_adds_the_days_the_person_wrote(chat, text, reply):
    chat.claude.plan = reply
    m = chat.say(text)
    assert m["status"] == "answer", m
    cents = want(chat)
    v = chat.app.views[(7, CUTS[4])]
    days = {e["key"].split("|")[-1]: e["day"] for e in v.rows}
    assert days["in-1"] == "2026-04-12"
    assert cents >= 88150
    with texts.use(m["lang"]):
        assert ud.brl_pt(cents) in m["text"]
        assert ud.day_long("2026-04-10") in m["text"] and ud.day_long("2026-04-20") in m["filter"]
        notes = " ".join(m["limits"])
        assert ud.say("days.guessed", a=ud.day_long("2026-04-10"), b=ud.day_long("2026-04-20")) in m["limits"]
        assert ud.say("days.not_the_month") in notes
    assert sum(c for _, _, c in v.parts_of(m["scope"])) == cents


@pytest.mark.parametrize("text", [PT, EN])
def test_a_view_of_days_is_fixed_and_late_rows_are_told(chat, text):
    chat.claude.plan = VIEW
    m = chat.say(text)
    assert m["status"] == "proposed", m
    total = m["block"]["total"]
    assert total == want(chat) and m["block"]["trend"] is None
    with texts.use(m["lang"]):
        assert ud.day_long("2026-04-10") in m["text"] and "None" not in m["text"]
    chat.app.decide(7, m["id"], m["token"], True)
    (b,) = chat.app.page(7, CUTS[4])["requests"]["views"]
    assert b["total"] == total
    v = chat.app.views[(7, CUTS[4])]
    p = next(c["params"] for c in v.cors if c["kind"] == "view")
    keys = set(v.view(p)["rows"])
    v.conn.execute("UPDATE ledger_entries SET first_seen='2099-01-31' WHERE key=?", (min(keys),))
    assert any(texts.many("days.late", 1, month=ud.month_pt("2026-05")) in x for x in ud.notes(v, p, keys, CUTS[4]))


@pytest.mark.parametrize(
    "text, key",
    [("de 25 a 31 de abril", "impossible"), ("April 25 to 31", "impossible"), ("de 20 de abril a 10 de abril", "backwards")],
)
def test_an_impossible_range_is_refused_before_any_call(chat, text, key):
    m = chat.say("quanto gastei " + text)
    assert m["status"] == "refused" and chat.claude.bodies == []
    said = {k: t["days." + key].split("{day}")[-1] for k, t in texts.TEXTS.items()}
    assert any(x in m["reason"].lower() for x in said.values())


def test_days_without_data_are_said(chat):
    chat.claude.plan = ASK
    m = chat.say("quanto gastei de 25 de maio a 10 de junho de 2026?")
    assert m["status"] == "answer"
    assert any("Os dados vão de" in x for x in m["limits"])


def test_the_posting_day_is_used_when_the_bank_gives_no_other(chat):
    chat.claude.plan = ASK
    chat.say(PT)
    v = chat.app.views[(7, CUTS[4])]
    v.conn.execute("UPDATE ledger_entries SET bought=NULL WHERE key LIKE '%|in-1'")
    v.conn.execute("UPDATE ledger_entries SET bought='0001-01-01' WHERE key LIKE '%|in-2'")
    got = {e["key"].split("|")[-1]: (e["day"], e["by_posting"]) for e in ud.jd.counted_rows(v.conn)}
    assert got["in-1"] == ("2026-05-05", True) and got["in-2"] == ("2026-04-25", True)
    assert got["out-1"] == ("2026-04-21", False)
    e = next(e for e in v.rows if e["key"].endswith("|in-2"))
    e["by_posting"] = True
    p = {"first_day": "2026-04-10", "last_day": "2026-04-20"}
    assert "1 pelo dia do lançamento" in " ".join(ud.days_note(v, p, {e["key"]}))


def test_weekends_stay_out(chat):
    chat.claude.plan = {"op": "no_answer", "why": "calculation"}
    m = chat.say("quanto gastei nos fins de semana de 10 a 20 de abril?")
    assert ud.day_long("2026-04-10") not in json.dumps(m, ensure_ascii=False)


def test_a_follow_up_keeps_the_days(chat):
    chat.claude.plan = ASK
    chat.say(PT)
    chat.claude.plan = dict(ASK, filter={"direction": "out", "labels": ["travel"]})
    m = chat.say("e em viagens?")
    assert ud.brl_pt(78150) in m["text"] and ud.day_long("2026-04-20") in m["filter"]
    m = chat.say("e em maio?")
    assert ud.day_long("2026-04-20") not in m["filter"]


def test_a_follow_up_about_everything_drops_the_days(chat):
    chat.claude.plan = ASK
    chat.say(PT)
    chat.claude.plan = {"op": "ask", "filter": {"direction": "both"}, "facts": ["overview"]}
    m = chat.say("e como estão as finanças ali?")
    assert "overview" in chat.claude.facts[-1]["facts"] and ud.day_long("2026-04-20") not in m["filter"]


@pytest.mark.parametrize("text", [PT, EN])
def test_the_days_say_what_the_trip_was_not_the_category(chat, text):
    chat.claude.plan = dict(ASK, filter={"direction": "out", "labels": ["travel"]})
    m = chat.say(text)
    with texts.use(m["lang"]):
        assert ud.brl_pt(want(chat)) in m["text"]
    m = chat.say("quanto gastei com viagens de 10 a 20 de abril?")  # the category, by its name
    assert ud.brl_pt(78150) in m["text"]


def test_the_text_says_both_days(chat):
    chat.claude.plan = ASK
    chat.claude.words = ["Em abril de 2026, o total foi R$ 961,50."]
    assert chat.say(PT)["by"] == "code"
    chat.app.clear(7)
    chat.claude.words, chat.claude.facts = ["De 10 a 20 de abril de 2026, o total foi R$ 961,50, sem motivo informado."], []
    assert chat.say(PT)["by"] == "model", chat.stored("SELECT error FROM llm_calls ORDER BY id DESC LIMIT 2")


def test_an_amount_is_written_the_way_of_the_language():
    known = {"total": {"sum_of_period": "746.87"}}
    with texts.use("pt"):
        assert "R$" in (wording.rejected("O total foi R$ 746.87 no período.", known, []) or "")
        assert wording.rejected("O total do período foi R$ 746,87.", known, []) is None
    with texts.use("en"):
        assert "R$" in (wording.rejected("The total was R$746,87 in the period.", known, []) or "")
        assert wording.rejected("The total of the period was R$746.87.", known, []) is None

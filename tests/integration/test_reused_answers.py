"""Judgment already made is used again: a question read before is not read by the model again, and an
answer worded before for the same figures is not worded again. And each case where that would be wrong."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing

import pytest

from cashflow.chat import questions, reuse
from cashflow.decide import corrections
from cashflow.web import texts
from tests.helpers import conversation as tc
from tests.helpers.world import CUTS

Q = "quanto foi educação por mês?"


@pytest.fixture
def talk():
    t = tc.Chat()
    t.setUp()
    yield t
    t.tearDown()


def calls(t):
    return len(t.claude.bodies), len(t.claude.facts)


def ask(t, text, cut=CUTS[4]):
    """The reply, and the calls it took: (to read the question, to word the answer)."""
    a = calls(t)
    m = t.say(text, cut)
    b = calls(t)
    return m, (b[0] - a[0], b[1] - a[1])


# ---------------------------------------------------------------- what is the same message


@pytest.mark.parametrize(
    "a, b",
    [
        ("Quanto foi educação?", "quanto foi  educacao"),
        ("QUANTO FOI?!", "quanto foi"),
        (" quanto foi… ", "Quanto foi."),
    ],
)
def test_case_accents_spaces_and_final_punctuation_do_not_matter(a, b):
    assert reuse.same(a) == reuse.same(b)


@pytest.mark.parametrize(
    "a, b",
    [
        ("quanto gastei em julho?", "quanto gastei em junho?"),
        ("compras acima de 10", "compras acima de 100"),
        ("compras acima de 1,50", "compras acima de 150"),
        ("quanto paguei a Ana Souza?", "quanto paguei a Ana Sousa?"),
        ("gastos com educação", "gastos sem educação"),
        ("10² reais", "102 reais"),
        ("loja s a", "loja sa"),
        ("gastos > 100", "gastos < 100"),
    ],
)
def test_near_misses_stay_apart(a, b):
    assert reuse.same(a) != reuse.same(b)


# ---------------------------------------------------------------- used again


def test_the_same_question_again_calls_no_model(talk):
    first, n = ask(talk, Q)
    assert n == (1, 1) and not first.get("reused")
    again, n = ask(talk, "Quanto foi educacao por mes")
    assert n == (0, 0)
    assert (again["text"], again["numbers"], again["rows"]) == (
        first["text"],
        first["numbers"],
        first["rows"],
    )
    assert again["reused"] == texts.say("reused.both")


def test_other_words_for_the_same_figures_take_one_call(talk):
    first, _ = ask(talk, Q)
    other, n = ask(talk, "educação, mês a mês: me mostra os gastos")
    assert n == (1, 0) and other["text"] == first["text"]
    assert other["reused"] == texts.say("reused.words")


def test_what_was_reused_is_on_record_beside_the_calls(talk):
    ask(talk, Q)
    ask(talk, Q)
    r = talk.app.page(7, CUTS[4])["requests"]
    assert (r["calls"], r["reused"]) == (2, 2)


def test_the_figures_are_computed_again_and_never_stored(talk):
    m, _ = ask(talk, Q)
    rows = talk.stored("SELECT * FROM readings")
    assert (
        len(rows) == 1
        and m["numbers"]
        and not any(x["value"].split()[-1] in str(rows) for x in m["numbers"] if "R$" in x["value"])
    )
    assert '"K' not in str(rows)  # refs of one call mean nothing in the next


def test_payees_are_kept_by_their_own_key(talk):
    talk.claude.plan = lambda b: {
        "op": "ask",
        "facts": ["total"],
        "filter": {
            "direction": "out",
            "refs": [i["ref"] for i in b["refs"] if "ZUMBRELA" in i["name"].upper()],
        },
    }
    talk.claude.words = ["Foram R$ 22 mil."]  # turned down: code writes it
    first, n = ask(talk, "quanto paguei ao colegio zumbrela?")
    again, m = ask(talk, "quanto paguei ao colégio Zumbrela?")
    assert n[0] == 1 and m[0] == 0 and first["rows"] == again["rows"] == 5
    (reply,) = talk.stored("SELECT reply FROM readings")[0]
    assert json.loads(reply)["filter"]["refs"][0] not in ("K1", "K2", "K3")


# ---------------------------------------------------------------- where it would be wrong


@pytest.mark.parametrize(
    "other", ["quanto foi educação em abril?", "quanto foi educação sem abril?"]
)
def test_another_question_is_read(talk, other):
    ask(talk, "quanto foi educação em março?")
    assert ask(talk, other)[1][0] == 1


def test_another_language_is_read_and_worded(talk):
    plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    talk.claude.plan, talk.claude.words = plan, ["ok"]
    ask(talk, "total")
    with texts.use("en"):
        talk.app.chat(7, CUTS[4], "how much did I spend in total?")
    with closing(sqlite3.connect(talk.app._path(7))) as c:
        kept = reuse.Kept(c, CUTS[4])
        with texts.use("pt"):
            a = kept.key("reading", "x")
        with texts.use("en"):
            b = kept.key("reading", "x")
    assert a != b


def test_a_message_that_points_back_is_read_in_its_own_context(talk):
    ask(talk, Q)
    _, n = ask(talk, "e em abril?")
    assert n[0] == 1
    talk.claude.plan = dict(tc.ASK, filter={"direction": "in"})
    ask(talk, "quanto recebi por mês?")
    _, n = ask(talk, "e em abril?")  # the same words, about something else
    assert n[0] == 1


@pytest.mark.parametrize(
    "text",
    [
        "e isso?",
        "quanto foi?",
        "e o dela?",
        "mostra o mesmo por mês",
        "what about that?",
        "quanto gastei em julho?",
        "quanto gastei no total?",
        "how much did I spend in all months?",
        "quanto gastei com isso?",
    ],
)
def test_words_that_lean_on_the_conversation_are_told_apart(text):
    assert not reuse.stands_alone(text, named=False)


@pytest.mark.parametrize(
    "text, words",
    [
        ("gastei em educação?", {"educacao"}),
        ("groceries per month", {"groceries"}),
        ("quanto foi no Mercado Pago?", {"mercado"}),  # "pago" still names the payee
        ("quanto paguei a Ana?", set()),
    ],
)
def test_the_words_that_name_a_category(text, words):
    assert reuse.category_words(text) == words


def test_a_question_that_names_its_subject_stands_alone():
    assert reuse.stands_alone("quanto paguei de tarifas?", named=False)
    assert reuse.stands_alone("quanto paguei ao colegio?", named=True)
    assert reuse.stands_alone("quanto gastei com alimentação por mês?", named=False)
    assert reuse.stands_alone("how much did I spend on food?", named=False)
    assert not reuse.stands_alone("e ao colegio?", named=True)


def test_the_same_question_after_others_is_not_read_again(talk):
    ask(talk, "quanto gastei com alimentação?")
    ask(talk, "quanto paguei de tarifas?")
    assert ask(talk, "Quanto gastei com alimentacao")[1] == (0, 0)


def test_a_new_month_is_worded_again(talk):
    talk.claude.words = ["Foram R$ 900,00 em janeiro de 2026."]
    _, n = ask(talk, Q, CUTS[3])
    assert n[0] == 1
    _, n = ask(talk, Q, CUTS[4])
    assert n == (0, 1)


def test_a_reading_with_a_month_is_not_taken_to_another_month(talk):
    talk.claude.plan = {
        "op": "ask", "month": CUTS[3][:7], "facts": ["total"],
        "filter": {"direction": "out", "labels": ["education"]},
    }  # fmt: skip
    ask(talk, "educação no mês passado", CUTS[3])
    assert ask(talk, "educação no mês passado", CUTS[4])[1][0] == 1


def test_a_payee_named_in_the_message_and_new_this_month_is_read_again(talk):
    """In April nobody is called that, so the model looked elsewhere; in May somebody is."""
    from unittest import mock

    from tests.helpers import page_world as tu
    from tests.helpers import world as tj

    base = tc.export

    def more():
        tx, cards = base()
        return tx, cards + [tj.card("new", CUTS[4], "Quitanda Vurbo", "5411", "77.00")]

    other = tu.Ui()
    with mock.patch.object(tj, "export", more):
        other.setUp()
    try:
        app = other.app
        app.client, app.model = talk.claude, "fake"
        talk.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
        app.chat(7, CUTS[3], "quanto paguei de tarifas na vurbo?")
        app.chat(7, CUTS[4], "quanto paguei de tarifas na vurbo?")
        assert calls(talk)[0] == 2
    finally:
        other.tearDown()


def test_a_correction_changes_the_figures_so_the_answer_is_worded_again(talk):
    first, _ = ask(talk, Q)
    page = talk.app.page(7, CUTS[4])
    with closing(sqlite3.connect(talk.app._path(7))) as c:
        before = c.execute("SELECT COUNT(*) FROM corrections").fetchone()[0]
    talk.claude.plan = lambda b: {
        "op": "reclassify",
        "ref": next(i["ref"] for i in b["refs"] if "ZUMBRELA" in i["name"].upper()),
        "label": "health",
    }
    m = talk.say("colegio zumbrela é saúde")
    assert m["status"] == "proposed", m
    talk.app.decide(7, m["id"], m["token"], True)
    assert len(talk.stored("SELECT id FROM corrections")) == before + 1
    talk.claude.plan, talk.claude.words = tc.ASK, ["Nada."]
    again, n = ask(talk, Q)
    assert n[1] >= 1 or again["rows"] == 0
    assert again["rows"] != first["rows"] and page["changes"] == 0


def test_a_change_is_never_made_from_a_stored_reading(talk):
    talk.claude.plan = lambda b: {
        "op": "reclassify",
        "ref": next(i["ref"] for i in b["refs"] if "ZUMBRELA" in i["name"].upper()),
        "label": "health",
    }
    a, n = ask(talk, "colegio zumbrela é saúde")
    b, m = ask(talk, "colegio zumbrela é saúde")
    assert (a["status"], b["status"], n[0], m[0]) == ("proposed", "proposed", 1, 1)
    assert not talk.stored("SELECT * FROM readings")


@pytest.mark.parametrize(
    "plan",
    [
        {"op": "no_answer", "why": "balance"},
        {"op": "refuse", "reason": "other"},
        {"op": "ask", "facts": ["nonsense"], "filter": {"direction": "out"}},
        {"op": "ask", "facts": ["total"], "filter": {"direction": "out", "refs": ["K999"]}},
    ],
)
def test_a_reading_that_was_not_accepted_is_not_stored(talk, plan):
    talk.claude.plan = plan
    ask(talk, Q)
    assert not talk.stored("SELECT * FROM readings")
    assert ask(talk, Q)[1][0] == 1


def test_a_text_that_was_turned_down_is_not_stored(talk):
    talk.claude.words = ["Foram R$ 5.999,99 em maio de 2026."]
    m, n = ask(talk, Q)
    assert m["by"] == "code" and n[1] == 2 and not talk.stored("SELECT * FROM wordings")
    assert ask(talk, Q)[1] == (0, 2)


def test_payees_the_message_does_not_name_are_not_stored(talk):
    talk.claude.plan = lambda b: {
        "op": "ask", "facts": ["total"],
        "filter": {"direction": "out", "refs": [next(i["ref"] for i in b["refs"] if i["direction"] == "out")]},
    }  # fmt: skip
    ask(talk, "quanto paguei naquele lugar de sempre?")
    assert not talk.stored("SELECT * FROM readings")


def test_a_yes_or_no_is_for_the_question_it_answered(talk):
    talk.claude.words = ["Sim. " + tc.GOOD]
    ask(talk, "educação passou de 5 mil em maio, por mês?")
    _, n = ask(talk, "educação ficou abaixo de 5 mil em maio, por mês?")
    assert n == (1, 1)


def test_another_prompt_is_another_reading(talk, monkeypatch):
    ask(talk, Q)
    monkeypatch.setattr(corrections, "TEXT_SYSTEM", corrections.TEXT_SYSTEM + " ")
    monkeypatch.setattr(questions, "SYSTEM", questions.SYSTEM + " ")
    assert ask(talk, Q)[1] == (1, 1)


def test_a_stored_reading_that_no_longer_fits_is_read_again(talk, monkeypatch):
    ask(talk, Q)
    with closing(sqlite3.connect(talk.app._path(7))) as c:
        (key,) = c.execute("SELECT key FROM readings").fetchone()
        c.execute("INSERT INTO readings VALUES (NULL,?,?,?,?)", (CUTS[4], key, "", '{"op":"ask"}'))
        c.commit()
    m, n = ask(talk, Q)
    assert m["status"] == "answer" and n[0] == 1


# ---------------------------------------------------------------- what stays


def test_the_stored_readings_cannot_be_changed(talk):
    ask(talk, Q)
    with closing(sqlite3.connect(talk.app._path(7))) as c:
        for t in ("readings", "wordings", "reused"):
            c.execute("INSERT INTO reused VALUES (NULL,?,?)", (CUTS[4], "reading"))
            with pytest.raises(sqlite3.DatabaseError):
                c.execute("UPDATE %s SET cut='x'" % t)  # noqa: S608 - fixed names
            with pytest.raises(sqlite3.DatabaseError):
                c.execute("DELETE FROM %s" % t)  # noqa: S608 - fixed names


def test_an_empty_conversation_keeps_them_and_a_reset_does_not(talk):
    ask(talk, Q)
    talk.app.clear(7)
    assert ask(talk, Q)[1] == (0, 0)
    talk.app.restore(7)
    assert ask(talk, Q)[1] == (1, 1)


def test_undoing_a_reset_brings_them_back(talk):
    ask(talk, Q)
    talk.app.restore(7)
    talk.app.restore(7, undo=True)
    assert ask(talk, Q)[1] == (0, 0)


def test_they_are_taken_to_the_copy_made_for_a_new_month(talk):
    from cashflow.web import ui_data as ud

    ask(talk, Q)
    with (
        closing(sqlite3.connect(talk.app._path(7))) as a,
        closing(sqlite3.connect(":memory:")) as b,
    ):
        a.backup(b)
        for t in ("readings", "wordings", "reused"):
            b.execute("DROP TABLE %s" % t)
        ud.append(a, b, {t: [] for t in ud.OWN})
        assert b.execute("SELECT COUNT(*) FROM readings").fetchone() == (1,)
        assert b.execute("SELECT COUNT(*) FROM wordings").fetchone() == (1,)


# ---------------------------------------------------------------- long conversations


LEANING = "quanto gastei em março de 2026?"  # no subject: read with the messages before it


@pytest.mark.parametrize("turns", [3, 4, 5, 11, 12, 13, 30])
def test_a_repeat_costs_nothing_however_long_the_conversation_is(talk, turns):
    for n in range(turns):
        talk.say(
            "quanto gastei com educação, pedido %s?" % "abcdefghijklmnopqrstuvwxyzabcdefgh"[n:][:3]
        )
    _, first = ask(talk, LEANING)
    body = talk.claude.bodies[-1]
    assert first[0] == 1 and len(body["earlier"]) == min(turns, 4)
    for _ in range(6):  # more repeats than the window holds
        assert ask(talk, LEANING)[1] == (0, 0)


def test_the_model_reads_a_repeat_with_the_context_of_the_first_time(talk, monkeypatch):
    for t in "abcde":
        talk.say("quanto gastei com educação, pedido %s?" % t)
    monkeypatch.setattr(reuse.Kept, "reading", lambda *a: None)
    ask(talk, LEANING)
    ask(talk, LEANING)
    a, b = talk.claude.bodies[-2:]
    assert a["earlier"] == b["earlier"] and len(a["earlier"]) == 4


def test_after_another_question_it_is_read_again_in_a_long_conversation(talk):
    for t in "abcde":
        talk.say("quanto gastei com educação, pedido %s?" % t)
    ask(talk, LEANING)
    ask(talk, "quanto paguei de tarifas?")
    assert ask(talk, LEANING)[1][0] == 1
    ask(talk, "e em abril?")
    ask(talk, "quanto recebi por mês?")
    assert ask(talk, "e em abril?")[1][0] == 1


# ---------------------------------------------------------------- a stored text is checked again


def test_a_stored_text_that_says_all_the_money_is_worded_again(talk):
    """Stored before the check existed, it must not come back."""
    talk.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    talk.claude.words = ["Veja o total na lista."]
    ask(talk, "quanto foi?")
    with closing(sqlite3.connect(talk.app._path(7))) as c:
        (key,) = c.execute("SELECT key FROM wordings").fetchone()
        bad = "Esse total é de todo o dinheiro que saiu da sua conta."
        c.execute("INSERT INTO wordings VALUES (NULL,?,?,?)", (CUTS[4], key, bad))
        c.commit()
    m, n = ask(talk, "quanto foi?")
    assert "todo o dinheiro" not in m["text"] and n == (0, 1)

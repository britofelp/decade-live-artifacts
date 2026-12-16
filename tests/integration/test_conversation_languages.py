"""The conversation in both languages: the same facts and figures for a question and its twin, and
every sentence in the language the person wrote in, whatever the page is in."""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3

import pytest
from tests.helpers import question_page as tq
from tests.helpers.question_page import BOTH, MONEY, PAIRS, put

from cashflow.web import texts
from cashflow.web import ui_data as ud

chat, talk = tq.chat, tq.talk
OWN = {
    "pt": re.compile(r"R\$ \d|\b(de 2026|saídas|entradas)\b"),
    "en": re.compile(r"R\$\d|\b(money|all months)\b"),
}


def said(m):
    """Every text of a reply, without names from the bank and without the person's own words."""
    out = [m["text"], m["filter"], *m["limits"]]
    for x in m["numbers"]:
        out += [x["name"], x["value"]]
    if m["suggest"]:
        out += [m["suggest"]["title"], m["suggest"]["block"]["about"]]
    return [re.sub(r"Cafe Zumbrela|Loja Zumbrela|Colegio Zumbrela|Zumbrela", "", x) for x in out]


def figures(m, lang):
    """Every number of a reply, without what its language does to it."""
    point = {"pt": (".", ","), "en": (",", ".")}[lang]
    text = " ".join(x["value"] for x in m["numbers"])
    found = re.findall(r"\d[\d.,]*\d|\d", text)
    return [x.replace(point[0], "").replace(point[1], ".") for x in found]


@pytest.mark.parametrize("item", MONEY, ids=lambda x: ascii(x["text"])[1:45])
@pytest.mark.parametrize("page", texts.LANGS)
def test_a_reply_is_wholly_in_the_language_of_the_question(chat, item, page):
    m = put(chat, item, page, {"op": "no_answer", "why": "advice"} if item.get("advice") else None)
    lang = texts.language_of(item["text"]) or page
    assert (m["status"], m["lang"]) == ("answer", lang)
    other = "en" if lang == "pt" else "pt"
    for text in said(m):
        assert texts.language_of(text, 2) in (None, lang), text
        assert not OWN[other].search(text), text
        if lang == "en":
            assert not re.search(r"[ãõçáâêíóôú]", text), text


def without_names(x):
    """The facts without the names of categories and payees, which follow the language."""
    if isinstance(x, dict):
        drop = ("name", "category", "withheld_because")
        return {k: without_names(v) for k, v in x.items() if k not in drop}
    return [without_names(v) for v in x] if isinstance(x, list) else x


@pytest.mark.parametrize(
    "a, b", [p for p in PAIRS if not p[0].get("bare")], ids=lambda x: ascii(x["text"])[1:40]
)
def test_a_question_and_its_twin_get_the_same_facts_and_figures(chat, a, b):
    advice = {"op": "no_answer", "why": "advice"} if a.get("advice") else None
    got = []
    for item in (a, b):
        chat.app.clear(7)
        chat.claude.__init__()
        chat.claude.words = ["Os números estão abaixo."]
        m = put(chat, item, "pt", advice)
        sent = [without_names(f["facts"]) for f in chat.claude.facts[-1:]]
        got.append(
            (
                json.dumps(sent, sort_keys=True),
                figures(m, m["lang"]),
                m["rows"],
                m["open"] if "open" in m else 0,
            )
        )
    assert got[0] == got[1]


@pytest.mark.parametrize("item", [x for x in BOTH if x.get("bare")], ids=lambda x: x["text"][:30])
def test_what_is_not_about_money_is_refused_in_its_language(chat, item):
    m = put(chat, item, "pt", {"op": "no_answer", "why": "outside"})
    assert m["status"] == "no_answer"
    assert m["reason"].startswith("I only" if m["lang"] == "en" else "Só respondo")


@pytest.mark.parametrize("page", texts.LANGS)
def test_an_unclear_message_is_answered_in_the_language_of_the_page(chat, page):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    with texts.use(page):
        assert chat.say("iof?")["lang"] == page


@pytest.mark.parametrize("lang", texts.LANGS)
def test_the_prompt_states_the_language_of_the_answer_and_its_formats(chat, lang):
    seen = []
    real = chat.claude.call
    chat.claude.call = lambda tier, system, body: seen.append(system) or real(tier, system, body)
    try:
        put(
            chat,
            {
                "text": "how much did i spend?" if lang == "en" else "quanto gastei?",
                "needs": ["total"],
            },
            "pt",
        )
    finally:
        del chat.claude.call
    told = {"en": ("in English,", "R$1,234.56"), "pt": ("in Brazilian Portuguese,", "R$ 1.234,56")}
    assert all(x in seen[-1] for x in told[lang])
    assert not any(x in seen[-1] for x in told["pt" if lang == "en" else "en"])


def test_a_reply_in_the_other_language_is_turned_down(chat):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    chat.claude.words = ["Os gastos do período estão na lista abaixo, com os meses de cada um."]
    m = chat.say("how much did i spend in total?")
    assert (m["by"], len(chat.claude.facts)) == ("code", 2)
    assert "From January 2026 to May 2026, the total was R$" in m["text"]


def test_a_name_nobody_has_is_said_in_english(chat):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    assert (
        "I did not find “Wexley Brontag”"
        in chat.say("how much did I send to Wexley Brontag?")["text"]
    )


@pytest.mark.parametrize("lab", sorted(ud.LABELS))
def test_a_category_is_known_by_its_name_in_either_language(chat, lab):
    v = chat.app.page(7, None) and next(iter(chat.app.views.values()))
    from cashflow.chat import questions

    for lang in texts.LANGS:
        with texts.use(lang):
            both = questions.called(v, lab)
    assert all(texts.TEXTS[x]["cat." + lab] in both for x in texts.LANGS)


# ---------------------------------------------------------------- the checks, on English wording


def test_a_conversation_from_before_there_were_two_languages_still_opens(chat):
    """A stored reply with no mark is in Portuguese, and stays as it was shown."""
    put(chat, {"text": "quanto gastei?", "needs": ["total"]}, "pt")
    path = chat.app._path(7)
    with contextlib.closing(sqlite3.connect(path)) as c, c:
        n, body = c.execute("SELECT id, body FROM chat_messages WHERE who='page'").fetchone()
        old = {k: x for k, x in json.loads(body).items() if k != "lang"}
        c.execute("UPDATE chat_messages SET body=? WHERE id=?", (json.dumps(old), n))
    with texts.use("en"):
        m = chat.thread()[-1]
    assert (m["lang"], m["text"], m["numbers"]) == ("pt", old["text"], old["numbers"])


def test_the_page_in_english_changes_no_stored_message(chat):
    put(chat, {"text": "quanto gastei com mercado?", "needs": ["total"], "labels": "groceries"}, "pt")
    before = chat.stored("SELECT * FROM chat_messages")
    with texts.use("en"):
        chat.app.page(7, None)
    assert chat.stored("SELECT * FROM chat_messages") == before

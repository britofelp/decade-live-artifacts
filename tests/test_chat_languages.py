"""The conversation in both languages: the same facts and figures for a question and its twin, and
every sentence in the language the person wrote in, whatever the page is in."""

from __future__ import annotations

import contextlib
import json
import re
import sqlite3

import chat_questions as cq
import pytest
import test_chat_questions as tq

from cashflow.chat import wording
from cashflow.web import texts
from cashflow.web import ui_data as ud

chat, talk = tq.chat, tq.talk
PAIRS = [(x, cq.twin(x)) for x in cq.QUESTIONS]
BOTH = [x for pair in PAIRS for x in pair]
MONEY = [x for x in BOTH if not x.get("bare")]
OWN = {
    "pt": re.compile(r"R\$ \d|\b(de 2026|saídas|entradas)\b"),
    "en": re.compile(r"R\$\d|\b(money|all months)\b"),
}


def test_the_set_has_every_question_in_both_languages():
    assert set(cq.TWINS) == {x["text"] for x in cq.QUESTIONS}
    unclear = {"iof ta quanto?", "ganho mais do q gasto?", "pra onde vai meu dinheiro"}
    for a, b in PAIRS:
        langs = {texts.language_of(x["text"]) for x in (a, b)} - {None}
        assert len(langs) == 2 or a["text"] in unclear or b["text"] in unclear, (
            a["text"],
            b["text"],
        )


def put(chat, item, page, reply=None):
    """Ask in the page's language `page`; a message before it is of the same language."""
    with texts.use(page):
        if "after" in item:
            before = next(x for x in BOTH if x["text"] == item["after"])
            chat.claude.plan = tq.the_plan(before)
            chat.say(before["text"])
        chat.claude.plan = reply or tq.the_plan(item)
        return chat.say(item["text"])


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


PEOPLE = {
    "period": {"from": "2025-09", "to": "2026-07"},
    "total": {"sum_of_period": "205256.59"},
    "average_of_complete_months": {"average_per_month": "18560.53", "months": 11},
}
SCHOOL = {
    "figures_are_only_of_categories": [{"category": "Education"}],
    "recent_average": {"average_per_month": "5288.82", "from": "2026-04", "to": "2026-07"},
    "stable": {"spread_percent": "3.2", "counts_as_equal_up_to_percent": 10},
    "projection": {"months_ahead": 12, "sum_of_months_ahead": "63465.84"},
    "last_day_of_data": "2026-08-11",
}
AVERAGE = "average_of_all_spending_one_offs_included_per_month_from_2025-09_to_2026-07"
COSTS = {
    "period": {"from": "2025-08", "to": "2026-08"},
    "costs": {
        "above_average": {
            "month": "2026-07",
            "categories": [
                {"category": "Insurance", "sum_of_month": "281.50", "average_per_month": "50.79"}
            ],
        },
        "subscriptions": {"total_per_month": "5182.51"},
        "all_spending": {AVERAGE: "78883.79"},
        "fees": {"sum_of_period": "9644.36", "interest": {"sum_of_period": "15.42"}},
    },
}
RIGHT = [
    (
        COSTS,
        "In July 2026, Insurance was above its monthly average (R$281.50, against an average of"
        " R$50.79 per month). Subscriptions come to R$5,182.51 per month, and all"
        " spending averages R$78,883.79 a month. Interest came to R$15.42, and all the fees added up to"
        " R$9,644.36 from August 2025 to August 2026.",
    ),
    (PEOPLE, "On average it was R$18,560.53 per month, and the total was R$205,256.59."),
    (
        PEOPLE,
        "The monthly average was R$18,560.53 between September 2025 and July 2026, and the bank does"
        " not give the purpose of these amounts, which are for this category only.",
    ),
    (PEOPLE, "It was R$205,256.59, and the bank doesn’t say what it was for."),
    (PEOPLE, "The average monthly total was R$18,560.53."),
    (
        SCHOOL,
        "If the recent level continues, Education stays at R$5,288.82 per month on average. These"
        " figures are for Education only, not for all your spending.",
    ),
    (SCHOOL, "If the recent level continues, 12 months of Education come to R$63,465.84 in total."),
    (SCHOOL, "The data goes up to August 11, 2026, and the months varied by 3.2%."),
    (SCHOOL, "The data goes up to 11 August 2026; since Apr 2026 the level has been steady."),
]
WRONG = [
    (
        PEOPLE,
        "Payments from September 2025 to July 2026 added up to R$18,560.53.",
        "per month, not a sum",
    ),
    (PEOPLE, "The average was R$205,256.59.", "205256.59 is a sum"),
    (PEOPLE, "It was R$205,256.59 per month.", "205256.59 is a sum"),
    (PEOPLE, "It was R$205,256.60.", "not in the facts: 205256.60"),
    (PEOPLE, "It was R$ 205.256,59 in total.", "not in the facts"),
    (PEOPLE, "It was R$205,256.59 up to August 2026.", "not in the facts: 2026-08"),
    (SCHOOL, "The data goes up to 12 August 2026.", "not in the facts"),
    (SCHOOL, "The months varied by up to 10%.", "the rule of 10%"),
    (SCHOOL, "The months are within 10% of each other.", "the rule of 10%"),
    (
        SCHOOL,
        "There is no separate Education figure in the data. It is R$5,288.82 per month.",
        "lacks",
    ),
    (SCHOOL, "The recent average of all your spending is R$5,288.82 per month.", "not of all"),
    (PEOPLE, "The bank does not report the purpose or the income.", "lacks"),
    (PEOPLE, "The data covers an unknown period.", "period is unknown"),
    (PEOPLE, "The period is not specified in the data.", "period is unknown"),
    (COSTS, "It would be worth cutting Insurance.", "advice"),
    (COSTS, "A typical month had R$78,883.79.", "one-offs included"),
    (COSTS, "Recurring spending was R$78,883.79.", "one-offs included"),
    (COSTS, "You spent R$78,883.79 a month on recurring expenses.", "one-offs included"),
    (COSTS, "You should look at Insurance.", "advice"),
    (COSTS, "Consider cancelling a subscription.", "advice"),
    (COSTS, "You could save on fees.", "advice"),
    (COSTS, "One. Two. Three. Four. Five.", "too long"),
    (
        PEOPLE,
        "The total was R$205,256.59. O banco não informa o motivo.",
        "not every sentence is in English",
    ),
]


@pytest.mark.parametrize("known, text", RIGHT)
def test_a_right_english_reply_is_accepted(known, text):
    with texts.use("en"):
        assert wording.rejected(text, known, []) is None


@pytest.mark.parametrize("known, text, why", WRONG)
def test_a_wrong_english_reply_is_rejected_with_its_reason(known, text, why):
    with texts.use("en"):
        assert why in (wording.rejected(text, known, []) or "")


@pytest.mark.parametrize("text", [
    "The data does not include income.", "The statements don't show your subscriptions, only the spending.",
    "There's no information about the installments.", "Income is not in the data.", "The data lacks your categories.",
    "The data does not show the balance for the month.", "Your spending is not recorded.",
])  # fmt: skip
def test_a_false_claim_in_english_is_found(text):
    assert wording.false_lack(text)


@pytest.mark.parametrize("text", [
    "The data doesn't include account balances or the value of investments.", "No interest was charged in May 2026.",
    "The bank gives no purpose for money sent to people.", "The data shows nothing after 11 August 2026.",
    "The data for August 2026 does not include every day.", "No installment ends in May 2026.",
    "Spending did not exceed income in May 2026.", "The account balance is not in the data.",
])  # fmt: skip
def test_a_true_english_sentence_passes(text):
    assert wording.false_lack(text) is None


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

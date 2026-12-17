"""Weekends and days of the week in questions and views. Invented rows, a scripted model."""

import datetime

import pytest

from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers import two_years
from tests.helpers.world import CUTS, card

CARDS = [  # weekends of April 2026: 4-5, 11-12, 18-19, 25-26
    ("we-a", "2026-04-11", "2026-04-13", "5411", "101.10"),  # Saturday, posted on Monday
    ("we-b", "2026-04-26", "2026-05-04", "5812", "202.20"),  # Sunday, posted in the next month
    ("we-c", "2026-03-29", "2026-04-02", "5411", "404.40"),  # Sunday of March, posted in April
    ("wd-a", "2026-04-10", "2026-04-12", "5411", "808.80"),  # Friday, posted on Sunday
]


def page():
    real = two_years.export

    def export():
        tx, cards = real()
        for tid, day, posted, mcc, amount in CARDS:
            cards.append(dict(card(tid, posted, "LOJA BRUMA", mcc, amount),
                              transactionDateTime=day + "T00:00:00Z"))  # fmt: skip
        return tx, cards

    two_years.export = export
    try:
        with two_years.chat() as c:
            c.claude.words = ["x 1"]
            yield c
    finally:
        two_years.export = real


@pytest.fixture(scope="module")
def chat():
    yield from page()


@pytest.fixture
def fresh():
    """With no text kept from another test: a kept one would be used instead of the one under test."""
    yield from page()


def ask(facts=("total",), direction="out", **more):
    f = dict({"direction": direction}, **more.pop("filter", {}))
    return dict({"op": "ask", "filter": f, "facts": list(facts)}, **more)


def rows(chat, days, month=None, label=None, way="out"):
    """By the day of the purchase, whole amounts, moves between own accounts out."""
    v = chat.app.views[(7, CUTS[4])]
    return {
        e["key"]: e["cents"]
        for e in v.live
        if e["direction"] == way and e["label"] not in ud.jd.INTERNAL
        if datetime.date.fromisoformat(e["day"]).weekday() in days
        if month in (None, e["day"][:7]) and label in (None, e["label"])
    }


APRIL = {"from": "2026-04", "to": "2026-04"}


@pytest.mark.parametrize(
    "text, plan, days, month, label",
    [
        ("How much did I spend on weekends in April?", ask(month="2026-04"), [5, 6], "2026-04", None),
        ("quanto gastei nos fins de semana de abril?", ask(filter=APRIL), [5, 6], "2026-04", None),
        ("quanto gastei em dias úteis em abril?", ask(month="2026-04"), range(5), "2026-04", None),
        ("how much do I spend on Fridays?", ask(), [4], None, None),
        ("quanto gasto às sextas?", ask(["total", "by_month", "average"]), [4], None, None),
        ("quanto gastei com mercado nos fins de semana de abril?",
         ask(month="2026-04", filter={"labels": ["groceries"]}), [5, 6], "2026-04", "groceries"),
        ("how much on groceries at weekends in March 2026?",
         ask(filter={"labels": ["groceries"]}), [5, 6], "2026-03", "groceries"),
        # what a model may do with words it was told are not its own
        ("quanto gastei nos fins de semana de abril?",
         ask(month="2026-04", filter={"words": ["fins de semana"]}), [5, 6], "2026-04", None),
        ("how much did I spend on weekends in April?",
         ask(["overview"], cannot=["calculation"]), [5, 6], "2026-04", None),
        ("how much did I spend on weekends in April?",
         {"op": "no_answer", "why": "calculation"}, [5, 6], "2026-04", None),
        ("quanto gastei nos fins de semana de abril?",
         {"op": "refuse", "why": "weekend"}, [5, 6], "2026-04", None),
        ("how much did I spend on weekends in April?",
         ask(month="2026-04", filter={"weekdays": [0]}), [5, 6], "2026-04", None),
    ],
)  # fmt: skip
def test_the_rows_are_those_of_the_days_named(chat, text, plan, days, month, label):
    chat.claude.plan = plan
    m = chat.say(text)
    assert m["status"] == "answer", m
    want = rows(chat, days, month, label)
    v = chat.app.views[(7, CUTS[4])]
    got = {}
    for e, _, c in v.parts_of(m["scope"]):
        got[e["key"]] = got.get(e["key"], 0) + c
    assert want and got == want and m["rows"] == len(want)
    with texts.use(m["lang"]):
        assert ud.brl_pt(sum(want.values())) in m["text"], m["text"]
        assert ud.days_of_week(list(days)) in m["filter"]
        assert ud.days_of_week(list(days)).lower() in m["text"].lower()
    assert "cannot" not in m["text"] and "não dá" not in m["text"]


def test_see_transactions_lists_exactly_those_rows(chat):
    chat.claude.plan = ask()
    m = chat.say("how much do I spend on weekends?")
    v = chat.app.views[(7, CUTS[4])]
    listed = [r for x in v.months for r in ud.detail(v, m["scope"], x)["rows"]]
    assert sum(abs(r["cents"]) for r in listed) == sum(rows(chat, [5, 6]).values())


def test_weekends_inside_a_range_of_days(chat):
    chat.claude.plan = ask()
    m = chat.say("quanto gastei nos fins de semana de 10 a 20 de abril?")
    keys = {e["key"].split("|")[-1] for e, _, _ in
            chat.app.views[(7, CUTS[4])].parts_of(m["scope"])}  # fmt: skip
    assert keys == {"we-a", "bare-3"}  # Saturday the 11th
    assert "nos fins de semana" in m["filter"] and "10/04/2026" in m["filter"]


def test_more_at_the_weekend_shows_the_other_days_too(chat):
    chat.claude.plan = ask(["overview"], cannot=["calculation"])
    for text in ("gasto mais no fim de semana?", "do I spend more at the weekend?"):
        m = chat.say(text)
        with texts.use(m["lang"]):
            for days in ([5, 6], range(5)):
                assert ud.brl_pt(sum(rows(chat, days).values())) in m["text"], m["text"]


def test_a_follow_up_keeps_the_days_of_the_week(chat):
    chat.app.clear(7)
    chat.claude.plan = ask(month="2026-04")
    chat.say("quanto gastei nos fins de semana de abril?")
    chat.claude.plan = ask(month="2026-04", filter={"labels": ["groceries"]})
    m = chat.say("e com mercado?")
    assert ud.brl_pt(10110) in m["text"] and "nos fins de semana" in m["filter"]
    chat.claude.plan = ask(month="2026-03")
    m = chat.say("e em março?")
    assert ud.brl_pt(sum(rows(chat, [5, 6], "2026-03").values())) in m["text"]


@pytest.mark.parametrize(
    "words, by",
    [
        ("Nos fins de semana de abril de 2026, o total foi %s.", "model"),
        ("Aos sábados e domingos de abril de 2026, você gastou %s.", "model"),
        ("Em abril de 2026, o total foi %s.", "code"),  # does not say which days
        ("Nos dias úteis de abril de 2026, o total foi %s.", "code"),  # the wrong days
        ("Às sextas-feiras de abril de 2026, o total foi %s.", "code"),
        ("Nos fins de semana de março de 2026, o total foi %s.", "code"),  # the wrong month
        ("Nos fins de semana de abril de 2026, houve 2 compras.", "code"),  # no total
    ],
)
def test_the_text_says_which_days_and_their_total(fresh, words, by):
    fresh.app.clear(7)
    fresh.claude.plan = ask(month="2026-04")
    total = sum(rows(fresh, [5, 6], "2026-04").values())
    fresh.claude.words = [words % ud.brl_pt(total)] if "%s" in words else [words]
    m = fresh.say("quanto gastei nos fins de semana de abril? " + "." * len(words))
    fresh.claude.words = ["x 1"]
    assert m["by"] == by, fresh.stored("SELECT error FROM llm_calls ORDER BY id DESC LIMIT 1")


def test_the_two_totals_are_not_swapped(fresh):
    fresh.claude.plan = ask()
    fresh.say("gastei quanto?")
    a, b = (ud.brl_pt(sum(rows(fresh, d).values())) for d in ([5, 6], range(5)))
    said = "Nos fins de semana o total foi %s, e nos dias úteis, %s."
    for n, (pair, by) in enumerate((((b, a), "code"), ((a, b), "model"))):
        fresh.app.clear(7)
        fresh.claude.words = [said % pair]
        m = fresh.say("gasto mais no fim de semana%s" % ("?" * (n + 1)))
        assert m["by"] == by, fresh.stored("SELECT error FROM llm_calls ORDER BY id DESC LIMIT 1")
    fresh.claude.words = ["x 1"]


def test_other_days_are_another_answer_to_keep(chat):
    chat.claude.plan = ask(month="2026-04")
    chat.claude.facts = []
    for text in ("quanto gastei às sextas em abril?", "quanto gastei aos sábados em abril?"):
        chat.say(text)
    a, b = (f["facts"]["days_counted"] for f in (chat.claude.facts[0], chat.claude.facts[-1]))
    assert a != b


@pytest.mark.parametrize("text", ["cria uma visão dos fins de semana por mês",
                                  "create a view of weekends by month"])  # fmt: skip
def test_a_view_of_those_days(chat, text):
    chat.app.clear(7)
    chat.claude.plan = {"op": "view", "title": "Visão", "filter": {"direction": "out"},
                        "group_by": "month", "measure": "sum"}  # fmt: skip
    m = chat.say(text)
    assert m["status"] == "proposed", m
    assert m["block"]["total"] == sum(rows(chat, [5, 6]).values())

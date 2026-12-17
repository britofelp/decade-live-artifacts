"""A payment far from what a taught rule has covered is asked about, not settled. Invented people and amounts."""

import json
import sqlite3
from contextlib import closing

import pytest

from cashflow.decide import stretched
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers.person import Person, ref

CUTS = [
    "2025-%02d-%02d" % (m, d)
    for m, d in ((1, 31), (2, 28), (3, 31), (4, 30), (5, 31), (6, 30), (7, 31), (8, 31))
]
MARCH, APRIL, MAY, JUNE, JULY = CUTS[2:7]
DOC = "11122233344"


def landlord(p, day, amount, **more):
    return p.pix(day, "Pix enviado Zeferino Quimby", amount, doc=DOC, **more)


@pytest.fixture
def person(tmp_path):
    p = Person(tmp_path / "person")
    p.pix("2025-01-01", "Pix enviado ZORBLAT LTDA", "900.00", doc="11222333000144")
    for c in CUTS[:3]:
        usual(p, c)
        p.run(c)
    yield p
    p.close()


def usual(p, cut, rent="1430.00"):
    """The rent, and what goes out every month to the last day."""
    if rent:
        landlord(p, cut[:8] + "05", rent)
    p.pix(cut, "Pix enviado ZORBLAT LTDA", "900.00", doc="11222333000144")
    p.buy(cut[:8] + "11", "PETZ", "100.00", "5995")


RENT = {"op": "reclassify", "label": "housing"}


def teach(p, text="the monthly pix to Zeferino Quimby is rent", **more):
    p.correct(MARCH, text, lambda r: dict(RENT, ref=ref(r, "Person"), **more))


def month(p, cut, *payments, rent="1430.00"):
    """Run a month with these payments to the landlord besides the rent -> their ids."""
    usual(p, cut, rent)
    ids = [landlord(p, cut[:8] + "20", a) for a in payments]
    p.run(cut)
    p.app.page(7, cut)  # opening the page brings the new month in
    return ids


def asked(p, cut, theme=False):
    with texts.use("en"):
        return [
            q
            for q in p.app.page(7, cut)["questions"]["open"]
            if q.get("beyond") and bool(q.get("same")) == theme
        ]


def housing(p, cut, m=None):
    m = m or cut[:7]
    return p.figure(cut, "label:out:housing", m) if "housing" in labels(p, cut).values() else 0


def labels(p, cut):
    return {e["key"].rsplit("|", 1)[1]: e["label"] for e in view(p, cut).rows}


def answer(p, cut, q, text):
    r = p.app.answer(7, cut, q["ref"], text)
    assert r["status"] == "applied", r


# ---------------------------------------------------------------- a category rule


def test_a_much_larger_payment_is_not_settled_silently(person):
    teach(person)
    (big,) = month(person, APRIL, "5210.00")
    calls = person.claude.calls
    total = person.figure(APRIL, "out", "2025-04")
    assert total == 143000 + 521000 + 90000 + 10000  # still in the month
    assert housing(person, APRIL) == 143000  # the usual one follows the rule
    assert person.figure(APRIL, "label:out:not_confirmed", "2025-04") == 521000
    (q,) = asked(person, APRIL)
    assert (q["cents"], q["rows"], q["likely"]) == (521000, 1, "Housing")
    assert "5,210.00" in q["title"] and "housing" in q["title"].lower()
    assert "1,430.00" in q["why"]
    assert person.figure(APRIL, q["scope"], "2025-04") == 521000
    assert person.claude.calls == calls  # found by code
    assert labels(person, APRIL)[big] == "not_confirmed"


def test_earlier_rows_do_not_move(person):
    teach(person)
    before = {m: housing(person, MARCH, m) for m in ("2025-01", "2025-02", "2025-03")}
    month(person, APRIL, "5210.00")
    assert {m: housing(person, APRIL, m) for m in before} == before == dict.fromkeys(before, 143000)


def test_what_was_there_when_the_rule_was_given_is_settled(person):
    month(person, APRIL, "5210.00")
    person.correct(
        APRIL, "the pix to Zeferino Quimby are rent", lambda r: dict(RENT, ref=ref(r, "Person"))
    )
    month(person, MAY, "5300.00")
    assert asked(person, MAY) == [] and housing(person, MAY, "2025-04") == 143000 + 521000


@pytest.mark.parametrize("amount", ["1573.00", "2145.00", "2860.00", "900.00", "715.00"])
def test_a_rise_or_the_usual_variation_is_no_question(person, amount):
    teach(person)
    month(person, APRIL, rent=amount)
    assert asked(person, APRIL) == []
    assert housing(person, APRIL) == int(amount.replace(".", ""))


def test_a_small_rise_every_year_never_adds_up_to_a_question(person):
    teach(person)
    for cut, amount in zip(CUTS[3:], ("1900.00", "2500.00", "3300.00", "4300.00", "5600.00")):
        month(person, cut, rent=amount)
        assert asked(person, cut) == [], amount


def test_a_much_smaller_payment_is_asked_about_only_if_it_weighs(person):
    teach(person)
    month(person, APRIL, "610.00", "40.00")
    (q,) = asked(person, APRIL)
    assert q["cents"] == 61000 and housing(person, APRIL) == 143000 + 4000


def test_too_little_history_is_no_question(tmp_path):
    p = Person(tmp_path / "new")
    p.pix("2025-01-01", "Pix enviado ZORBLAT LTDA", "900.00", doc="11222333000144")
    usual(p, CUTS[0], rent=None)
    p.run(CUTS[0])
    usual(p, CUTS[1])
    p.run(CUTS[1])
    usual(p, MARCH)
    p.run(MARCH)
    teach(p)  # two payments
    month(p, APRIL, "5210.00", rent=None)
    assert asked(p, APRIL) == [] and housing(p, APRIL) == 521000
    p.close()


def test_a_confirmed_one_is_never_asked_again_and_similar_ones_follow(person):
    teach(person)
    month(person, APRIL, "5210.00")
    (q,) = asked(person, APRIL)
    answer(person, APRIL, q, "Housing")
    assert asked(person, APRIL) == [] and housing(person, APRIL) == 143000 + 521000
    month(person, MAY, "6000.00")
    assert asked(person, MAY) == [] and housing(person, MAY) == 143000 + 600000
    month(person, JUNE, "30000.00")  # of another size again
    assert [q["cents"] for q in asked(person, JUNE)] == [3000000]
    assert housing(person, JUNE, "2025-04") == 143000 + 521000


def test_a_corrected_one_is_never_asked_again_and_similar_ones_follow(person):
    teach(person)
    month(person, APRIL, "5210.00")
    answer(person, APRIL, asked(person, APRIL)[0], "Education")
    month(person, MAY, "5300.00")
    assert asked(person, MAY) == []
    for m in ("2025-04", "2025-05"):
        assert housing(person, MAY, m) == 143000
    assert person.figure(MAY, "label:out:education", "2025-04") == 521000
    assert person.figure(MAY, "label:out:education", "2025-05") == 530000
    assert housing(person, MAY, "2025-02") == 143000


def test_payments_of_one_size_are_one_question_and_others_another(person):
    teach(person)
    month(person, APRIL, "5210.00", "40000.00")
    month(person, MAY, "5400.00")
    assert sorted((q["cents"], q["rows"]) for q in asked(person, MAY)) == [
        (521000 + 540000, 2),
        (4000000, 1),
    ]


def test_it_stays_asked_and_the_same_at_every_later_month(person):
    teach(person)
    (big,) = month(person, APRIL, "5210.00")
    for cut in (MAY, JUNE, JULY):
        month(person, cut)
        assert labels(person, cut)[big] == "not_confirmed"
        assert [q["cents"] for q in asked(person, cut)] == [521000]


def test_amounts_the_person_stated_are_kept(person):
    teach(person, "pix above 1000 to Zeferino Quimby are rent", min_amount="1000.01")
    month(person, APRIL, "5210.00")
    assert asked(person, APRIL) == [] and housing(person, APRIL) == 143000 + 521000


def test_a_limit_the_model_chose_is_not_one_the_person_stated(person):
    teach(person, "the monthly 1430 pix to Zeferino Quimby is rent", min_amount="1000")
    month(person, APRIL, "5210.00")
    assert [q["cents"] for q in asked(person, APRIL)] == [521000]


def test_a_range_is_exactly_the_range(person):
    teach(
        person,
        "pix from 1000 to 6000 to Zeferino Quimby are rent",
        min_amount="1000",
        max_amount="6000",
    )
    month(person, APRIL, "5210.00", "6100.00")
    assert asked(person, APRIL) == [] and housing(person, APRIL) == 143000 + 521000


def test_one_already_cancelled_out_is_no_question(person):
    teach(person)
    person.claude.labels["recebido"] = "refund_cashback"
    usual(person, APRIL)
    landlord(person, "2025-04-20", "5210.00")
    person.pix(
        "2025-04-21",
        "Pix recebido ZORBLAT LTDA",
        "5210.00",
        direction="CREDITO",
        doc="11222333000144",
    )
    person.run(APRIL)
    keys = [e["key"] for e in view(person, APRIL).rows if e["cents"] == 521000]
    with closing(sqlite3.connect(person.app._path(7))) as c:
        c.execute(
            "INSERT INTO corrections (cut, kind, params) VALUES (?,'cancel',?)",
            (APRIL, json.dumps({"tx": sorted(keys)})),
        )
        c.commit()
    person.app._drop(7)
    assert asked(person, APRIL) == []


def view(p, cut):
    """The month as the page has it, with the corrections typed there."""
    p.app.page(7, cut)
    return p.app._fresh(7, cut)


def test_the_answer_about_the_category_says_what_is_left_out(person):
    teach(person)
    month(person, APRIL, "5210.00")
    with texts.use("en"):
        person.claude.plan = {
            "op": "ask",
            "filter": {
                "direction": "out",
                "labels": ["housing"],
                "from": "2025-04",
                "to": "2025-04",
            },
            "facts": ["total"],
        }
        m = person.app.chat(7, APRIL, "how much was my rent in April 2025?")["chat"][-1]
    said = json.dumps(m, ensure_ascii=False)
    assert "1,430.00" in m["text"] and "5,210.00" in said and "not confirmed" in said


def test_the_report_names_it_with_the_command(person):
    teach(person)
    month(person, APRIL, "5210.00")
    v = view(person, APRIL)
    from cashflow.analyse import report, unsure

    R = report.Report(1, APRIL)
    text = json.dumps(unsure.section(v.rows, R, APRIL))
    assert (
        "5,210.00" in text.replace("5210.00", "5,210.00")
        and "housing" in text
        and "reclassify --tx" in text
    )
    assert "only fairly sure" not in text  # that is said of the model's guesses


# ---------------------------------------------------------------- a theme


def follow(p):
    p.correct(
        MARCH,
        "start tracking what I spend on the dog",
        {"op": "track", "theme": "dog", "words": ["petz"]},
    )


def theme(p, cut):
    (b,) = p.app.page(7, cut)["requests"]["views"]
    return b


def test_a_theme_leaves_a_far_payment_out_and_says_so(person):
    follow(person)
    person.buy("2025-04-20", "PETZ", "700.00", "5995")
    month(person, APRIL)
    with texts.use("en"):
        b = theme(person, APRIL)
    assert b["total"] == 40000 and b["rows"] == 4
    assert "700.00" in b["notes"]
    assert person.figure(APRIL, b["scope"], "2025-04") == 10000
    (q,) = asked(person, APRIL, theme=True)
    assert q["cents"] == 70000 and "dog" in q["title"].lower() and "100.00" in q["why"]
    assert person.figure(APRIL, q["scope"], "2025-04") == 70000


@pytest.mark.parametrize("said, april, may", [("yes", 80000, 90000), ("no", 10000, 10000)])
def test_the_answer_about_a_theme_is_remembered(person, said, april, may):
    follow(person)
    person.buy("2025-04-20", "PETZ", "700.00", "5995")
    month(person, APRIL)
    answer(person, APRIL, asked(person, APRIL, theme=True)[0], said)
    person.buy("2025-05-20", "PETZ", "800.00", "5995")
    month(person, MAY)
    assert asked(person, MAY, theme=True) == []
    b = theme(person, MAY)
    assert not b["notes"]
    assert person.figure(MAY, b["scope"], "2025-04") == april
    assert person.figure(MAY, b["scope"], "2025-05") == may
    assert person.figure(MAY, b["scope"], "2025-02") == 10000


def test_the_analysis_and_the_page_give_one_theme(person):
    follow(person)
    person.buy("2025-04-20", "PETZ", "700.00", "5995")
    month(person, APRIL)
    (t,) = view(person, APRIL).an["themes"]
    assert (t["rows"], t["total"]) == (4, "400.00")
    assert t["not_confirmed"] == {"rows": 1, "total": "700.00"}


# ---------------------------------------------------------------- the line itself


@pytest.mark.parametrize(
    "params, text, sides",
    [
        ({}, "pix to him is rent", (True, True)),
        ({"min_cents": 1}, "the monthly 1500 pix is rent", (True, False)),
        ({"min_cents": 1}, "acima de mil é aluguel", (False, False)),
        ({"min_cents": 1}, None, (False, False)),
        ({"max_cents": 1}, "pix up to 500 are lunch", (False, False)),
        ({"max_cents": 1}, "the small ones are lunch", (False, True)),
        ({"min_cents": 1, "max_cents": 2}, "x", (False, False)),
        ({}, "é aluguel, qualquer valor", (False, False)),
    ],
)
def test_the_sides_a_person_left_open(params, text, sides):
    assert stretched.open_sides(params, text) == sides


def test_what_is_like_a_payment():
    assert stretched.like(5211) == {"min_cents": 2606, "max_cents": 10422}


def test_both_languages_have_the_question(person):
    teach(person)
    month(person, APRIL, "5210.00")
    with texts.use("pt"):
        (q,) = [q for q in ud.questions(view(person, APRIL))["open"] if q.get("beyond")]
    assert "5.210,00" in q["title"] and "Moradia" in q["title"]


def test_an_answer_in_other_words_is_about_that_payment_only(person):
    """The model reads it; the preview covers the payment asked about, and later ones like it follow."""
    teach(person)
    month(person, APRIL, "5210.00")
    (q,) = asked(person, APRIL)
    person.claude.plan = lambda r: {
        "op": "reclassify",
        "ref": r["refs"][0]["ref"],
        "label": "education",
    }
    r = person.app.answer(7, APRIL, q["ref"], "that one was for education")
    assert r["status"] == "proposed", r
    assert person.app.decide(7, r["id"], r["token"], True)["status"] == "confirmed"
    month(person, MAY, "5300.00")
    assert (
        asked(person, MAY) == []
        and housing(person, MAY) == housing(person, MAY, "2025-04") == 143000
    )
    assert person.figure(MAY, "label:out:education", "2025-05") == 530000


def test_changing_the_category_of_the_rule_does_not_settle_what_waits(person):
    """The rule was an answer on the page; the person changes it while a far payment is open."""
    (q,) = [q for q in person.app.page(7, MARCH)["questions"]["open"] if q["person"]]
    answer(person, MARCH, q, "Housing")
    month(person, APRIL, "5210.00")
    assert len(asked(person, APRIL)) == 1
    (a,) = person.app.page(7, APRIL)["questions"]["answered"]
    assert a["rows"] == 4  # what waits is not among the answered
    answer(person, APRIL, a, "Education")
    (q,) = asked(person, APRIL)
    assert q["likely"] == "Education" and q["cents"] == 521000


def test_it_reaches_the_copy_built_from_a_new_main_store(person):
    """Opening a later month builds the page's copy again: the answers keep naming the right rule."""
    follow(person)
    teach(person)
    person.buy("2025-04-20", "PETZ", "700.00", "5995")
    month(person, APRIL, "5210.00")
    for q in asked(person, APRIL):
        answer(person, APRIL, q, "Housing")
    for q in asked(person, APRIL, theme=True):
        answer(person, APRIL, q, "yes")
    for cut in (MAY, JUNE):
        month(person, cut)
        assert asked(person, cut) == asked(person, cut, theme=True) == []
        assert housing(person, cut, "2025-04") == 143000 + 521000
        assert theme(person, cut)["rows"] == 4 + CUTS.index(cut) - 2

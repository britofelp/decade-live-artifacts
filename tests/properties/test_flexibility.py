"""Flexibility.

The brief: "Plain-language corrections that don't fit an up-front schema (reclassify, restructure, ask for something new) are
absorbed and carried forward without being re-stated." (docs/00-case-brief.md, P3)

The four corrections are the brief's own examples. Each is typed once on the page, in March, and must still hold three
months later, when four more payments have arrived.
"""

import pytest

from tests.helpers.person import ref

CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31", "2026-06-30"]
MARCH, JUNE = CUTS[2], CUTS[5]


@pytest.fixture
def person(person):
    for c in CUTS:
        m = c[:7]
        person.pix(m + "-05", "Pix enviado Zeferino Quimby", "1500.00", doc="11122233344")
        person.pix(m + "-09", "Pix enviado Zeferino Quimby", "80.00", doc="11122233344")
        person.buy(m + "-11", "PETZ", "120.00", "5995")
        person.buy(m + "-12", "Clinica Bicho Feliz", "40.00", "742")
        person.buy(m + "-13", "Restaurante", "60.00", "5812")
    person.pix(
        "2026-01-15", "Pagamento IPTU PREFEITURA", "1200.01", kind="OUTROS", doc="44555666000177"
    )
    person.pix("2026-02-20", "Pix enviado ZORBLAT LTDA", "333.00", doc="11222333000144")
    person.pix(
        "2026-02-21",
        "Pix recebido ZORBLAT LTDA",
        "333.00",
        direction="CREDITO",
        doc="11222333000144",
    )
    for cut in CUTS[:3]:
        person.run(cut)
    return person


def three_months_later(person):
    for cut in CUTS[3:]:
        person.run(cut)
    typed = len(person.claude.requests)
    person.app.page(7, JUNE)
    assert len(person.claude.requests) == typed  # nothing was said again


def test_a_monthly_pix_to_a_person_is_rent(person):
    person.correct(
        MARCH,
        "the monthly 1500 pix to Zeferino Quimby is rent",
        lambda r: {
            "op": "reclassify",
            "ref": ref(r, "Person"),
            "label": "housing",
            "min_amount": "1000",
        },
    )
    assert person.figure(MARCH, "label:out:housing", "2026-03") == 150000
    three_months_later(person)
    for month in ("2026-02", "2026-04", "2026-05", "2026-06"):
        assert person.figure(JUNE, "label:out:housing", month) == 150000
        assert (
            person.figure(JUNE, "label:out:transfer_person", month) == 8000
        )  # the small one was never rent


def test_an_annual_tax_bill_is_spread_across_the_year(person):
    total = person.figure(MARCH, "out", "2026-01")
    person.correct(
        MARCH,
        "spread the IPTU over 12 months",
        lambda r: {"op": "spread", "ref": ref(r, "pagamento iptu"), "months": 12},
    )
    three_months_later(person)
    assert (
        total - person.figure(JUNE, "out", "2026-01") == 120001 - 10001
    )  # a month keeps its share, to the cent
    shares = [
        person.figure(JUNE, "out", c[:7]) - (150000 + 8000 + 12000 + 4000 + 6000)
        for c in CUTS
        if c[:7] != "2026-02"
    ]
    assert all(s in (10000, 10001) for s in shares)


def test_two_transactions_cancel_each_other_out(person):
    out, into = (person.figure(MARCH, s, "2026-02") for s in ("out", "in"))
    assert into == 33300
    person.correct(
        MARCH,
        "the two 333.00 Zorblat payments cancel out",
        lambda r: {
            "op": "cancel",
            "refs": [ref(r, "pix enviado zorblat"), ref(r, "pix recebido zorblat", "in")],
            "amount": "333.00",
        },
    )
    three_months_later(person)
    assert person.figure(JUNE, "out", "2026-02") == out - 33300
    assert person.figure(JUNE, "in", "2026-02") == 0


def test_the_dog_becomes_a_theme_and_grows_by_itself(person):
    person.correct(
        MARCH,
        "start tracking what I spend on the dog",
        {"op": "track", "theme": "dog", "words": ["petz"], "mcc": ["0742"]},
    )
    three_months_later(person)
    themes = [x for x in scopes(person.app.page(7, JUNE)) if x.startswith("theme:")]
    assert themes, "the page shows no theme"
    assert person.figure(JUNE, themes[0], "2026-06") == 16000  # a shop and a vet, in two categories
    assert person.figure(JUNE, themes[0], "2026-03") == 16000


def test_the_four_hold_together(person):
    """Given one after the other, none undoes another."""
    person.correct(
        MARCH,
        "the 1500 pix is rent",
        lambda r: {
            "op": "reclassify",
            "ref": ref(r, "Person"),
            "label": "housing",
            "min_amount": "1000",
        },
    )
    person.correct(
        MARCH,
        "spread the IPTU",
        lambda r: {"op": "spread", "ref": ref(r, "pagamento iptu"), "months": 12},
    )
    person.correct(
        MARCH,
        "the two 333.00 cancel out",
        lambda r: {
            "op": "cancel",
            "refs": [ref(r, "pix enviado zorblat"), ref(r, "pix recebido zorblat", "in")],
            "amount": "333.00",
        },
    )
    person.correct(
        MARCH, "track the dog", {"op": "track", "theme": "dog", "words": ["petz"], "mcc": ["0742"]}
    )
    three_months_later(person)
    assert person.app.page(7, JUNE)["changes"] == 4
    assert person.figure(JUNE, "label:out:housing", "2026-06") == 150000
    assert person.figure(JUNE, "in", "2026-02") == 0
    assert person.figure(JUNE, "out", "2026-06") in (190000, 190001)


def test_a_category_nobody_planned_for(person):
    person.correct(
        MARCH,
        "PETZ is pet care, a category of its own",
        lambda r: {"op": "reclassify", "ref": ref(r, "petz"), "label": "pet_care"},
    )
    three_months_later(person)
    assert person.figure(JUNE, "label:out:pet_care", "2026-06") == 12000


def test_nothing_changes_until_it_is_confirmed(person):
    before = person.figure(MARCH, "label:out:shopping", "2026-03")
    reply = person.say(
        MARCH,
        "PETZ is travel",
        lambda r: {"op": "reclassify", "ref": ref(r, "petz"), "label": "travel"},
    )
    assert reply["status"] == "proposed"
    assert person.figure(MARCH, "label:out:shopping", "2026-03") == before
    assert person.app.decide(7, reply["id"], reply["token"], False)["status"] == "discarded"
    assert person.app.page(7, MARCH)["changes"] == 0


def scopes(x):
    """Every figure of the page that can be opened."""
    if isinstance(x, dict):
        return ([x["scope"]] if isinstance(x.get("scope"), str) else []) + [
            s for v in x.values() for s in scopes(v)
        ]
    return [s for v in x for s in scopes(v)] if isinstance(x, list) else []

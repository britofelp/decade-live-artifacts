"""Determinism.

The brief: "Same input → same analysis, generally. More important: settled conclusions persist unless new data or a correction
contradicts them." (docs/00-case-brief.md, P2)
"""

import json

from tests.helpers.person import Claude, Person, ref

CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31", "2026-06-30"]
FILES = ("ledger.json", "analysis.json", "index.html")


def life(person, months=6):
    """Rent to a person, two shops and a restaurant, every month."""
    for c in CUTS[:months]:
        m = c[:7]
        person.pix(m + "-05", "Pix enviado Zeferino Quimby", "1500.00", doc="11122233344")
        person.pix(m + "-06", "Pix enviado ZORBLAT LTDA", "200.00", doc="11222333000144")
        person.pix(m + "-08", "Pix enviado QUUXMART LTDA", "90.10", doc="22333444000155")
        person.buy(m + "-09", "Restaurante", "55.55", "5812")


def month(person, cut):
    return [person.file(cut, f) for f in FILES]


def test_the_same_data_in_two_empty_folders_gives_the_same_files(tmp_path):
    made = []
    for name in ("one", "two"):
        p = Person(tmp_path / name)
        life(p)
        for cut in CUTS[:3]:
            p.run(cut)
        made.append(month(p, CUTS[2]))
        p.close()
    assert made[0] == made[1]


def test_running_a_month_again_changes_no_byte(person):
    life(person)
    person.run(CUTS[2])
    before = month(person, CUTS[2])
    person.run(CUTS[2])
    assert month(person, CUTS[2]) == before


def test_the_order_of_the_bank_s_rows_changes_no_figure(tmp_path):
    made = []
    for name in ("as sent", "reversed"):
        p = Person(tmp_path / name)
        life(p)
        if name == "reversed":
            p.account.reverse()
            p.card.reverse()
        p.run(CUTS[2])
        made.append((json.loads(p.file(CUTS[2], "ledger.json"))["months"], p.labels(CUTS[2])))
        p.close()
    assert made[0] == made[1]


def test_what_is_settled_stays_settled_when_claude_changes_its_mind(person):
    life(person)
    person.run(CUTS[1])
    settled = person.labels(CUTS[1])
    assert settled["a-1"] == "services"
    person.claude.other = "travel"  # from now on it would say something else about every payee
    person.pix("2026-03-20", "Pix enviado FRAMBOESA LTDA", "70.00", doc="33444555000166")
    person.run(CUTS[2])
    now = person.labels(CUTS[2])
    assert {k: now[k] for k in settled} == settled
    assert now["a-7"] == "services"  # a known payee, in the new month
    assert now["a-18"] == "travel"  # the new payee is the only one asked about


def test_a_closed_month_keeps_its_figures_when_months_are_added(person):
    life(person)
    person.run(CUTS[1])
    closed = json.loads(person.file(CUTS[1], "ledger.json"))["months"]
    for cut in CUTS[2:5]:
        person.run(cut)
    assert json.loads(person.file(CUTS[4], "ledger.json"))["months"][:2] == closed


def test_new_data_changes_the_month_it_belongs_to_and_no_other(person):
    life(person)
    person.run(CUTS[2])
    before = {
        m["month"]: m["outflow"] for m in json.loads(person.file(CUTS[2], "ledger.json"))["months"]
    }
    person.pix(
        "2026-03-30", "Pix enviado ZORBLAT LTDA", "10.00", doc="11222333000144"
    )  # the bank now shows one more payment
    person.run(CUTS[2])
    after = {
        m["month"]: m["outflow"] for m in json.loads(person.file(CUTS[2], "ledger.json"))["months"]
    }
    assert float(after.pop("2026-03")) - float(before.pop("2026-03")) == 10
    assert after == before


def test_a_correction_changes_what_it_names_and_nothing_else(person):
    life(person)
    person.run(CUTS[2])
    scopes = ("label:out:services", "label:out:restaurants", "out")
    before = [person.figure(CUTS[2], s, "2026-03") for s in scopes]
    person.correct(
        CUTS[2],
        "Zorblat is groceries",
        lambda r: {"op": "reclassify", "ref": ref(r, "pix enviado zorblat"), "label": "groceries"},
    )
    after = [person.figure(CUTS[2], s, "2026-03") for s in scopes]
    assert person.figure(CUTS[2], "label:out:groceries", "2026-03") == 20000
    assert after == [before[0] - 20000, before[1], before[2]]


def test_claude_never_sees_a_settled_payee_again(tmp_path):
    p = Person(tmp_path / "person", Claude({"zorblat": "shopping"}))
    life(p)
    for cut in CUTS:
        p.run(cut)
    assert len(p.claude.sorted) == len(set(p.claude.sorted)) == 2
    p.close()

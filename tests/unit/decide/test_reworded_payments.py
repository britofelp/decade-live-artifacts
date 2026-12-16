"""The bank rewords a payment without an id: ask, never guess. Invented rows, unrelated to any benchmark case."""

import pytest

from cashflow.decide import reworded


def row(month, day, cents, party="desc:old", **more):
    base = {
        "key": "acc|A|%s-%s-%s" % (party, month, day),
        "kind": "account",
        "date": "2026-%02d-%02d" % (month, day),
        "month": "2026-%02d" % month,
        "direction": "out",
        "cents": cents,
        "tx_type": "BOLETO",
        "dkey": "%s|BOLETO|out" % party,
        "label": "taxes_fees",
        "source": "rule",
    }
    base.update(more)
    if "tx_type" in more or "direction" in more:
        base["dkey"] = "%s|%s|%s" % (party, base["tx_type"], base["direction"])
    return base


PAID = [row(m, 10, 42000 + m) for m in (1, 2, 3)]
COR = {"id": 1, "cut": "2026-03-31", "kind": "reclassify"}
COR["params"] = {"party": "desc:old|out", "label": "education"}


def find(new, old=PAID, cor=COR, more=()):
    by = {e["key"]: 1 for e in old}
    return reworded.find(list(old) + list(new), [cor, *more], by)


def test_a_similar_payment_under_new_words_is_asked_about():
    got = find([row(4, 12, 42500, "desc:new")])
    assert [(a["party"], a["old"], a["correction"], a["label"]) for a in got] == [
        ("desc:new|out", "desc:old|out", 1, "education")
    ]
    assert find([row(4, 12, 42500, "desc:new"), row(5, 11, 42600, "desc:new")]) == got


@pytest.mark.parametrize(
    "new",
    [
        [row(4, 10, 42000, "desc:new", direction="in")],
        [row(4, 10, 42000, "desc:new", tx_type="PIX")],
        [row(4, 10, 42000, "desc:new", key="acc|B|1")],
        [row(4, 10, 42000, "desc:new", kind="card")],
        [row(4, 10, 45000, "desc:new")],
        [row(4, 10, 39000, "desc:new")],
        [row(4, 14, 42000, "desc:new")],
        [row(4, 6, 42000, "desc:new")],
        [row(5, 10, 42000, "desc:new")],
        [row(4, 10, 42000, "id:new")],
        [row(4, 10, 42000, "desc:new", label="education")],
        [row(2, 10, 900, "desc:new"), row(4, 10, 42000, "desc:new")],
        [row(4, 9, 42000), row(4, 10, 42000, "desc:new")],
        [row(4, 10, 42000, "desc:new"), row(4, 20, 42000, "desc:new")],
    ],
    ids=[
        "way",
        "type",
        "account",
        "card",
        "dearer",
        "cheaper",
        "later_day",
        "earlier_day",
        "month_between",
        "has_id",
        "same_label",
        "known_before",
        "old_still_there",
        "twice",
    ],
)
def test_a_near_miss_is_not(new):
    assert find(new) == []


@pytest.mark.parametrize(
    "old",
    [
        PAID[:2],
        [PAID[0], PAID[2]],
        PAID + [row(2, 20, 42000)],
        [row(1, 10, 20000), *PAID[1:]],
        [row(1, 25, 42000), *PAID[1:]],
    ],
    ids=["two_months", "a_gap", "twice_a_month", "other_amount", "other_day"],
)
def test_a_payment_that_was_not_regular_is_not(old):
    assert find([row(4, 10, 42000, "desc:new")], old) == []


def test_corrections_that_do_not_follow_the_payee_are_left_out():
    new = [row(4, 10, 42000, "desc:new")]
    only = dict(COR, params={"tx": [e["key"] for e in PAID], "label": "education"})
    assert find(new, cor=only) == []
    small = dict(COR, params=dict(COR["params"], max_cents=41000))
    assert find(new, cor=small) == []


def test_a_no_is_remembered_and_a_yes_joins_the_two_histories():
    new = [row(4, 10, 42000, "desc:new")]
    no = {"id": 2, "cut": "2026-04-30", "kind": "distinct"}
    no["params"] = {"party": "desc:new|out", "not_party": "desc:old|out"}
    assert find(new, more=[no]) == []
    yes = {"id": 2, "cut": "2026-04-30", "kind": "reclassify"}
    yes["params"] = {"party": "desc:new|out", "label": "education", "same_as": "desc:old|out"}
    rows = [*PAID, *new, row(5, 10, 42000, "desc:third")]
    by = dict({e["key"]: 1 for e in PAID}, **{new[0]["key"]: 2})
    assert [a["party"] for a in reworded.find(rows, [COR, yes], by)] == ["desc:third|out"]

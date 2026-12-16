"""The bank rewords a payment without an id: ask, never guess. Invented rows, unrelated to any benchmark case."""

import json

import pytest
from test_judgment import acc

from cashflow.decide import privacy as pv
from cashflow.decide import reworded
from cashflow.paths import under
from cashflow.web import server as ui
from cashflow.web import ui_data as ud

OLD, NEW = "ZARPOLIN ATELIE MENSALIDADE", "ATELIE ZARP PLANO 0042"
CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]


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
    ids="way type account card dearer cheaper later_day earlier_day month_between has_id same_label "
    "known_before old_still_there twice".split(),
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


@pytest.fixture
def page(env):
    with open(env.dir + "/accounts.json", encoding="utf-8") as f:
        data = json.load(f)
    for m in range(1, 6):
        name = OLD if m < 4 else NEW
        data[0]["transactions"].append(
            acc("zarp-%d" % m, "2026-%02d-08" % m, name, "381.40", "BOLETO")
        )
    env.write("accounts", data)
    for c in CUTS:
        env.cut(c)
    app = ui.App(under(env.root), "/nonexistent", env.dir)
    yield app
    for v in app.views.values():
        v.conn.close()
    pv.load_holder(None)


def label(app, n, cut):
    d = app.page(7, cut) and app.views[(7, cut)]
    return next(e for e in d.rows if e["key"].endswith("|zarp-%d" % n))["label"]


def correct(app):
    app.page(7, CUTS[2])
    v = app.views[(7, CUTS[2])]
    e = next(e for e in v.rows if e["key"].endswith("|zarp-3"))
    store, _ = app._view(app._user(7), CUTS[2])
    ud.dec.add_correction(store, CUTS[2], "reclassify", {"party": e["party"], "label": "education"}, "x")
    store.close()
    for old in app.views.values():
        old.conn.close()
    app.views.clear()


def same(app, cut):
    return [q for q in app.page(7, cut)["questions"]["open"] if q.get("same")]


@pytest.mark.parametrize("said", ["yes", "no"])
def test_the_page_asks_and_the_answer_holds(page, said):
    before = label(page, 4, CUTS[3])
    assert same(page, CUTS[3]) == []
    correct(page)
    assert (label(page, 3, CUTS[2]), same(page, CUTS[2])) == ("education", [])
    (q,) = same(page, CUTS[3])
    assert label(page, 4, CUTS[3]) == "unknown" and "educação" in q["title"].lower() + q["why"].lower()
    assert len([x for x in page.page(7, CUTS[3])["questions"]["open"] if x["scope"] == q["scope"]]) == 1
    with pytest.raises(ud.Refused):
        page.answer(7, CUTS[3], q["ref"], "talvez")
    assert page.answer(7, CUTS[3], q["ref"], said)["status"] == "applied"
    for n, cut in ((4, CUTS[3]), (4, CUTS[4]), (5, CUTS[4])):
        assert label(page, n, cut) == ("education" if said == "yes" else before)
        assert same(page, cut) == []
    assert label(page, 3, CUTS[4]) == "education"

"""The page asks about a reworded payment, and the answer holds."""

from __future__ import annotations

import json

import pytest
from tests.helpers.world import acc

from cashflow.decide import privacy as pv
from cashflow.paths import under
from cashflow.web import server as ui
from cashflow.web import ui_data as ud

OLD, NEW = "ZARPOLIN ATELIE MENSALIDADE", "ATELIE ZARP PLANO 0042"
CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]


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
    ud.dec.add_correction(
        store, CUTS[2], "reclassify", {"party": e["party"], "label": "education"}, "x"
    )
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
    assert (
        label(page, 4, CUTS[3]) == "unknown" and "educação" in q["title"].lower() + q["why"].lower()
    )
    assert (
        len([x for x in page.page(7, CUTS[3])["questions"]["open"] if x["scope"] == q["scope"]])
        == 1
    )
    with pytest.raises(ud.Refused):
        page.answer(7, CUTS[3], q["ref"], "talvez")
    assert page.answer(7, CUTS[3], q["ref"], said)["status"] == "applied"
    for n, cut in ((4, CUTS[3]), (4, CUTS[4]), (5, CUTS[4])):
        assert label(page, n, cut) == ("education" if said == "yes" else before)
        assert same(page, cut) == []
    assert label(page, 3, CUTS[4]) == "education"

"""A payee is one payee however it was paid: what is called one-off, ranked or named must agree on that."""

import glob
import os
import sqlite3
from contextlib import closing
from unittest import mock

import pytest

from cashflow.analyse import oneoff, report
from cashflow.chat import helping
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.paths import under
from cashflow.web import ui_data as ud
from tests.helpers import conversation as tc
from tests.helpers import question_page as tq
from tests.helpers.builders import ROOT, quiet_main
from tests.helpers.world import CUTS, acc

DATA = os.environ.get("BENCHMARK_DATA") or os.path.join(ROOT, "data", "openfinance")
MOVER, MASON = "12121212000144", "55444333000122"
BASE = tq.export


def export():
    """A mover paid by PIX in February and, under another description, by TED in April; a mason paid
    once; and the same words with another bank id, which is somebody else."""
    tx, cards = BASE()
    tx += [
        acc("move-1", "2026-02-11", "Pix enviado MUDANCAX LTDA", "3100.00", cp=MOVER),
        acc("move-2", "2026-04-15", "Ted enviada MUDANCAX", "3300.00", "TED", cp=MOVER),
        acc("wall", "2026-04-16", "Pix enviado PEDREIRAX LTDA", "3500.00", cp=MASON),
        acc("wall-2", "2026-03-16", "Ted enviada PEDREIRAX LTDA", "3400.00", "TED", cp="99888777000155"),
    ]  # fmt: skip
    return tx, cards


@pytest.fixture(scope="module")
def world():
    with mock.patch.object(tc, "export", export):
        c = tc.Chat()
        c.setUp()
    yield c
    c.tearDown()


@pytest.fixture
def v(world):
    world.app.page(7, CUTS[4])
    return world.app.views[(7, CUTS[4])]


def wrong(rows, once):
    """The rows called one-off whose payee has a payment out that counts in another month."""
    months = {}
    for e in rows:
        if e["direction"] == "out" and e["label"] not in jd.INTERNAL:
            months.setdefault(jd.party_key(e["dkey"]), set()).add(e["month"])
    return [
        e["key"]
        for e in rows
        if e["key"] in once
        and not e["dkey"].startswith(("row:", "label:"))
        and months.get(jd.party_key(e["dkey"]), set()) - {e["month"]}
    ]


def test_a_payee_paid_in_two_ways_in_two_months_is_not_one_off(v):
    once = {(e["cents"], e["month"]) for e, _, _ in v.parts_of("one")}
    assert (330000, "2026-04") not in once and (310000, "2026-02") not in once
    assert {(350000, "2026-04"), (340000, "2026-03")} <= once  # two ids: never joined by name


@pytest.mark.parametrize("cut", CUTS)
def test_no_one_off_payment_has_a_payee_paid_in_another_month(world, cut):
    world.app.page(7, cut)
    v = world.app.views[(7, cut)]
    assert wrong(v.live, v.once) == []


def mover(v):
    """The two payments to the mover: one payee, two decision keys and two descriptions."""
    party = jd.party_key("id:%s|TED|out" % pv.short_hash(MOVER))
    got = [e for e in v.live if jd.party_key(e["dkey"]) == party]
    assert len({e["dkey"] for e in got}) == len(got) == 2
    return got


def test_a_payee_with_one_bank_id_is_one_group_of_a_view(v):
    got = mover(v)
    by_pix = mock.patch.dict(got[0], name="pix enviado mudancax ltda")
    by_ted = mock.patch.dict(got[1], name="ted enviada mudancax")
    with by_pix, by_ted:
        p = {"title": "x", "direction": "out", "group_by": "payee", "measure": "sum"}
        found = [g for g in v.view(p)["groups"] if "mudancax" in g["group"]]
    assert [(g["value"], g["rows"]) for g in found] == [("6400.00", 2)]


def test_the_largest_payee_of_a_category_counts_every_way_it_was_paid(v):
    got = mover(v)
    parts = [x for x in v.parts if x[0]["direction"] == "in" or x[0] in got]
    services = [mock.patch.dict(e, label="services") for e in got]
    with services[0], services[1], mock.patch.object(v, "parts", parts):
        said = " ".join(i["text"] for i in ud.insights(v))
    assert "responde por 100,0% dessa categoria" in said


def test_an_example_of_a_single_payment_is_a_payee_paid_once(v):
    by = {}
    for e in v.live:
        by.setdefault(jd.party_key(e["dkey"]), []).append(e)
    found = helping._payee(v, lambda es: len(es) == 1)
    assert found and len(by[jd.party_key(found[1]["dkey"])]) == 1


def test_a_payment_exactly_at_the_line_is_one_off(v):
    """The line is 5% of an average month. The mason is paid once, 3,500.00."""
    live = [e for e in v.live if e["key"].endswith("|wall")]
    for average, want in ((7_000_000, "one"), (7_000_020, "var")):
        with mock.patch.object(oneoff, "average", return_value=average):
            got = oneoff.split(v.conn, live, v.parts, [CUTS[3][:7]], CUTS[4][:7])
        assert [got.bucket[e["key"]] for e in live] == [want]


@pytest.mark.slow
@pytest.mark.parametrize("user", (1, 2, 3))
def test_no_wrong_one_off_in_any_month_of_the_provided_users(user, tmp_path):
    """Rules only, no model: what is checked is who was paid, not the category."""
    if not glob.glob(os.path.join(DATA, "openfinance-%d" % user)):
        if os.environ.get("CI") and os.path.isdir(os.path.dirname(DATA)):
            pytest.fail("the exports are in the repository but not where this test looks")
        pytest.skip("NOT CHECKED, the provided exports are missing: set BENCHMARK_DATA")
    args = ["--user", str(user), "--all-cuts", "--data-root", DATA, "--runs-root", str(tmp_path)]
    assert quiet_main(args)[0] == 0
    with closing(sqlite3.connect(under(str(tmp_path)).work(user))) as store:
        cuts = ud.cuts_of(store)
        assert len(cuts) >= 12
        for cut in cuts:
            with closing(ud.as_of(store, cut)) as conn:
                rows = report._at(conn, cut, "U%d" % user)[1]
                assert wrong(rows, oneoff.keys(conn, rows, (), (), cut)) == [], cut

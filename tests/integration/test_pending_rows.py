"""Pending card rows are in no total, and the page and the analysis say how many and how much. Invented data."""

import contextlib
import os

from cashflow.analyse import leftout, report
from cashflow.paths import under
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers.world import CUTS, card, export


def waiting(tid, day, amount):
    return dict(card(tid, day, "Padoca", "5462", amount), billPostDate="0001-01-01")


def build(env, through):
    tx, cards = export()
    cards += [waiting("w-1", "2026-01-20", "1000.00"), waiting("w-2", "2026-05-29", "234.50")]
    env.write("accounts", [{"id": "A", "transactions": tx}])
    env.write("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])
    for c in CUTS[:through]:
        env.cut(c)


def said(env, cut, lang):
    v = ud.View(env.db(), "U7", cut)
    with texts.use(lang):
        return leftout.sentences(v.conn, cut), ud.page(v)["pending"]


def test_the_count_the_amount_and_how_long(env):
    build(env, 5)
    s, page = said(env, CUTS[4], "en")
    assert page == " ".join(s)
    assert s[0].startswith("2 card payments worth R$1,234.50")
    assert s[1].startswith("1 of them, worth R$1,000.00, was already pending in an earlier month")
    assert "2026" in s[1]
    s, _ = said(env, CUTS[0], "en")
    assert len(s) == 1
    assert "1 card payment worth R$1,000.00" in s[0]
    assert "1.234,50" in said(env, CUTS[4], "pt")[0][0]


def test_nothing_pending_says_nothing(env):
    env.cut(CUTS[0])
    assert said(env, CUTS[0], "en") == ([], "")


def test_it_is_in_the_analysis_and_in_no_total(env):
    build(env, 5)
    with contextlib.closing(env.db()) as c:
        r, s = report.compute(c, "U7", 7, CUTS[4], os.path.join(under(env.root).output(7)))
        assert (
            c.execute(
                "SELECT COUNT(*) FROM ledger_entries WHERE counted=1 AND status='pending'"
            ).fetchone()[0]
            == 0
        )
    assert "1,234.50" in s["pending"][2]

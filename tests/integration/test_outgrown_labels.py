"""A label judged on little, and now covering a lot, is flagged and never changed. Invented data."""

import json
import os

import pytest

from cashflow.analyse import unsure
from cashflow.decide import decisions as dec
from cashflow.paths import under
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers.guesses import LAST, Guessed, row
from tests.helpers.world import CUTS, acc

GROWS, JUMPS, TURNS, QUIET = "50000000000055", "60000000000066", "70000000000077", "80000000000088"


def export():
    tx = [acc("grow-0", "2026-01-08", "Pix enviado SPROINGO LTDA", "20.00", cp=GROWS),
          acc("grow-3", "2026-04-08", "Pix enviado SPROINGO LTDA", "8000.00", cp=GROWS),
          acc("turn-back", "2026-03-09", "Pix recebido TWIRLEX LTDA", "7000.00", direction="CREDITO", cp=TURNS)]  # fmt: skip
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [
            acc(
                "base-%d" % n,
                m + "-06",
                "Pix enviado ZORBLAT PAGAMENTOS LTDA",
                "9000.00",
                cp="11222333000144",
            ),
            acc(
                "jump-%d" % n,
                m + "-07",
                "Pix enviado LEAPCO LTDA",
                "1000.00" if n == 0 else "5000.00",
                cp=JUMPS,
            ),
            acc("turn-%d" % n, m + "-08", "Pix enviado TWIRLEX LTDA", "2000.00", cp=TURNS),
            acc("quiet-%d" % n, m + "-09", "Pix enviado HUMDRUM LTDA", "3.00", cp=QUIET),
        ]
    return tx


@pytest.fixture
def w(tmp_path):
    w = Guessed().build(tmp_path / "w")
    w.write("accounts", [{"id": "A", "transactions": export()}])
    with open(w.fx, "w", encoding="utf-8") as f:
        json.dump({"default": "shopping", "default_in": "refund_cashback"}, f)
    assert w.main("--all-cuts")[0] == 0
    yield w
    w.close()


def found(w, cut):
    v = w.view(cut)
    by = {
        row(v, t)["dkey"]: t
        for t in ("grow-0", "jump-0", "turn-0", "quiet-0")
        if any(e["key"].endswith("|" + t) for e in v.rows)
    }
    return {by.get(k, k): why for k, why in unsure.outgrown(v.conn, v.rows, cut).items()}


def test_each_reason_is_found_only_once_it_is_true(w):
    assert found(w, CUTS[0]) == {}
    assert found(w, CUTS[2]) == {"turn-0": ["direction"]}
    assert found(w, LAST) == {"grow-0": ["grew"], "jump-0": ["amount"], "turn-0": ["direction"]}


def test_the_label_stays_in_force_and_is_not_counted_as_unexplained(w):
    v = w.view()
    e = row(v, "grow-3")
    assert e["label"] == "shopping"
    assert "likely" not in e
    assert ud.unexplained(v)["guessed"] == 0


def asked(w, cut=LAST):
    with texts.use("en"):
        return [q for q in ud.questions(w.view(cut))["open"] if q.get("review")]


def test_it_is_an_open_question_whose_first_answer_keeps_the_label(w):
    qs = asked(w)
    assert len(qs) == 3
    assert {q["likely"] for q in qs} == {"Shopping"}
    grow = next(q for q in qs if "8,020" in q["title"])
    assert "Jan 2026" in grow["why"] or "January 2026" in grow["why"]


@pytest.mark.parametrize("text, label", [("Shopping", "shopping"), ("Health", "health")])
def test_an_answer_covers_every_payment_and_closes_the_question(w, text, label):
    v = w.view()
    with texts.use("en"):
        assert ud.answer(w.db(), v, ud.ref("review:" + row(v, "grow-0")["dkey"]), text) == (
            label,
            False,
        )
    v = w.view()
    assert row(v, "grow-0")["label"] == row(v, "grow-3")["label"] == label
    assert len(asked(w)) == 2


def test_the_run_changes_no_decision(w):
    c = w.db()
    n = c.execute("SELECT COUNT(*) FROM decisions").fetchone()[0]
    v = w.view()
    unsure.outgrown(v.conn, v.rows, LAST)
    assert c.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == n
    assert dec.active(c, row(v, "grow-0")["dkey"], LAST)["source"] != "user"


def test_the_analysis_lists_it(w):
    import contextlib

    from cashflow.analyse import report

    with contextlib.closing(w.db()) as c:
        r, s = report.compute(c, "U7", 7, LAST, os.path.join(under(w.root).output(7)))
    text = report.render(r, s, {k: (x[2], "code", None) for k, x in s.items()}, "U7", LAST)[0]
    assert "Labels to look at again" in text
    assert "8,020.00" in text

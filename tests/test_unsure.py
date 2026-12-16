"""Large guesses of the model are shown as guesses. Invented payees and amounts."""

import contextlib
import json
import os
import re

import pytest

from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.analyse import metrics
from cashflow.analyse import report
from cashflow.paths import under
from cashflow.web import texts
from cashflow.web import ui_data as ud
from cashflow.analyse import unsure
from cashflow.ingest.ledger import build
from test_judgment import CUTS, World, acc, card

CAR, BOSS, SMALL, BROKER = "10000000000011", "20000000000022", "30000000000033", "40000000000044"
LAST = CUTS[4]


def export():
    tx = []
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [
            acc("pay-%d" % n, m + "-05", "Salario GRUNTCO LTDA", "9000.00", "FOLHA_PAGAMENTO", "CREDITO", BOSS),
            acc("food-%d" % n, m + "-06", "Pix enviado ZORBLAT PAGAMENTOS LTDA", "5000.00", cp="11222333000144"),
            acc("tiny-%d" % n, m + "-07", "Pix enviado WIBBLE PAGAMENTOS LTDA", "3.00", cp=SMALL),
        ]
    tx += [
        acc("car-0", "2026-01-12", "Pix enviado VROOMEX LTDA", "4000.00", cp=CAR),
        acc("back-0", "2026-02-12", "Pix enviado GRUNTCO LTDA", "6000.00", cp=BOSS),
        acc("fund-0", "2026-02-13", "Pix enviado STONKO LTDA", "7000.00", cp=BROKER),
        acc("car-1", "2026-04-12", "Pix enviado VROOMEX LTDA", "2500.00", cp=CAR),
    ]
    return tx, [card("mk-1", "2026-02-09", "Mercado", "5411")]


GUESSES = {
    "default": "shopping",
    "labels": {
        "pix enviado vroomex ltda": "transport",
        "pix enviado gruntco ltda": "services",
        "pix enviado wibble pagamentos ltda": "health",
        "pix enviado stonko ltda": "investment_move",
    },
    "medium": [
        "pix enviado vroomex ltda",
        "pix enviado gruntco ltda",
        "pix enviado wibble pagamentos ltda",
        "pix enviado stonko ltda",
    ],
}


class Guessed(World):
    def build(self, root):
        super().build(root)
        tx, cards = export()
        self.write("accounts", [{"id": "A", "transactions": tx}])
        self.write("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])
        self.fx = os.path.join(self.root, "guesses.json")
        with open(self.fx, "w", encoding="utf-8") as f:
            json.dump(GUESSES, f)
        return self

    def main(self, *a, model=None):
        return super().main(*a, model=model or "fake:" + self.fx)

    def view(self, cut=LAST):
        return ud.View(self.db(), "U7", cut)


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    w = Guessed().build(tmp_path_factory.mktemp("guessed") / "w")
    rc, out = w.main("--all-cuts")
    assert rc == 0, out
    yield w
    w.close()


@pytest.fixture
def mine(tmp_path):
    """A world of its own, for the tests that answer."""
    w = Guessed().build(tmp_path / "w")
    assert w.main("--all-cuts")[0] == 0
    yield w
    w.close()


def row(v, tid):
    return next(e for e in v.rows if e["key"].endswith("|" + tid))


def test_the_rule_is_the_one_off_line_set_in_advance():
    from cashflow.analyse import oneoff

    assert unsure.LARGE is oneoff.ONE_OFF


def test_a_large_medium_guess_is_not_confirmed_and_its_decision_is_unchanged(made):
    v = made.view()
    e = row(v, "car-0")
    assert (e["label"], e["likely"]) == ("not_confirmed", "transport")
    d = dec.active(v.conn, e["dkey"], LAST)
    assert (d["id"], d["label"], d["confidence"]) == (e["decision"], "transport", "medium")


def test_a_small_guess_and_a_sure_label_keep_their_category(made):
    v = made.view()
    assert row(v, "tiny-0")["label"] == "health"
    assert row(v, "food-0")["label"] == "shopping"
    assert "likely" not in row(v, "food-0")


def test_a_guessed_internal_move_stays_out_of_spending_but_is_not_confirmed(made):
    v = made.view()
    e = row(v, "fund-0")
    assert (e["label"], e["likely"]) == ("move_not_confirmed", "investment_move")
    assert "move_not_confirmed" in jd.INTERNAL
    assert e["key"] not in {x["key"] for x, _, _ in v.parts}


def test_the_model_is_never_offered_the_new_labels():
    assert "not_confirmed" not in jd.SYSTEM
    assert not {"not_confirmed", "move_not_confirmed"} & set(jd.CATEGORIES)


def test_totals_do_not_move_and_the_share_counts_it(made):
    v = made.view()
    assert sum(v.series("out").values()) == 100 * (25000 + 15 + 4000 + 2500 + 6000 + 50)
    u = ud.unexplained(v)
    assert u["guessed"] * u["total"] == pytest.approx(100 * (6500 + 6000 + 7000))
    assert u["both"] == pytest.approx(u["unknown"] + u["people"] + u["guessed"])


def test_it_never_leads_a_category(made):
    v = made.view()
    names = {c["label"] for c in v.an["categories"]}
    assert "transport" not in names
    assert "services" not in names
    with texts.use("en"):
        x = next(i for i in ud.recurring(v)["items"] if i["scope"].endswith("not_confirmed"))
        assert x["open"]
        largest = [i for i in ud.insights(v) if i["scope"] and i["scope"].startswith("label:out:")]
    assert not [i for i in largest if "Transport" in i["title"] or "Services" in i["title"]]


def test_each_one_raises_a_question_with_the_likely_label_first(made):
    v = made.view()
    with texts.use("en"):
        asked = [q for q in ud.questions(v)["open"] if q.get("likely")]
        assert [q["likely"] for q in asked] == ["Investments in and out", "Transport", "Services"]
        boss = asked[2]
    assert "also" in boss["why"]
    assert "Salary" in boss["why"]
    assert "R$45,000.00" in boss["why"]
    assert "also" not in asked[1]["why"].split("sure")[0]


def answer(w, tid, text, cut=LAST):
    c = w.db()
    v = ud.View(c, "U7", cut)
    with texts.use("en"):
        return ud.answer(c, v, ud.ref(row(v, tid)["party"]), text)


def test_yes_settles_it_in_every_later_month(mine):
    assert answer(mine, "car-0", "Transport", CUTS[1]) == ("transport", False)
    v = mine.view(CUTS[1])
    assert row(v, "car-0")["label"] == "transport"
    v = mine.view()
    assert row(v, "car-0")["label"] == row(v, "car-1")["label"] == "transport"
    assert mine.view(CUTS[0]).rows[0] is not None
    assert row(mine.view(CUTS[0]), "car-0")["label"] == "not_confirmed"


def test_another_answer_wins_too(mine):
    answer(mine, "back-0", "Loans and financing")
    assert row(mine.view(), "back-0")["label"] == "loan_payment"


def test_a_guess_is_no_flip_when_it_becomes_large(made):
    with open(os.path.join(under(made.root).output(7), "metrics.json"), encoding="utf-8") as f:
        assert not [x for m in json.load(f)["flips"] for x in m["flips"] + m["changed_with_new_rows_on_key"]]
    a = {"cut": "1", "rows": [{"row": "r", "key": "k", "label": "transport", "source": "m", "decision": 1}]}
    b = {"cut": "2", "rows": [dict(a["rows"][0], label="not_confirmed", likely="transport")]}
    assert metrics.flips(a, b)["flips"] == []


def test_a_view_by_category_shows_it_apart_and_says_so(made):
    v = made.view()
    p = {"title": "t", "group_by": "category", "measure": "sum", "direction": "out"}
    assert "not_confirmed" in {g["group"] for g in v.view(p)["groups"]}
    with texts.use("en"):
        (note,) = ud.notes(v, dict(p, labels=["transport"]), ())
    assert "R$6,500.00" in note
    assert "Transport" in note


def test_the_chat_says_what_is_likely_but_not_confirmed(made):
    from cashflow.chat import picture
    from cashflow.chat import questions

    v = made.view()
    view = {"title": "x", "direction": "out", "group_by": "month", "measure": "sum", "labels": ["transport"]}
    plan = {"view": view, "facts": ["total"], "month": None, "ahead": 12}
    with texts.use("en"):
        known, _, lim, _, _, _ = questions.facts(v, plan, {})
        assert any("R$6,500.00" in x for x in lim)
        assert known["likely_but_not_confirmed"] == {"sum_of_period": "6500.00"}
        gap = picture.unexplained(v, v.label)
    assert gap.known["largest_not_confirmed"][0]["likely"] == "Investments in and out"


def test_the_report_shows_it_apart_with_the_command_to_confirm(made):
    with contextlib.closing(made.db()) as c:
        r, s = report.compute(c, "U7", 7, LAST, os.path.join(under(made.root).output(7)))
    text = report.render(r, s, {k: (x[2], "code", None) for k, x in s.items()}, "U7", LAST)[0]
    part = text.split("## Not confirmed")[1].split("\n## ")[0]
    assert re.search(r"transport \| out \| 2 \| 6,500\.00", part)
    assert "also" in part
    assert "--label transport" in text
    out = text.split("## Outflow by category")[1].split("\n## ")[0]
    assert "| transport |" not in out


def test_an_answer_about_open_rows_covers_the_guess_on_the_command_line(mine):
    c = mine.db()
    build(c, LAST)
    key = row(mine.view(), "car-0")["dkey"]
    assert mine.main("--cut", LAST, "--correct", "reclassify", "--key", key, "--label", "transport")[0] == 0
    assert row(mine.view(), "car-1")["label"] == "transport"

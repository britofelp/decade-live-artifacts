"""The report's rules: numbers in prose, instalment plans, loans that join, and sentences people can read."""

from __future__ import annotations

import json

import pytest
from tests.helpers.prose import (
    conn,  # noqa: F401 - fixtures
)

from cashflow.analyse import report
from cashflow.util import echoes

FACTS = {"outflow": "1234.56", "months": 13, "share_pct": "8.0", "last_month": "2026-08"}
SIGNED = {"net": "-17874.50", "month": "2026-08", "n": 4}


@pytest.mark.parametrize(
    "facts, text, ok",
    [
        (FACTS, "Outflow was R$1,234.56 over 13 months to 2026-08 (8.0%).", True),
        (FACTS, "No numbers at all.", True),
        (FACTS, "Outflow was about R$1,235 over 13 months.", False),
        (FACTS, "Outflow was R$1234.56, roughly 95 a day.", False),
        # numbers keep their sign
        (SIGNED, "Net was R$-17874.50 in 2026-08 over 4 months.", True),
        (SIGNED, "Net was -R$17,874.50.", True),
        (SIGNED, "Net was R$17874.50.", False),
        (SIGNED, "There were -4 months.", False),
        (SIGNED, "In 2026-09 net fell.", False),
    ],
)
def test_numbers_in_prose_must_be_facts(facts, text, ok):
    assert bool(report.numbers_ok(text, facts)) is ok


@pytest.mark.parametrize(
    "facts, ok",
    [
        ({"label": "transfer_person", "m": "2026-08", "v": "12.30", "n": 3}, True),
        ({"payee": "Pix enviado ZORBLAT"}, False),
        ({"top": [{"label": "Person A"}]}, False),
    ],
)
def test_facts_refuse_free_text(facts, ok):
    assert bool(report._facts_ok(facts)) is ok


def plan_rows(spec):
    rows, inst = [], {}
    for i, (dkey, cents, n, total, day, month) in enumerate(spec):
        key = "card|c|%d" % i
        rows.append({"key": key, "dkey": dkey, "cents": cents, "direction": "out", "month": month})
        inst[key] = (n, total, day)
    return rows, inst


def tops(spec, months=("2026-08", "2026-07")):
    return sorted((e["dkey"], i, t) for i, t, e in report.open_plans(*plan_rows(spec), months))


def test_a_whole_plan_on_one_bill_is_closed():
    spent, inst = plan_rows([("k1", 5000, n, 4, "2026-07-03", "2026-08") for n in (1, 2, 3, 4)])
    assert report.open_plans(spent, inst, ("2026-08", "2026-07")) == []


def test_a_plan_split_by_cents_is_one_plan():
    spent, inst = plan_rows(
        [
            ("k1", 10050, 1, 6, "2026-06-10", "2026-07"),
            ("k1", 10045, 2, 6, "2026-06-10", "2026-08"),
            ("k2", 2000, 1, 3, "2026-08-01", "2026-08"),
            ("k2", 9000, 1, 3, "2026-08-01", "2026-08"),
        ]
    )
    plans = report.open_plans(spent, inst, ("2026-08", "2026-07"))
    assert sorted((e["dkey"], i, t, e["cents"]) for i, t, e in plans) == [
        ("k1", 2, 6, 10045),
        ("k2", 1, 3, 2000),
        ("k2", 1, 3, 9000),
    ]
    spent, inst = plan_rows(
        [("k1", 10050, 1, 6, "2026-06-10", "2026-07"), ("k1", 10045, 6, 6, "2026-06-10", "2026-07")]
    )
    assert report.open_plans(spent, inst, ("2026-08", "2026-07")) == []


def test_instalments_dated_a_month_apart_are_one_plan():
    dated = [
        ("k1", 9916, 1, 12, "2026-05-05", "2026-05"),
        ("k1", 9920, 2, 12, "2026-05-11", "2026-05"),
        ("k1", 9916, 3, 12, "2026-06-11", "2026-06"),
        ("k1", 9916, 4, 12, "2026-07-11", "2026-07"),
        ("k1", 9916, 5, 12, "2026-08-11", "2026-08"),
    ]
    assert tops(dated) == [("k1", 5, 12)]
    assert tops(dated[:2], ("2026-05", "2026-04")) == [("k1", 2, 12)]
    last = [
        ("k1", 9916, 11, 12, "2026-07-11", "2026-07"),
        ("k1", 9916, 12, 12, "2026-08-11", "2026-08"),
    ]
    assert tops(last) == []  # the plan ended, so its earlier instalment is not open either


@pytest.mark.parametrize(
    "other",
    [
        pytest.param(
            ("k1", 9916, 1, 12, "2026-08-11", "2026-08"), id="a second purchase a month later"
        ),
        pytest.param(("k1", 9916, 3, 12, "2026-08-11", "2026-08"), id="numbers do not follow"),
        pytest.param(("k1", 5000, 2, 12, "2026-08-11", "2026-08"), id="another amount"),
        pytest.param(("k1", 9916, 2, 10, "2026-08-11", "2026-08"), id="another length"),
        pytest.param(("k2", 9916, 2, 12, "2026-08-11", "2026-08"), id="another payee"),
        pytest.param(("k1", 9916, 2, 12, "2026-08-25", "2026-08"), id="too far apart"),
    ],
)
def test_separate_plans_stay_separate(other):
    assert len(tops([("k1", 9916, 1, 12, "2026-07-11", "2026-07"), other])) == 2


def test_overlapping_plans_of_one_amount_stay_separate():
    # two plans, each with its own purchase date on every instalment
    own_date = [
        ("k1", 100, n, 6, d, m)
        for d, first in (("2026-06-01", 6), ("2026-07-01", 7))
        for n, m in ((i + 1, "2026-%02d" % (first + i)) for i in range(9 - first))
    ]
    assert tops(own_date) == [("k1", 2, 6), ("k1", 3, 6)]
    # two plans of the same amount, every instalment dated on its own, ten days apart
    ten_days_apart = [
        ("k1", 100, n, 6, "2026-%02d-%s" % (5 + n, day), "2026-%02d" % (5 + n))
        for day in ("01", "11")
        for n in (1, 2, 3)
    ]
    assert tops(ten_days_apart) == [("k1", 3, 6), ("k1", 3, 6)]


def test_each_run_is_compared_with_the_report_on_shared_rows(tmp_path):
    for n, labels in ((1, {"a": "x", "b": "y", "z": "x"}), (2, {"a": "x", "b": "x"})):
        p = tmp_path / ("run-%d" % n) / "cut-C"
        p.mkdir(parents=True)
        (p / "analysis.json").write_text(
            json.dumps({"rows": [{"row": k, "label": v, "cents": 100} for k, v in labels.items()]}),
            encoding="utf-8",
        )
    rows = [
        {"key": "a", "label": "x"},
        {"key": "b", "label": "x"},
        {"key": "only-here", "label": "x"},
    ]
    assert report.cold_vs_report(str(tmp_path / "result.json"), "C", rows) == [
        (1, 1, 2, 100, 200),
        (2, 0, 2, 0, 200),
    ]


def loan_row(month, cents):
    return {"month": month, "cents": cents, "label": "loan_payment"}


def loans(*cents):
    g = {
        "loan-%d" % i: [loan_row(m, c) for m in ("2026-06", "2026-07")] for i, c in enumerate(cents)
    }
    g["loan_release"] = [loan_row("2026-08", 10000)]
    return g


def test_one_match_joins():
    g = loans(10100, 50000)
    report.join_loan_releases(g)
    assert {k: len(v) for k, v in g.items()} == {"loan-0": 3, "loan-1": 2}


def test_two_candidates_do_not_join():
    g = loans(10100, 9950)
    report.join_loan_releases(g)
    assert {k: len(v) for k, v in g.items()} == {"loan-0": 2, "loan-1": 2, "loan_release": 1}


def test_a_month_the_loan_already_has_does_not_join():
    g = loans(10000)
    g["loan_release"] = [loan_row("2026-07", 10000)]
    report.join_loan_releases(g)
    assert {k: len(v) for k, v in g.items()} == {"loan-0": 2, "loan_release": 1}


def payee_row(dkey, name, cents, month="2026-08", decision=7, label="unknown"):
    return {
        "key": "acc|%s|%d" % (dkey, cents),
        "dkey": dkey,
        "name": name,
        "cents": cents,
        "month": month,
        "label": label,
        "decision": decision,
    }


def test_largest_first_and_a_hidden_name_gives_no_key():
    rows = [
        payee_row("id:aa|PIX|in", "Business A (name withheld)", 500, "2026-07"),
        payee_row("id:aa|PIX|in", "pix", 600),
        payee_row("id:bb|PIX|out", "pix zorblat ltda", 300, decision=8),
        payee_row("id:cc|PIX|out", "Person B", 200, decision=9),
        payee_row("id:dd|PIX|out", "pix", 100),
        payee_row("id:ee|PIX|out", "pix zorblat ltda", 9999, label="services"),
    ]
    got = [(name, len(g), how) for name, g, how in report.top_unknown(rows)]
    assert got == [
        ("Business A (name withheld)", 2, ("2026-07", 7)),
        ("pix zorblat ltda", 1, "id:bb|PIX|out"),
        ("Person B", 1, ("2026-08", 9)),
        ("pix", 1, ("2026-08", 7)),
    ]
    assert len(report.top_unknown(rows, 2)) == 2


@pytest.mark.parametrize("raw, want", [
    ("a net of R$-388319.65 here", "a net of -R$388,319.65 here"), ("-1234.50", "-1,234.50"), ("12.34", "12.34"),
    ("1234.5", "1234.5"), ("2026-08", "2026-08"), ("99999.12%", "99999.12%"), ("R$1,234.56", "R$1,234.56"),
])  # fmt: skip
def test_readable(raw, want):
    assert report.readable(raw) == want


@pytest.mark.parametrize(
    "text",
    [
        "Over 13 months (2025-08 to 2026-08) it was 5.00.",
        "travel at R$10.00 (29.0%)",
        "R$10.00 (10.0%)",
    ],
)
def test_ordinary_brackets_are_fine(text):
    assert not echoes(text)

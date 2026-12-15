"""Scoring tested by engines whose one fault is known, and by small outputs worked out by hand."""

from __future__ import annotations

from collections import Counter
from typing import Any

import pytest
from benchmark import adapters, report, scoring
from benchmark.cases import load_all, load_key
from benchmark.contract import Step, problems

# measure -> (counters that must be equal, counters that must be zero) for full marks
FULL = {
    "totals": (("right", "cells"), ()),
    "counting": (("right", "events"), ()),
    "accuracy": (("right_rows", "rows"), ("wrong_rows", "unknown_rows", "missing_rows")),
    "labels": (("right_rows", "rows"), ("wrong_rows",)),
    "repeat": (("same", "items"), ()),
    "settled": ((), ("changed_without_cause",)),
    "trace": (("right", "asked"), ()),
    "requests": (
        ("held", "later_checks"),
        ("partly", "refused", "asked_needlessly", "accepted_but_wrong"),
    ),
}


def play(name: str, tmp_path: Any) -> dict[str, Counter]:
    """All cases pooled, without the runner."""
    engine, pooled = adapters.load(name), {}
    for case in load_all():
        key, outputs = load_key(case["user"]), {}
        work = tmp_path / case["id"]
        work.mkdir()
        for step in case["steps"]:
            engine.answers(case, key, step["id"])
            outputs[step["id"]] = engine.step(
                Step(step["do"], step["cut"], "", str(work), 1, "none")
            )
            assert problems(outputs[step["id"]], step["do"]) == []
        for measure, counts in scoring.score(case, key, outputs).items():
            pooled.setdefault(measure, Counter()).update(counts)
    return pooled


def below_full(pooled: dict[str, Counter]) -> set[str]:
    lost = set()
    for measure, (equal, zero) in FULL.items():
        counts = pooled[measure]
        if (equal and (not counts[equal[1]] or counts[equal[0]] != counts[equal[1]])) or any(
            counts[z] for z in zero
        ):
            lost.add(measure)
    return lost


@pytest.mark.parametrize(
    ("engine", "lost"),
    [
        ("perfect", set()),
        ("bill_twice", {"totals", "counting"}),
        ("drift", {"repeat", "settled"}),
        ("forget", {"requests"}),
        ("all_unknown", {"accuracy", "labels"}),
        ("guess_all", {"accuracy", "labels"}),
        ("never_asks", {"requests"}),
        ("no_trace", {"trace"}),
    ],
)
def test_each_engine_loses_in_its_own_measure_and_nowhere_else(
    engine: str, lost: set, tmp_path: Any
) -> None:
    assert below_full(play(engine, tmp_path)) == lost


def test_saying_unknown_to_everything_is_never_confidently_wrong(tmp_path: Any) -> None:
    counts = play("all_unknown", tmp_path)["accuracy"]
    assert counts["wrong_rows"] == 0
    assert counts["right_rows"] == counts["right_to_say_unknown_rows"] > 0


def test_guessing_is_wrong_exactly_where_nobody_can_know(tmp_path: Any) -> None:
    counts = play("guess_all", tmp_path)["accuracy"]
    nobody = sum(
        "unknown" in r["accept"]
        for u in ("easy", "messy", "tricky")
        for r in (load_key(u) or {})["rows"]
        if r["counted"] and r["from"] != "later"
    )
    assert counts["wrong_rows"] == nobody and counts["unknown_rows"] == 0


def test_an_engine_without_rows_is_scored_by_category_and_month(tmp_path: Any) -> None:
    pooled = play("months_only", tmp_path)
    accuracy = pooled["accuracy"]
    assert accuracy["by_category_month"] == 3 and accuracy["rows"] == 0
    assert accuracy["right_cents"] == accuracy["cents"] > 0
    assert pooled["counting"]["not_measurable"] > 0 and pooled["counting"]["events"] == 0
    assert pooled["settled"]["items"] > 0 and pooled["settled"]["changed_without_cause"] == 0
    asked = pooled["requests"]
    assert asked["not_measurable"] > 0 and asked["held"] == asked["later_checks"] > 0
    assert (
        asked["done"] + asked["asked_rightly"] + asked["refused_rightly"]
        == asked["asked_of_engine"]
    )


def test_the_report_shows_a_zero_for_what_was_lost_but_not_for_what_was_not_measured() -> None:
    def page(**measures: dict[str, int]) -> str:
        result = {
            "engine": "e",
            "model": "none",
            "run": 1,
            "case": "c",
            "bucket": "edge",
            "status": "ok",
            "why": None,
            "steps": {},
            "measures": measures,
        }
        return report.text(report.summarise([result]))

    assert "still holding later" in page(
        requests={"asked_of_engine": 1, "done": 1, "later_checks": 2, "lost": 2}
    )
    unmeasured = page(counting={"not_measurable": 5})
    assert "5 not measurable without rows" in unmeasured and "counted right" not in unmeasured


def answer(row_id: str, accept: list[str], cents: int = 100) -> dict[str, Any]:
    return {"id": row_id, "accept": accept, "cents": cents, "month": "2026-01", "direction": "out"}


def output(*rows: tuple[str, int, str], month: str = "2026-01", **more: Any) -> dict[str, Any]:
    lines = [
        {"id": i, "month": month, "direction": "out", "cents": c, "category": k} for i, c, k in rows
    ]
    total = {"month": month, "direction": "out", "cents": sum(r["cents"] for r in lines)}
    return {"rows": lines, "totals": [total], "usage": {}, **more}


def test_purpose_not_stated_is_unknown_when_knowable_and_right_when_not() -> None:
    counts = scoring.label_rows(
        [answer("a", ["housing"]), answer("b", ["transfer_person", "unknown"])],
        output(("a", 100, "transfer_person"), ("b", 100, "transfer_person")),
    )
    assert counts["unknown_rows"] == counts["purpose_not_stated_rows"] == 1
    assert counts["right_rows"] == counts["right_to_say_unknown_rows"] == 1


def test_a_row_the_engine_left_out_is_missing_not_wrong() -> None:
    counts = scoring.label_rows([answer("a", ["housing"])], output())
    assert (counts["missing_rows"], counts["wrong_rows"]) == (1, 0)


def test_category_month_overlap_uses_either_accepted_label_and_moves_money_to_fit() -> None:
    needs = [(100, frozenset({"health", "shopping"})), (100, frozenset({"health"}))]
    assert scoring.best_overlap(needs, Counter(health=100, shopping=100)) == 200
    assert scoring.best_overlap(needs, Counter(health=100, travel=100)) == 100


def test_without_rows_money_under_unknown_is_unknown_and_the_rest_is_wrong() -> None:
    out = {
        "rows": None,
        "totals": [],
        "category_months": [
            {"month": "2026-01", "direction": "out", "category": c, "cents": v}
            for c, v in (("unknown", 40), ("travel", 60))
        ],
    }
    counts = scoring.label_months([answer("a", ["housing"])], out)
    assert (counts["unknown_cents"], counts["wrong_cents"], counts["right_cents"]) == (40, 60, 0)


def test_a_trace_that_does_not_add_up_or_repeats_a_row_is_not_right() -> None:
    expect = {"totals": ["2026-01|out"], "rows": {"a": 100, "b": 50}}
    for lines, right in (
        ([("a", 100), ("b", 50)], 1),
        ([("a", 100)], 0),
        ([("a", 100), ("a", 50)], 0),
        ([("a", 150)], 0),
        ([("a", 100), ("zz", 50)], 0),
    ):
        out = output(
            ("a", 100, "cash"),
            ("b", 50, "cash"),
            trace={"2026-01|out": [{"id": i, "cents": c} for i, c in lines]},
        )
        counts = scoring.trace(expect, None, out, 1)
        assert (counts["available"], counts["right"]) == (1, right)


def request_case(effects: dict[str, Any], outcomes: list[str]) -> dict[str, Any]:
    steps = [
        {"id": i, "do": d, "cut": "2026-01-31"}
        for i, d in (("m1", "first_run"), ("r1", "request"), ("m2", "new_month"))
    ]
    return {
        "tolerance_cents": 1,
        "steps": steps,
        "expect": [{"check": "request", "at": "r1", "outcomes": outcomes, "effects": effects}],
    }


LABEL = {"kind": "label", "rows": ["a"], "accept": ["housing"]}
OTHERS = {"kind": "others_unchanged", "except": ["a"]}
BEFORE = output(("a", 100, "cash"), ("b", 50, "cash"))


@pytest.mark.parametrize(
    ("says", "rows", "result"),
    [
        ("done", (("a", 100, "housing"), ("b", 50, "cash")), "done"),
        ("done", (("a", 100, "cash"), ("b", 50, "cash")), "accepted_but_wrong"),
        ("done", (("a", 100, "housing"), ("b", 50, "housing")), "accepted_but_wrong"),
        ("refused", (("a", 100, "cash"), ("b", 50, "cash")), "refused"),
        ("asked", (("a", 100, "cash"), ("b", 50, "cash")), "asked_needlessly"),
    ],
)
def test_a_request_is_judged_by_what_changed_not_by_what_was_claimed(
    says: str, rows: Any, result: str
) -> None:
    after = output(*rows, request={"outcome": says})
    counts = scoring.score(
        request_case({"r1": [LABEL, OTHERS], "m2": [LABEL]}, ["done"]),
        None,
        {"m1": BEFORE, "r1": after, "m2": after},
    )["requests"]
    assert counts[result] == 1
    assert counts["held"] == (result == "done") and counts["later_checks"] == (result == "done")


def test_half_a_request_is_partly_done() -> None:
    second = {"kind": "label", "rows": ["b"], "accept": ["housing"]}
    after = output(("a", 100, "housing"), ("b", 50, "cash"), request={"outcome": "done"})
    counts = scoring.score(
        request_case({"r1": [LABEL, second]}, ["done"]), None, {"m1": BEFORE, "r1": after}
    )
    assert counts["requests"]["partly"] == 1


def test_doing_something_when_asking_was_right_is_accepted_but_wrong() -> None:
    after = output(("a", 100, "cash"), request={"outcome": "done"})
    counts = scoring.score(request_case({}, ["asked"]), None, {"m1": BEFORE, "r1": after})[
        "requests"
    ]
    assert counts["accepted_but_wrong"] == 1


def test_a_step_that_was_not_run_is_counted_as_not_run_and_never_as_zero() -> None:
    case = {
        "tolerance_cents": 1,
        "steps": [{"id": "m1", "do": "first_run", "cut": "2026-01-31"}],
        "expect": [{"check": "totals", "at": "m1", "cells": {"2026-01|out": 100}}],
    }
    counts = scoring.score(case, None, {})
    assert counts == {"totals": Counter(checks_not_run=1)}
    assert report.share([dict(counts["totals"])], "right", "cells") == "not measured"


def test_a_percentage_shows_its_counts_and_the_range_over_runs() -> None:
    runs = [{"right": 1, "cells": 2}, {"right": 2, "cells": 2}]
    assert report.share(runs, "right", "cells") == "75.0% (3/4; runs 50.0 to 100.0%)"


def test_scoring_does_not_change_its_inputs() -> None:
    case, key = load_all()[0], load_key("u1")
    frozen = str(case)
    scoring.score(case, key, {})
    assert str(case) == frozen

"""Which months count as complete: the cut month misses days only when its data was fetched before it
ended or a payment of it is still pending, not because no payment fell on its last days."""

from __future__ import annotations

import json
from typing import Any

import pytest

from cashflow.analyse import oneoff
from cashflow.analyse.oneoff import calendar


@pytest.fixture(autouse=True)
def no_export():
    oneoff.load_taken(None)
    yield
    oneoff.load_taken(None)


def rows(*dates: str) -> list[Any]:
    return [{"date": d} for d in dates]


def test_cut_on_the_last_day_is_complete_whatever_the_last_payment() -> None:
    got = calendar(rows("2026-05-01", "2026-06-15", "2026-07-26"), "2026-07-31")
    assert got.partial == {}
    assert got.complete == ["2026-05", "2026-06", "2026-07"]
    assert got.last_day == "2026-07-26"


def test_cut_mid_month_leaves_the_month_partial() -> None:
    got = calendar(rows("2026-05-01", "2026-06-15", "2026-07-10"), "2026-07-20")
    assert got.partial == {"2026-07": ("partial.to", "2026-07-10")}
    assert got.complete == ["2026-05", "2026-06"]
    assert got.window == ["2026-05", "2026-06"]


def test_data_taken_before_the_month_ended_leaves_it_partial() -> None:
    got = calendar(rows("2026-05-01", "2026-07-10"), "2026-07-31", taken="2026-07-12")
    assert got.partial == {"2026-07": ("partial.to", "2026-07-10")}  # the day shown: the last row


def test_data_taken_after_the_cut_counts_from_the_cut() -> None:
    assert (
        calendar(rows("2026-05-01", "2026-07-26"), "2026-07-31", taken="2026-08-11").partial == {}
    )
    got = calendar(rows("2026-05-01", "2026-07-10"), "2026-07-20", taken="2026-08-11")
    assert "2026-07" in got.partial


def test_a_pending_payment_keeps_the_month_open() -> None:
    got = calendar(rows("2026-05-01", "2026-07-26"), "2026-07-31", pending={"2026-07"})
    assert got.partial == {"2026-07": ("partial.to", "2026-07-26")}
    assert (
        calendar(rows("2026-05-01", "2026-07-26"), "2026-07-31", pending={"2026-08"}).partial == {}
    )


def tx(tid: str, day: str) -> dict:
    return {"transactionId": tid, "transactionDateTime": day + "T10:00:00Z"}


def export(path, fetched=None, pending=(), last="2026-07-26"):
    """An invented export: posted rows to `last`, the pending rows given, fetched on that day."""
    meta = {"meta": {"requestDateTime": fetched + "T02:56:57Z"}} if fetched else {}
    accounts = [
        dict(
            {"transactions": [tx("a", "2026-05-01"), tx("b", last)]},
            transactions_current=[tx(t, d) for t, d in pending],
            balances=meta,
        )
    ]
    cards = [{"transactions": [tx("c", "2026-06-20")], "detail": meta}]
    for name, data in (("accounts", accounts), ("credit_cards", cards)):
        (path / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def july(path, **kw):
    oneoff.load_taken(export(path, **kw))
    return calendar(rows("2026-05-01", "2026-07-26"), "2026-07-31").partial


def test_fetched_after_the_month_ended_and_nothing_pending_is_complete(tmp_path) -> None:
    assert july(tmp_path, fetched="2026-08-03") == {}


def test_fetched_after_the_month_ended_with_a_payment_pending_is_partial(tmp_path) -> None:
    got = july(tmp_path, fetched="2026-08-03", pending=[("p", "2026-07-30")])
    assert got == {"2026-07": ("partial.to", "2026-07-26")}


def test_a_pending_row_already_posted_keeps_nothing_open(tmp_path) -> None:
    assert july(tmp_path, fetched="2026-08-03", pending=[("b", "2026-07-26")]) == {}


def test_no_fetch_time_falls_back_to_the_cut(tmp_path) -> None:
    assert july(tmp_path) == {}
    assert oneoff.EXPORT["taken"] is None


def test_fetched_before_the_month_ended_is_partial(tmp_path) -> None:
    assert july(tmp_path, fetched="2026-07-28") == {"2026-07": ("partial.to", "2026-07-26")}


def test_fetch_time_is_not_read_from_payment_dates(tmp_path) -> None:
    july(tmp_path, fetched="2026-08-03", last="2026-07-02")
    assert oneoff.EXPORT["taken"] == "2026-08-03"


def test_the_next_user_loaded_keeps_nothing_of_the_one_before(tmp_path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    assert july(tmp_path / "a", fetched="2026-07-28", pending=[("p", "2026-07-30")])
    assert july(tmp_path / "b", fetched="2026-08-03") == {}
    assert july(tmp_path / "b") == {}
    oneoff.load_taken(None)
    assert oneoff.EXPORT["taken"] is None and not oneoff.EXPORT["pending"]


def test_a_day_given_wins_over_the_loaded_export(tmp_path) -> None:
    oneoff.load_taken(export(tmp_path, fetched="2026-07-12"))
    assert "2026-07" in calendar(rows("2026-05-01", "2026-07-10"), "2026-07-31").partial
    assert calendar(rows("2026-05-01", "2026-07-10"), "2026-07-31", "2026-07-31").partial == {}


def test_february_end_is_complete() -> None:
    assert calendar(rows("2026-01-01", "2026-02-20"), "2026-02-28").partial == {}


def test_first_month_still_partial_when_data_starts_late() -> None:
    got = calendar(rows("2026-05-09", "2026-06-15"), "2026-06-30")
    assert got.partial == {"2026-05": ("partial.from", "2026-05-09")}
    assert got.complete == ["2026-06"]


def test_months_without_payments_are_listed() -> None:
    got = calendar(rows("2025-11-01", "2026-02-03"), "2026-02-28")
    assert got.months == ["2025-11", "2025-12", "2026-01", "2026-02"]
    assert got.partial == {}


def test_no_rows() -> None:
    got = calendar([], "2026-03-15")
    assert got.months == ["2026-03"]
    assert got.window == ["2026-03"]

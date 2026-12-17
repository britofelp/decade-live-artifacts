"""Which spending is fixed, one-off or variable. One rule for the page, the conversation and views.

One-off: a large row whose payee was paid in one month only, whatever the payment type, or that the
bank does not identify. A payee is its bank id, or its description if it has none: never a name. It
is worked out again at every cut, so a payee paid again later stops being one-off."""

from __future__ import annotations

import datetime
import sqlite3
from collections.abc import Collection, Iterable, Sequence
from decimal import Decimal
from typing import TYPE_CHECKING, Any, NamedTuple

from cashflow.decide import judgment as jd

if TYPE_CHECKING:
    from cashflow.decide import decisions as dec
    from cashflow.decide.judgment import Row

WINDOW = 12  # complete months an average looks at, at most
ONE_OFF = 0.05  # of an average month's spending: the least a one-off row is worth
Part = tuple["Row", str, int]  # row, month it counts in, cents


class Split(NamedTuple):
    recs: Any
    plans: Any
    inst: Any
    threshold: int
    bucket: dict[str, str]


# what the loaded export says about the day it was taken: "taken", the date of its latest fetch
# (meta.requestDateTime), and "pending", the months of its payments not yet posted. Set with the
# holder, one user at a time; empty when no export is loaded.
EXPORT: dict[str, Any] = {"taken": None, "pending": frozenset()}


def load_taken(export_dir: str | None) -> str | None:
    """Read the export's fetch day and pending months into EXPORT; None and none without one."""
    from cashflow.ingest.ofb_mock import (
        server,
    )  # the mock reads exports; nothing here needs it else

    data: dict[str, Any] = dict(server.load_export(export_dir)) if export_dir else {}
    fetched: list[str] = []

    def walk(x: object) -> None:
        if isinstance(x, dict):
            meta = x.get("meta")
            if isinstance(meta, dict) and isinstance(meta.get("requestDateTime"), str):
                fetched.append(meta["requestDateTime"][:10])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)

    walk(data)
    lists = [a for k in ("accounts", "credit_cards") for a in data.get(k) or []]
    posted = {r.get("transactionId") for a in lists for r in a.get("transactions") or []}
    taken = max(fetched) if fetched else None
    EXPORT["taken"] = taken
    EXPORT["pending"] = frozenset(
        str(r.get("transactionDateTime") or "")[:7]
        for a in lists
        for r in a.get("transactions_current") or []
        if r.get("transactionId") not in posted and r.get("transactionDateTime")
    )
    return taken


class Calendar(NamedTuple):
    months: list[str]
    partial: dict[str, tuple[str, str]]  # month with missing days: (sentence key, day)
    complete: list[str]
    window: list[str]
    last_day: str


def calendar(
    rows: Iterable[Row], cut: str, taken: str | None = None, pending: Collection[str] | None = None
) -> Calendar:
    """taken: the day the data was fetched; pending: months with payments not yet posted. By default
    the loaded export's; with none, the cut and no month."""
    taken = min(cut, taken or EXPORT["taken"] or cut)
    pending = EXPORT["pending"] if pending is None else pending
    cm, dates = cut[:7], [e["date"] for e in rows] or [cut]
    first, last = min(dates), max(dates)
    months = [first[:7]]
    while months[-1] < cm:
        y, m = int(months[-1][:4]), int(months[-1][5:])
        months.append("%04d-%02d" % ((y, m + 1) if m < 12 else (y + 1, 1)))
    partial = {}
    if first[8:] != "01":
        partial[first[:7]] = ("partial.from", first)
    y, m = int(cm[:4]), int(cm[5:])
    after = datetime.date(y + m // 12, m % 12 + 1, 1)
    # the month misses days when its data was fetched before it ended, whatever day it was last
    # paid, and is not settled while a payment of it is pending (the ledger leaves those out)
    if taken < (after - datetime.timedelta(days=1)).isoformat() or cm in pending:
        partial[cm] = ("partial.to", last)
    complete = [m for m in months if m not in partial]
    return Calendar(months, partial, complete, complete[-WINDOW:] or months[-1:], last)


def average(total: int, months: Sequence[str]) -> int:
    return int(round(Decimal(total) / len(months))) if months else 0


def split(
    conn: sqlite3.Connection,
    live: Sequence[Row],
    parts: Sequence[Part],
    window: Sequence[str],
    cm: str,
) -> Split:
    """live: the rows that count; parts: where their money counts, without internal moves."""
    from cashflow.analyse import report  # it imports analysis, which uses this module

    recs, plans = report.commitments(conn, live, cm)
    inst = report._instalments(conn, live)
    keys, paid = {r[-1] for r in recs}, {}  # type: ignore[var-annotated]
    for e, _, _ in parts:
        paid.setdefault(jd.party_key(e["dkey"]), set()).add(e["month"])
    spent = sum(c for e, m, c in parts if e["direction"] == "out" and m in window)
    threshold = int(ONE_OFF * average(spent, window))
    bucket = {}
    for e in live:
        if e["direction"] != "out":
            continue
        payee = jd.party_key(e["dkey"])
        once = payee.startswith(("row:", "label:")) or len(paid.get(payee, ())) == 1
        bucket[e["key"]] = (
            "fix"
            if e["key"] in inst or e["label"] == "loan_payment" or e["dkey"] in keys
            else "one"
            if once and threshold and e["cents"] >= threshold
            else "var"
        )
    return Split(recs, plans, inst, threshold, bucket)


def keys(
    conn: sqlite3.Connection,
    rows: Sequence[Row],
    cancelled: Collection[str],
    spreads: Sequence[dec.Correction],
    cut: str,
) -> set[str]:
    """The ledger keys of the one-off rows at this cut, as the page has them."""
    from cashflow.analyse.analysis import placed

    live = [e for e in rows if e["key"] not in cancelled]
    parts = [
        (e, m, c)
        for e in live
        if e["label"] not in jd.INTERNAL
        for m, c in placed(e, spreads)[0]
        if m <= cut[:7]
    ]
    got = split(conn, live, parts, calendar(rows, cut).window, cut[:7])
    return {k for k, b in got.bucket.items() if b == "one"}

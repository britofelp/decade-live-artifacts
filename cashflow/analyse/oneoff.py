"""Which spending is fixed, one-off or variable. One rule for the page, the conversation and views.

One-off: a large row whose payee was paid in one month only, whatever the payment type, or that the
bank does not identify. A payee is its bank id, or its description if it has none: never a name. It
is worked out again at every cut, so a payee paid again later stops being one-off."""

from __future__ import annotations

import datetime
import os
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


# what the loaded export says about how far its data runs, for calendar(): "through", the last day
# whole in its data, and "pending", the months of its payments not yet posted. Set by load_user, one
# user at a time; empty when no export is loaded.
EXPORT: dict[str, Any] = {"through": None, "pending": frozenset()}
BRT = datetime.timezone(datetime.timedelta(hours=-3))  # the banks' day; fetch times are in UTC


def _fetched(x: object) -> list[datetime.datetime]:
    """Every meta.requestDateTime inside x."""
    out = []
    if isinstance(x, dict):
        meta = x.get("meta")
        when = meta.get("requestDateTime") if isinstance(meta, dict) else None
        if isinstance(when, str):
            try:
                t = datetime.datetime.fromisoformat(when.replace("Z", "+00:00"))
            except ValueError:
                t = None
            if t is not None:
                out.append(t if t.tzinfo else t.replace(tzinfo=datetime.timezone.utc))
        for v in x.values():
            out += _fetched(v)
    elif isinstance(x, list):
        for v in x:
            out += _fetched(v)
    return out


def load_taken(export_dir: str | None) -> str | None:
    """Read into EXPORT how far the export's data runs, and its pending months; nothing without one.
    Each account and card with transactions was last fetched at some time (the export dates its
    resources, not its transaction lists); the data runs through the day before the earliest of
    those, in Brasília time (a fetch during a day cannot hold all of it). An export with
    no fetch time leaves "through" empty: calendar() then takes the cut."""
    from cashflow.ingest.ofb_mock import (
        server,
    )  # the mock reads exports; nothing here needs it else

    data: dict[str, Any] = dict(server.load_export(export_dir)) if export_dir else {}
    lists = [a for k in ("accounts", "credit_cards") for a in data.get(k) or []]
    # a card with no transaction list says nothing of how far transactions run
    rowed = [a for a in lists if a.get("transactions") or a.get("transactions_current")]
    last = [max(f) for f in (_fetched(a) for a in rowed) if f]
    through = (
        (min(last).astimezone(BRT).date() - datetime.timedelta(days=1)).isoformat()
        if last
        else None
    )
    posted = {r.get("transactionId") for a in lists for r in a.get("transactions") or []}
    EXPORT["through"] = through
    EXPORT["pending"] = frozenset(
        str(r.get("transactionDateTime") or "")[:7]
        for a in lists
        for r in a.get("transactions_current") or []
        if r.get("transactionId") not in posted and r.get("transactionDateTime")
    )
    return through


def load_user(export_dir: str | None) -> None:
    """What every entry point reads from a user's export before anything else, in memory only: the
    holder's names to mask, and how far the data runs. None forgets both."""
    from cashflow.decide import privacy as pv

    pv.load_holder(os.path.join(export_dir, "customer_data.json") if export_dir else None)
    load_taken(export_dir)


class Calendar(NamedTuple):
    months: list[str]
    partial: dict[str, tuple[str, str]]  # month with missing days: (sentence key, day)
    complete: list[str]
    window: list[str]
    last_day: str


def calendar(
    rows: Iterable[Row],
    cut: str,
    through: str | None = None,
    pending: Collection[str] | None = None,
) -> Calendar:
    """through: the last day whole in the data; pending: months with payments not yet posted. Unless
    passed, both are read from EXPORT (the export load_user loaded); with no export, through is the
    cut and no month is pending."""
    through = min(cut, through or EXPORT["through"] or cut)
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
    if through < (after - datetime.timedelta(days=1)).isoformat() or cm in pending:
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

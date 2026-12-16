"""Static read-only HTML view of one cut (D-011), generated from the store's derived tables and
sync_log.

People are masked ("Person A"), as is any name that may be a person's; account numbers and ids are
not shown: resources appear as ordinal labels ("Account 1", "Card 2"). The sync table shows the sync
of record for the cut (its first sync run), so re-running a cut does not change the page; re-syncs
are recorded in sync_log and ledger.jsonl.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from html import escape
from typing import Any

from cashflow.analyse.analysis import Analysis
from cashflow.decide import decisions as dec
from cashflow.decide.judgment import Row
from cashflow.ingest.ledger import Ledger
from cashflow.util import brl

CSS = """body{font-family:system-ui,sans-serif;margin:2rem;color:#222;max-width:60rem}
table{border-collapse:collapse;margin:0.5rem 0 1.5rem}th,td{border:1px solid #ccc;\
padding:0.25rem 0.6rem}
th{background:#f3f3f3;text-align:left}td.n{text-align:right;font-variant-numeric:tabular-nums}
.muted{color:#666;font-size:0.9rem}"""


def _table(
    header: Iterable[object], rows: Iterable[Iterable[object]], numeric_from: int = 1
) -> str:
    out = ["<table><tr>%s</tr>" % "".join("<th>%s</th>" % escape(str(h)) for h in header)]
    for r in rows:
        out.append(
            "<tr>%s</tr>"
            % "".join(
                "<td%s>%s</td>" % (' class="n"' if i >= numeric_from else "", escape(str(x)))
                for i, x in enumerate(r)
            )
        )
    out.append("</table>")
    return "\n".join(out)


def _judgment(conn: sqlite3.Connection, cut: str, an: Analysis, rows: Sequence[Row]) -> list[str]:
    """Category tables, corrections, themes and the decision log. People appear as 'Person A'
    (D-008)."""
    months = an["months"]
    out: list[str] = []
    for d, title in (("in", "Inflow by category"), ("out", "Outflow by category")):
        cats = sorted(
            (c for c in an["categories"] if c["direction"] == d), key=lambda c: -float(c["total"])
        )
        out += [
            "<h2>%s</h2>" % title,
            _table(
                ["Category"] + months + ["Total"],
                [
                    [c["label"] + (" (internal move)" if c["internal_move"] else "")]
                    + [c["months"].get(m, "") for m in months]
                    + [c["total"]]
                    for c in cats
                ],
            ),
        ]
    u, p, n = an["unknown"], an["purpose_not_stated"], an["unknown_never_asked"]

    def pct(x: Mapping[str, Any]) -> list[str]:
        return [
            "%d" % x["rows"],
            x["value"],
            "%.1f%%" % (100 * x["rows_share"]),
            "%.1f%%" % (100 * x["value_share"]),
        ]

    out += [
        "<h2>What we do not know</h2>",
        _table(
            ("What", "Rows", "Value", "Share of rows", "Share of value"),
            [
                ["unknown"] + pct(u),
                ["of which no model was available"] + pct(n),
                ["transfers with a person, purpose not stated"] + pct(p),
                ["likely category, not confirmed"] + pct(an["not_confirmed"]),
            ],
        ),
    ]
    if an["corrections"]:
        out += [
            "<h2>Corrections in force</h2>",
            _table(
                ("Correction", "Kind", "Given at cut"),
                [["#%d" % c["id"], c["kind"], c["cut"]] for c in an["corrections"]],
            ),
            "<p>Cancelled out: in %s, out %s. Spread into months after this cut: in %s, out %s.</p>"
            % (
                an["cancelled"]["in"],
                an["cancelled"]["out"],
                an["spread_into_later_months"]["in"],
                an["spread_into_later_months"]["out"],
            ),
        ]
    for t in an["themes"]:
        out += [
            "<h2>Theme: %s</h2>" % escape(t["theme"]),
            _table(
                ("Month", "Spend"),
                list(t["months"].items()) + [("Total (%d rows)" % t["rows"], t["total"])],
            ),
        ]
        if "not_confirmed" in t:
            out.append(
                "<p>Left out until the person answers: %(total)s in %(rows)d payments of a size "
                "far from the others.</p>" % t["not_confirmed"]
            )
    names: dict[str, str] = {}
    for e in rows:
        names.setdefault(e["dkey"], e["name"])
        names.setdefault("tx:" + e["key"], e["name"])
    log = dec.all_until(conn, cut)
    out += [
        "<h2>Decision log (%d records, append-only)</h2>" % len(log),
        _table(
            (
                "#",
                "Counterparty",
                "Label",
                "Confidence",
                "Decided by",
                "Why",
                "Cut",
                "Supersedes",
                "Rows then",
                "Model call",
            ),
            [
                (
                    d["id"],
                    names.get(d["key"], "(no row counted at this cut)"),
                    d["label"],
                    d["confidence"],
                    d["source"],
                    d["reason"],
                    d["cut"],
                    d["supersedes"] or "",
                    json.loads(d["evidence"])["rows_total"],
                    d["llm_call"] or "",
                )
                for d in log
            ],
            numeric_from=99,
        ),
    ]
    calls = conn.execute(
        "SELECT id, cut, model_id, items, fields_sent, ok, tokens_in, tokens_out, cost_usd"
        " FROM llm_calls WHERE cut<=? ORDER BY id",
        (cut,),
    ).fetchall()
    out += [
        "<h2>Model calls on record: %d</h2>" % len(calls),
        _table(
            (
                "#",
                "Cut",
                "Model",
                "Items",
                "Fields sent",
                "OK",
                "Tokens in",
                "Tokens out",
                "US$ (list price)",
            ),
            [c[:8] + ("%.4f" % c[8],) for c in calls],
            numeric_from=99,
        ),
    ]
    return out


def render(
    conn: sqlite3.Connection, user: str, cut: str, led: Ledger, an: Analysis, rows: Sequence[Row]
) -> str:
    """The whole page as one HTML string. Reads the store, writes nothing."""
    q = conn.execute
    months = q(
        "SELECT month, SUM(CASE WHEN direction='in' THEN cents ELSE 0 END),"
        " SUM(CASE WHEN direction='out' THEN cents ELSE 0 END) FROM ledger_entries WHERE counted=1"
        " GROUP BY month ORDER BY month"
    ).fetchall()
    mrows = [(m, brl(i), brl(o), brl(i - o)) for m, i, o in months]
    ti, to = sum(m[1] for m in months), sum(m[2] for m in months)
    mrows.append(("Total", brl(ti), brl(to), brl(ti - to)))

    kinds = q(
        "SELECT kind, status, role, COUNT(*), COALESCE(SUM(cents),0) FROM ledger_entries"
        " GROUP BY kind, status, role ORDER BY kind, status, role"
    ).fetchall()
    krows = [(k, s, r, n, brl(c)) for k, s, r, n, c in kinds]
    misc = [
        (
            "pending (excluded)",
            q(
                "SELECT COUNT(*) FROM ledger_entries"
                " WHERE kind IN ('account','card') AND status='pending'"
            ).fetchone()[0],
        ),
        (
            "pending replaced by a posted copy, same id",
            q("SELECT COUNT(*) FROM ledger_entries WHERE replaced_by_id=1").fetchone()[0],
        ),
        (
            "pending replaced by a posted row, linked (different id)",
            q("SELECT COUNT(*) FROM ledger_links WHERE kind='pending_replaced'").fetchone()[0],
        ),
        (
            "future card rows now posted (matured)",
            q("SELECT COUNT(*) FROM ledger_entries WHERE matured=1").fetchone()[0],
        ),
        (
            "account debits = bill payments (mirror)",
            q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_bill_payment'").fetchone()[0],
        ),
        (
            "card credits = bill payments (mirror)",
            q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_card_payment'").fetchone()[0],
        ),
        (
            "account rows = FX operations (mirror)",
            q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_fx'").fetchone()[0],
        ),
        (
            "loan releases mirrored by an account debit",
            q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_loan_release'").fetchone()[0],
        ),
    ]
    run = q("SELECT MIN(sync_run) FROM sync_log WHERE cut=?", (cut,)).fetchone()[0]
    srows = []
    if run is not None:
        for ep, nres, calls, pages, cap, bad in q(
            "SELECT endpoint, COUNT(DISTINCT resource), SUM(calls), SUM(pages), MAX(cap),"
            " SUM(CASE WHEN status='ok' THEN 0 ELSE 1 END) FROM sync_log WHERE sync_run=?"
            " GROUP BY endpoint ORDER BY endpoint",
            (run,),
        ).fetchall():
            srows.append(
                (
                    ep,
                    nres,
                    calls,
                    pages,
                    cap if cap is not None else "-",
                    "ok" if not bad else "%d failed" % bad,
                )
            )
    warnings: list[tuple[str, int, str]] = []
    if "no_date" in led["counts"]:
        warnings = [
            (
                "rows the bank sent without a date (kept, in no month or total)",
                led["counts"]["no_date"],
                led["totals"]["excluded"]["no_date"],
            )
        ]
    if "overdraft_releases_ambiguous" in led["counts"]:
        warnings.append(
            (
                "overdraft charges that may be counted twice (no single account debit fits)",
                led["counts"]["overdraft_releases_ambiguous"],
                "kept",
            )
        )
    return "\n".join(
        [
            "<!DOCTYPE html>",
            '<html lang="en"><head><meta charset="utf-8"><title>Cashflow %s, cut %s</title>'
            "<style>%s</style></head><body>" % (escape(user), escape(cut), CSS),
            "<h1>Cashflow: %s, cut %s</h1>" % (escape(user), escape(cut)),
            '<p class="muted">Built from the raw landing store only. Posted rows counted once; '
            "mirrors and pending rows excluded. Amounts in BRL. "
            "This table is the ledger before corrections.</p>",
            "<h2>Cashflow by month</h2>",
            _table(("Month", "Inflow", "Outflow", "Net"), mrows),
        ]
        + _judgment(conn, cut, an, rows)
        + [
            "<h2>Closed months restated since the previous cut</h2>",
            _table(
                (
                    "Month",
                    "Inflow before",
                    "Inflow now",
                    "Outflow before",
                    "Outflow now",
                    "Why (rows)",
                ),
                [
                    (
                        r["month"],
                        r["inflow_before"],
                        r["inflow_after"],
                        r["outflow_before"],
                        r["outflow_after"],
                        "; ".join("%s: %d" % kv for kv in sorted(r["causes"].items())),
                    )
                    for r in led["restated_closed_months"]
                ]
                or [("none", "", "", "", "", "")],
            ),
            "<h2>Data warnings</h2>",
            _table(
                ("What", "Count", "Value"),
                [
                    (
                        "foreign rows without a BRL value (excluded)",
                        led["counts"]["fx_missing_brl"],
                        "unknown",
                    ),
                    *warnings,
                    (
                        "card rows dropped as the same event under two ids (CC copy kept)",
                        led["counts"]["card_cross_id_duplicates"]["pairs"],
                        led["counts"]["card_cross_id_duplicates"]["posted_value_removed"],
                    ),
                    (
                        "card rows with more than one cross-id candidate",
                        led["counts"]["card_cross_id_duplicates"]["ambiguous_rows"],
                        "",
                    ),
                ]
                + [
                    ("bill-only foreign rows, BRL check: " + k, v, "")
                    for k, v in led["counts"]["bill_only_fx_check"].items()
                ],
            ),
            "<h2>Mirrors, pending, replaced</h2>",
            _table(("What", "Count"), misc),
            "<h2>Ledger units by kind, status and role</h2>",
            _table(("Kind", "Status", "Role", "Units", "Sum"), krows, numeric_from=3),
            "<h2>Sync of record for this cut (calls vs monthly caps)</h2>",
            '<p class="muted">Calls = counted (2XX, non-pagination) calls per endpoint, summed '
            "over resources; the cap applies per resource per month.</p>",
            _table(
                (
                    "Endpoint",
                    "Resources",
                    "Calls",
                    "Pagination pages",
                    "Cap / resource / month",
                    "Status",
                ),
                srows,
            ),
            "</body></html>",
            "",
        ]
    )

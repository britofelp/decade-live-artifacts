"""Static read-only HTML view of one cut (D-011), generated from the store's derived tables and sync_log.

No payee names, account numbers or ids are shown: resources appear as ordinal labels ("Account 1", "Card 2").
The sync table shows the sync of record for the cut (its first sync run), so re-running a cut does not change
the page; re-syncs are recorded in sync_log and ledger.jsonl.
"""
from html import escape

from util import brl

CSS = """body{font-family:system-ui,sans-serif;margin:2rem;color:#222;max-width:60rem}
table{border-collapse:collapse;margin:0.5rem 0 1.5rem}th,td{border:1px solid #ccc;padding:0.25rem 0.6rem}
th{background:#f3f3f3;text-align:left}td.n{text-align:right;font-variant-numeric:tabular-nums}
.muted{color:#666;font-size:0.9rem}"""


def _table(header, rows, numeric_from=1):
    out = ["<table><tr>%s</tr>" % "".join("<th>%s</th>" % escape(str(h)) for h in header)]
    for r in rows:
        out.append("<tr>%s</tr>" % "".join(
            '<td%s>%s</td>' % (' class="n"' if i >= numeric_from else "", escape(str(x))) for i, x in enumerate(r)))
    out.append("</table>")
    return "\n".join(out)


def render(conn, user, cut, led):
    q = conn.execute
    months = q("SELECT month, SUM(CASE WHEN direction='in' THEN cents ELSE 0 END),"
               " SUM(CASE WHEN direction='out' THEN cents ELSE 0 END) FROM ledger_entries WHERE counted=1"
               " GROUP BY month ORDER BY month").fetchall()
    mrows = [(m, brl(i), brl(o), brl(i - o)) for m, i, o in months]
    ti, to = sum(m[1] for m in months), sum(m[2] for m in months)
    mrows.append(("Total", brl(ti), brl(to), brl(ti - to)))

    kinds = q("SELECT kind, status, role, COUNT(*), COALESCE(SUM(cents),0) FROM ledger_entries"
              " GROUP BY kind, status, role ORDER BY kind, status, role").fetchall()
    krows = [(k, s, r, n, brl(c)) for k, s, r, n, c in kinds]
    misc = [
        ("pending (excluded)", q("SELECT COUNT(*) FROM ledger_entries WHERE kind IN ('account','card') AND status='pending'").fetchone()[0]),
        ("pending replaced by a posted copy, same id", q("SELECT COUNT(*) FROM ledger_entries WHERE replaced_by_id=1").fetchone()[0]),
        ("pending replaced by a posted row, linked (different id)", q("SELECT COUNT(*) FROM ledger_links WHERE kind='pending_replaced'").fetchone()[0]),
        ("future card rows now posted (matured)", q("SELECT COUNT(*) FROM ledger_entries WHERE matured=1").fetchone()[0]),
        ("account debits = bill payments (mirror)", q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_bill_payment'").fetchone()[0]),
        ("card credits = bill payments (mirror)", q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_card_payment'").fetchone()[0]),
        ("account rows = FX operations (mirror)", q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_fx'").fetchone()[0]),
        ("loan releases mirrored by an account debit", q("SELECT COUNT(*) FROM ledger_links WHERE kind='mirror_loan_release'").fetchone()[0]),
    ]
    run = q("SELECT MIN(sync_run) FROM sync_log WHERE cut=?", (cut,)).fetchone()[0]
    srows = []
    if run is not None:
        for ep, nres, calls, pages, cap, bad in q(
                "SELECT endpoint, COUNT(DISTINCT resource), SUM(calls), SUM(pages), MAX(cap),"
                " SUM(CASE WHEN status='ok' THEN 0 ELSE 1 END) FROM sync_log WHERE sync_run=?"
                " GROUP BY endpoint ORDER BY endpoint", (run,)).fetchall():
            srows.append((ep, nres, calls, pages, cap if cap is not None else "-", "ok" if not bad else "%d failed" % bad))
    return "\n".join([
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8"><title>Cashflow %s, cut %s</title><style>%s</style></head><body>'
        % (escape(user), escape(cut), CSS),
        "<h1>Cashflow: %s, cut %s</h1>" % (escape(user), escape(cut)),
        '<p class="muted">Built from the raw landing store only. Posted rows counted once; mirrors and pending rows '
        "excluded. Amounts in BRL. Model calls: 0.</p>",
        "<h2>Cashflow by month</h2>",
        _table(("Month", "Inflow", "Outflow", "Net"), mrows),
        "<h2>Closed months restated since the previous cut</h2>",
        _table(("Month", "Inflow before", "Inflow now", "Outflow before", "Outflow now", "Why (rows)"),
               [(r["month"], r["inflow_before"], r["inflow_after"], r["outflow_before"], r["outflow_after"],
                 "; ".join("%s: %d" % kv for kv in sorted(r["causes"].items())))
                for r in led["restated_closed_months"]] or [("none", "", "", "", "", "")]),
        "<h2>Data warnings</h2>",
        _table(("What", "Count", "Value"), [
            ("foreign rows without a BRL value (excluded)", led["counts"]["fx_missing_brl"], "unknown"),
            ("card rows suspected to be counted twice under two ids (still counted)",
             led["counts"]["suspected_card_duplicates"]["rows"], led["counts"]["suspected_card_duplicates"]["value"]),
        ] + [("bill-only foreign rows, BRL check: " + k, v, "") for k, v in led["counts"]["bill_only_fx_check"].items()]),
        "<h2>Mirrors, pending, replaced</h2>",
        _table(("What", "Count"), misc),
        "<h2>Ledger units by kind, status and role</h2>",
        _table(("Kind", "Status", "Role", "Units", "Sum"), krows, numeric_from=3),
        "<h2>Sync of record for this cut (calls vs monthly caps)</h2>",
        '<p class="muted">Calls = counted (2XX, non-pagination) calls per endpoint, summed over resources; the cap '
        "applies per resource per month.</p>",
        _table(("Endpoint", "Resources", "Calls", "Pagination pages", "Cap / resource / month", "Status"), srows),
        "</body></html>",
        "",
    ])

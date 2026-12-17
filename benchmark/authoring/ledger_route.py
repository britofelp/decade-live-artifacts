"""The project's ledger at a list of cuts, only to compare with the answer key. Never used to write the key."""

from __future__ import annotations

import sqlite3
from typing import Any


def ledgers(export: str, cuts: list[str]) -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    """cut -> (monthly totals in cents, rows by key) after syncing every cut in order."""
    from cashflow.ingest import ledger
    from cashflow.ingest.ofb_mock.server import Transmitter, start
    from cashflow.ingest.sync import http_get, open_store, sync_cut
    from cashflow.util import cents, parse_day

    server_side = Transmitter(export)
    server, base = start(server_side)
    conn: sqlite3.Connection = open_store(":memory:")
    out = {}
    try:
        for cut in cuts:
            server_side.as_of = parse_day(cut)
            assert http_get(base + "/__mock/as-of")[0] == 200
            summary = sync_cut(conn, base, cut)
            assert summary["errors"] == 0, summary
            led, entries, _ = ledger.compute(conn, cut)
            out[cut] = (
                {m["month"]: (cents(m["inflow"]), cents(m["outflow"])) for m in led["months"]},
                {e["key"]: e for e in entries},
            )
    finally:
        server.shutdown()
        server.server_close()
        conn.close()
    return out

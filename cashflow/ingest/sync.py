"""Incremental sync from the (mock) transmitter into the raw landing store (D-009).

Store: storage/work/<user>.sqlite (paths.py)
- raw_responses: every HTTP response body byte-for-byte, append-only (UPDATE/DELETE abort via
  triggers).
- sync_log: one row per fetched (endpoint, resource) per sync run: calls (counted, non-pagination
  2XX), pages (pagination calls), the transmitter's cap and month usage (from its X-Mock-* headers),
  window and status.

Windows (Pluggy-style): for transaction lists, from = (last successful toDate for that resource,
from sync runs at cuts <= this cut) - 4 days; first sync: from = cut - 365 days (OFB 12-month
history). Bills: fromDueDate = cursor - 40 days (a bill becomes visible only after its last payment;
payments trail dueDate by up to a few weeks). Lists, transactions-current, loan payments and
exchange events are re-read every sync; bill transactions and exchange details are fetched once per
bill / operation.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import sqlite3
import urllib.error
import urllib.request
from collections.abc import Mapping
from typing import Any, TypedDict
from urllib.parse import urlencode

Window = tuple[datetime.date, datetime.date]


class SyncSummary(TypedDict):
    """What one sync run did. calls leaves out pagination; pages counts it."""

    sync_run: int
    calls: int
    pages: int
    raw_rows: int
    errors: int


OVERLAP_DAYS = 4
BILL_OVERLAP_DAYS = 40
HISTORY_DAYS = 365
PAGE_SIZE = 100

ACC = "/open-banking/accounts/v2/accounts"
CARD = "/open-banking/credit-cards-accounts/v2/accounts"
EX = "/open-banking/exchanges/v1/operations"

SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_responses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cut TEXT NOT NULL,
  sync_run INTEGER NOT NULL,
  endpoint TEXT NOT NULL,
  resource TEXT NOT NULL,
  params TEXT NOT NULL,
  fetched_seq INTEGER NOT NULL,
  http_status INTEGER NOT NULL,
  sha256 TEXT NOT NULL,
  body BLOB NOT NULL
);
CREATE TRIGGER IF NOT EXISTS raw_no_update BEFORE UPDATE ON raw_responses
  BEGIN SELECT RAISE(ABORT, 'raw_responses is append-only'); END;
CREATE TRIGGER IF NOT EXISTS raw_no_delete BEFORE DELETE ON raw_responses
  BEGIN SELECT RAISE(ABORT, 'raw_responses is append-only'); END;
CREATE TABLE IF NOT EXISTS sync_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cut TEXT NOT NULL,
  sync_run INTEGER NOT NULL,
  endpoint TEXT NOT NULL,
  resource TEXT NOT NULL,
  window_from TEXT,
  window_to TEXT,
  calls INTEGER NOT NULL,
  pages INTEGER NOT NULL,
  cap INTEGER,
  used_in_month INTEGER,
  status TEXT NOT NULL
);
"""


def open_store(path: str) -> sqlite3.Connection:
    """Open a user's store, creating the raw landing tables if they are missing."""
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({})
)  # localhost only, ignore proxy env


def http_get(url: str) -> tuple[int, bytes, dict[str, str]]:
    """-> (status, body, headers). An HTTP error status is returned, not raised."""
    try:
        with _OPENER.open(url, timeout=30) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


class Syncer:
    """One sync run at one cut: plans the windows, fetches, stores every response as received."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        base_url: str,
        cut: datetime.date | str,
        page_size: int = PAGE_SIZE,
    ) -> None:
        self.conn, self.base, self.page_size = conn, base_url, page_size
        self.cut = cut if isinstance(cut, datetime.date) else datetime.date.fromisoformat(cut)
        self.cut_s = self.cut.isoformat()
        self.run = (
            conn.execute("SELECT COALESCE(MAX(sync_run), 0) FROM sync_log").fetchone()[0] or 0
        ) + 1
        self.run = max(
            self.run,
            (
                conn.execute("SELECT COALESCE(MAX(sync_run), 0) FROM raw_responses").fetchone()[0]
                or 0
            )
            + 1,
        )
        self.seq = 0
        self.summary: SyncSummary = {
            "sync_run": self.run,
            "calls": 0,
            "pages": 0,
            "raw_rows": 0,
            "errors": 0,
        }

    # -------------------------------------------------------------- state from the store
    def cursor(self, endpoint: str, resource: str) -> datetime.date | None:
        """End of the last successful window for this resource, at or before this cut."""
        row = self.conn.execute(
            "SELECT MAX(window_to) FROM sync_log WHERE endpoint=? AND resource=?"
            " AND status='ok' AND cut<=?",
            (endpoint, resource, self.cut_s),
        ).fetchone()
        return datetime.date.fromisoformat(row[0]) if row and row[0] else None

    def fetched_before(self, endpoint: str, resource: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM sync_log WHERE endpoint=? AND resource=?"
            " AND status='ok' AND cut<=? LIMIT 1",
            (endpoint, resource, self.cut_s),
        ).fetchone()
        return row is not None

    def window(self, endpoint: str, resource: str, overlap: int = OVERLAP_DAYS) -> Window:
        cur = self.cursor(endpoint, resource)
        if cur is None:
            lo = self.cut - datetime.timedelta(days=HISTORY_DAYS)
        else:
            lo = min(cur, self.cut) - datetime.timedelta(days=overlap)
        return lo, self.cut

    # -------------------------------------------------------------- one paginated fetch
    def fetch(
        self,
        endpoint: str,
        resource: str,
        path: str,
        query: Mapping[str, str],
        window: Window | None = None,
    ) -> tuple[bool, Any]:
        """GET all pages; store every response; log one sync_log row. Returns (ok, data).

        data is the endpoint's own payload: a list for list endpoints, an object for the others.
        """
        page, calls, pages, status = 1, 0, 0, "ok"
        data: Any = None
        cap: int | None = None
        used: int | None = None
        while True:
            q = dict(query)
            q["page"] = str(page)
            q["page-size"] = str(self.page_size)
            qs = urlencode(sorted(q.items()))
            st, body, headers = http_get(self.base + path + "?" + qs)
            self.seq += 1
            params = json.dumps({"path": path, "query": dict(sorted(q.items()))}, sort_keys=True)
            self.conn.execute(
                "INSERT INTO raw_responses (cut, sync_run, endpoint, resource, params, fetched_seq,"
                " http_status, sha256, body) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    self.cut_s,
                    self.run,
                    endpoint,
                    resource,
                    params,
                    self.seq,
                    st,
                    hashlib.sha256(body).hexdigest(),
                    sqlite3.Binary(body),
                ),
            )
            self.summary["raw_rows"] += 1
            if st != 200:
                status = "HTTP %d" % st
                self.summary["errors"] += 1
                break
            if page == 1:
                calls += 1
                cap = int(headers.get("X-Mock-Call-Cap") or 0) or None
                used = int(headers.get("X-Mock-Calls-Used") or 0) or None
            else:
                pages += 1
            env = json.loads(body)
            if isinstance(env.get("data"), list):
                data = (data or []) + env["data"]
            else:
                data = env.get("data")
            if not (env.get("links") or {}).get("next"):
                break
            page += 1
        self.summary["calls"] += calls
        self.summary["pages"] += pages
        wf, wt = window or (None, None)
        self.conn.execute(
            "INSERT INTO sync_log (cut, sync_run, endpoint, resource, window_from, window_to,"
            " calls, pages, cap, used_in_month, status) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                self.cut_s,
                self.run,
                endpoint,
                resource,
                wf.isoformat() if wf else None,
                wt.isoformat() if wt else None,
                calls,
                pages,
                cap,
                used,
                status,
            ),
        )
        return status == "ok", data

    # -------------------------------------------------------------- the sync plan
    def sync(self) -> SyncSummary:
        """Fetch everything due at this cut and commit."""
        _, accs = self.fetch("accounts.list", "-", ACC, {})
        for aid in sorted(a["accountId"] for a in accs or []):
            lo, hi = self.window("accounts.transactions", aid)
            self.fetch(
                "accounts.transactions",
                aid,
                "%s/%s/transactions" % (ACC, aid),
                {"fromBookingDate": lo.isoformat(), "toBookingDate": hi.isoformat()},
                (lo, hi),
            )
            self.fetch(
                "accounts.transactions-current", aid, "%s/%s/transactions-current" % (ACC, aid), {}
            )
        _, cards = self.fetch("cards.list", "-", CARD, {})
        for cid in sorted(c["creditCardAccountId"] for c in cards or []):
            lo, hi = self.window("cards.transactions", cid)
            self.fetch(
                "cards.transactions",
                cid,
                "%s/%s/transactions" % (CARD, cid),
                {"fromTransactionDate": lo.isoformat(), "toTransactionDate": hi.isoformat()},
                (lo, hi),
            )
            self.fetch(
                "cards.transactions-current", cid, "%s/%s/transactions-current" % (CARD, cid), {}
            )
            lo, hi = self.window("cards.bills", cid, BILL_OVERLAP_DAYS)
            _, bills = self.fetch(
                "cards.bills",
                cid,
                "%s/%s/bills" % (CARD, cid),
                {"fromDueDate": lo.isoformat(), "toDueDate": hi.isoformat()},
                (lo, hi),
            )
            for bid in sorted(b["billId"] for b in bills or []):
                res = "%s/%s" % (cid, bid)
                if not self.fetched_before("cards.bill-transactions", res):
                    self.fetch(
                        "cards.bill-transactions",
                        res,
                        "%s/%s/bills/%s/transactions" % (CARD, cid, bid),
                        {},
                    )
        for kind in ("loans", "financings"):
            base = "/open-banking/%s/v2/contracts" % kind
            _, cons = self.fetch(kind + ".list", "-", base, {})
            for kid in sorted(c["contractId"] for c in cons or []):
                self.fetch(kind + ".payments", kid, "%s/%s/payments" % (base, kid), {})
        _, ops = self.fetch("exchanges.list", "-", EX, {})
        for oid in sorted(o["operationId"] for o in ops or []):
            if not self.fetched_before("exchanges.detail", oid):
                self.fetch("exchanges.detail", oid, "%s/%s" % (EX, oid), {})
            self.fetch("exchanges.events", oid, "%s/%s/events" % (EX, oid), {})
        self.conn.commit()
        return self.summary


def sync_cut(
    conn: sqlite3.Connection, base_url: str, cut: datetime.date | str, page_size: int = PAGE_SIZE
) -> SyncSummary:
    return Syncer(conn, base_url, cut, page_size).sync()

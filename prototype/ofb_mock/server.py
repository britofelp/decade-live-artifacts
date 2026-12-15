"""Mock Open Finance Brasil transmitter (D-009): one user's export as visible at a cut date.

Run standalone:  python3 prototype/ofb_mock/server.py <export_dir> --as-of 2026-01-31 [--port 0]
In-process:      t = Transmitter(export_dir); srv, base = start(t)   (run.py and the tests do this)

Rules (assumptions are marked [A]):
- Data: accounts.json, credit_cards.json, credit_operations.json, exchanges.json. customer_data.json
  is never opened or served.
- As-of date C: set at startup (--as-of / Transmitter(as_of=)) or by the control endpoint `PUT
  /__mock/as-of?date=YYYY-MM-DD`. `GET /__mock/as-of`, `GET /__mock/window` (first/last data dates)
  and `GET /__mock/counters` are for the driver; they are not OFB endpoints and are never capped.
- Rows are served UNCHANGED (the export's JSON objects); only lists are filtered and paginated. List
  items for accounts / cards / contracts / operations are built from the export's ids plus a few
  metadata fields [A], because the export has no list rows of its own.
- Envelope: {data, links{self,first,prev,next,last}, meta{totalRecords,totalPages,requestDateTime}}.
  page (1-based), page-size default 25, max 1000 (above -> 422). requestDateTime = C at 23:59:59Z (a
  simulated clock, so served bodies are reproducible).
- Visibility at C (D-003, D-012):
  * account transactions: date(transactionDateTime) <= C, any status (TRANSACAO_PROCESSANDO rows
    included, as-is); window fromBookingDate/toBookingDate on the same date; toBookingDate is
    clamped to C.
  * transactions-current (accounts and cards): rows of the export's transactions_current with date
    in [C-7, C] (OFB: "last 7 days") [A].
  * card transactions: date(transactionDateTime) <= C. Rows whose billPostDate is after C, or is the
    0001-01-01 placeholder, are served from their transaction date and flagged only by their own
    fields (future instalments, D-012). Window params fromTransactionDate/toTransactionDate
    (fromBookingDate/ toBookingDate accepted as aliases).
  * bills: visible when max(dueDate, every payments[].paymentDate) <= C [A], so a bill is never
    served with a payment from the future; fromDueDate/toDueDate filter on dueDate, and a bill
    without one passes every window [A]: none could ever reach it. Bill objects are export `bill`
    objects (payments included); /bills/{billId}/transactions serves that bill's rows
    with transaction date <= C.
  * loans / financings: contract visible when contractDate <= C; /payments serves the export's
    payments.data object with releases[] filtered to paidDate <= C (its scalar balance fields are
    the snapshot's values [A]).
  * exchanges: operation visible when date(operationDate) <= C; /events filtered to date(eventDate)
    <= C.
- Monthly call caps (Manual v7.0 §5.2 minimums, Q-016 doc): counted per (endpoint, resource, month
  of C); only 2XX, non-pagination (page absent or 1) calls count; over cap -> HTTP 423. Class
  mapping [A]: transactions with a window longer than 7 days or no fromDate: 8 ("full history");
  transactions with a window of 7 days or less and transactions-current: 240; balances: 420 (not
  served: the export holds only a snapshot balance, which would leak the future); every other
  endpoint: 30. Responses carry X-Mock-Call-Cap and X-Mock-Calls-Used headers for the sync log.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import threading
from collections.abc import Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, TypedDict
from urllib.parse import parse_qs, urlencode, urlsplit

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from util import Json, date_of, parse_day

FILES = ("accounts", "credit_cards", "credit_operations", "exchanges")  # never customer_data
CAP_FULL, CAP_SHORT, CAP_BALANCE, CAP_DEFAULT = 8, 240, 420, 30
SHORT_WINDOW_DAYS = 7
CURRENT_DAYS = 7
PAGE_SIZE_DEFAULT, PAGE_SIZE_MAX = 25, 1000
POLL_S = (
    0.005  # how often the server checks for shutdown(); the default, 0.5, is paid on every stop
)

ACC = "/open-banking/accounts/v2/accounts"
CARD = "/open-banking/credit-cards-accounts/v2/accounts"
EX = "/open-banking/exchanges/v1/operations"
ROUTES = [  # (endpoint name, regex); resource id groups follow the path order
    ("accounts.list", re.compile(r"^%s$" % ACC)),
    ("accounts.transactions", re.compile(r"^%s/([^/]+)/transactions$" % ACC)),
    ("accounts.transactions-current", re.compile(r"^%s/([^/]+)/transactions-current$" % ACC)),
    ("accounts.balances", re.compile(r"^%s/([^/]+)/balances$" % ACC)),
    ("cards.list", re.compile(r"^%s$" % CARD)),
    ("cards.transactions", re.compile(r"^%s/([^/]+)/transactions$" % CARD)),
    ("cards.transactions-current", re.compile(r"^%s/([^/]+)/transactions-current$" % CARD)),
    ("cards.bills", re.compile(r"^%s/([^/]+)/bills$" % CARD)),
    ("cards.bill-transactions", re.compile(r"^%s/([^/]+)/bills/([^/]+)/transactions$" % CARD)),
    ("loans.list", re.compile(r"^/open-banking/loans/v2/contracts$")),
    ("loans.payments", re.compile(r"^/open-banking/loans/v2/contracts/([^/]+)/payments$")),
    ("financings.list", re.compile(r"^/open-banking/financings/v2/contracts$")),
    (
        "financings.payments",
        re.compile(r"^/open-banking/financings/v2/contracts/([^/]+)/payments$"),
    ),
    ("exchanges.list", re.compile(r"^%s$" % EX)),
    ("exchanges.detail", re.compile(r"^%s/([^/]+)$" % EX)),
    ("exchanges.events", re.compile(r"^%s/([^/]+)/events$" % EX)),
]


Query = dict[str, list[str]]  # as parse_qs returns it
Response = tuple[int, bytes, dict[str, str]]  # status, body, headers


class Export(TypedDict):
    """One user's export, with empty defaults for the files it lacks."""

    accounts: list[Json]
    credit_cards: list[Json]
    credit_operations: dict[str, list[Json] | None]
    exchanges: list[Json]


class HttpError(Exception):
    """An error the transmitter answers with, in the Open Finance error envelope."""

    def __init__(self, status: int, code: str, msg: str) -> None:
        super().__init__(msg)
        self.status, self.code, self.msg = status, code, msg


def load_export(export_dir: str) -> Export:
    out: dict[str, Any] = {}
    for name in FILES:
        p = os.path.join(export_dir, name + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                out[name] = json.load(f)
        else:
            out[name] = None
    return {
        "accounts": out["accounts"] or [],
        "credit_cards": out["credit_cards"] or [],
        "credit_operations": out["credit_operations"] or {},
        "exchanges": out["exchanges"] or [],
    }


def _d(s: str | None) -> datetime.date | None:
    return date_of(s)


def bill_visible_date(bill: Json) -> datetime.date | None:
    """The day a bill can first be served: its due date or its last payment, whichever is later."""
    days = [_d(bill.get("dueDate"))] + [
        _d(p.get("paymentDate")) for p in bill.get("payments") or []
    ]
    known = [x for x in days if x is not None]
    return max(known) if known else None


class Transmitter:
    """Holds the export, the as-of date and the call counters. handle() is pure enough to test
    without HTTP."""

    def __init__(
        self,
        export_dir: str,
        as_of: datetime.date | str | None = None,
        counters_path: str | None = None,
    ) -> None:
        self.data = load_export(export_dir)
        self.as_of = parse_day(as_of) if isinstance(as_of, str) else as_of
        self.counters_path = counters_path
        self.counters: dict[str, int] = {}
        if counters_path and os.path.exists(counters_path):
            with open(counters_path, encoding="utf-8") as f:
                self.counters = json.load(f)
        self.lock = threading.Lock()
        self.acc = {a["id"]: a for a in self.data["accounts"]}
        self.cards = {c["id"]: c for c in self.data["credit_cards"]}
        self.contracts = {
            k: {c["id"]: c for c in (self.data["credit_operations"].get(k) or [])}
            for k in ("loans", "financings")
        }
        self.ops = {x["id"]: x for x in self.data["exchanges"]}

    # ------------------------------------------------------------ control
    def window(self) -> dict[str, str]:
        """First and last transaction dates in the export; empty if it has none."""
        days: list[datetime.date | None] = []
        for a in self.data["accounts"]:
            days += [_d(r.get("transactionDateTime")) for r in a.get("transactions") or []]
        for c in self.data["credit_cards"]:
            days += [_d(r.get("transactionDateTime")) for r in c.get("transactions") or []]
        known = [x for x in days if x is not None]
        return {"first": min(known).isoformat(), "last": max(known).isoformat()} if known else {}

    def _control(
        self, method: str, path: str, q: Query
    ) -> tuple[int, Mapping[str, str | int | None]]:
        if path == "/__mock/as-of":
            if method in ("PUT", "POST"):
                self.as_of = parse_day(q.get("date", [""])[0])
            return 200, {"asOf": self.as_of.isoformat() if self.as_of else None}
        if path == "/__mock/window":
            return 200, self.window()
        if path == "/__mock/counters":
            return 200, self.counters
        raise HttpError(404, "NAO_ENCONTRADO", "unknown control path")

    # ------------------------------------------------------------ main entry
    def handle(self, method: str, raw_path: str) -> Response:
        """Returns (status, body_bytes, headers dict)."""
        parts = urlsplit(raw_path)
        path, q = parts.path, parse_qs(parts.query, keep_blank_values=True)
        try:
            if path.startswith("/__mock/"):
                st, obj = self._control(method, path, q)
                return st, json.dumps(obj, sort_keys=True).encode("utf-8"), {}
            if method != "GET":
                raise HttpError(405, "METODO_NAO_PERMITIDO", "only GET")
            if self.as_of is None:
                raise HttpError(503, "SEM_DATA_DE_CORTE", "as-of date not set")
            for name, rx in ROUTES:
                m = rx.match(path)
                if m:
                    return self._serve(name, m.groups(), path, q, self.as_of)
            raise HttpError(404, "NAO_ENCONTRADO", "unknown path")
        except HttpError as e:
            body = {
                "errors": [{"code": e.code, "title": e.code, "detail": e.msg}],
                "meta": {"requestDateTime": self._req_dt()},
            }
            return e.status, json.dumps(body, sort_keys=True).encode("utf-8"), {}

    def _req_dt(self) -> str | None:
        return (self.as_of.isoformat() + "T23:59:59Z") if self.as_of else None

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _one(q: Query, *names: str) -> str | None:
        for n in names:
            if n in q and q[n][0] != "":
                return q[n][0]
        return None

    def _date_param(self, q: Query, *names: str) -> datetime.date | None:
        v = self._one(q, *names)
        if v is None:
            return None
        try:
            return parse_day(v)
        except ValueError:
            raise HttpError(422, "PARAMETRO_INVALIDO", "bad date parameter") from None

    def _window(self, q: Query, C: datetime.date) -> tuple[datetime.date | None, datetime.date]:
        lo = self._date_param(q, "fromBookingDate", "fromTransactionDate")
        hi = self._date_param(q, "toBookingDate", "toTransactionDate")
        hi = C if hi is None or hi > C else hi
        if lo is not None and lo > hi:
            raise HttpError(422, "PARAMETRO_INVALIDO", "from after to")
        return lo, hi

    def _cap(self, name: str, lo: datetime.date | None, hi: datetime.date) -> int:
        if name in ("accounts.transactions", "cards.transactions"):
            if lo is None or (hi - lo).days + 1 > SHORT_WINDOW_DAYS:
                return CAP_FULL
            return CAP_SHORT
        if name.endswith("transactions-current"):
            return CAP_SHORT
        if name.endswith("balances"):
            return CAP_BALANCE
        return CAP_DEFAULT

    def _page(self, q: Query) -> tuple[int, int]:
        try:
            page = int(self._one(q, "page") or 1)
            size = int(self._one(q, "page-size") or PAGE_SIZE_DEFAULT)
        except ValueError:
            raise HttpError(422, "PARAMETRO_INVALIDO", "bad page parameter") from None
        if page < 1 or size < 1 or size > PAGE_SIZE_MAX:
            raise HttpError(
                422, "PARAMETRO_INVALIDO", "page >= 1, 1 <= page-size <= %d" % PAGE_SIZE_MAX
            )
        return page, size

    def _link(self, path: str, q: Query, page: int) -> str:
        qq = {k: v[0] for k, v in q.items() if k != "page"}
        qq["page"] = str(page)
        return path + "?" + urlencode(sorted(qq.items()))

    def _envelope(self, data: list[Json] | Json, path: str, q: Query, page: int, size: int) -> Json:
        if isinstance(data, list):
            total = len(data)
            pages = max(1, (total + size - 1) // size)
            if page > pages:
                raise HttpError(422, "PAGINA_INEXISTENTE", "page beyond last page")
            chunk = data[(page - 1) * size : page * size]
            links = {
                "self": self._link(path, q, page),
                "first": self._link(path, q, 1),
                "last": self._link(path, q, pages),
            }
            if page > 1:
                links["prev"] = self._link(path, q, page - 1)
            if page < pages:
                links["next"] = self._link(path, q, page + 1)
            return {
                "data": chunk,
                "links": links,
                "meta": {
                    "totalRecords": total,
                    "totalPages": pages,
                    "requestDateTime": self._req_dt(),
                },
            }
        return {
            "data": data,
            "links": {"self": self._link(path, q, 1)},
            "meta": {"totalRecords": 1, "totalPages": 1, "requestDateTime": self._req_dt()},
        }

    # ------------------------------------------------------------ resources
    def _serve(
        self, name: str, ids: Sequence[str], path: str, q: Query, C: datetime.date
    ) -> Response:
        page, size = self._page(q)
        lo: datetime.date | None = None
        hi = C
        if name in ("accounts.transactions", "cards.transactions"):
            lo, hi = self._window(q, C)
        elif name.endswith("transactions-current"):
            lo, hi = self._window(q, C)
            floor = C - datetime.timedelta(days=CURRENT_DAYS)
            lo = floor if lo is None or lo < floor else lo
        cap = self._cap(name, lo, hi)
        resource = "/".join(ids) if ids else "-"
        ckey = "%s|%s|%s" % (name, resource, C.strftime("%Y-%m"))
        counted = page == 1
        with self.lock:
            used = self.counters.get(ckey, 0)
            if counted and used >= cap:
                raise HttpError(423, "LIMITE_MENSAL_EXCEDIDO", "monthly call limit reached")
            data = self._data(name, ids, q, C, lo, hi)
            body = json.dumps(
                self._envelope(data, path, q, page, size), ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            if counted:
                used += 1
                self.counters[ckey] = used
                self._save_counters()
        return 200, body, {"X-Mock-Call-Cap": str(cap), "X-Mock-Calls-Used": str(used)}

    def _save_counters(self) -> None:
        if self.counters_path:
            tmp = self.counters_path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.counters, f, sort_keys=True)
            os.replace(tmp, self.counters_path)

    def _get(self, table: Mapping[str, Json], key: str) -> Json:
        if key not in table:
            raise HttpError(404, "NAO_ENCONTRADO", "unknown resource")
        return table[key]

    def _data(
        self,
        name: str,
        ids: Sequence[str],
        q: Query,
        C: datetime.date,
        lo: datetime.date | None,
        hi: datetime.date,
    ) -> list[Json] | Json:
        def in_win(s: str | None) -> bool:
            d = _d(s)
            return d is not None and d <= C and (lo is None or d >= lo) and d <= hi

        if name == "accounts.list":
            return [
                {
                    "accountId": a["id"],
                    "type": ((a.get("detail") or {}).get("data") or {}).get("type"),
                    "subtype": ((a.get("detail") or {}).get("data") or {}).get("subtype"),
                }
                for a in self.data["accounts"]
            ]
        if name == "accounts.transactions":
            return [
                r
                for r in self._get(self.acc, ids[0]).get("transactions") or []
                if in_win(r.get("transactionDateTime"))
            ]
        if name == "accounts.transactions-current":
            return [
                r
                for r in self._get(self.acc, ids[0]).get("transactions_current") or []
                if in_win(r.get("transactionDateTime"))
            ]
        if name == "accounts.balances":
            raise HttpError(404, "NAO_ENCONTRADO", "balances are not served at historical cuts")
        if name == "cards.list":
            return [
                {
                    "creditCardAccountId": c["id"],
                    "creditCardNetwork": (c.get("list_metadata") or {}).get("creditCardNetwork"),
                    "productType": (c.get("list_metadata") or {}).get("productType"),
                }
                for c in self.data["credit_cards"]
            ]
        if name in ("cards.transactions", "cards.transactions-current"):
            lname = "transactions" if name == "cards.transactions" else "transactions_current"
            return [
                r
                for r in self._get(self.cards, ids[0]).get(lname) or []
                if in_win(r.get("transactionDateTime"))
            ]
        if name == "cards.bills":
            flo = self._date_param(q, "fromDueDate")
            fhi = self._date_param(q, "toDueDate")
            out = []
            for b in self._get(self.cards, ids[0]).get("bills") or []:
                bill = b.get("bill") or {}
                vis = bill_visible_date(bill)
                due = _d(bill.get("dueDate"))
                if vis is None or vis > C:
                    continue
                in_window = due is None or (
                    (flo is None or due >= flo) and (fhi is None or due <= fhi)
                )
                if in_window:
                    out.append(bill)
            return out
        if name == "cards.bill-transactions":
            for b in self._get(self.cards, ids[0]).get("bills") or []:
                bill = b.get("bill") or {}
                if bill.get("billId") == ids[1]:
                    vis = bill_visible_date(bill)
                    if vis is None or vis > C:
                        break
                    return [
                        r
                        for r in b.get("transactions") or []
                        if (_d(r.get("transactionDateTime")) or C) <= C
                    ]
            raise HttpError(404, "NAO_ENCONTRADO", "unknown or not yet visible bill")
        if name in ("loans.list", "financings.list"):
            kind = name.split(".")[0]
            out = []
            for c in self.data["credit_operations"].get(kind) or []:
                d = (c.get("identification") or {}).get("data") or {}
                cd = _d(d.get("contractDate"))
                if cd is None or cd <= C:
                    out.append(
                        {
                            "contractId": c["id"],
                            "productType": d.get("productType"),
                            "productSubType": d.get("productSubType"),
                        }
                    )
            return out
        if name in ("loans.payments", "financings.payments"):
            c = self._get(self.contracts[name.split(".")[0]], ids[0])
            pdata = (c.get("payments") or {}).get("data") or {}
            shown = dict(pdata)
            shown["releases"] = [
                r for r in pdata.get("releases") or [] if (_d(r.get("paidDate")) or C) <= C
            ]
            return shown
        if name == "exchanges.list":
            return [
                {"operationId": x["id"]}
                for x in self.data["exchanges"]
                if (_d(((x.get("detail") or {}).get("data") or {}).get("operationDate")) or C) <= C
            ]
        if name == "exchanges.detail":
            x = self._get(self.ops, ids[0])
            d = (x.get("detail") or {}).get("data") or {}
            if (_d(d.get("operationDate")) or C) > C:
                raise HttpError(404, "NAO_ENCONTRADO", "operation not yet visible")
            return d
        if name == "exchanges.events":
            x = self._get(self.ops, ids[0])
            return [e for e in x.get("events") or [] if (_d(e.get("eventDate")) or C) <= C]
        raise HttpError(404, "NAO_ENCONTRADO", "unknown path")


def _handler_for(transmitter: Transmitter) -> type[BaseHTTPRequestHandler]:
    class H(BaseHTTPRequestHandler):
        def _go(self) -> None:
            st, body, headers = transmitter.handle(self.command, self.path)
            self.send_response(st)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            for k, v in headers.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        do_GET = do_PUT = do_POST = _go

        def log_message(self, format: str, *args: Any) -> None:
            """Stay quiet."""

    return H


def start(transmitter: Transmitter, port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    """Start on 127.0.0.1 in a daemon thread. Returns (server, base_url); call server.shutdown() to
    stop."""
    srv = ThreadingHTTPServer(("127.0.0.1", port), _handler_for(transmitter))
    threading.Thread(target=srv.serve_forever, args=(POLL_S,), daemon=True).start()
    return srv, "http://127.0.0.1:%d" % srv.server_address[1]


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("export_dir")
    ap.add_argument("--as-of")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--counters")
    a = ap.parse_args()
    s, base = start(Transmitter(a.export_dir, a.as_of, a.counters), a.port)
    print("mock transmitter at", base)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        s.shutdown()

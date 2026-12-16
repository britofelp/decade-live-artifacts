"""Raw store, sync and ledger rules end to end over localhost HTTP. Synthetic fixtures only."""

import hashlib
import json
import sqlite3
from urllib.parse import urlencode

import pytest

from cashflow import cli as run
from cashflow.analyse import analysis
from cashflow.decide import judgment as jd
from cashflow.ingest.ledger import build
from cashflow.ingest.ofb_mock.server import Transmitter, start
from cashflow.ingest.sync import http_get, open_store, sync_cut
from tests.helpers.builders import FIX

C1, C2, C3 = "2026-01-31", "2026-02-28", "2026-03-31"


class Bank:
    """One transmitter on a free localhost port, synced into one store."""

    def __init__(self, base, conn):
        self.base, self.conn = base, conn

    def cut(self, c):
        run.set_as_of(self.base, c)
        sync_cut(self.conn, self.base, c)
        return build(self.conn, c)

    def entry(self, key_suffix):
        rows = self.conn.execute(
            "SELECT key, status, role, counted, cents, month FROM ledger_entries"
        ).fetchall()
        hit = [r for r in rows if r[0].endswith(key_suffix)]
        assert len(hit) == 1, key_suffix
        return dict(zip(("key", "status", "role", "counted", "cents", "month"), hit[0]))


def month(led, m):
    return [x for x in led["months"] if x["month"] == m][0]


@pytest.fixture
def bank(tmp_path):
    srv, base = start(Transmitter(FIX))
    conn = open_store(str(tmp_path / "store.sqlite"))
    yield Bank(base, conn)
    srv.shutdown()
    srv.server_close()
    conn.close()


def test_loan_and_exchange_rows_trace_to_the_response_that_lists_them(bank):
    for c in (C1, C2, C3):
        bank.cut(c)
    rows = {r["key"]: r for r in jd.counted_rows(bank.conn)}
    loans = [r for r in rows.values() if r["kind"] == "loan_release"]
    fx = [r for r in rows.values() if r["kind"] == "fx_op"]
    assert loans and fx
    for r, endpoint, needle in [(x, "loans.payments", x["key"].split("|")[3]) for x in loans] + [
        (x, "exchanges.detail", "operationDate") for x in fx
    ]:
        assert r["raw_id"] is None
        ep, cut, body = bank.conn.execute(
            "SELECT endpoint, cut, body FROM raw_responses WHERE id=?",
            (analysis.raw_id(bank.conn, r, C3),),
        ).fetchone()
        assert ep == endpoint
        assert needle in bytes(body).decode()
        assert cut >= r["date"]


def test_append_only(bank):
    bank.cut(C1)
    n = bank.conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
    assert n > 0
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        bank.conn.execute("UPDATE raw_responses SET body = x'00' WHERE id = 1")
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        bank.conn.execute("DELETE FROM raw_responses")
    bank.cut(C2)
    ids = [r[0] for r in bank.conn.execute("SELECT id FROM raw_responses ORDER BY id")]
    assert ids[:n] == list(range(1, n + 1))  # earlier rows still there, later appended


def test_body_byte_identical_to_served(bank):
    bank.cut(C2)
    for params, body, sha in bank.conn.execute(
        "SELECT params, body, sha256 FROM raw_responses WHERE endpoint='accounts.transactions'"
    ):
        p = json.loads(params)
        st, served, _ = http_get(
            bank.base + p["path"] + "?" + urlencode(sorted(p["query"].items()))
        )
        assert st == 200
        assert bytes(body) == served
        assert hashlib.sha256(served).hexdigest() == sha


def test_incremental_window_with_overlap(bank):
    bank.cut(C1)
    bank.cut(C2)
    w = bank.conn.execute(
        "SELECT cut, window_from, window_to FROM sync_log WHERE endpoint='accounts.transactions'"
        " ORDER BY id"
    ).fetchall()
    assert w[0] == (C1, "2025-01-31", C1)  # first sync: 12 months back
    assert w[1] == (C2, "2026-01-27", C2)  # then from the cursor minus 4 days


def test_423_logged_and_stored(bank):
    for _ in range(8):
        http_get(bank.base + "/__mock/as-of")  # control calls are never capped
    run.set_as_of(bank.base, C1)
    for _ in range(8):
        http_get(bank.base + "/open-banking/accounts/v2/accounts/acc-synth-A/transactions")
    sync_cut(bank.conn, bank.base, C1)
    st = bank.conn.execute(
        "SELECT status FROM sync_log WHERE endpoint='accounts.transactions'"
    ).fetchone()[0]
    assert st == "HTTP 423"
    assert (
        bank.conn.execute("SELECT COUNT(*) FROM raw_responses WHERE http_status=423").fetchone()[0]
        == 1
    )


def test_card_union_cc_wins(bank):
    bank.cut(C1)
    led = bank.cut(C2)
    assert bank.entry("|c-02")["cents"] == 5500  # CC brazilianAmount wins over the BT copy (50.00)
    assert bank.entry("|c-07")["status"] == "posted"  # BT-only row kept
    assert led["counts"]["card_transactions"] == 6  # c-01..c-05, c-07; c-01, c-02 once each
    assert month(led, "2026-01")["outflow"] == "1056.00"


def test_bill_payment_mirrors_excluded(bank):
    bank.cut(C1)
    led = bank.cut(C2)
    a = bank.entry("|a-03")
    assert (a["role"], a["counted"]) == ("mirror_bill_payment", 0)
    c = bank.entry("|c-05")
    assert (c["role"], c["counted"]) == ("mirror_card_payment", 0)
    p = bank.entry("|bill-1|0")
    assert p["counted"] == 0
    assert month(led, "2026-02")["outflow"] == "245.00"
    assert month(led, "2026-02")["inflow"] == "0.00"


def test_fx_counted_once_per_operation(bank):
    led = bank.cut(C1)
    assert bank.entry("|a-04")["role"] == "mirror_fx"
    fx = bank.entry("fx|fx-synth-1")
    assert (fx["counted"], fx["cents"]) == (1, 55000)
    assert led["counts"]["fx_events_seen_not_counted"] == 2
    assert month(led, "2026-01")["outflow"] == "1026.00"  # 550 once, not 3x


def test_loan_release_not_a_second_outflow(bank):
    bank.cut(C1)
    bank.cut(C2)
    led = bank.cut(C3)
    assert bank.entry("|a-05")["role"] == "loan_payment"
    assert bank.entry("|rel-1|None|2026-02-15|80.00")["counted"] == 0
    assert bank.entry("|rel-2|None|2026-03-15|80.00")["counted"] == 1  # no account debit: counted
    assert month(led, "2026-03")["outflow"] == "80.00"


def test_pending_excluded_then_replaced(bank):
    led1 = bank.cut(C1)
    assert led1["counts"]["pending"] == 3  # cur-1, cur-2, future instalment c-04
    assert bank.entry("|cur-1")["status"] == "pending"
    assert bank.entry("|c-04")["counted"] == 0
    assert "2026-02" not in [m["month"] for m in led1["months"]]
    led2 = bank.cut(C2)
    assert led2["counts"]["pending"] == 0
    assert led2["counts"]["replaced_by_id"] == 1  # cur-2 posted with the same id
    assert led2["counts"]["replaced_linked"] == 1  # cur-1 -> a-06 (same amount, +3 days)
    assert bank.entry("|cur-1")["status"] == "replaced"
    assert bank.entry("|cur-2")["counted"] == 1
    assert bank.entry("|a-06")["counted"] == 1
    c4 = bank.entry("|c-04")
    assert (c4["status"], c4["month"]) == ("posted", "2026-02")
    assert led2["counts"]["matured"] == 1
    led3 = bank.cut(C3)
    assert led3["counts"]["pending"] == 2  # a-08 processing, c-06 placeholder date
    assert led3["totals"]["excluded"]["pending"] == "27.34"


def test_warm_rerun_byte_identical(tmp_path):
    args = ["--user", "9", "--export-dir", FIX, "--runs-root", str(tmp_path)]
    assert run.main(args + ["--cut", C1]) == 0
    assert run.main(args + ["--warm-check", "--cut", C2]) == 0
    w = tmp_path / "outputs" / "u9" / "warm-check" / ("cut-%s" % C2)
    for name in ("ledger.json", "index.html"):
        a = (w / "run-1" / ("cut-%s" % C2) / name).read_bytes()
        b = (w / "run-2" / ("cut-%s" % C2) / name).read_bytes()
        assert a == b, name
    recs = [json.loads(x) for x in (w / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [sum(r["model_calls"].values()) for r in recs] == [0, 0]
    assert recs[1]["sync"]["raw_rows"] > 0  # the re-run fetched again (append-only) ...
    assert recs[0]["ledger_sha256"] == recs[1]["ledger_sha256"]  # ... without changing outputs

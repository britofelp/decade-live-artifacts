"""Raw store, sync and ledger rules end to end over localhost HTTP. Synthetic fixtures only."""
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")

import analysis  # noqa: E402
import judgment as jd  # noqa: E402
import run  # noqa: E402
from ledger import build  # noqa: E402
from ofb_mock.server import Transmitter, start  # noqa: E402
from sync import http_get, open_store, sync_cut  # noqa: E402

C1, C2, C3 = "2026-01-31", "2026-02-28", "2026-03-31"


class Env(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Transmitter(FIX)
        self.srv, self.base = start(self.t)
        self.conn = open_store(os.path.join(self.tmp.name, "store.sqlite"))

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.conn.close()
        self.tmp.cleanup()

    def cut(self, c):
        run.set_as_of(self.base, c)
        sync_cut(self.conn, self.base, c)
        return build(self.conn, c)

    def entry(self, key_suffix):
        rows = self.conn.execute("SELECT key, status, role, counted, cents, month FROM ledger_entries").fetchall()
        hit = [r for r in rows if r[0].endswith(key_suffix)]
        self.assertEqual(len(hit), 1, key_suffix)
        return dict(zip(("key", "status", "role", "counted", "cents", "month"), hit[0]))

    @staticmethod
    def month(led, m):
        return [x for x in led["months"] if x["month"] == m][0]


class TraceRaw(Env):
    def test_loan_and_exchange_rows_trace_to_the_response_that_lists_them(self):
        for c in (C1, C2, C3):
            self.cut(c)
        rows = {r["key"]: r for r in jd.counted_rows(self.conn)}
        loans = [r for r in rows.values() if r["kind"] == "loan_release"]
        fx = [r for r in rows.values() if r["kind"] == "fx_op"]
        self.assertTrue(loans and fx)
        for r, endpoint, needle in [(x, "loans.payments", x["key"].split("|")[3]) for x in loans] + [
                (x, "exchanges.detail", "operationDate") for x in fx]:
            self.assertIsNone(r["raw_id"])
            ep, cut, body = self.conn.execute("SELECT endpoint, cut, body FROM raw_responses WHERE id=?",
                                              (analysis.raw_id(self.conn, r, C3),)).fetchone()
            self.assertEqual(ep, endpoint)
            self.assertIn(needle, bytes(body).decode())
            self.assertGreaterEqual(cut, r["date"])


class RawStore(Env):
    def test_append_only(self):
        self.cut(C1)
        n = self.conn.execute("SELECT COUNT(*) FROM raw_responses").fetchone()[0]
        self.assertGreater(n, 0)
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute("UPDATE raw_responses SET body = x'00' WHERE id = 1")
        with self.assertRaises(sqlite3.DatabaseError):
            self.conn.execute("DELETE FROM raw_responses")
        self.cut(C2)
        ids = [r[0] for r in self.conn.execute("SELECT id FROM raw_responses ORDER BY id")]
        self.assertEqual(ids[:n], list(range(1, n + 1)))  # earlier rows still there, later appended

    def test_body_byte_identical_to_served(self):
        self.cut(C2)
        for params, body, sha in self.conn.execute(
                "SELECT params, body, sha256 FROM raw_responses WHERE endpoint='accounts.transactions'"):
            p = json.loads(params)
            from urllib.parse import urlencode
            st, served, _ = http_get(self.base + p["path"] + "?" + urlencode(sorted(p["query"].items())))
            self.assertEqual(st, 200)
            self.assertEqual(bytes(body), served)
            self.assertEqual(hashlib.sha256(served).hexdigest(), sha)

    def test_incremental_window_with_overlap(self):
        self.cut(C1)
        self.cut(C2)
        w = self.conn.execute("SELECT cut, window_from, window_to FROM sync_log WHERE endpoint='accounts.transactions'"
                              " ORDER BY id").fetchall()
        self.assertEqual(w[0], (C1, "2025-01-31", C1))  # first sync: 12 months back
        self.assertEqual(w[1], (C2, "2026-01-27", C2))  # then from the cursor minus 4 days

    def test_423_logged_and_stored(self):
        for _ in range(8):
            http_get(self.base + "/__mock/as-of")  # control calls are never capped
        run.set_as_of(self.base, C1)
        for _ in range(8):
            http_get(self.base + "/open-banking/accounts/v2/accounts/acc-synth-A/transactions")
        sync_cut(self.conn, self.base, C1)
        st = self.conn.execute("SELECT status FROM sync_log WHERE endpoint='accounts.transactions'").fetchone()[0]
        self.assertEqual(st, "HTTP 423")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM raw_responses WHERE http_status=423").fetchone()[0], 1)


class LedgerRules(Env):
    def test_card_union_cc_wins(self):
        self.cut(C1)
        led = self.cut(C2)
        self.assertEqual(self.entry("|c-02")["cents"], 5500)  # CC brazilianAmount wins over the BT copy (50.00)
        self.assertEqual(self.entry("|c-07")["status"], "posted")  # BT-only row kept
        self.assertEqual(led["counts"]["card_transactions"], 6)  # c-01..c-05, c-07; c-01, c-02 once each
        self.assertEqual(self.month(led, "2026-01")["outflow"], "1056.00")

    def test_bill_payment_mirrors_excluded(self):
        self.cut(C1)
        led = self.cut(C2)
        a = self.entry("|a-03")
        self.assertEqual((a["role"], a["counted"]), ("mirror_bill_payment", 0))
        c = self.entry("|c-05")
        self.assertEqual((c["role"], c["counted"]), ("mirror_card_payment", 0))
        p = self.entry("|bill-1|0")
        self.assertEqual(p["counted"], 0)
        self.assertEqual(self.month(led, "2026-02")["outflow"], "245.00")
        self.assertEqual(self.month(led, "2026-02")["inflow"], "0.00")

    def test_fx_counted_once_per_operation(self):
        led = self.cut(C1)
        self.assertEqual(self.entry("|a-04")["role"], "mirror_fx")
        fx = self.entry("fx|fx-synth-1")
        self.assertEqual((fx["counted"], fx["cents"]), (1, 55000))
        self.assertEqual(led["counts"]["fx_events_seen_not_counted"], 2)
        self.assertEqual(self.month(led, "2026-01")["outflow"], "1026.00")  # 550 once, not 3x

    def test_loan_release_not_a_second_outflow(self):
        self.cut(C1)
        self.cut(C2)
        led = self.cut(C3)
        self.assertEqual(self.entry("|a-05")["role"], "loan_payment")
        self.assertEqual(self.entry("|rel-1|None|2026-02-15|80.00")["counted"], 0)
        self.assertEqual(self.entry("|rel-2|None|2026-03-15|80.00")["counted"], 1)  # no account debit: counted
        self.assertEqual(self.month(led, "2026-03")["outflow"], "80.00")

    def test_pending_excluded_then_replaced(self):
        led1 = self.cut(C1)
        self.assertEqual(led1["counts"]["pending"], 3)  # cur-1, cur-2, future instalment c-04
        self.assertEqual(self.entry("|cur-1")["status"], "pending")
        self.assertEqual(self.entry("|c-04")["counted"], 0)
        self.assertNotIn("2026-02", [m["month"] for m in led1["months"]])
        led2 = self.cut(C2)
        self.assertEqual(led2["counts"]["pending"], 0)
        self.assertEqual(led2["counts"]["replaced_by_id"], 1)  # cur-2 posted with the same id
        self.assertEqual(led2["counts"]["replaced_linked"], 1)  # cur-1 -> a-06 (same amount, +3 days)
        self.assertEqual(self.entry("|cur-1")["status"], "replaced")
        self.assertEqual(self.entry("|cur-2")["counted"], 1)
        self.assertEqual(self.entry("|a-06")["counted"], 1)
        c4 = self.entry("|c-04")
        self.assertEqual((c4["status"], c4["month"]), ("posted", "2026-02"))
        self.assertEqual(led2["counts"]["matured"], 1)
        led3 = self.cut(C3)
        self.assertEqual(led3["counts"]["pending"], 2)  # a-08 processing, c-06 placeholder date
        self.assertEqual(led3["totals"]["excluded"]["pending"], "27.34")


class WarmDeterminism(unittest.TestCase):
    def test_warm_rerun_byte_identical(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = ["--user", "9", "--export-dir", FIX, "--runs-root", tmp]
            self.assertEqual(run.main(args + ["--cut", C1]), 0)
            self.assertEqual(run.main(args + ["--warm-check", "--cut", C2]), 0)
            w = os.path.join(tmp, "u9", "warm-check", "cut-%s" % C2)
            for name in ("ledger.json", "index.html"):
                with open(os.path.join(w, "run-1", "cut-%s" % C2, name), "rb") as f:
                    a = f.read()
                with open(os.path.join(w, "run-2", "cut-%s" % C2, name), "rb") as f:
                    b = f.read()
                self.assertEqual(a, b)
            with open(os.path.join(w, "ledger.jsonl"), encoding="utf-8") as f:
                recs = [json.loads(x) for x in f]
            self.assertEqual([sum(r["model_calls"].values()) for r in recs], [0, 0])
            self.assertGreater(recs[1]["sync"]["raw_rows"], 0)  # the re-run fetched again (append-only) ...
            self.assertEqual(recs[0]["ledger_sha256"], recs[1]["ledger_sha256"])  # ... without changing outputs


if __name__ == "__main__":
    unittest.main()

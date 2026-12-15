"""Contract items for the walking skeleton: ledger.jsonl record, warm-check that can fail, customer_data never opened.
Synthetic fixtures only; localhost only; no model calls."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")

import run  # noqa: E402
from ofb_mock.server import Transmitter  # noqa: E402
from sync import http_get  # noqa: E402

C1, C2 = "2026-01-31", "2026-02-28"


def quiet_main(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = run.main(argv)
    return rc, out.getvalue()


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


class LedgerRecord(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.args = ["--user", "9", "--export-dir", FIX, "--runs-root", self.tmp.name]
        self.root = os.path.join(self.tmp.name, "u9")

    def tearDown(self):
        self.tmp.cleanup()

    def recs(self):
        return read_jsonl(os.path.join(self.root, "ledger.jsonl"))

    def test_record_has_every_contract_field(self):
        self.assertEqual(quiet_main(self.args + ["--cut", C1])[0], 0)
        (r,) = self.recs()
        for k in ("user", "cut", "totals", "new_since_previous_cut", "model_calls", "tokens_in", "tokens_out", "cost_usd",
                  "wall_time_s", "transactions_total", "ledger_sha256", "sync"):
            self.assertIn(k, r)
        self.assertEqual((r["user"], r["cut"]), ("U9", C1))

    def test_model_calls_reported_by_tier_with_zero_tokens_and_cost(self):
        quiet_main(self.args + ["--cut", C1])
        (r,) = self.recs()
        self.assertEqual(r["model_calls"], {"haiku": 0, "sonnet": 0, "opus": 0})
        self.assertEqual((r["tokens_in"], r["tokens_out"], r["cost_usd"]), (0, 0, 0.0))

    def test_wall_time_is_a_positive_number(self):
        quiet_main(self.args + ["--cut", C1])
        (r,) = self.recs()
        self.assertIsInstance(r["wall_time_s"], float)
        self.assertGreater(r["wall_time_s"], 0)

    def test_new_since_previous_cut_counts_first_seen_rows_only(self):
        quiet_main(self.args + ["--cut", C1])
        quiet_main(self.args + ["--cut", C2])
        r1, r2 = self.recs()
        self.assertEqual(r1["new_since_previous_cut"], r1["transactions_total"])  # first cut: everything is new
        self.assertEqual(r2["transactions_total"] - r1["transactions_total"], r2["new_since_previous_cut"])
        self.assertLess(r2["new_since_previous_cut"], r2["transactions_total"])

    def test_totals_in_record_match_ledger_json_on_disk(self):
        quiet_main(self.args + ["--cut", C1])
        (r,) = self.recs()
        with open(os.path.join(self.root, "cut-%s" % C1, "ledger.json"), encoding="utf-8") as f:
            led = json.load(f)
        self.assertEqual(r["totals"], led["totals"])

    def test_one_record_appended_per_run(self):
        quiet_main(self.args + ["--cut", C1])
        quiet_main(self.args + ["--cut", C1])
        self.assertEqual(len(self.recs()), 2)


class WarmCheckCanFail(unittest.TestCase):
    """A check that cannot fail is no check: break each property and expect exit 1."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.args = ["--user", "9", "--export-dir", FIX, "--runs-root", self.tmp.name]
        self.assertEqual(quiet_main(self.args + ["--cut", C1])[0], 0)

    def tearDown(self):
        self.tmp.cleanup()

    def test_passes_on_the_unmodified_pipeline(self):
        rc, out = quiet_main(self.args + ["--warm-check", "--cut", C2])
        self.assertEqual(rc, 0)
        self.assertIn("WARM CHECK PASS", out)

    def test_fails_when_html_differs_between_runs(self):
        real = run.render
        calls = []

        def flaky(*a):
            calls.append(1)
            return real(*a) + ("<!-- %d -->" % len(calls))

        with mock.patch.object(run, "render", flaky):
            rc, out = quiet_main(self.args + ["--warm-check", "--cut", C2])
        self.assertEqual(rc, 1)
        self.assertIn("index.html  run-1 vs run-2: DIFFERENT", out)
        self.assertIn("WARM CHECK FAIL", out)

    def test_fails_when_ledger_differs_between_runs(self):
        real = run.build
        calls = []

        def flaky(conn, cut):
            calls.append(1)
            led = real(conn, cut)
            led["noise"] = len(calls)
            return led

        with mock.patch.object(run, "build", flaky):
            rc, out = quiet_main(self.args + ["--warm-check", "--cut", C2])
        self.assertEqual(rc, 1)
        self.assertIn("ledger.json run-1 vs run-2: DIFFERENT", out)

    def test_fails_when_a_model_call_is_recorded(self):
        real = run.run_cut

        def with_model_call(*a, **kw):
            rec, lb, hb = real(*a, **kw)
            rec["model_calls"] = dict(rec["model_calls"], haiku=1)
            return rec, lb, hb

        with mock.patch.object(run, "run_cut", with_model_call):
            rc, out = quiet_main(self.args + ["--warm-check", "--cut", C2])
        self.assertEqual(rc, 1)
        self.assertIn("model calls: 2", out)
        self.assertIn("WARM CHECK FAIL", out)

    def test_warm_run_does_not_touch_the_main_store(self):
        import sqlite3
        db = os.path.join(self.tmp.name, "u9", "store.sqlite")
        c = sqlite3.connect(db)
        before = c.execute("SELECT COUNT(*), MAX(id) FROM raw_responses").fetchone()
        c.close()
        quiet_main(self.args + ["--warm-check", "--cut", C2])
        c = sqlite3.connect(db)
        after = c.execute("SELECT COUNT(*), MAX(id) FROM raw_responses").fetchone()
        c.close()
        self.assertEqual(before, after)


class CustomerDataNeverServedStoredOrSent(unittest.TestCase):
    def test_customer_data_is_never_served_stored_or_sent(self):
        """The run reads it in memory to mask the holder; no output, store or call log holds any of its values."""
        with tempfile.TemporaryDirectory() as d:
            exp, runs = os.path.join(d, "exp"), os.path.join(d, "runs")
            shutil.copytree(FIX, exp)
            with open(os.path.join(exp, "customer_data.json"), "w", encoding="utf-8") as f:
                json.dump({"identifications": {"data": [{"civilName": "SYNTHCUSTOMERSENTINEL",
                                                         "documents": {"cpfNumber": "98765432100"}}]}}, f)
            self.assertEqual(quiet_main(["--user", "9", "--export-dir", exp, "--runs-root", runs,
                                         "--all-cuts"])[0], 0)
            for root, _, files in os.walk(runs):
                for name in files:
                    with open(os.path.join(root, name), "rb") as f:
                        body = f.read()
                    self.assertNotIn(b"SYNTHCUSTOMERSENTINEL", body, name)
                    self.assertNotIn(b"98765432100", body, name)
                    self.assertNotIn(b"customer_data", body, name)
            t = Transmitter(exp, "2026-01-31")
            self.assertNotIn("customer_data", t.data)
            for path in ("/open-banking/customers/v2/personal/identifications", "/customer_data", "/__mock/window"):
                st, body, _ = t.handle("GET", path)
                self.assertNotIn(b"SYNTHCUSTOMERSENTINEL", body or b"")

    def test_mock_server_never_opens_customer_data(self):
        with tempfile.TemporaryDirectory() as d:
            for name in os.listdir(FIX):
                shutil.copy(os.path.join(FIX, name), d)
            with open(os.path.join(d, "customer_data.json"), "w", encoding="utf-8") as f:
                f.write('{"marker": "SYNTH-CUSTOMER-SENTINEL"}')
            real_open = open
            opened = []

            def spy(file, *a, **kw):
                opened.append(os.path.basename(str(file)))
                return real_open(file, *a, **kw)

            with mock.patch("builtins.open", spy):
                t = Transmitter(d, "2026-01-31")
            self.assertNotIn("customer_data.json", opened)
            for path in ("/open-banking/customers/v2/personal/identifications", "/customer_data", "/__mock/window"):
                st, body, _ = t.handle("GET", path)
                self.assertNotIn(b"SYNTH-CUSTOMER-SENTINEL", body or b"")

    def test_sync_never_requests_a_customer_endpoint(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            quiet_main(["--user", "9", "--export-dir", FIX, "--runs-root", tmp, "--cut", C1])
            c = sqlite3.connect(os.path.join(tmp, "u9", "store.sqlite"))
            eps = [r[0] for r in c.execute("SELECT DISTINCT endpoint FROM sync_log")]
            paths = [r[0] for r in c.execute("SELECT params FROM raw_responses")]
            c.close()
        self.assertTrue(eps)
        self.assertFalse([e for e in eps if "customer" in e.lower()])
        self.assertFalse([p for p in paths if "customer" in p.lower()])


if __name__ == "__main__":
    unittest.main()

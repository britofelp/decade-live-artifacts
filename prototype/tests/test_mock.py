"""Mock transmitter: visibility by cut, pagination, monthly caps. Synthetic fixtures only."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")

from ofb_mock.server import ACC, CARD, EX, Transmitter  # noqa: E402

A, K = "acc-synth-A", "card-synth-A"


def get(t, path):
    st, body, headers = t.handle("GET", path)
    return st, (json.loads(body) if body else None), headers, body


def ids(env):
    return sorted(r["transactionId"] for r in env["data"])


class Visibility(unittest.TestCase):
    def test_account_rows_by_booking_date(self):
        t = Transmitter(FIX, "2026-01-31")
        st, env, _, _ = get(t, ACC + "/%s/transactions?page-size=1000" % A)
        self.assertEqual(st, 200)
        self.assertEqual(ids(env), ["a-01", "a-02", "a-04", "a-09", "a-10"])
        t.as_of = t.as_of.replace(month=3)  # 2026-03-31
        st, env, _, _ = get(t, ACC + "/%s/transactions?page-size=1000&fromBookingDate=2026-03-01" % A)
        self.assertEqual(ids(env), ["a-08"])  # pending row served from its own date, unchanged
        self.assertEqual(env["data"][0]["completedAuthorisedPaymentType"], "TRANSACAO_PROCESSANDO")

    def test_rows_served_unchanged(self):
        with open(os.path.join(FIX, "accounts.json"), encoding="utf-8") as f:
            src = {r["transactionId"]: r for r in json.load(f)[0]["transactions"]}
        t = Transmitter(FIX, "2026-03-31")
        _, env, _, _ = get(t, ACC + "/%s/transactions?page-size=1000" % A)
        for r in env["data"]:
            self.assertEqual(r, src[r["transactionId"]])
            self.assertEqual(list(r.keys()), list(src[r["transactionId"]].keys()))

    def test_transactions_current_last_7_days(self):
        t = Transmitter(FIX, "2026-01-31")
        _, env, _, _ = get(t, ACC + "/%s/transactions-current" % A)
        self.assertEqual(ids(env), ["cur-1", "cur-2"])
        t = Transmitter(FIX, "2026-02-28")
        _, env, _, _ = get(t, ACC + "/%s/transactions-current" % A)
        self.assertEqual(ids(env), [])

    def test_card_future_rows_served_from_transaction_date(self):
        t = Transmitter(FIX, "2026-01-31")
        _, env, _, _ = get(t, CARD + "/%s/transactions?page-size=1000" % K)
        self.assertEqual(ids(env), ["c-01", "c-02", "c-03", "c-04"])  # c-04 billPostDate 2026-02-15, flagged by itself
        t = Transmitter(FIX, "2026-03-31")
        _, env, _, _ = get(t, CARD + "/%s/transactions?page-size=1000" % K)
        self.assertIn("c-06", ids(env))  # 0001-01-01 placeholder, visible from its transaction date

    def test_bill_visible_after_due_and_payments(self):
        t = Transmitter(FIX, "2026-02-08")  # due date reached, payment (02-09) not yet
        _, env, _, _ = get(t, CARD + "/%s/bills" % K)
        self.assertEqual(env["data"], [])
        st, _, _, _ = get(t, CARD + "/%s/bills/bill-1/transactions" % K)
        self.assertEqual(st, 404)
        t = Transmitter(FIX, "2026-02-09")
        _, env, _, _ = get(t, CARD + "/%s/bills" % K)
        self.assertEqual([b["billId"] for b in env["data"]], ["bill-1"])
        _, env, _, _ = get(t, CARD + "/%s/bills/bill-1/transactions" % K)
        self.assertEqual(ids(env), ["c-01", "c-02", "c-07"])

    def test_exchange_events_and_releases_filtered(self):
        t = Transmitter(FIX, "2026-01-21")
        _, env, _, _ = get(t, EX + "/fx-synth-1/events")
        self.assertEqual(len(env["data"]), 1)
        _, env, _, _ = get(t, "/open-banking/loans/v2/contracts/loan-synth-1/payments")
        self.assertEqual(env["data"]["releases"], [])
        t = Transmitter(FIX, "2026-02-28")
        _, env, _, _ = get(t, "/open-banking/loans/v2/contracts/loan-synth-1/payments")
        self.assertEqual([r["paymentId"] for r in env["data"]["releases"]], ["rel-1"])

    def test_control_endpoint_sets_as_of(self):
        t = Transmitter(FIX)
        st, _, _, _ = get(t, ACC)
        self.assertEqual(st, 503)
        st, _, _ = t.handle("PUT", "/__mock/as-of?date=2026-01-31")
        self.assertEqual(st, 200)
        self.assertEqual(t.as_of.isoformat(), "2026-01-31")

    def test_customer_data_never_loaded(self):
        t = Transmitter(FIX, "2026-01-31")
        self.assertNotIn("customer_data", t.data)


class Pagination(unittest.TestCase):
    def test_pages_and_links(self):
        t = Transmitter(FIX, "2026-03-31")
        seen, path, pages = [], ACC + "/%s/transactions?page-size=4" % A, 0
        while path:
            st, env, _, _ = get(t, path)
            self.assertEqual(st, 200)
            self.assertLessEqual(len(env["data"]), 4)
            seen += [r["transactionId"] for r in env["data"]]
            self.assertEqual(env["meta"]["totalRecords"], 10)
            self.assertEqual(env["meta"]["totalPages"], 3)
            path = env["links"].get("next")
            pages += 1
        self.assertEqual(pages, 3)
        self.assertEqual(len(seen), 10)
        self.assertEqual(len(set(seen)), 10)

    def test_default_and_max_page_size(self):
        t = Transmitter(FIX, "2026-03-31")
        _, env, _, _ = get(t, ACC + "/%s/transactions" % A)
        self.assertEqual(env["meta"]["totalPages"], 1)  # 10 rows < default 25
        st, _, _, _ = get(t, ACC + "/%s/transactions?page-size=1001" % A)
        self.assertEqual(st, 422)
        st, _, _, _ = get(t, ACC + "/%s/transactions?page-size=1000" % A)
        self.assertEqual(st, 200)


class Caps(unittest.TestCase):
    def test_full_history_cap_8_then_423(self):
        t = Transmitter(FIX, "2026-03-31")
        p = ACC + "/%s/transactions?page-size=4" % A
        for i in range(8):
            st, _, h, _ = get(t, p)
            self.assertEqual(st, 200)
            self.assertEqual(h["X-Mock-Call-Cap"], "8")
            self.assertEqual(h["X-Mock-Calls-Used"], str(i + 1))
            st, _, _, _ = get(t, p + "&page=2")  # pagination: never counted, never blocked
            self.assertEqual(st, 200)
        st, env, _, _ = get(t, p)
        self.assertEqual(st, 423)
        self.assertEqual(env["errors"][0]["code"], "LIMITE_MENSAL_EXCEDIDO")
        st, _, _, _ = get(t, p + "&page=3")
        self.assertEqual(st, 200)

    def test_short_window_and_other_classes(self):
        t = Transmitter(FIX, "2026-03-31")
        _, _, h, _ = get(t, ACC + "/%s/transactions?fromBookingDate=2026-03-25&toBookingDate=2026-03-31" % A)
        self.assertEqual(h["X-Mock-Call-Cap"], "240")
        _, _, h, _ = get(t, ACC + "/%s/transactions-current" % A)
        self.assertEqual(h["X-Mock-Call-Cap"], "240")
        _, _, h, _ = get(t, CARD + "/%s/bills" % K)
        self.assertEqual(h["X-Mock-Call-Cap"], "30")

    def test_cap_is_per_month_and_resource_and_errors_do_not_count(self):
        t = Transmitter(FIX, "2026-03-31")
        p = ACC + "/%s/transactions" % A
        for _ in range(3):
            self.assertEqual(get(t, p + "?page-size=5000")[0], 422)  # 4XX: not counted
        for _ in range(8):
            self.assertEqual(get(t, p)[0], 200)
        self.assertEqual(get(t, p)[0], 423)
        self.assertEqual(get(t, CARD + "/%s/transactions" % K)[0], 200)  # other resource: own counter
        t.as_of = t.as_of.replace(month=4, day=30)  # new month: fresh counter
        self.assertEqual(get(t, p)[0], 200)


if __name__ == "__main__":
    unittest.main()

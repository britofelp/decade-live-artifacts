"""Part A rules: foreign rows without BRL, bill-only FX check, pending same-id, loan mirrors, restatements."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ledger import build, fx_check  # noqa: E402
from sync import open_store  # noqa: E402

C1, C2 = "2026-01-31", "2026-02-28"


def card(tid, amount, cur="BRL", brl=None, date="2026-01-10", post="2026-01-15", **kw):
    r = {"transactionId": tid, "transactionName": "SYNTHETIC SHOP", "creditDebitType": "DEBITO",
         "transactionType": "PAGAMENTO", "transactionDateTime": date + "T00:00:00Z", "billPostDate": post,
         "amount": {"amount": amount, "currency": cur},
         "brazilianAmount": {"amount": brl, "currency": "BRL"} if brl else None}
    r.update(kw)
    return r


def acc(tid, amount, typ, date="2026-01-10", direction="DEBITO"):
    return {"transactionId": tid, "transactionName": "SYNTHETIC ROW", "type": typ, "creditDebitType": direction,
            "transactionDateTime": date + "T00:00:00Z", "transactionAmount": {"amount": amount, "currency": "BRL"},
            "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA"}


class Rules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = open_store(os.path.join(self.tmp.name, "s.sqlite"))

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def put(self, cut, endpoint, resource, data):
        self.conn.execute("INSERT INTO raw_responses (cut, sync_run, endpoint, resource, params, fetched_seq,"
                          " http_status, sha256, body) VALUES (?,1,?,?,'{}',1,200,'x',?)",
                          (cut, endpoint, resource, json.dumps({"data": data}).encode()))

    def test_foreign_row_without_brl_is_excluded_and_flagged(self):
        self.put(C1, "cards.transactions", "k", [card("a", "100.00", "USD"), card("b", "10.00")])
        led = build(self.conn, C1)
        self.assertEqual(led["totals"]["outflow"], "10.00")
        self.assertEqual(led["counts"]["fx_missing_brl"], 1)

    def test_bill_only_fx_checked_against_card_rate(self):
        self.put(C1, "cards.transactions", "k", [card("a", "100.00", "USD", "500.00")])
        self.put(C1, "cards.bill-transactions", "k/b1", [
            card("b", "10.00", "USD", "51.00"), card("c", "10.00", "USD", "1.75"), card("d", "10.00", "USD", "20.00"),
            card("e", "10.00", "EUR", "60.00")])
        self.assertEqual(build(self.conn, C1)["counts"]["bill_only_fx_check"],
                         {"ok": 1, "tax_sized": 1, "odd": 1, "no_reference": 1})
        self.assertEqual(fx_check(5, None), "no_reference")

    def test_same_id_still_pending_is_not_replaced(self):
        self.put(C1, "cards.transactions-current", "k", [card("a", "10.00", post="2026-02-15")])
        self.put(C1, "cards.transactions", "k", [card("a", "10.00", post="2026-02-15")])
        led = build(self.conn, C1)
        self.assertEqual((led["counts"]["pending"], led["counts"]["replaced_by_id"]), (1, 0))
        self.assertEqual(build(self.conn, C2)["counts"]["replaced_by_id"], 1)

    def test_loan_mirror_needs_a_credit_operation_debit(self):
        rel = {"releases": [{"paymentId": "p", "instalmentId": "1", "paidDate": "2026-01-10", "paidAmount": "2.00"}]}
        self.put(C1, "loans.payments", "L", rel)
        self.put(C1, "accounts.transactions", "A", [acc("x", "2.00", "PIX")])
        led = build(self.conn, C1)
        self.assertEqual(led["counts"]["mirrors"]["loan_release_mirrored_by_account"], 0)
        self.put(C1, "accounts.transactions", "A", [acc("y", "2.00", "OPERACAO_CREDITO")])
        led = build(self.conn, C1)
        self.assertEqual(led["counts"]["mirrors"]["loan_release_mirrored_by_account"], 1)

    def test_restated_closed_month_is_disclosed(self):
        self.put(C1, "accounts.transactions", "A", [acc("x", "300.00", "OUTROS", "2026-01-30")])
        self.assertEqual(build(self.conn, C1)["restated_closed_months"], [])
        self.put(C2, "cards.bills", "k", [{"billId": "b", "payments": [{"paymentDate": "2026-02-02", "amount": "300.00"}]}])
        r = build(self.conn, C2)["restated_closed_months"]
        self.assertEqual([(x["month"], x["outflow_change"], x["causes"]) for x in r],
                         [("2026-01", "-300.00", {"became mirror_bill_payment": 1})])

    def test_duplicate_under_two_ids_is_disclosed_not_removed(self):
        self.put(C1, "cards.transactions", "k", [card("a", "10.00")])
        self.put(C1, "cards.bill-transactions", "k/b1", [card("b", "10.00")])
        led = build(self.conn, C1)
        self.assertEqual(led["counts"]["suspected_card_duplicates"], {"rows": 1, "value": "10.00"})
        self.assertEqual(led["totals"]["outflow"], "20.00")


if __name__ == "__main__":
    unittest.main()

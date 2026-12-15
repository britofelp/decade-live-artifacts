"""Rows the bank sends without a date: kept and reported, never dropped, dated or double counted."""

import datetime
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ledger import build
from ofb_mock.server import Transmitter, start
from sync import open_store, sync_cut

C1, C2, C3 = "2026-01-31", "2026-02-28", "2026-03-31"


@pytest.fixture
def conn(tmp_path):
    c = open_store(str(tmp_path / "store.sqlite"))
    yield c
    c.close()


def put(conn, cut, endpoint, resource, data):
    conn.execute(
        "INSERT INTO raw_responses (cut, sync_run, endpoint, resource, params, fetched_seq,"
        " http_status, sha256, body) VALUES (?,1,?,?,'{}',1,200,'x',?)",
        (cut, endpoint, resource, json.dumps({"data": data}).encode()),
    )


def account_row(tid, amount, when):
    return {
        "transactionId": tid,
        "transactionName": "SYNTHETIC ROW",
        "type": "PIX",
        "creditDebitType": "DEBITO",
        "transactionDateTime": when,
        "transactionAmount": {"amount": amount, "currency": "BRL"},
        "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
    }


def card_row(tid, amount):
    return {
        "transactionId": tid,
        "transactionName": "SYNTHETIC SHOP",
        "transactionType": "PAGAMENTO",
        "creditDebitType": "DEBITO",
        "amount": {"amount": amount, "currency": "BRL"},
    }


def stored(conn, key):
    return conn.execute(
        "SELECT date, month, status, role, counted, cents FROM ledger_entries WHERE key=?", (key,)
    ).fetchone()


def test_posted_row_without_a_date_is_kept_and_reported(conn):
    rows = [account_row("a", "10.00", "2026-01-10T00:00:00Z"), account_row("b", "7.00", None)]
    put(conn, C1, "accounts.transactions", "acc", rows)
    put(conn, C1, "cards.bill-transactions", "card/bill", [card_row("c", "5.00")])
    led = build(conn, C1)
    assert [m["month"] for m in led["months"]] == ["2026-01"]
    assert led["totals"]["outflow"] == "10.00"
    assert led["counts"]["transactions_total"] == 3
    assert led["counts"]["no_date"] == 2
    assert led["totals"]["excluded"]["no_date"] == "12.00"
    assert stored(conn, "acc|acc|b") == (None, None, "posted", "no_date", 0, 700)
    assert stored(conn, "card|card|c") == (None, None, "posted", "no_date", 0, 500)


def test_row_is_counted_once_its_date_arrives(conn):
    put(conn, C1, "accounts.transactions", "acc", [account_row("b", "7.00", None)])
    assert build(conn, C1)["months"] == []
    put(conn, C2, "accounts.transactions", "acc", [account_row("b", "7.00", "2026-01-10")])
    led = build(conn, C2)
    assert "no_date" not in led["counts"]
    assert led["totals"]["outflow"] == "7.00"
    assert [r["month"] for r in led["restated_closed_months"]] == ["2026-01"]


def test_undated_loan_release_exchange_and_bill_payment_are_reported(conn):
    put(
        conn, C1, "loans.payments", "loan", {"releases": [{"paymentId": "p", "paidAmount": "3.00"}]}
    )
    value = {"amount": "4.00", "currency": "BRL"}
    put(
        conn,
        C1,
        "exchanges.detail",
        "op",
        {"operationType": "VENDA", "localCurrencyOperationValue": value},
    )
    bill = {"billId": "b", "dueDate": "2026-01-10", "payments": [{"amount": "9.00"}]}
    put(conn, C1, "cards.bills", "card", [bill])
    led = build(conn, C1)
    assert led["totals"]["outflow"] == "0.00"
    assert led["counts"]["no_date"] == 3
    # the bill payment is in the count only: a bill payment never counts, dated or not
    assert led["totals"]["excluded"]["no_date"] == "7.00"
    kinds = conn.execute("SELECT kind FROM ledger_entries ORDER BY kind").fetchall()
    assert kinds == [("bill_payment",), ("fx_op",), ("loan_release",)]


def test_nothing_is_reported_when_every_row_has_a_date(conn):
    put(conn, C1, "accounts.transactions", "acc", [account_row("a", "10.00", "2026-01-10")])
    led = build(conn, C1)
    assert "no_date" not in led["counts"]
    assert "no_date" not in led["totals"]["excluded"]


@pytest.fixture
def export(tmp_path):
    """One card whose only bill was paid on 2026-01-12 and has no due date."""
    bill = {
        "billId": "b1",
        "payments": [
            {"paymentDate": "2026-01-12", "amount": "30.00", "valueType": "VALOR_PAGAMENTO_FATURA"}
        ],
    }
    purchase = dict(
        card_row("t1", "30.00"),
        transactionDateTime="2026-01-05T00:00:00Z",
        billPostDate="2026-01-10",
        billId="b1",
    )
    cards = [
        {"id": "card", "transactions": [], "bills": [{"bill": bill, "transactions": [purchase]}]}
    ]
    (tmp_path / "credit_cards.json").write_text(json.dumps(cards), encoding="utf-8")
    return str(tmp_path)


def bills_at(export, as_of, query=""):
    path = "/open-banking/credit-cards-accounts/v2/accounts/card/bills" + query
    status, body, _ = Transmitter(export, as_of).handle("GET", path)
    assert status == 200
    return [b["billId"] for b in json.loads(body)["data"]]


def test_paid_bill_without_due_date_is_served_once_its_payment_is_visible(export):
    window = "?fromDueDate=2025-12-01&toDueDate=2026-03-31"
    assert bills_at(export, "2026-01-11", window) == []
    assert bills_at(export, "2026-01-12", window) == ["b1"]
    assert bills_at(export, "2026-03-31", "?fromDueDate=2026-03-01&toDueDate=2026-03-31") == ["b1"]


def test_bill_without_due_date_is_not_duplicated_by_monthly_syncs(export, conn):
    transmitter = Transmitter(export)
    server, base = start(transmitter)
    try:
        for n, cut in enumerate((C1, C2, C3), 1):
            transmitter.as_of = datetime.date.fromisoformat(cut)
            assert sync_cut(conn, base, cut)["errors"] == 0
            led = build(conn, cut)
            # raw store: one bills response per sync, and the bill's rows fetched a single time
            fetched = dict(
                conn.execute(
                    "SELECT endpoint, COUNT(*) FROM raw_responses WHERE endpoint LIKE 'cards.bill%'"
                    " GROUP BY endpoint"
                )
            )
            assert fetched == {"cards.bills": n, "cards.bill-transactions": 1}
            # ledger: one purchase and one payment, whatever the number of syncs
            keys = conn.execute("SELECT key FROM ledger_entries ORDER BY key").fetchall()
            assert keys == [("card|card|t1",), ("pay|card|b1|0",)]
            assert led["totals"]["outflow"] == "30.00"
            assert led["restated_closed_months"] == []
    finally:
        server.shutdown()
        server.server_close()

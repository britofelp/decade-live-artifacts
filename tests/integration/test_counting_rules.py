"""Ledger rules: foreign rows without BRL, bill-only FX check, pending same-id, loan mirrors, restatements, cross-id
CC/BT duplicates."""

import json

import pytest

from cashflow.ingest.ledger import build, fx_check
from cashflow.ingest.sync import open_store

C1, C2 = "2026-01-31", "2026-02-28"


def card(tid, amount, cur="BRL", brl=None, date="2026-01-10", post="2026-01-15", **kw):
    r = {
        "transactionId": tid,
        "transactionName": "SYNTHETIC SHOP",
        "creditDebitType": "DEBITO",
        "transactionType": "PAGAMENTO",
        "transactionDateTime": date + "T00:00:00Z",
        "billPostDate": post,
        "amount": {"amount": amount, "currency": cur},
        "brazilianAmount": {"amount": brl, "currency": "BRL"} if brl else None,
    }
    r.update(kw)
    return r


def acc(tid, amount, typ, date="2026-01-10", direction="DEBITO"):
    return {
        "transactionId": tid,
        "transactionName": "SYNTHETIC ROW",
        "type": typ,
        "creditDebitType": direction,
        "transactionDateTime": date + "T00:00:00Z",
        "transactionAmount": {"amount": amount, "currency": "BRL"},
        "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
    }


@pytest.fixture
def conn(tmp_path):
    conn = open_store(str(tmp_path / "s.sqlite"))
    yield conn
    conn.close()


@pytest.fixture
def put(conn):
    """Store one response body as the sync would."""

    def put(cut, endpoint, resource, data):
        conn.execute(
            "INSERT INTO raw_responses (cut, sync_run, endpoint, resource, params, fetched_seq,"
            " http_status, sha256, body) VALUES (?,1,?,?,'{}',1,200,'x',?)",
            (cut, endpoint, resource, json.dumps({"data": data}).encode()),
        )

    return put


def test_foreign_row_without_brl_is_excluded_and_flagged(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "100.00", "USD"), card("b", "10.00")])
    led = build(conn, C1)
    assert led["totals"]["outflow"] == "10.00"
    assert led["counts"]["fx_missing_brl"] == 1


def test_bill_only_fx_checked_against_card_rate(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "100.00", "USD", "500.00")])
    put(
        C1,
        "cards.bill-transactions",
        "k/b1",
        [
            card("b", "10.00", "USD", "51.00"),
            card("c", "10.00", "USD", "1.75"),
            card("d", "10.00", "USD", "20.00"),
            card("e", "10.00", "EUR", "60.00"),
        ],
    )
    assert build(conn, C1)["counts"]["bill_only_fx_check"] == {
        "ok": 1,
        "tax_sized": 1,
        "odd": 1,
        "no_reference": 1,
    }
    assert fx_check(5, None) == "no_reference"


def test_same_id_still_pending_is_not_replaced(conn, put):
    put(C1, "cards.transactions-current", "k", [card("a", "10.00", post="2026-02-15")])
    put(C1, "cards.transactions", "k", [card("a", "10.00", post="2026-02-15")])
    led = build(conn, C1)
    assert (led["counts"]["pending"], led["counts"]["replaced_by_id"]) == (1, 0)
    assert build(conn, C2)["counts"]["replaced_by_id"] == 1


def test_loan_mirror_needs_a_credit_operation_debit(conn, put):
    rel = {
        "releases": [
            {"paymentId": "p", "instalmentId": "1", "paidDate": "2026-01-10", "paidAmount": "2.00"}
        ]
    }
    put(C1, "loans.payments", "L", rel)
    put(C1, "accounts.transactions", "A", [acc("x", "2.00", "PIX")])
    led = build(conn, C1)
    assert led["counts"]["mirrors"]["loan_release_mirrored_by_account"] == 0
    put(C1, "accounts.transactions", "A", [acc("y", "2.00", "OPERACAO_CREDITO")])
    led = build(conn, C1)
    assert led["counts"]["mirrors"]["loan_release_mirrored_by_account"] == 1


def test_restated_closed_month_is_disclosed(conn, put):
    put(C1, "accounts.transactions", "A", [acc("x", "300.00", "OUTROS", "2026-01-30")])
    assert build(conn, C1)["restated_closed_months"] == []
    put(
        C2,
        "cards.bills",
        "k",
        [{"billId": "b", "payments": [{"paymentDate": "2026-02-02", "amount": "300.00"}]}],
    )
    r = build(conn, C2)["restated_closed_months"]
    assert [(x["month"], x["outflow_change"], x["causes"]) for x in r] == [
        ("2026-01", "-300.00", {"became mirror_bill_payment": 1})
    ]


def test_cross_id_duplicate_is_collapsed_cc_wins(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00", billId="b1")])
    put(C1, "cards.bill-transactions", "k/b1", [card("b", "10.00", billId="b1")])
    led = build(conn, C1)
    assert led["counts"]["card_cross_id_duplicates"] == {
        "pairs": 1,
        "posted_value_removed": "10.00",
        "ambiguous_rows": 0,
        "kept_posted_bt_over_pending_cc": 0,
    }
    assert led["totals"]["outflow"] == "10.00"
    assert led["totals"]["excluded"]["duplicate_cross_id"] == "10.00"
    links = conn.execute("SELECT kind, from_key, to_key FROM ledger_links").fetchall()
    assert links == [("duplicate_cross_id", "card|k|b", "card|k|a")]
    status = dict(conn.execute("SELECT key, status FROM ledger_entries").fetchall())
    assert (status["card|k|a"], status["card|k|b"]) == ("posted", "duplicate")


def test_identical_same_day_purchases_without_counterpart_are_kept(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00"), card("b", "10.00")])
    put(
        C1,
        "cards.bill-transactions",
        "k/b1",
        [card("c", "10.00"), card("d", "10.00"), card("e", "10.00")],
    )
    led = build(conn, C1)
    dup = led["counts"]["card_cross_id_duplicates"]
    assert (
        dup["pairs"] == 2
    )  # one-to-one: two CC rows pair with two BT rows, the third BT row stays
    assert dup["ambiguous_rows"] == 5
    assert led["totals"]["outflow"] == "30.00"


def test_two_identical_purchases_in_one_list_are_both_kept(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00"), card("b", "10.00")])
    led = build(conn, C1)
    assert led["counts"]["card_cross_id_duplicates"]["pairs"] == 0
    assert led["totals"]["outflow"] == "20.00"


def test_instalments_are_not_merged(conn, put):
    put(
        C1,
        "cards.transactions",
        "k",
        [card("a", "10.00", post="2026-01-15", chargeIdentificator="1/3", chargeNumber=1)],
    )
    put(
        C1,
        "cards.bill-transactions",
        "k/b2",
        [card("b", "10.00", post="2026-01-15", chargeIdentificator="2/3", chargeNumber=2)],
    )
    put(
        C1, "cards.bill-transactions", "k/b3", [card("c", "10.00", post="2026-01-20")]
    )  # no instalment
    led = build(conn, C1)
    assert led["counts"]["card_cross_id_duplicates"]["pairs"] == 0
    assert led["totals"]["outflow"] == "30.00"


def test_different_bills_are_not_merged(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00", billId="b1")])
    put(C1, "cards.bill-transactions", "k/b2", [card("b", "10.00", billId="b2")])
    assert build(conn, C1)["counts"]["card_cross_id_duplicates"]["pairs"] == 0


def test_tax_line_next_to_its_purchase_stays_separate(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00", "USD", "50.00", chargeNumber=1)])
    put(
        C1,
        "cards.bill-transactions",
        "k/b1",
        [
            card("b", "10.00", "USD", "50.00", chargeNumber=0),
            card("c", "10.00", "USD", "1.75", chargeNumber=0, transactionType="OUTROS"),
        ],
    )
    led = build(conn, C1)
    assert led["counts"]["card_cross_id_duplicates"]["pairs"] == 1
    assert led["totals"]["outflow"] == "51.75"  # purchase once, IOF line kept
    status = dict(conn.execute("SELECT key, status FROM ledger_entries").fetchall())
    assert (status["card|k|b"], status["card|k|c"]) == ("duplicate", "posted")


def test_charge_number_0_and_1_mean_no_instalments(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00", chargeNumber=1)])
    put(C1, "cards.bill-transactions", "k/b1", [card("b", "10.00", chargeNumber=0)])
    led = build(conn, C1)
    assert led["counts"]["card_cross_id_duplicates"]["pairs"] == 1
    assert led["totals"]["outflow"] == "10.00"


def test_pending_cc_copy_gives_way_to_posted_bt_copy(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00", post="0001-01-01")])
    put(C1, "cards.bill-transactions", "k/b1", [card("b", "10.00")])
    led = build(conn, C1)
    assert led["counts"]["card_cross_id_duplicates"]["kept_posted_bt_over_pending_cc"] == 1
    assert led["totals"]["outflow"] == "10.00"  # the purchase stays in the cut
    status = dict(conn.execute("SELECT key, status FROM ledger_entries").fetchall())
    assert (status["card|k|a"], status["card|k|b"]) == ("duplicate", "posted")


def test_different_names_need_counterparty_and_mcc_match(conn, put):
    put(C1, "cards.transactions", "k", [card("a", "10.00", transactionType="TARIFA")])
    put(
        C1,
        "cards.bill-transactions",
        "k/b1",
        [card("b", "10.00", transactionType="TARIFA", transactionName="SYNTHETIC OTHER")],
    )
    assert build(conn, C1)["counts"]["card_cross_id_duplicates"]["pairs"] == 0

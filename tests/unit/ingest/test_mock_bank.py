"""Mock transmitter: visibility by cut, pagination, monthly caps. Synthetic fixtures only."""

import json
import os
import shutil

from cashflow.ingest.ofb_mock.server import ACC, CARD, EX, Transmitter
from tests.helpers.builders import FIX

A, K = "acc-synth-A", "card-synth-A"


def get(t, path):
    st, body, headers = t.handle("GET", path)
    return st, (json.loads(body) if body else None), headers, body


def ids(env):
    return sorted(r["transactionId"] for r in env["data"])


def test_account_rows_by_booking_date():
    t = Transmitter(FIX, "2026-01-31")
    st, env, _, _ = get(t, ACC + "/%s/transactions?page-size=1000" % A)
    assert st == 200
    assert ids(env) == ["a-01", "a-02", "a-04", "a-09", "a-10"]
    t.as_of = t.as_of.replace(month=3)  # 2026-03-31
    st, env, _, _ = get(t, ACC + "/%s/transactions?page-size=1000&fromBookingDate=2026-03-01" % A)
    assert ids(env) == ["a-08"]  # pending row served from its own date, unchanged
    assert env["data"][0]["completedAuthorisedPaymentType"] == "TRANSACAO_PROCESSANDO"


def test_rows_served_unchanged():
    with open(os.path.join(FIX, "accounts.json"), encoding="utf-8") as f:
        src = {r["transactionId"]: r for r in json.load(f)[0]["transactions"]}
    t = Transmitter(FIX, "2026-03-31")
    _, env, _, _ = get(t, ACC + "/%s/transactions?page-size=1000" % A)
    for r in env["data"]:
        assert r == src[r["transactionId"]]
        assert list(r.keys()) == list(src[r["transactionId"]].keys())


def test_transactions_current_last_7_days():
    t = Transmitter(FIX, "2026-01-31")
    _, env, _, _ = get(t, ACC + "/%s/transactions-current" % A)
    assert ids(env) == ["cur-1", "cur-2"]
    t = Transmitter(FIX, "2026-02-28")
    _, env, _, _ = get(t, ACC + "/%s/transactions-current" % A)
    assert ids(env) == []


def test_card_future_rows_served_from_transaction_date():
    t = Transmitter(FIX, "2026-01-31")
    _, env, _, _ = get(t, CARD + "/%s/transactions?page-size=1000" % K)
    assert ids(env) == [
        "c-01",
        "c-02",
        "c-03",
        "c-04",
    ]  # c-04 billPostDate 2026-02-15, flagged by itself
    t = Transmitter(FIX, "2026-03-31")
    _, env, _, _ = get(t, CARD + "/%s/transactions?page-size=1000" % K)
    assert "c-06" in ids(env)  # 0001-01-01 placeholder, visible from its transaction date


def test_bill_visible_after_due_and_payments():
    t = Transmitter(FIX, "2026-02-08")  # due date reached, payment (02-09) not yet
    _, env, _, _ = get(t, CARD + "/%s/bills" % K)
    assert env["data"] == []
    st, _, _, _ = get(t, CARD + "/%s/bills/bill-1/transactions" % K)
    assert st == 404
    t = Transmitter(FIX, "2026-02-09")
    _, env, _, _ = get(t, CARD + "/%s/bills" % K)
    assert [b["billId"] for b in env["data"]] == ["bill-1"]
    _, env, _, _ = get(t, CARD + "/%s/bills/bill-1/transactions" % K)
    assert ids(env) == ["c-01", "c-02", "c-07"]


def test_exchange_events_and_releases_filtered():
    t = Transmitter(FIX, "2026-01-21")
    _, env, _, _ = get(t, EX + "/fx-synth-1/events")
    assert len(env["data"]) == 1
    _, env, _, _ = get(t, "/open-banking/loans/v2/contracts/loan-synth-1/payments")
    assert env["data"]["releases"] == []
    t = Transmitter(FIX, "2026-02-28")
    _, env, _, _ = get(t, "/open-banking/loans/v2/contracts/loan-synth-1/payments")
    assert [r["paymentId"] for r in env["data"]["releases"]] == ["rel-1"]


def test_control_endpoint_sets_as_of():
    t = Transmitter(FIX)
    st, _, _, _ = get(t, ACC)
    assert st == 503
    st, _, _ = t.handle("PUT", "/__mock/as-of?date=2026-01-31")
    assert st == 200
    assert t.as_of.isoformat() == "2026-01-31"


def test_customer_data_never_loaded():
    t = Transmitter(FIX, "2026-01-31")
    assert "customer_data" not in t.data


def test_pages_and_links():
    t = Transmitter(FIX, "2026-03-31")
    seen, path, pages = [], ACC + "/%s/transactions?page-size=4" % A, 0
    while path:
        st, env, _, _ = get(t, path)
        assert st == 200
        assert len(env["data"]) <= 4
        seen += [r["transactionId"] for r in env["data"]]
        assert env["meta"]["totalRecords"] == 10
        assert env["meta"]["totalPages"] == 3
        path = env["links"].get("next")
        pages += 1
    assert pages == 3
    assert len(seen) == 10
    assert len(set(seen)) == 10


def test_default_and_max_page_size():
    t = Transmitter(FIX, "2026-03-31")
    _, env, _, _ = get(t, ACC + "/%s/transactions" % A)
    assert env["meta"]["totalPages"] == 1  # 10 rows < default 25
    st, _, _, _ = get(t, ACC + "/%s/transactions?page-size=1001" % A)
    assert st == 422
    st, _, _, _ = get(t, ACC + "/%s/transactions?page-size=1000" % A)
    assert st == 200


def test_full_history_cap_8_then_423():
    t = Transmitter(FIX, "2026-03-31")
    p = ACC + "/%s/transactions?page-size=4" % A
    for i in range(8):
        st, _, h, _ = get(t, p)
        assert st == 200
        assert h["X-Mock-Call-Cap"] == "8"
        assert h["X-Mock-Calls-Used"] == str(i + 1)
        st, _, _, _ = get(t, p + "&page=2")  # pagination: never counted, never blocked
        assert st == 200
    st, env, _, _ = get(t, p)
    assert st == 423
    assert env["errors"][0]["code"] == "LIMITE_MENSAL_EXCEDIDO"
    st, _, _, _ = get(t, p + "&page=3")
    assert st == 200


def test_short_window_and_other_classes():
    t = Transmitter(FIX, "2026-03-31")
    _, _, h, _ = get(
        t, ACC + "/%s/transactions?fromBookingDate=2026-03-25&toBookingDate=2026-03-31" % A
    )
    assert h["X-Mock-Call-Cap"] == "240"
    _, _, h, _ = get(t, ACC + "/%s/transactions-current" % A)
    assert h["X-Mock-Call-Cap"] == "240"
    _, _, h, _ = get(t, CARD + "/%s/bills" % K)
    assert h["X-Mock-Call-Cap"] == "30"


def test_cap_is_per_month_and_resource_and_errors_do_not_count():
    t = Transmitter(FIX, "2026-03-31")
    p = ACC + "/%s/transactions" % A
    for _ in range(3):
        assert get(t, p + "?page-size=5000")[0] == 422  # 4XX: not counted
    for _ in range(8):
        assert get(t, p)[0] == 200
    assert get(t, p)[0] == 423
    assert get(t, CARD + "/%s/transactions" % K)[0] == 200  # other resource: own counter
    t.as_of = t.as_of.replace(month=4, day=30)  # new month: fresh counter
    assert get(t, p)[0] == 200


CUSTOMER_PATHS = (
    "/open-banking/customers/v2/personal/identifications",
    "/customer_data",
    "/__mock/window",
)


def test_mock_server_never_opens_customer_data(tmp_path, monkeypatch):
    for name in os.listdir(FIX):
        shutil.copy(os.path.join(FIX, name), str(tmp_path))
    (tmp_path / "customer_data.json").write_text(
        '{"marker": "SYNTH-CUSTOMER-SENTINEL"}', encoding="utf-8"
    )
    real_open = open
    opened = []

    def spy(file, *a, **kw):
        opened.append(os.path.basename(str(file)))
        return real_open(file, *a, **kw)

    with monkeypatch.context() as m:
        m.setattr("builtins.open", spy)
        t = Transmitter(str(tmp_path), "2026-01-31")
    assert "accounts.json" in opened  # the spy saw the reads
    assert "customer_data.json" not in opened
    for path in CUSTOMER_PATHS:
        _, body, _ = t.handle("GET", path)
        assert b"SYNTH-CUSTOMER-SENTINEL" not in (body or b"")

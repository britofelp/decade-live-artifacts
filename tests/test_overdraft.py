"""Overdraft interest and IOF reach us twice: as a payment in the contract and as the account's own
debit. They are counted once, and only on strong evidence that the two are the same charge."""

import json

import pytest

from cashflow.analyse.analysis import analyse, trace
from cashflow.analyse.views import render
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.ingest.ledger import build
from cashflow.ingest.sync import open_store

CUT = "2026-01-31"
INTEREST = {"type": "ENCARGOS_JUROS_CHEQUE_ESPECIAL", "name": "COBRANCA JUROS"}
IOF = {"type": "OUTROS", "name": "COBRANCA I.O.F. IOF Saldo Devedor Conta"}


@pytest.fixture
def conn():
    conn = open_store(":memory:")
    yield conn
    conn.close()


def put(conn, endpoint, resource, data):
    conn.execute(
        "INSERT INTO raw_responses (cut, sync_run, endpoint, resource, params, fetched_seq,"
        " http_status, sha256, body) VALUES (?,1,?,?,'{}',1,200,'x',?)",
        (CUT, endpoint, resource, json.dumps({"data": data}).encode()),
    )


def charge(amount="7.22", date="2026-01-03", tid="debit", **mark):
    mark = mark or INTEREST
    return {
        "transactionId": tid,
        "transactionName": mark["name"],
        "type": mark["type"],
        "creditDebitType": mark.get("direction", "DEBITO"),
        "transactionDateTime": date + "T00:00:00Z",
        "transactionAmount": {"amount": amount, "currency": "BRL"},
        "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
    }


def book(conn, debits, releases=(("7.22", "2026-01-02"),), product="CHEQUE_ESPECIAL", accounts=1):
    """One contract and its releases, with the debits on the first account. Returns the ledger."""
    ids = ["A%d" % i for i in range(accounts)]
    put(conn, "accounts.list", "", [{"accountId": a} for a in ids])
    put(conn, "loans.list", "", [{"contractId": "L", "productSubType": product}])
    rows = [
        {"paymentId": "p%d" % i, "paidDate": date, "paidAmount": amount}
        for i, (amount, date) in enumerate(releases)
    ]
    put(conn, "loans.payments", "L", {"releases": rows})
    put(conn, "accounts.transactions", "A0", debits)
    return build(conn, CUT)


def paired(led):
    return led["counts"]["mirrors"]["loan_release_mirrored_by_account"]


@pytest.mark.parametrize("mark", [INTEREST, IOF], ids=["interest by type", "iof by description"])
@pytest.mark.parametrize("date", ["2026-01-01", "2026-01-02", "2026-01-03"])
def test_the_charge_is_counted_once_as_the_account_debit(conn, mark, date):
    led = book(conn, [charge(date=date, **mark)])
    assert led["totals"]["outflow"] == "7.22"
    assert led["totals"]["excluded"]["mirror_loan_release"] == "7.22"
    rows = conn.execute("SELECT kind, role, counted FROM ledger_entries ORDER BY kind").fetchall()
    assert rows == [("account", "normal", 1), ("loan_release", "mirror_loan_release", 0)]
    links = conn.execute("SELECT kind, to_key, cents_gap FROM ledger_links").fetchall()
    assert links == [("mirror_loan_release", "acc|A0|debit", 0)]
    assert "overdraft_releases_ambiguous" not in led["counts"]


FOREIGN_IOF = {"type": "ENCARGOS_JUROS_CHEQUE_ESPECIAL", "name": "IOF DEBITO EXTERIOR"}
WEAK = {
    "one cent apart": {"amount": "7.23"},
    "two days apart": {"date": "2026-01-04"},
    "nothing marks it": {"type": "OUTROS", "name": "SYNTHETIC ROW"},
    "a loan instalment": {"type": "OPERACAO_CREDITO", "name": "SYNTHETIC ROW"},
    "iof on something else": {"type": "OUTROS", "name": "IOF CAMBIO"},
    "iof on something else, typed as overdraft": FOREIGN_IOF,
    "money in": dict(INTEREST, direction="CREDITO"),
}


@pytest.mark.parametrize("change", WEAK.values(), ids=WEAK.keys())
def test_each_missing_piece_of_evidence_leaves_both_counted(conn, change):
    led = book(conn, [charge(**change)])
    assert paired(led) == 0
    assert led["counts"]["loan_releases_counted_unmatched"] == 1
    assert "overdraft_releases_ambiguous" not in led["counts"]


def test_only_an_overdraft_contract_is_paired_this_way(conn):
    assert paired(book(conn, [charge()], product="CREDITO_PESSOAL_SEM_CONSIGNACAO")) == 0


def test_with_two_accounts_the_account_is_not_known(conn):
    led = book(conn, [charge()], accounts=2)
    assert paired(led) == 0
    assert led["counts"]["overdraft_releases_ambiguous"] == 1


def test_two_possible_debits_leave_everything_counted_and_reported(conn):
    led = book(conn, [charge(tid="x"), charge(tid="y", **IOF)])
    assert (paired(led), led["totals"]["outflow"]) == (0, "21.66")
    assert led["counts"]["overdraft_releases_ambiguous"] == 1
    dec.init(conn)
    rows = jd.resolve(conn, CUT, None)
    page = render(conn, "U9", CUT, led, analyse(conn, rows, led), rows)
    assert "overdraft charges that may be counted twice" in page


def test_one_debit_never_covers_two_releases(conn):
    led = book(conn, [charge()], releases=[("7.22", "2026-01-02"), ("7.22", "2026-01-03")])
    assert (paired(led), led["totals"]["outflow"]) == (0, "21.66")
    assert led["counts"]["overdraft_releases_ambiguous"] == 2


def test_a_release_with_no_debit_stays_counted(conn):
    """A mortgage instalment the bank lists before, or without, the account debit."""
    put(conn, "financings.list", "", [{"contractId": "F", "productSubType": "SFH"}])
    row = {"paymentId": "p", "instalmentId": "1", "paidDate": "2026-01-21", "paidAmount": "2139.49"}
    put(conn, "financings.payments", "F", {"releases": [row]})
    led = book(conn, [charge()])
    assert paired(led) == 1  # the overdraft one
    assert led["totals"]["outflow"] == "2146.71"
    assert led["counts"]["loan_releases_counted_unmatched"] == 1


def test_the_trace_says_why_the_release_is_not_counted(conn):
    book(conn, [charge()])
    key = conn.execute("SELECT key FROM ledger_entries WHERE kind='loan_release'").fetchone()[0]
    text = "\n".join(trace(conn, [], {"cut": CUT, "rows": []}, tx=key))
    assert "not counted: mirror_loan_release" in text
    assert "acc|A0|debit" in text

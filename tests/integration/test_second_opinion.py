"""The product's figures against a second opinion: bank.py, which reads the exports by itself and shares no code with it."""

import re
import unicodedata

import pytest
from bank import Bank


@pytest.fixture(scope="module")
def bank(user):
    return Bank(user)


def cents(text):
    return int(text.replace(".", ""))


def test_every_month_has_the_same_income_and_spending(ledger, bank):
    product = {m["month"]: (cents(m["inflow"]), cents(m["outflow"])) for m in ledger["months"]}
    assert len(product) == 13
    assert product == bank.months()


def test_paying_a_card_bill_is_never_spending(ledger, bank):
    """What both leave out, and that adding it back would be a large mistake."""
    left_out = sum(e.cents for e in bank.bill_debits)
    assert ledger["counts"]["mirrors"]["account_debit_bill_payment"] == len(bank.bill_debits)
    assert ledger["counts"]["mirrors"]["card_credit_bill_payment"] == len(bank.bill_credits)
    assert cents(ledger["totals"]["excluded"]["mirror_bill_payment"]) == left_out > 20_000_000


def test_a_purchase_sent_twice_counts_once(ledger, bank):
    assert ledger["counts"]["card_cross_id_duplicates"]["pairs"] == bank.copies
    assert (bank.user == 2) == (bank.copies == 0)  # U1 and U3 have such rows


def test_open_instalment_plans(app, user, bank):
    purchases, monthly, left = bank.open_plans()
    said = next(
        x["title"] + " " + x["text"]
        for x in app.page(user, None)["insights"]
        if x["scope"] == "plans"
    )
    assert re.search(r"\b%d compras? parceladas?" % purchases, said)
    assert {brl(monthly), brl(left)} <= set(re.findall(r"[\d.]+,\d\d", said))


def brl(n):
    return f"{n / 100:,.2f}".translate(str.maketrans(",.", ".,"))


def payee(e):
    """Who was paid: the document number, or the description without its digits; "" for one word, such as Hotel, which names
    nobody. Never our own categories or keys."""
    if e.doc and re.sub(r"\D", "", e.doc):
        return re.sub(r"\D", "", e.doc)
    name = unicodedata.normalize("NFKD", e.name).encode("ascii", "ignore").decode().lower()
    words = re.sub(r"[^a-z]+", " ", name).split()
    return " ".join(words) if len(words) > 1 else ""


@pytest.fixture(scope="module")
def spending(app, user, bank):
    """(one-off rows, fixed rows, all spending rows) of the page as (day, cents), and the bank's rows by the same pair."""
    page = app.page(user, None)
    shown = {
        s: [
            (r["date"], r["row_cents"])
            for m in page["monthly"]["months"]
            for r in app.detail(user, None, s, m["m"])["rows"]
        ]
        for s in ("one", "fix", "out")
    }
    rows = {}
    for e in bank.entries:
        if e.way == "DEBITO":
            rows.setdefault((e.day, e.cents), []).append(e)
    return page, shown, rows


def months_paid(bank, who):
    return {e.day[:7] for e in bank.entries if e.way == "DEBITO" and payee(e) == who}


def test_nobody_behind_a_one_off_payment_was_paid_in_another_month(spending, bank):
    _, shown, rows = spending
    for at in shown["one"]:
        assert any(payee(e) == "" or len(months_paid(bank, payee(e))) == 1 for e in rows[at]), at


def test_no_large_payment_to_somebody_paid_once_is_missing_from_the_one_offs(spending, bank):
    page, shown, rows = spending
    large = [at for at in shown["out"] if at[1] >= page["monthly"]["threshold"]]
    assert large
    for at in large:
        if at in rows and all(e.doc and len(months_paid(bank, payee(e))) == 1 for e in rows[at]):
            assert at in shown["one"] + shown["fix"], at

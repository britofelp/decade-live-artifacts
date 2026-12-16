"""Verifiability.

The brief: "Steps can be asserted on, intermediates inspected, every conclusion traced to the data and decisions behind it.
Verifiable beats taken-on-faith." (docs/00-case-brief.md, P4)

On the three real exports, as the page shows them. A figure is followed all the way: figure -> rows -> decision -> the bank's
stored reply -> the export file.
"""

import hashlib
import json
import os
import shutil
import sqlite3
from contextlib import closing
from decimal import ROUND_HALF_UP, Decimal

import pytest

from cashflow import paths
from cashflow.web import server
from tests.helpers.builders import quiet_main
from tests.helpers.person import Person

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

GUESS = "Não confirmado, provável: "


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    root = tmp_path_factory.mktemp("stores")
    shutil.copytree(os.path.join(ROOT, "storage", "main"), str(root / "storage" / "main"))
    app = server.App(paths.under(str(root)), os.path.join(ROOT, "data", "openfinance"))
    yield app
    for v in app.views.values():
        v.conn.close()


@pytest.fixture(scope="module", params=[1, 2, 3], ids=["U1", "U2", "U3"])
def user(request):
    return request.param


def cents(t):
    """What a row of the bank's reply is worth, whatever kind of reply it is."""
    for field in ("transactionAmount", "amount", "localCurrencyOperationValue", "paidAmount"):
        v = t.get(field)
        if v is not None:
            v = v if isinstance(v, dict) else {"amount": v, "currency": "BRL"}
            if v["currency"] != "BRL":
                v = t["brazilianAmount"]
            return int((Decimal(v["amount"]) * 100).quantize(Decimal(1), ROUND_HALF_UP))
    return None


def figures(x):
    """Every part of the page that shows cents and can be opened: (scope, cents)."""
    if isinstance(x, dict):
        here = (
            [(x["scope"], x["cents"])]
            if isinstance(x.get("scope"), str) and isinstance(x.get("cents"), int)
            else []
        )
        return here + [f for v in x.values() for f in figures(v)]
    return [f for v in x for f in figures(v)] if isinstance(x, list) else []


def test_every_month_s_figures_open_to_rows_that_add_up(app, user):
    months = app.page(user, None)["monthly"]["months"]
    assert len(months) == 13
    for m in months:
        for scope in ("in", "out", "fix", "var", "one"):
            opened = app.detail(user, None, scope, m["m"])
            assert sum(r["cents"] for r in opened["rows"]) == opened["cents"] == m[scope], (
                m["m"],
                scope,
            )
        assert m["fix"] + m["var"] + m["one"] == m["out"]


def test_the_categories_of_a_month_add_up_to_its_spending(app, user):
    page = app.page(user, None)
    month = page["ref_month"]
    scopes = {s for s, _ in figures(page["recurring"])}
    assert len(scopes) > 5
    total = 0
    for s in scopes:
        opened = app.detail(user, None, s, month)
        assert sum(r["cents"] for r in opened["rows"]) == opened["cents"], s
        total += opened["cents"]
    assert total == app.detail(user, None, "out", month)["cents"]


def test_every_row_of_a_month_leads_to_the_bank_s_reply_and_to_who_decided(app, user):
    """The stored reply is the one named, unchanged, and it holds this very amount."""
    month = app.page(user, None)["ref_month"]
    rows = (
        app.detail(user, None, "in", month)["rows"] + app.detail(user, None, "out", month)["rows"]
    )
    waiting, guesses = {r["ref"] for r in app.detail(user, None, "open", month)["rows"]}, 0
    assert rows
    with closing(
        sqlite3.connect(os.path.join(ROOT, "storage", "main", "u%d.sqlite" % user))
    ) as store:
        for r in rows:
            t = app.trace(user, None, r["ref"])
            assert t["decisions"] and all(d["by"] and d["label"] for d in t["decisions"])
            last = t["decisions"][-1]
            if r["label"].startswith(
                GUESS
            ):  # a large guess: the category is the decision's, and it still waits for an answer
                assert r["label"] == GUESS + last["label"]
                assert (last["by"], last["confidence"]) == ("model", "média") and r[
                    "ref"
                ] in waiting
                guesses += 1
            else:
                assert r["label"] == last["label"]
            body, sha = store.execute(
                "SELECT body, sha256 FROM raw_responses WHERE id=?", (t["raw"]["id"],)
            ).fetchone()
            assert hashlib.sha256(body).hexdigest() == sha and sha.startswith(
                t["raw"]["sha"].replace(" ", "")
            )
            data = json.loads(bytes(body))["data"]
            found = data if isinstance(data, list) else data.get("releases") or [data]
            assert r["row_cents"] in {abs(cents(x) or 0) for x in found}
    assert guesses  # each of the three has some in July


def said(t):
    amount = t.get("transactionAmount") or t["amount"]
    return (
        Decimal(amount["amount"]).quantize(Decimal("0.0001")),
        amount["currency"],
        t["creditDebitType"],
        t["transactionDateTime"],
        t["transactionName"],
    )


def test_the_stored_replies_hold_what_the_export_says(user):
    """Nothing is edited on the way in: each stored transaction is in the export, with that amount, direction, time and name."""
    sent = {}
    for folder, _, names in os.walk(
        os.path.join(ROOT, "data", "openfinance", "openfinance-%d" % user)
    ):
        for name in set(names) & {"accounts.json", "credit_cards.json"}:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                for product in json.load(f):
                    bills = [t for b in product.get("bills") or [] for t in b["transactions"] or []]
                    for t in (
                        (product["transactions"] or [])
                        + (product["transactions_current"] or [])
                        + bills
                    ):
                        sent.setdefault(t["transactionId"], []).append(t)
    checked = 0
    with closing(
        sqlite3.connect(os.path.join(ROOT, "storage", "main", "u%d.sqlite" % user))
    ) as store:
        for (body,) in store.execute(
            "SELECT body FROM raw_responses WHERE endpoint IN ('accounts.transactions', 'cards.transactions')"
        ):
            for t in json.loads(bytes(body))["data"]:
                assert said(t) in [said(x) for x in sent[t["transactionId"]]]
                checked += 1
    assert checked > 1000


def test_a_stored_reply_cannot_be_changed_or_removed(tmp_path, user):
    copy = str(tmp_path / "store.sqlite")
    shutil.copy(os.path.join(ROOT, "storage", "main", "u%d.sqlite" % user), copy)
    with closing(sqlite3.connect(copy)) as store:
        for table in ("raw_responses", "decisions", "corrections", "llm_calls"):
            for change in ("DELETE FROM %s", "UPDATE %s SET cut='2020-01-31'"):
                with pytest.raises(sqlite3.DatabaseError, match="append-only"):
                    store.execute(change % table)


def test_the_command_line_traces_a_figure_to_its_rows_decisions_and_reply(tmp_path):
    p = Person(tmp_path / "person")
    p.pix("2026-01-05", "Pix enviado ZORBLAT LTDA", "200.10", doc="11222333000144")
    p.pix("2026-01-06", "Pix enviado ZORBLAT LTDA", "0.25", doc="11222333000144")
    p.run("2026-01-31")
    code, text = quiet_main(
        [
            "--user",
            "7",
            "--export-dir",
            p.export,
            "--runs-root",
            p.root,
            "--trace",
            "--label",
            "services",
            "--month",
            "2026-01",
        ]
    )
    assert code == 0
    assert "TOTAL out services 2026-01: 200.35" in text and "sum out 200.35" in text
    assert text.count("raw response") == text.count("ROW acc|A|") == 2
    assert "services (high) by fake-haiku" in text
    p.close()

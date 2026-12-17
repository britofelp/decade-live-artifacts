"""The second route to every expected number: reads an export directly, with no prototype code.

Written from the counting rules in benchmark/README.md, not from cashflow/ingest/ledger.py. `Book(export, cut)` holds what
a bank would have shown by `cut` and which of those rows count. Differences from the ledger on purpose: matching
is a maximum matching (augmenting paths), not greedy, so an agreement between the two is not the same code twice.
"""

from __future__ import annotations

import datetime as dt
import json
import os
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

Row = dict[str, Any]
PROCESSING = "TRANSACAO_PROCESSANDO"


def to_cents(value: Any) -> int:
    return int((Decimal(str(value)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def to_day(value: str | None) -> dt.date | None:
    if not value or value.startswith("0001"):
        return None
    return dt.date(int(value[:4]), int(value[5:7]), int(value[8:10]))


def load(export: str) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in ("accounts", "credit_cards", "credit_operations", "exchanges"):
        with open(os.path.join(export, name + ".json"), encoding="utf-8") as handle:
            out[name] = json.load(handle)
    return out


def maximum_matching(left: list[Row], right: list[Row], fits: Any) -> dict[str, str]:
    """Most pairs possible, nearest date tried first. Returns left id -> right id."""
    options = {
        a["id"]: sorted((abs((a["day"] - b["day"]).days), b["id"]) for b in right if fits(a, b))
        for a in left
    }
    taken: dict[str, str] = {}

    def place(a: str, seen: set) -> bool:
        for _, b in options[a]:
            if b not in seen:
                seen.add(b)
                if b not in taken or place(taken[b], seen):
                    taken[b] = a
                    return True
        return False

    for a in sorted(options, key=lambda k: (options[k][0][0] if options[k] else 99, k)):
        place(a, set())
    return {a: b for b, a in taken.items()}


def near(a: Row, b: Row) -> bool:
    return abs(a["cents"] - b["cents"]) <= 1 and abs((a["day"] - b["day"]).days) <= 7


class Book:
    """`dates` says whose posting date to believe when a purchase is in both lists: the card's or the bill's.
    Monthly totals that differ between the two are not objective, so they are kept out of the answer key."""

    def __init__(self, data: dict[str, Any], cut: str, dates: str = "listed") -> None:
        self.dates = dates
        self.cut = dt.date(*map(int, cut.split("-")))
        self.rows: dict[str, Row] = {}
        self.payments: list[Row] = []
        self._accounts(data["accounts"])
        self._cards(data["credit_cards"])
        self._moves(data)

    def _accounts(self, accounts: list[Any]) -> None:
        for account in accounts:
            for raw in account["transactions"] or []:
                day = to_day(raw["transactionDateTime"])
                assert day is not None
                if day <= self.cut:
                    pending = raw["completedAuthorisedPaymentType"] == PROCESSING
                    self.rows["acc|%s|%s" % (account["id"], raw["transactionId"])] = {
                        "day": day,
                        "cents": to_cents(raw["transactionAmount"]["amount"]),
                        "direction": "in" if raw["creditDebitType"] == "CREDITO" else "out",
                        "kind": "account",
                        "why_not": "pending" if pending else None,
                        "raw": raw,
                        "bought": day,
                    }

    def _cards(self, cards: list[Any]) -> None:
        for card in cards:
            listed = {
                r["transactionId"]: r
                for r in card["transactions"] or []
                if (to_day(r["transactionDateTime"]) or self.cut) <= self.cut
            }
            billed: dict[str, Any] = {}
            for entry in card["bills"] or []:
                bill = entry["bill"]
                shown = [
                    d
                    for d in [to_day(bill["dueDate"])]
                    + [to_day(p["paymentDate"]) for p in bill.get("payments") or []]
                    if d
                ]
                if not shown or max(shown) > self.cut:
                    continue
                for number, pay in enumerate(bill.get("payments") or []):
                    self.payments.append(
                        {
                            "id": "%s|%s|%d" % (card["id"], bill["billId"], number),
                            "card": card["id"],
                            "cents": to_cents(pay["amount"]),
                            "day": to_day(pay["paymentDate"]),
                        }
                    )
                for raw in entry["transactions"] or []:
                    if (to_day(raw["transactionDateTime"]) or self.cut) <= self.cut:
                        billed[raw["transactionId"]] = raw
            for tid in list(listed) + [t for t in billed if t not in listed]:
                raw = listed.get(tid) or billed[tid]
                dated = billed.get(tid, raw) if self.dates == "billed" else raw
                posted = to_day(dated["billPostDate"])
                bought = to_day(raw["transactionDateTime"])
                amount = (
                    raw["amount"] if raw["amount"]["currency"] == "BRL" else raw["brazilianAmount"]
                )
                late = posted is None and str(dated["billPostDate"] or "").startswith("0001")
                why = "pending" if late or (posted is not None and posted > self.cut) else None
                self.rows["card|%s|%s" % (card["id"], tid)] = {
                    "day": posted or bought,
                    "bought": bought,
                    "cents": to_cents(amount["amount"]),
                    "kind": "card",
                    "direction": "in" if raw["creditDebitType"] == "CREDITO" else "out",
                    "why_not": why,
                    "raw": raw,
                    "card": card["id"],
                    "lists": (tid in listed, tid in billed),
                }
        self._same_purchase_two_ids()

    def _same_purchase_two_ids(self) -> None:
        """One bank gives a purchase one id in the card's list and another in the bill. Same card, amount, currency,
        day, name and instalment, once in each list only, is one purchase. Pairs are one to one."""
        sides: dict[Any, tuple[list[str], list[str]]] = {}
        for key, row in sorted(self.rows.items()):
            if row["kind"] == "card" and row["lists"] != (True, True):
                raw = row["raw"]
                sign = (
                    row["card"],
                    row["direction"],
                    raw["amount"]["amount"],
                    raw["amount"]["currency"],
                    row["bought"],
                    raw["transactionName"],
                    raw.get("transactionType"),
                    raw.get("chargeIdentificator"),
                )
                sides.setdefault(sign, ([], []))[0 if row["lists"][0] else 1].append(key)
        self.twins: dict[str, str] = {}
        for listed, billed in sides.values():
            # A posted copy pairs before a placeholder copy (0001-01-01) of the same purchase.
            listed.sort(key=lambda key: (self.rows[key]["why_not"] is not None, key))
            for a, b in zip(listed, billed):
                keep, drop = (a, b) if self.dates == "listed" else (b, a)
                if self.rows[keep]["why_not"] and not self.rows[drop]["why_not"]:
                    keep, drop = drop, keep
                self.rows[drop]["why_not"] = "same purchase, other id"
                self.twins[drop] = keep

    def _moves(self, data: dict[str, Any]) -> None:
        def pick(kind: str, direction: str) -> list[Row]:
            return [
                dict(r, id=k)
                for k, r in sorted(self.rows.items())
                if r["kind"] == kind and r["direction"] == direction and r["why_not"] is None
            ]

        self.bill_pairs = maximum_matching(pick("account", "out"), self.payments, near)
        for key in self.bill_pairs:
            self.rows[key]["why_not"] = "card bill"
        credits = [dict(r, day=r["bought"] or r["day"]) for r in pick("card", "in")]
        for key in maximum_matching(
            credits, self.payments, lambda a, b: a["card"] == b["card"] and near(a, b)
        ):
            self.rows[key]["why_not"] = "card bill"
        operations = []
        for op in data["exchanges"]:
            detail = op["detail"]["data"]
            day = to_day(detail["operationDate"])
            if day and day <= self.cut:
                operations.append(
                    {
                        "id": "fx|" + op["id"],
                        "day": day,
                        "cents": to_cents(detail["localCurrencyOperationValue"]["amount"]),
                        "direction": "out" if detail["operationType"] == "VENDA" else "in",
                    }
                )
        free = pick("account", "out") + pick("account", "in")
        self.fx_pairs = maximum_matching(
            operations, free, lambda a, b: a["direction"] == b["direction"] and near(a, b)
        )
        for op in operations:
            self.rows[str(op["id"])] = {
                **op,
                "kind": "fx",
                "why_not": None,
                "raw": {},
                "bought": op["day"],
            }
        for key in self.fx_pairs.values():
            self.rows[key]["why_not"] = "exchange"
        releases: list[Row] = []
        for kind in ("loans", "financings"):
            for contract in data["credit_operations"].get(kind) or []:
                about = (contract.get("identification") or {}).get("data") or {}
                for rel in ((contract.get("payments") or {}).get("data") or {}).get(
                    "releases"
                ) or []:
                    day = to_day(rel["paidDate"])
                    if day and day <= self.cut:
                        releases.append(
                            {
                                "id": "rel|%s|%s|%d"
                                % (contract["id"], day.isoformat(), len(releases)),
                                "day": day,
                                "cents": to_cents(rel["paidAmount"]),
                                "direction": "out",
                                "overdraft": about.get("productSubType") == "CHEQUE_ESPECIAL",
                            }
                        )

        def same_charge(release: Row, debit: Row) -> bool:
            """An instalment is debited as a credit operation, an overdraft charge as interest or IOF."""
            kind = debit["raw"]["type"]
            if release["overdraft"]:
                name = debit["raw"]["transactionName"].upper()
                return near(release, debit) and (
                    kind == "ENCARGOS_JUROS_CHEQUE_ESPECIAL" or "IOF" in name
                )
            return near(release, debit) and kind == "OPERACAO_CREDITO"

        self.loan_pairs = maximum_matching(releases, pick("account", "out"), same_charge)
        for rel in releases:
            if rel["id"] not in self.loan_pairs:
                self.rows[rel["id"]] = {
                    **rel,
                    "kind": "release",
                    "why_not": None,
                    "raw": {},
                    "bought": rel["day"],
                }

    def counted(self) -> dict[str, Row]:
        return {k: r for k, r in self.rows.items() if r["why_not"] is None}

    def totals(self) -> dict[str, tuple[int, int]]:
        out: dict[str, tuple[int, int]] = {}
        for row in self.counted().values():
            month = row["day"].isoformat()[:7]
            money_in, money_out = out.get(month, (0, 0))
            out[month] = (
                (money_in + row["cents"], money_out)
                if row["direction"] == "in"
                else (money_in, money_out + row["cents"])
            )
        return dict(sorted(out.items()))

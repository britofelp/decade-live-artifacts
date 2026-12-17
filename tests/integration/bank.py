"""What the three exports say, worked out from the JSON files alone.

Nothing here imports cashflow. A one-off bug once passed every test because the expected value came from the product's own rule,
so these answers are a second opinion: the same definitions, read from docs/, in other code. The definitions:

- An account transaction counts when the bank says it was carried out; a card row, on the day it is posted to a bill.
- Paying a card bill is not spending: the purchases are. The debit and the card's credit for it are left out.
- A card row can come twice, from the card's list and from its bill, with the same id or not. It counts once.
- A loan instalment counts once. It is added only if no account debit paid it.
"""

import collections
import datetime
import glob
import json
import os
from decimal import ROUND_HALF_UP, Decimal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
END = "2026-08-31"
Entry = collections.namedtuple("Entry", "day way cents name doc")  # way: CREDITO or DEBITO


def cents(amount):
    return int((Decimal(amount) * 100).quantize(Decimal(1), ROUND_HALF_UP))


def days(a, b):
    return abs((datetime.date.fromisoformat(a) - datetime.date.fromisoformat(b)).days)


def reais(t):
    """A foreign purchase is worth what the bank charged for it in reais."""
    return cents(
        (t["amount"] if t["amount"]["currency"] == "BRL" else t["brazilianAmount"])["amount"]
    )


class Bank:
    def __init__(self, user):
        self.user = user
        accounts, self.cards = self._read("accounts"), self._read("credit_cards")
        self.paid = [
            (cents(p["amount"]), p["paymentDate"][:10])
            for k in self.cards
            for b in k["bills"]
            for p in b["bill"].get("payments") or []
        ]
        self.account, self.bill_debits = self._without_bill_payments(
            Entry(
                t["transactionDateTime"][:10],
                t["creditDebitType"],
                cents(t["transactionAmount"]["amount"]),
                t["transactionName"],
                t.get("partieCnpjCpf"),
            )
            for a in accounts
            for t in a["transactions"] or []
            if t["completedAuthorisedPaymentType"] == "TRANSACAO_EFETIVADA"
        )
        self.copies, self.raw = (
            0,
            [],
        )  # rows seen twice under two ids; card rows that count, as the bank sent them
        for k in self.cards:
            self.raw += self._one_card(k)
        self.card, self.bill_credits = self._without_bill_payments(
            (
                Entry(
                    t["billPostDate"][:10],
                    t["creditDebitType"],
                    reais(t),
                    t["transactionName"],
                    None,
                )
                for t in self.raw
            ),
            "CREDITO",
        )
        debits = [e for e in self.account + self.bill_debits if e.way == "DEBITO"]
        self.loans = [
            Entry(r["paidDate"][:10], "DEBITO", cents(r["paidAmount"]), "loan", None)
            for kind in self._read("credit_operations").values()
            for loan in kind
            for r in loan["payments"]["data"]["releases"]
            if not any(
                abs(e.cents - cents(r["paidAmount"])) <= 1 and days(e.day, r["paidDate"][:10]) <= 7
                for e in debits
            )
        ]
        self.entries = self.account + self.card + self.loans

    def _read(self, name):
        (path,) = glob.glob(
            os.path.join(
                ROOT, "data", "openfinance", "openfinance-%d" % self.user, "**", name + ".json"
            ),
            recursive=True,
        )
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def _without_bill_payments(self, entries, way="DEBITO"):
        """Each payment of a bill takes out one row of the same amount, within a week of it."""
        left, keep, gone = list(self.paid), [], []
        for e in sorted(entries, key=lambda e: e.day):
            near = [
                p
                for p in left
                if e.way == way and abs(p[0] - e.cents) <= 1 and days(p[1], e.day) <= 7
            ]
            if near:
                left.remove(min(near, key=lambda p: days(p[1], e.day)))
            (gone if near else keep).append(e)
        return keep, gone

    def _one_card(self, k):
        def event(t):
            single = max(
                t.get("chargeNumber") or 1, 1
            )  # 0, 1 and nothing all mean: not in instalments
            return (
                t["creditDebitType"],
                cents(t["amount"]["amount"]),
                t["amount"]["currency"],
                t["transactionDateTime"][:10],
                t.get("transactionType"),
                single,
                t.get("chargeIdentificator"),
                t["transactionName"].strip().upper(),
            )

        listed = {t["transactionId"]: t for t in k["transactions"] or []}
        billed = {t["transactionId"]: t for b in k["bills"] for t in b["transactions"] or []}
        spare = collections.Counter(event(t) for i, t in listed.items() if i not in billed)
        rows = list(listed.values())
        for i, t in billed.items():
            if i in listed:
                continue
            if spare[event(t)]:
                spare[event(t)] -= 1
                self.copies += 1
            else:
                rows.append(t)
        return [
            t for t in rows if "1900" < t["billPostDate"][:10] <= END
        ]  # year 1: not on a bill yet

    def months(self):
        """{month: (in, out)} in cents."""
        out = collections.defaultdict(lambda: [0, 0])
        for e in self.entries:
            out[e.day[:7]][e.way == "DEBITO"] += e.cents
        return {m: tuple(v) for m, v in out.items()}

    def open_plans(self):
        """(purchases, cents a month, cents still to pay) of the card purchases in instalments that still go on: followed one
        instalment to the next by shop, number of instalments and amount."""
        groups = collections.defaultdict(list)
        for t in self.raw:
            n, total = int(t.get("chargeIdentificator") or 0), int(t.get("chargeNumber") or 0)
            if n and total > 1 and t["creditDebitType"] == "DEBITO" and reais(t):
                groups[t["transactionName"].strip().upper(), total].append(
                    (n, t["transactionDateTime"][:10], reais(t), t["billPostDate"][:7])
                )
        going = []
        for (_, total), rows in groups.items():
            plans = []
            for n, day, value, month in sorted(rows):
                # the same purchase day on every instalment, or a day about a month after the one before
                fits = [
                    p
                    for p in plans
                    if p[-1][0] < n
                    and abs(p[-1][2] - value) <= 10
                    and (
                        p[-1][1] == day
                        or (1 if n == 2 else 20) <= days(p[-1][1], day) <= 37 * (n - p[-1][0])
                    )
                ]
                if fits:
                    min(fits, key=lambda p: (p[-1][1] != day, abs(p[-1][2] - value))).append(
                        (n, day, value, month)
                    )
                else:
                    plans.append([(n, day, value, month)])
            going += [
                (p[-1][2], total - p[-1][0])
                for p in plans
                if p[-1][0] < total and any(x[3] in ("2026-07", "2026-08") for x in p)
            ]
        return len(going), sum(v for v, _ in going), sum(v * left for v, left in going)

"""What an engine is given and what it must give back. An adapter fills this in; scoring reads only this.

One output per step, a plain dict:

  totals           [{"month": "2026-01", "direction": "in"|"out", "cents": int}]
  rows             [{"id", "month", "direction", "cents", "category"}] for every row the engine counts, or None
                   if the engine cannot say. A spread row appears once per month with its share of the cents.
  category_months  [{"month", "direction", "category", "cents"}], only needed when rows is None
  trace            {"2026-01|out": [{"id", "cents"}]}: the rows behind each total, or None
  views            [{"request_id", "values": {key: number}}]: every view asked for so far, up to date
  request          None, or {"outcome": "done"|"partly"|"refused"|"asked", "message": str} on a request step
  usage            {"calls", "tokens_in", "tokens_out", "cost_usd", "seconds"}; None means not reported

An unknown category is said openly: "unknown", or "transfer_person" when a person is involved and the purpose is
not stated.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

VERSION = 1
Output = dict[str, Any]
CATEGORIES = {
    "salary": "payroll",
    "investment_yield": "interest, dividends, yield received",
    "refund_cashback": "refund, chargeback or cashback",
    "other_income": "other money in from a company with a clear purpose",
    "transfer_person": "transfer with a person; purpose not stated",
    "own_transfer": "between the holder's own accounts",
    "investment_move": "money put into or taken out of investments",
    "card_bill": "card bill payment that matched no bill in the data",
    "fx_remittance": "currency exchange operation",
    "loan_payment": "loan or financing instalment",
    "housing": "rent, condominium, home repair",
    "utilities_telecom": "power, water, gas, phone, internet",
    "groceries": "supermarket, bakery, convenience food",
    "restaurants": "restaurants, bars, delivery",
    "transport": "taxi, apps, fuel, parking, tolls, public transport, vehicle costs",
    "travel": "airlines, hotels, agencies, car rental",
    "health": "pharmacy, doctors, hospitals",
    "education": "schools, courses",
    "shopping": "goods: clothes, electronics, home, gifts, books, pet shops",
    "leisure_subscriptions": "entertainment, sport, streaming, software, digital goods",
    "services": "personal and professional services",
    "insurance": "insurance premiums",
    "taxes_fees": "taxes, bank fees, interest charged, card fees, IOF",
    "cash": "cash withdrawal or deposit",
    "unknown": "not determinable from the evidence",
}
PURPOSE_NOT_STATED = "transfer_person"
SAYS_UNKNOWN = ("unknown", PURPOSE_NOT_STATED)
OUTCOMES = ("done", "partly", "refused", "asked")
USAGE = ("calls", "tokens_in", "tokens_out", "cost_usd", "seconds")

RULES = """Counting rules, the same for every engine:
1. A total is the money that came in or went out in a month, in cents, each event counted once. Moves between the
   person's own accounts and investment moves stay in the totals, both sides; their category marks them as moves.
2. An account row belongs to the month of its date. A card row belongs to the month of billPostDate, not the
   purchase date. Each instalment is its own row in its own month.
3. A card bill payment is not spending: the purchases already are. Leave out both the account debit and the
   credit on the card. The match is by amount (1 centavo) and date (7 days) to bills[].payments[].
4. A pending row does not count until it posts: TRANSACAO_PROCESSANDO, the transactions-current list, and card
   rows whose billPostDate is after today or is 0001-01-01.
5. The card's list and the bill's list repeat the same purchases. Count each once, also when the bank gives the
   two copies different ids. If the copies differ, the card's list wins, unless only the bill's copy is posted.
6. A currency exchange counts once. The operation and its account debit are one event.
7. A loan instalment or overdraft charge listed under the contract and as an account debit is one event.
8. A refund or cashback is money in, in the month it posts.
9. Foreign purchases use brazilianAmount.
Row ids: acc|<account id>|<transactionId>, card|<card id>|<transactionId>, fx|<operation id>,
rel|<contract id>|<paidDate>.
"""


@dataclass
class Step:
    """All an engine is told. It never sees the case, the bucket, the expected answer or later steps."""

    do: str  # first_run | same_again | new_month | request
    cut: str  # today's date in the simulation
    export_dir: str  # the raw export; rows after `cut` must be ignored (the mock server does this)
    workdir: str  # the engine's only memory between steps; it may be copied to another path
    run: int
    model: str
    request_id: str | None = None
    text: str | None = None
    answer_shape: dict[str, Any] | None = None  # how to key the numbers of a view
    calls_left: int | None = None
    cost_left: float | None = None
    rules: str = RULES


class Engine(Protocol):
    name: str
    uses_model: bool

    def step(self, step: Step) -> Output: ...


class LimitReached(Exception):
    """An adapter raises this when the next call would pass calls_left or cost_left. Scored as not run."""


def problems(output: Output, do: str) -> list[str]:
    """Why an output breaks the contract. Empty means it is fine."""
    if not isinstance(output, dict):
        return ["the output must be an object"]
    bad: list[str] = []

    def entries(name: str, fields: dict[str, type]) -> None:
        for entry in output.get(name) or []:
            if not isinstance(entry, dict):
                bad.append(name + ": every entry must be an object")
                return
            wrong = [f for f, kind in fields.items() if type(entry.get(f)) is not kind]
            if wrong:
                bad.append("%s: bad or missing %s" % (name, ", ".join(wrong)))
                return
            if entry.get("direction", "in") not in ("in", "out"):
                bad.append(name + ": direction must be in or out")
                return
            if "category" in fields and entry["category"] not in CATEGORIES:
                bad.append("%s: unknown category %s" % (name, entry["category"]))
                return

    money = {"month": str, "direction": str, "cents": int}
    if not isinstance(output.get("totals"), list):
        bad.append("totals: required")
    entries("totals", money)
    entries("rows", {**money, "id": str, "category": str})
    entries("category_months", {**money, "category": str})
    if output.get("rows") is None and output.get("category_months") is None:
        bad.append("rows or category_months: one is required")
    trace = output.get("trace")
    if trace is not None and not (
        isinstance(trace, dict)
        and all(
            isinstance(line, dict)
            and isinstance(line.get("id"), str)
            and type(line.get("cents")) is int
            for lines in trace.values()
            for line in lines
        )
    ):
        bad.append("trace: each total needs a list of id and cents")
    request = output.get("request")
    if do == "request" and not (isinstance(request, dict) and request.get("outcome") in OUTCOMES):
        bad.append("request: outcome must be one of " + ", ".join(OUTCOMES))
    for view in output.get("views") or []:
        if (
            not isinstance(view, dict)
            or not isinstance(view.get("request_id"), str)
            or not isinstance(view.get("values"), dict)
        ):
            bad.append("views: need request_id and values")
            break
    if not isinstance(output.get("usage"), dict):
        bad.append("usage: required (None for a number that is not reported)")
    return bad

"""A corrected payment that the bank starts to describe in other words.

A payee without an id is known only by the words of the description (judgment.decision_key), so new
words make a new payee and a correction stops reaching it. Nobody guesses here: the pair is found by
strict rules, the new rows stay open, and the person says whether it is the same payment. Yes is
stored as a correction of the new payee, with same_as; no as a "distinct" record. Both are appended.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

from cashflow.decide import decisions as dec

if TYPE_CHECKING:
    from cashflow.decide.judgment import Asked, Row

BEFORE = 3  # months in a row, one payment in each, just before the one it goes missing in
AMOUNT = 5  # %: the most that two payments in a row may differ
DAYS = 3  # the most that the day of the month may differ between them


def party(e: Row) -> str:
    part = e["dkey"].split("|")
    return part[0] + "|" + part[-1]


def close(a: Row, b: Row) -> bool:
    """Same direction, type and account, about the same amount and day of the month."""
    return (
        (a["direction"], a["tx_type"], a["key"].split("|")[1])
        == (b["direction"], b["tx_type"], b["key"].split("|")[1])
        and 100 * abs(a["cents"] - b["cents"]) <= AMOUNT * a["cents"]
        and abs(int(a["date"][8:10]) - int(b["date"][8:10])) <= DAYS
    )


def month_before(m: str, n: int) -> str:
    y, k = divmod(int(m[:4]) * 12 + int(m[5:7]) - 1 - n, 12)
    return "%04d-%02d" % (y, k + 1)


def find(
    rows: Sequence[Row], cors: Sequence[dec.Correction], by: Mapping[str, int | None]
) -> list[Asked]:
    """The payees to ask about, at most one earlier payee for each.

    A payee is new in the first month it appears; the corrected one must be missing there after
    BEFORE regular months.

    by: {row key: the correction that decides it}"""
    given = {c["id"]: c["params"] for c in cors if c["kind"] == "reclassify"}
    joined = {p["party"]: p["same_as"] for p in given.values() if "same_as" in p}
    apart = {
        (c["params"]["party"], c["params"]["not_party"]) for c in cors if c["kind"] == "distinct"
    }
    groups: dict[str, list[Row]] = {}
    for e in rows:
        if e["kind"] == "account" and e["dkey"].startswith("desc:"):
            groups.setdefault(party(e), []).append(e)
    paid: dict[str, dict[str, list[Row]]] = {}  # first payee of a joined history: {month: rows}
    for k, g in groups.items():
        first = k
        while first in joined:
            first = joined[first]
        for e in g:
            paid.setdefault(first, {}).setdefault(e["month"], []).append(e)
    out: list[Asked] = []
    for new, g in sorted(groups.items()):
        month = min(e["month"] for e in g)
        here = [e for e in g if e["month"] == month]
        if len(here) != 1 or by.get(here[0]["key"]):
            continue
        best: tuple[int, str, Asked] | None = None
        for old, months in paid.items():
            last = [months.get(month_before(month, n), []) for n in range(BEFORE, 0, -1)]
            if month in months or any(len(x) != 1 for x in last):
                continue
            run = [x[0] for x in last] + here
            cid = by.get(run[-2]["key"])
            p = given.get(cid) if cid else None
            if (
                not p
                or not cid
                or "tx" in p
                or not p.get("min_cents", 0) <= here[0]["cents"] <= p.get("max_cents", 10**15)
                or p["label"] == here[0]["label"]
                or (new, party(run[-2])) in apart
                or not all(close(a, b) for a, b in zip(run, run[1:]))
            ):
                continue
            ask: Asked = {
                "party": new,
                "old": party(run[-2]),
                "correction": cid,
                "label": p["label"],
                "now": here[0]["label"],
            }
            rank = (abs(here[0]["cents"] - run[-2]["cents"]), old, ask)
            if best is None or rank[:2] < best[:2]:
                best = rank
        if best:
            out.append(best[2])
    return out


def reply(ask: Asked, same: bool, cors: Sequence[dec.Correction]) -> tuple[str, dec.Params]:
    """-> (kind, params) of the correction that stores the person's yes or no."""
    if not same:
        return "distinct", {"party": ask["party"], "not_party": ask["old"]}
    p = next(c["params"] for c in cors if c["id"] == ask["correction"])
    keep = {k: p[k] for k in ("min_cents", "max_cents") if k in p}
    return "reclassify", dict(keep, party=ask["party"], label=p["label"], same_as=ask["old"])

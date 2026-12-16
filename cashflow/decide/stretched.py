"""A payment far from what a rule the person taught has settled so far.

"The monthly PIX to this payee is rent" was said of the payments seen then. A much larger one to
the same payee may be something else, so it is not settled: it is shown as not confirmed, with the
taught category as the likely one, and the person is asked. A followed theme leaves it out and asks.

The line, chosen on 2026-12-16 before any data was tried: a payment is far when it is more than
TIMES the largest one the rule has settled, or less than 1/TIMES of the smallest, because up to
twice the usual can still be two usual payments in one, and beyond that most of the money is of a
size the rule never covered.

Three things keep the questions few. A rule that has settled fewer than HISTORY payments is not
judged. A payment under 5% of the spending of an average month before it, the line that makes a
payment one-off, follows the rule but says nothing about its usual size. And amounts the person
stated are theirs: no payment inside them is asked about.

What was there when the rule was given is settled, and each later payment is judged once, in order
of date, against those settled before it. So the result is the same at every later month. An answer
is a correction about that payee and payments of a like size (within TIMES); later ones follow it.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Any, TypedDict

from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv

if TYPE_CHECKING:
    from cashflow.decide.judgment import Row

TIMES = 2
HISTORY = 3

OVER = re.compile(
    r"\b(acima d[eo]|mais (de|que|do que)|maior(es)?|a partir de|pelo menos|no minimo|ou mais"
    r"|above|over|more than|larger|bigger|greater|at least|or more)\b"
)
UNDER = re.compile(
    r"\b(abaixo d[eo]|menos (de|que|do que)|menor(es)?|ate|no maximo|ou menos"
    r"|below|under|less than|smaller|up to|at most|or less)\b"
)
ANY = re.compile(r"\b((qualquer|todo) valor|any (amount|size)|whatever the (amount|size))\b")


class Far(TypedDict):
    """Why a payment waits for the person. The payments of one question share `first`."""

    correction: int
    first: str  # the ledger key of the first payment of this question
    cents: int  # and its amount
    up: bool
    usual: int  # the largest (up) or the smallest settled before it
    settled: int  # how many were


class Lines:
    """The least money worth a question, by month: 5% of an average complete month before it."""

    def __init__(self, conn: sqlite3.Connection, rows: Sequence[Row], cut: str) -> None:
        from cashflow.analyse import oneoff  # it uses judgment, as this module does

        last = {d["key"]: d["label"] for d in dec.all_until(conn, cut) if d["source"] != "user"}
        self.spent: dict[str, int] = {}
        for e in rows:
            if e["direction"] == "out" and last.get(e["dkey"], "unknown") not in jd.INTERNAL:
                self.spent[e["month"]] = self.spent.get(e["month"], 0) + e["cents"]
        self.complete = oneoff.calendar(rows, cut).complete if rows else []
        self.window, self.share, self.average = oneoff.WINDOW, oneoff.ONE_OFF, oneoff.average

    def of(self, month: str) -> int:
        """0 if there is no complete month before it."""
        before = [m for m in self.complete if m < month][-self.window :]
        return int(self.share * self.average(sum(self.spent.get(m, 0) for m in before), before))


def open_sides(p: dec.Params, text: str | None) -> tuple[bool, bool]:
    """Whether a payment can be (too large, too small) for a rule: not on a side where the person
    stated the amount, nor beyond it if they said so ("above 1000")."""
    said = pv.fold(text)
    if ANY.search(said):
        return False, False
    low, high = "min_cents" in p, "max_cents" in p
    up = not high and not (low and (not text or OVER.search(said)))
    down = not low and not (high and (not text or UNDER.search(said)))
    return up, down


def like(cents: int) -> dict[str, int]:
    """The amounts an answer about one payment also covers."""
    return {"min_cents": -(-cents // TIMES), "max_cents": cents * TIMES}


def far(cents: int, seen: Sequence[int], sides: tuple[bool, bool]) -> bool | None:
    """True: too large; False: too small; None: not far, or not to be judged."""
    if len(seen) < HISTORY:
        return None
    up, down = cents > TIMES * max(seen), cents * TIMES < min(seen)
    return up if up and sides[0] or down and sides[1] else None


def first_given(c: dec.Correction, cors: Sequence[dec.Correction]) -> dec.Correction:
    """The answer this one changed, if any: to change a category does not settle what waits."""
    by = {x["id"]: x for x in cors}
    while c["params"].get("over") and c["params"]["over"][0] in by:
        c = by[c["params"]["over"][0]]
    return c


def in_order(rows: Iterable[Row]) -> list[Row]:
    return sorted(rows, key=lambda e: (e["date"], e["key"]))


def waiting(e: Row, cid: int, up: bool, seen: Sequence[int], asked: list[tuple[Row, Far]]) -> Far:
    """The question a far payment belongs to: one open for this payee and size, or its own."""
    for first, f in asked:
        size = like(f["cents"])
        if (
            f["up"] == up
            and jd.party_key(first["dkey"]) == jd.party_key(e["dkey"])
            and size["min_cents"] <= e["cents"] <= size["max_cents"]
        ):
            return f
    f = Far(
        correction=cid,
        first=e["key"],
        cents=e["cents"],
        up=up,
        usual=max(seen) if up else min(seen),
        settled=len(seen),
    )
    asked.append((e, f))
    return f


def cancelled(cors: Iterable[dec.Correction]) -> set[str]:
    return {k for c in cors if c["kind"] == "cancel" for k in c["params"]["tx"]}


def find(
    conn: sqlite3.Connection, rows: Sequence[Row], cut: str, by: Mapping[str, int | None]
) -> dict[str, Far]:
    """{ledger key: why it waits}, of rows that a category rule of the person decides.

    by: {ledger key: the correction that decides it}"""
    cors = dec.corrections(conn, cut)
    rules = [
        c
        for c in cors
        if c["kind"] == "reclassify"
        and "tx" not in c["params"]
        and not {"min_cents", "max_cents"} <= set(c["params"])
        and c["params"]["label"] not in jd.OPEN
    ]
    given = {c["id"]: c["params"]["label"] for c in cors if c["kind"] == "reclassify"}
    texts = dict(conn.execute("SELECT id, text FROM corrections"))
    gone = cancelled(cors)
    live = in_order(e for e in rows if e["key"] not in gone and by.get(e["key"]))
    lines = Lines(conn, rows, cut) if rules else None
    out: dict[str, Far] = {}
    for c in rules:
        p, sides = c["params"], open_sides(c["params"], texts.get(c["id"]))
        start = first_given(c, cors)
        for way in ("in", "out"):
            seen: list[int] = []
            asked: list[tuple[Row, Far]] = []
            for e in live:
                cid = by[e["key"]]
                mine = cid == c["id"]
                if e["direction"] != way or given.get(cid or 0) != p["label"]:
                    continue
                if not mine and not jd.matches(p, e):  # another answer, of the same category, is
                    continue  # history of this rule only where they overlap
                there = e["date"] <= start["cut"] or jd.is_one(e, start["params"].get("rows", ()))
                up = None if not mine or there else far(e["cents"], seen, sides)
                if up is None:
                    seen.append(e["cents"])
                elif lines and 0 < lines.of(e["month"]) <= e["cents"]:
                    out[e["key"]] = waiting(e, c["id"], up, seen, asked)
    return out


def theme(
    conn: sqlite3.Connection,
    rows: Sequence[Row],
    cut: str,
    c: dec.Correction,
    lines: Lines | None = None,
) -> tuple[list[Row], dict[str, Far]]:
    """-> (the rows of a followed theme, {ledger key: why it waits} of those it leaves out)."""
    cors = dec.corrections(conn, cut)
    said = [x["params"] for x in cors if x["kind"] == "theme_part" and x["params"]["of"] == c["id"]]
    gone = cancelled(cors)
    lines = lines or Lines(conn, rows, cut)
    seen: list[int] = []
    asked: list[tuple[Row, Far]] = []
    kept, out = [], {}
    for e in in_order(rows):
        fits = e["direction"] == "out" and any(jd.matches(q, e) for q in c["params"]["any"])
        if not fits or e["key"] in gone:
            continue
        up = None
        if e["date"] > c["cut"]:
            answer = [
                p for p in said if jd.is_one(e, p["rows"]) or "party" in p and jd.matches(p, e)
            ]
            if answer and not answer[-1]["yes"]:
                continue
            up = None if answer else far(e["cents"], seen, (True, True))
            if up is not None and 0 < lines.of(e["month"]) <= e["cents"]:
                out[e["key"]] = waiting(e, c["id"], up, seen, asked)
                continue
        if up is None:
            seen.append(e["cents"])
        kept.append(e)
    return kept, out


def target(g: Sequence[Row]) -> dict[str, Any]:
    """What an answer about these payments covers: they and the later ones to the same payee of a
    like size, or only they if the bank names no payee."""
    if g[0]["dkey"].startswith(("label:", "row:")):
        return {"tx": sorted(e["key"] for e in g)}
    f = g[0]["beyond"]
    return dict(like(f["cents"]), party=jd.party_key(g[0]["dkey"]), over=[f["correction"]])


def part(g: Sequence[Row], f: Far, yes: bool) -> dec.Params:
    """The stored yes or no about payments of a theme."""
    p = {"of": f["correction"], "rows": sorted(e["key"] for e in g), "yes": yes}
    if g[0]["dkey"].startswith(("label:", "row:")):
        return p
    return dict(p, party=jd.party_key(g[0]["dkey"]), **like(f["cents"]))

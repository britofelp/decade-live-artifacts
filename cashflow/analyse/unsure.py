"""Large guesses, shown as guesses.

A label the model gave at medium confidence is the most likely reading, not a fact. If the money of
its payee is large, the rows are shown as "not confirmed" with the label beside them as the likely
one, until the person answers. The decision itself is not touched: this is worked out again at every
cut from the stored label and confidence.

Large: all the payee's money in one direction, up to the cut, is at least LARGE of the spending of
an average complete month, with the labels as the rules and the model left them. It is the same line
that makes a payment one-off. A label is also flagged, not changed, when what is known of its payee
changed after it was judged: see outgrown.
"""

from __future__ import annotations

import sqlite3
import statistics
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any

from cashflow.analyse import oneoff
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.decide import stretched
from cashflow.util import amount

if TYPE_CHECKING:
    from cashflow.analyse.report import Report, Section
    from cashflow.decide.judgment import Row

LARGE = oneoff.ONE_OFF
TIMES = 5  # the median amount is this many times above or below the one it was judged on
ROWS = 3  # rows since then, at least, for that to count
Found = tuple[dict[str, dec.Decision], dict[str, int], int]


def find(conn: sqlite3.Connection, rows: Sequence[Row], cut: str) -> Found:
    """-> ({decision key: the last decision that is not the person's}, {payee: its money}, the
    least money that is large)."""
    last = {d["key"]: d for d in dec.all_until(conn, cut) if d["source"] != "user"}
    money: dict[str, int] = {}
    spent: dict[str, int] = {}
    for e in rows:
        party = jd.party_key(e["dkey"])
        money[party] = money.get(party, 0) + e["cents"]
        label = last[e["dkey"]]["label"] if e["dkey"] in last else "unknown"
        if e["direction"] == "out" and label not in jd.INTERNAL:
            spent[e["month"]] = spent.get(e["month"], 0) + e["cents"]
    window = oneoff.calendar(rows, cut).window if rows else []
    line = int(LARGE * oneoff.average(sum(spent.get(m, 0) for m in window), window))
    return last, money, line


def by_model(d: dec.Decision | None) -> bool:
    return bool(d) and d["source"] not in ("rule", "user") and d["label"] not in jd.OPEN  # type: ignore[index]


def mark(rows: Sequence[Row], found: Found) -> None:
    """Set guess on each row whose label is the model's at medium confidence, and large on those
    whose payee's money is large."""
    last, money, line = found
    for e in rows:
        d = last.get(e["dkey"])
        if by_model(d) and d["confidence"] == "medium":  # type: ignore[index]
            e["guess"] = True
            e["large"] = 0 < line <= money[jd.party_key(e["dkey"])]


def shown(label: str) -> str:
    """The category a large guess is shown under. A move between own accounts stays one, so the
    totals do not change."""
    return jd.MOVE_NOT_CONFIRMED if label in jd.INTERNAL else jd.NOT_CONFIRMED


def other_side(party: str) -> str:
    who, _, way = party.rpartition("|")
    return "%s|%s" % (who, "out" if way == "in" else "in")


def other_rows(rows: Sequence[Row], party: str) -> list[Row]:
    """What the same bank id sent, if it is paid here, or the other way round. Never by name."""
    if not party.startswith("id:"):
        return []
    other = other_side(party)
    return [e for e in rows if jd.party_key(e["dkey"]) == other]


def outgrown(conn: sqlite3.Connection, rows: Sequence[Row], cut: str) -> dict[str, list[str]]:
    """{decision key: why its label should be looked at again}, of labels the model gave and that
    are shown as settled. Only where the payee's money is large today. "grew": it was not when the
    label was given; "amount": the payments since then are of another size; "direction": the same
    bank id now pays the other way too, for a large sum."""
    last, money, line = find(conn, rows, cut)
    groups: dict[str, list[Row]] = {}
    parties: dict[str, list[Row]] = {}
    for e in rows:
        parties.setdefault(jd.party_key(e["dkey"]), []).append(e)
        if e["source"] not in ("rule", "user", "none") and e["label"] not in jd.OPEN:
            groups.setdefault(e["dkey"], []).append(e)
    out: dict[str, list[str]] = {}
    for key, g in groups.items():
        d, party = last.get(key), jd.party_key(key)
        if not by_model(d) or not 0 < line <= money[party] or key.startswith(("label:", "row:")):
            continue
        given = d["cut"]  # type: ignore[index]
        why = []
        if sum(e["cents"] for e in parties[party] if e["date"] <= given) < line:
            why.append("grew")
        then = [e["cents"] for e in g if e["date"] <= given]
        now = [e["cents"] for e in g if e["date"] > given]
        if then and len(now) >= ROWS:
            a, b = sorted((statistics.median(then), statistics.median(now)))
            if b >= TIMES * a:
                why.append("amount")
        other = parties.get(other_side(party), []) if party.startswith("id:") else []
        if (
            other
            and min(e["date"] for e in other) > given
            and line <= sum(e["cents"] for e in other)
        ):
            why.append("direction")
        if why:
            out[key] = why
    return out


def money_by_label(rows: Sequence[Row]) -> Mapping[str, int]:
    out: dict[str, int] = {}
    for e in rows:
        k = e.get("likely") or e["label"]
        out[k] = out.get(k, 0) + e["cents"]
    return out


def how_to_answer(g: Sequence[Row], label: str, R: Report, cut: str) -> str:
    """The command that answers for these rows of one decision key. The key can hold a name, so a
    masked payee gets the way to find it on the person's machine instead."""
    key = g[0]["dkey"]
    hidden = any(
        "withheld" in e["name"]
        or "Holder" in e["name"]
        or e["name"].startswith("Person ")
        or not pv.unknown_words(pv.tokens(e["name"]))
        for e in g
    )
    shown = "DECISION KEY" if hidden or key.startswith(("label:", "row:")) else key
    how = R.cmd(
        "--cut", cut, "--correct reclassify --key '%s' --label %s" % (shown, label), flag=False
    )
    if shown == key:
        return how
    e = min(g, key=lambda e: (e["month"], e["key"]))
    return (
        "the name is not shown here. Find the rows of decision %s in %s, which runs on your "
        "machine. Then pass their decision key, or --tx and the ledger key if the trace says "
        "so: %s"
        % (
            "#%s" % e["decision"] if e["decision"] else "(none)",
            R.cmd("--cut", cut, "--trace --label", e["label"], "--month", e["month"]),
            how,
        )
    )


WORDS = {
    "grew": "its payee held much less money when the label was given",
    "amount": "the amounts since then are of a very different size",
    "direction": "the same bank id now moves money the other way too",
}


def review_blocks(
    conn: sqlite3.Connection, rows: Sequence[Row], R: Report, cut: str, notes: list[tuple[str, str]]
) -> list[Any]:
    """The report's table of labels to look at again, or nothing."""
    table = []
    for key, why in outgrown(conn, rows, cut).items():
        g = [e for e in rows if e["dkey"] == key]
        table.append(
            [g[0]["name"], g[0]["label"], len(g), amount(sum(e["cents"] for e in g))]
            + ["; ".join(WORDS[x] for x in why)]
            + [R.t(notes, "to keep it: " + how_to_answer(g, g[0]["label"], R, cut))]
        )
    if not table:
        return []
    head = ["Payee", "Label", "Rows", "Value", "Why", "Trace"]
    return [
        ("p", "Labels to look at again. Each one stays in force until the person answers."),
        ("table", head, table),
    ]


def far(f: stretched.Far) -> str:
    return "the %s of the %d settled by correction #%d is R$%s" % (
        "largest" if f["up"] else "smallest",
        f["settled"],
        f["correction"],
        amount(f["usual"]),
    )


def how_to_confirm(g: Sequence[Row], R: Report, cut: str) -> str:
    """The commands that show these payments and settle them, one by one."""
    find_ = R.cmd("--cut", cut, "--trace --label", g[0]["label"], "--month", g[0]["month"])
    args = "--correct reclassify --tx 'LEDGER KEY' --label %s" % g[0]["likely"]
    return "decision #%s; answer it on the page, or find its ledger key with %s and run %s" % (
        g[0]["decision"],
        find_,
        R.cmd("--cut", cut, args, flag=False),
    )


def section(
    rows: Sequence[Row], R: Report, cut: str
) -> tuple[Section, tuple[str, Any, Any]] | None:
    """The report's section on the large guesses, with the command that confirms each one."""
    groups: dict[tuple[str, str], list[Row]] = {}
    for e in rows:
        if "likely" in e:
            first = e["beyond"]["first"] if "beyond" in e else ""
            groups.setdefault((e["dkey"], first), []).append(e)
    if not groups:
        return None
    notes: list[tuple[str, str]] = []
    table, total = [], 0
    for (key, first), g in sorted(
        groups.items(), key=lambda x: (-sum(e["cents"] for e in x[1]), x[0])
    ):
        cents = sum(e["cents"] for e in g)
        total += cents
        if first:
            table.append(
                [g[0]["name"], g[0]["likely"], g[0]["direction"], len(g), amount(cents)]
                + [far(g[0]["beyond"]), R.t(notes, how_to_confirm(g, R, cut))]
            )
            continue
        other = other_rows(rows, jd.party_key(key))
        also = ""
        if other:
            by = money_by_label(other)
            also = "also %s R$%s (%s)" % (
                "sent the person" if other[0]["direction"] == "in" else "was paid",
                amount(sum(by.values())),
                ", ".join(sorted(by, key=lambda k: (-by[k], k))[:3]),
            )
        note = "decision #%s; to confirm: %s" % (
            g[0]["decision"],
            how_to_answer(g, g[0]["likely"], R, cut),
        )
        table.append(
            [g[0]["name"], g[0]["likely"], g[0]["direction"], len(g), amount(cents), also]
            + [R.t(notes, note)]
        )
    payees = len({key for key, _ in groups})
    n = "%d payee%s" % (payees, "" if payees == 1 else "s")
    text = (
        "R$%s with %s has a likely category that nobody confirmed. It is in no category above and "
        "counts as not explained." % (amount(total), n)
    )
    guessed = (
        "The model was only fairly sure (medium confidence), and each payee holds at least %d%% of "
        "the spending of an average complete month. The stored decision is unchanged; an answer "
        "from the person settles it." % round(100 * LARGE)
    )
    by_rule = (
        "A correction of the person covers the payee, but these payments are more than %d times "
        "the largest one it had settled, or less than 1/%d of the smallest. They wait for "
        "an answer." % (stretched.TIMES, stretched.TIMES)
    )
    how = " ".join(
        x
        for x, said in (
            (guessed, any(not f for _, f in groups)),
            (by_rule, any(f for _, f in groups)),
        )
        if said
    )
    head = ["Payee", "Likely category", "Direction", "Rows", "Value", "What else is known", "Trace"]
    return ("Not confirmed", {}, text, None), (
        "unsure",
        [("p", how), ("table", head, table)],
        notes,
    )

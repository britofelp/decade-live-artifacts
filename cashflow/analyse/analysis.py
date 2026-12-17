"""The analysis at one cut, in plain code only: category x month totals, corrections, themes,
unknown share, trace.

Every total is a sum of ledger rows; every row names its decision; a model decision names its call.
Corrections that restructure (spread, cancel) act here, on the view; the ledger and raw store never
change, and the totals reconcile: shown + cancelled + spread into months after the cut = ledger. A
view (correction kind `view`) is a declarative spec re-executed here at every cut; it reads the same
rows and never changes a total.
"""

from __future__ import annotations

import datetime
import json
import sqlite3
from collections.abc import Collection, Iterable, Sequence
from typing import Any, Callable, TypedDict, cast

from cashflow.analyse import oneoff
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import stretched
from cashflow.decide.judgment import Row
from cashflow.ingest.ledger import Ledger
from cashflow.util import brl


class Category(TypedDict):
    direction: str
    label: str
    internal_move: bool
    total: str
    months: dict[str, str]


class Share(TypedDict):
    rows: int
    value: str
    rows_share: float
    value_share: float


class _Group(TypedDict):
    group: str
    value: int | str | None  # a count, an amount, or None for the average of nothing
    rows: int


class Group(_Group, total=False):
    share: float | None


class LeftOut(TypedDict):
    rows: int
    value: str


class _View(TypedDict):
    title: str
    group_by: str
    measure: str
    direction: str
    groups: list[Group]
    total: int | str | None
    rows: list[str]
    internal_moves_left_out: LeftOut


class View(_View, total=False):
    """A stored view. The share fields exist only if it asks for shares; analyse() adds the rest."""

    share_of: str
    total_share: float | None
    correction: int
    since_cut: str


class _Theme(TypedDict):
    theme: str
    correction: int
    since_cut: str
    rows: int
    total: str
    months: dict[str, str]


class Apart(TypedDict):
    rows: int
    total: str


class Theme(_Theme, total=False):
    not_confirmed: Apart  # what it leaves out until the person answers (stretched)


class CorrectionRef(TypedDict):
    id: int
    kind: str
    cut: str


class _AnalysisRow(TypedDict):
    row: str
    key: str
    label: str
    decision: int | None
    source: str
    month: str
    direction: str
    cents: int
    cancelled_by: int | None
    spread_by: int | None


class AnalysisRow(_AnalysisRow, total=False):
    likely: str  # only on a row shown as not confirmed


class _Analysis(TypedDict):
    cut: str
    user: str | None
    months: list[str]
    categories: list[Category]
    totals: dict[str, str]
    reconciles_with_ledger: bool
    spread_into_later_months: dict[str, str]
    cancelled: dict[str, str]
    unknown: Share
    unknown_never_asked: Share
    purpose_not_stated: Share
    not_confirmed: Share
    themes: list[Theme]
    corrections: list[CorrectionRef]
    rows: list[AnalysisRow]


class Analysis(_Analysis, total=False):
    """analysis.json. views is absent when the person has none."""

    views: list[View]


def _add_months(m: str, n: int) -> str:
    y, k = divmod(int(m[:4]) * 12 + int(m[5:]) - 1 + n, 12)
    return "%04d-%02d" % (y, k + 1)


def spread_parts(cents: int, month: str, n: int) -> list[tuple[str, int]]:
    """Equal cents per month; the first months carry the remainder, so the parts always add up."""
    q, r = divmod(cents, n)
    return [(_add_months(month, i), q + (1 if i < r else 0)) for i in range(n)]


def placed(e: Row, spreads: Sequence[dec.Correction]) -> tuple[list[tuple[str, int]], int | None]:
    """-> ([(month, cents)], id of the spread correction or None): the months a row counts in."""
    sp = [c for c in spreads if jd.matches(c["params"], e)]
    if not sp:
        return [(e["month"], e["cents"])], None
    p = sp[-1]["params"]
    # --start anchors only rows already there when the correction was given; a later matching row is
    # anchored at its own month, and no part ever lands before the row's month
    later_row = e["month"] > sp[-1]["cut"][:7]
    start = e["month"] if later_row or not p.get("start") else max(p["start"], e["month"])
    return spread_parts(e["cents"], start, p["months"]), sp[-1]["id"]


def spread_starts(p: dec.Params, hit: Sequence[Row], cut: str) -> list[str]:
    """The months in which a spread given at `cut` really starts, for a preview."""
    cor: dec.Correction = {"id": 0, "cut": cut, "kind": "spread", "params": p}
    return sorted({placed(e, [cor])[0][0][0] for e in hit})


def view_period(p: dec.Params, first: str) -> tuple[str, str | None]:
    """-> (first month, last month or None if it goes on) of a view, for a preview."""
    return max(p.get("from", first), first), p.get("to")


def counted_in(p: dec.Params, e: Row, spreads: Sequence[dec.Correction]) -> list[tuple[str, int]]:
    """[(month, cents)] of a row for a filter. A range of days, or days of the week, read the day of
    the purchase and the whole amount; everything else the months the money is counted in."""
    if "first_day" in p or "weekdays" in p:
        day = e["day"]
        inside = p.get("first_day", "") <= day <= p.get("last_day", "9999")
        if "weekdays" in p:  # Monday is 0
            inside = inside and datetime.date.fromisoformat(day).weekday() in p["weekdays"]
        return [(day[:7], e["cents"])] if inside else []
    return placed(e, spreads)[0]


def payee_names(rows: Sequence[Row]) -> dict[str, str]:
    """{payee with a bank id: its one name}: a masked one if any, else the one most rows have."""
    found: dict[str, dict[str, int]] = {}
    for e in rows:
        if e["dkey"].startswith("id:"):
            names = found.setdefault(jd.party_key(e["dkey"]), {})
            names[e["name"]] = names.get(e["name"], 0) + 1

    def rank(name: str, n: int) -> tuple[bool, int, str]:
        return not (name.startswith("Person ") or name.endswith("(name withheld)")), -n, name

    return {k: min(x, key=lambda name: rank(name, x[name])) for k, x in found.items()}


def view(
    p: dec.Params,
    rows: Sequence[Row],
    cancelled: Collection[str],
    spreads: Sequence[dec.Correction],
    cut: str,
    months: Iterable[str],
    once: Collection[str] = (),
) -> View:
    """Evaluate one stored view. Same treatment as the category tables: cancelled rows are out, a
    spread row counts in the months it is spread over, parts after the cut are out. Internal moves
    are out, as in the totals "excluding internal moves", unless the filter names a category, payee
    or word; left_out says how much that was. The amount range reads the booked amount of the row;
    from/to read the month the money is shown in. A row spread over several months counts once in
    each month shown, and once in any other group and in the total. once: the keys of the one-off
    rows at this cut (oneoff.keys), for a view of only those.
    """
    base = {k: p[k] for k in ("mcc", "type", "direction", "min_cents", "max_cents") if k in p}
    months = list(months)
    start = min(months, default="") if "weekdays" in p else ""  # bought before the data begins

    def inside(m: str) -> bool:
        lo = str(p.get("first_day") or p.get("from", ""))[:7]
        hi = str(p.get("last_day") or p.get("to", cut))[:7]
        return max(lo, start) <= m <= min(hi, cut[:7])

    keep = any(k in p for k in ("labels", "keys", "words")) and not p.get("share_of")
    groups: dict[str, list[int]] = {}  # name: [cents, rows]
    names = payee_names(rows) if p["group_by"] == "payee" else {}
    hit: list[tuple[str, int]] = []
    left = {"rows": 0, "cents": 0}
    whole: dict[str | None, int] = {}
    if p["group_by"] == "month":
        groups = {m: [0, 0] for m in months if inside(m)}
    for e in rows:
        if e["key"] in cancelled or p.get("one_off") and e["key"] not in once:
            continue
        parts = [(m, c) for m, c in counted_in(p, e, spreads) if inside(m)]
        internal = e["label"] in jd.INTERNAL
        if not internal and e["direction"] == p.get("share_of"):
            for m, c in parts:
                whole[m] = whole.get(m, 0) + c
        if (
            not parts
            or not jd.matches(base, e)
            or "labels" in p
            and e["label"] not in p["labels"]
            or "keys" in p
            and e["dkey"] not in p["keys"]
            or "words" in p
            and not any(jd.matches({"words": w}, e) for w in p["words"])
        ):
            continue
        if internal and not keep:
            left["rows"] += 1
            left["cents"] += sum(c for _, c in parts)
            continue
        hit.append((e["key"], sum(c for _, c in parts)))
        if p["group_by"] != "month":
            name = {
                "category": e["label"],
                "payee": names.get(jd.party_key(e["dkey"]), e["name"]),
                "type": e["tx_type"] or "-",
            }[p["group_by"]]
            parts = [(name, sum(c for _, c in parts))]
        for g, c in parts:
            cell = groups.setdefault(g, [0, 0])
            cell[0] += c
            cell[1] += 1

    def value(c: int, n: int) -> int | str | None:
        return (
            n
            if p["measure"] == "count"
            else brl(c)
            if p["measure"] == "sum"
            else brl((2 * c + n) // (2 * n))
            if n
            else None
        )

    def share(c: int, g: str | None = None) -> float | None:
        w = whole.get(g, 0) if g in whole or p["group_by"] == "month" and g else sum(whole.values())
        return round(100.0 * c / w, 1) if w else None

    order = (
        sorted(groups)
        if p["group_by"] == "month"
        else sorted(groups, key=lambda g: (-groups[g][0], g))
    )
    out: dict[str, Any] = {
        "title": p["title"],
        "group_by": p["group_by"],
        "measure": p["measure"],
        "direction": p["direction"],
        "groups": [
            dict(
                {"group": g, "value": value(*groups[g]), "rows": groups[g][1]},
                **({"share": share(groups[g][0], g)} if p.get("share_of") else {}),
            )
            for g in order
        ],
        "total": value(sum(c for _, c in hit), len(hit)),
        "rows": [k for k, _ in hit],
        "internal_moves_left_out": {"rows": left["rows"], "value": brl(left["cents"])},
    }
    if p.get("share_of"):
        out.update(share_of=p["share_of"], total_share=share(sum(c for _, c in hit)))
    return cast("View", out)


def analyse(conn: sqlite3.Connection, rows: Sequence[Row], led: Ledger) -> Analysis:
    cut = led["cut"]
    cors = dec.corrections(conn, cut)
    cancelled = {k: c["id"] for c in cors if c["kind"] == "cancel" for k in c["params"]["tx"]}
    spreads = [c for c in cors if c["kind"] == "spread"]
    cells: dict[tuple[str, str], dict[str, int]] = {}  # (direction, label): {month: cents}
    later, gone = {"in": 0, "out": 0}, {"in": 0, "out": 0}
    parts_of = {}
    for e in rows:
        if e["key"] in cancelled:
            gone[e["direction"]] += e["cents"]
            continue
        parts, by = placed(e, spreads)
        if by:
            parts_of[e["key"]] = by
        for m, c in parts:
            if m > cut[:7]:
                later[e["direction"]] += c
            else:
                k = (e["direction"], e["label"])
                cells.setdefault(k, {}).setdefault(m, 0)
                cells[k][m] += c
    months = sorted({m for v in cells.values() for m in v})
    once: Collection[str] = ()
    if any(c["kind"] == "view" and c["params"].get("one_off") for c in cors):
        once = oneoff.keys(conn, rows, cancelled, spreads, cut)
    shown = {
        d: sum(sum(v.values()) for (x, _), v in cells.items() if x == d) for d in ("in", "out")
    }
    ok = all(
        brl(shown[d] + later[d] + gone[d]) == booked
        for d, booked in (("in", led["totals"]["inflow"]), ("out", led["totals"]["outflow"]))
    )
    if not ok:
        raise AssertionError("category totals do not reconcile with the ledger")

    def share(pick: Callable[[Row], bool]) -> Share:
        n, v = sum(1 for e in rows if pick(e)), sum(e["cents"] for e in rows if pick(e))
        total = sum(e["cents"] for e in rows)
        return {
            "rows": n,
            "value": brl(v),
            "rows_share": round(n / len(rows), 4) if rows else 0.0,
            "value_share": round(v / total, 4) if total else 0.0,
        }

    themes: list[Theme] = []
    for cor in cors:
        if cor["kind"] == "track":
            hit, apart = stretched.theme(conn, rows, cut, cor)
            monthly: dict[str, int] = {}
            for e in hit:
                monthly[e["month"]] = monthly.get(e["month"], 0) + e["cents"]
            themes.append(
                {
                    "theme": cor["params"]["theme"],
                    "correction": cor["id"],
                    "since_cut": cor["cut"],
                    "rows": len(hit),
                    "total": brl(sum(monthly.values())),
                    "months": {m: brl(v) for m, v in sorted(monthly.items())},
                }
            )
            if apart:  # far from the rest, and left out until the person answers
                out_of_it = sum(e["cents"] for e in rows if e["key"] in apart)
                themes[-1]["not_confirmed"] = {"rows": len(apart), "total": brl(out_of_it)}
    views = [
        cast(
            "View",
            dict(
                view(c["params"], rows, cancelled, spreads, cut, months, once),
                correction=c["id"],
                since_cut=c["cut"],
            ),
        )
        for c in cors
        if c["kind"] == "view"
    ]
    out: Analysis = {
        "cut": cut,
        "user": led.get("user"),
        "months": months,
        "categories": [
            {
                "direction": d,
                "label": label,
                "internal_move": label in jd.INTERNAL,
                "total": brl(sum(v.values())),
                "months": {m: brl(x) for m, x in sorted(v.items())},
            }
            for (d, label), v in sorted(cells.items())
        ],
        "totals": {
            "inflow": brl(shown["in"]),
            "outflow": brl(shown["out"]),
            "inflow_without_internal_moves": brl(
                sum(
                    sum(v.values())
                    for (d, label), v in cells.items()
                    if d == "in" and label not in jd.INTERNAL
                )
            ),
            "outflow_without_internal_moves": brl(
                sum(
                    sum(v.values())
                    for (d, label), v in cells.items()
                    if d == "out" and label not in jd.INTERNAL
                )
            ),
        },
        "reconciles_with_ledger": ok,
        "spread_into_later_months": {k: brl(v) for k, v in later.items()},
        "cancelled": {k: brl(v) for k, v in gone.items()},
        "unknown": share(lambda e: e["label"] == "unknown"),
        "unknown_never_asked": share(lambda e: e["decision"] is None),
        "purpose_not_stated": share(lambda e: e["label"] == "transfer_person"),
        "not_confirmed": share(lambda e: "likely" in e),
        "themes": themes,
        "corrections": [{"id": c["id"], "kind": c["kind"], "cut": c["cut"]} for c in cors],
        "rows": [
            {
                "row": e["key"],
                "key": e["dkey"],
                "label": e["label"],
                "decision": e["decision"],
                "source": e["source"],
                "month": e["month"],
                "direction": e["direction"],
                "cents": e["cents"],
                "cancelled_by": cancelled.get(e["key"]),
                "spread_by": parts_of.get(e["key"]),
            }
            for e in rows
        ],
    }
    for said, e in zip(out["rows"], rows):
        if "likely" in e:
            said["likely"] = e["likely"]
    if views:  # absent without views, so output that has none is byte-identical
        out["views"] = views
    return out


def raw_id(conn: sqlite3.Connection, e: Row, cut: str) -> int | None:
    """The raw response behind a row. Account and card rows carry it; for a loan payment it is the
    first response that lists it, for an exchange the last detail response up to the cut (the one
    the ledger reads)."""
    if e["raw_id"] is not None:
        return e["raw_id"]
    part = e["key"].split("|")
    if e["kind"] == "fx_op":
        last: int | None = conn.execute(
            "SELECT MAX(id) FROM raw_responses WHERE endpoint='exchanges.detail' AND resource=? "
            "AND http_status=200 AND cut<=?",
            (part[1], cut),
        ).fetchone()[0]
        return last
    for i, body in conn.execute(
        "SELECT id, body FROM raw_responses WHERE endpoint=? AND resource=? AND http_status=200 "
        "AND cut<=? ORDER BY id",
        (part[1] + ".payments", part[2], cut),
    ):
        for r in json.loads(bytes(body))["data"].get("releases") or []:
            if [
                str(r.get(k)) for k in ("paymentId", "instalmentId", "paidDate", "paidAmount")
            ] == part[3:]:
                return cast("int", i)
    return None


def uncounted(conn: sqlite3.Connection, key: str) -> list[str]:
    """Why a ledger row is in no total: its status or role, and the row it was paired with."""
    out = []
    for date, cents, status, role in conn.execute(
        "SELECT date, cents, status, role FROM ledger_entries WHERE key=? AND counted=0", (key,)
    ):
        out.append(
            "ROW %s  %s %s  not counted: %s"
            % (key, date, brl(cents or 0), role if status == "posted" else status)
        )
        for kind, a, b, days in conn.execute(
            "SELECT kind, from_key, to_key, day_gap FROM ledger_links WHERE ? IN (from_key, "
            "to_key) ORDER BY kind, from_key, to_key",
            (key,),
        ):
            out.append("  %s: paired with %s, %d day(s) apart" % (kind, b if a == key else a, days))
    return out


def trace(
    conn: sqlite3.Connection,
    rows: Sequence[Row],
    an: Analysis,
    label: str | None = None,
    month: str | None = None,
    tx: str | None = None,
    limit: int = 20,
    view: int | None = None,
) -> list[str]:
    """Printed lines: category total -> rows -> decision chain -> model call -> raw Open Finance
    response id."""
    out: list[str] = []
    cut = an["cut"]
    if tx:
        picked = [e for e in rows if e["key"] == tx]
        if not picked:
            out += uncounted(conn, tx)
    elif view:
        found = [x for x in an.get("views", ()) if x["correction"] == view]
        if not found:
            return ["no view with correction id %d at cut %s" % (view, cut)]
        v = found[0]
        out.append(
            "VIEW #%d %s: %s of %s by %s, total %s (given at cut %s; the request is in "
            "corrections.text, in this store only)"
            % (
                view,
                v["title"],
                v["measure"],
                v["direction"],
                v["group_by"],
                v["total"],
                v["since_cut"],
            )
        )
        out += [
            "  %s: %s, %d rows%s"
            % (g["group"], g["value"], g["rows"], ", %s%%" % g["share"] if "share" in g else "")
            for g in v["groups"]
        ]
        picked = [e for e in rows if e["key"] in set(v["rows"])]
    else:
        picked = [e for e in rows if e["label"] == label and (not month or e["month"] == month)]
        for c in an["categories"]:
            if c["label"] == label:
                out.append(
                    "TOTAL %s %s %s: %s"
                    % (
                        c["direction"],
                        label,
                        month or "all months",
                        c["months"].get(month, "0.00") if month else c["total"],
                    )
                )
        out.append(
            "rows booked: %d, sum in %s, sum out %s (a spread or cancelled row differs from the "
            "total, see flag)"
            % (
                len(picked),
                brl(sum(e["cents"] for e in picked if e["direction"] == "in")),
                brl(sum(e["cents"] for e in picked if e["direction"] == "out")),
            )
        )
    info = {r["row"]: r for r in an["rows"]}
    for e in picked[:limit]:
        f = info[e["key"]]
        out.append(
            "ROW %s  %s %s %s  %s%s%s"
            % (
                e["key"],
                e["date"],
                e["direction"],
                brl(e["cents"]),
                e["name"],
                ("  [likely %s, not confirmed]" % e["likely"] if "likely" in e else "")
                + (
                    "  [cancelled by correction %d]" % f["cancelled_by"]
                    if f["cancelled_by"]
                    else ""
                ),
                "  [spread by correction %d]" % f["spread_by"] if f["spread_by"] else "",
            )
        )
        rid = raw_id(conn, e, cut)
        raw = conn.execute(
            "SELECT endpoint, cut, sha256 FROM raw_responses WHERE id=?", (rid,)
        ).fetchone()
        out.append(
            "  raw response %s: %s, synced at cut %s, sha256 %s"
            % ((rid,) + (raw[0], raw[1], raw[2][:16]) if raw else (rid, "-", "-", "-"))
        )
        out.append(
            "  decision key %s%s"
            % (
                e["dkey"],
                " (not a payee: correct this row with --tx and its ledger key)"
                if e["dkey"].startswith(("label:", "row:"))
                else "",
            )
        )
        for k in (e["dkey"], "tx:" + e["key"]):
            for d in dec.chain(conn, k):
                if d["cut"] > cut:
                    continue
                out.append(
                    "  decision %d%s: %s (%s) by %s at cut %s: %s"
                    % (
                        d["id"],
                        " supersedes %d" % d["supersedes"] if d["supersedes"] else "",
                        d["label"],
                        d["confidence"],
                        d["source"],
                        d["cut"],
                        d["reason"],
                    )
                )
                if d["llm_call"]:
                    m = conn.execute(
                        "SELECT model_id, items, fields_sent FROM llm_calls WHERE id=?",
                        (d["llm_call"],),
                    ).fetchone()
                    out.append(
                        "    model call %d: %s, %d items, fields sent %s" % ((d["llm_call"],) + m)
                    )
    if len(picked) > limit:
        out.append("... %d more rows" % (len(picked) - limit))
    return out

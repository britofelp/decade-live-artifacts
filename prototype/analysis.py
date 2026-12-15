"""The analysis at one cut, in plain code only: category x month totals, corrections, themes,
unknown share, trace.

Every total is a sum of ledger rows; every row names its decision; a model decision names its call.
Corrections that restructure (spread, cancel) act here, on the view; the ledger and raw store never
change, and the totals reconcile: shown + cancelled + spread into months after the cut = ledger. A
view (correction kind `view`) is a declarative spec re-executed here at every cut; it reads the same
rows and never changes a total.
"""

import json

import decisions as dec
import judgment as jd
from util import brl


def _add_months(m, n):
    y, k = divmod(int(m[:4]) * 12 + int(m[5:]) - 1 + n, 12)
    return "%04d-%02d" % (y, k + 1)


def spread_parts(cents, month, n):
    """Equal cents per month; the first months carry the remainder, so the parts always add up."""
    q, r = divmod(cents, n)
    return [(_add_months(month, i), q + (1 if i < r else 0)) for i in range(n)]


def placed(e, spreads):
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


def view(p, rows, cancelled, spreads, cut, months):
    """Evaluate one stored view. Same treatment as the category tables: cancelled rows are out, a
    spread row counts in the months it is spread over, parts after the cut are out. Internal moves
    are out, as in the totals "excluding internal moves", unless the filter names a category, payee
    or word; left_out says how much that was. The amount range reads the booked amount of the row;
    from/to read the month the money is shown in. A row spread over several months counts once in
    each month shown, and once in any other group and in the total.
    """
    base = {k: p[k] for k in ("mcc", "type", "direction", "min_cents", "max_cents") if k in p}
    inside = lambda m: p.get("from", "") <= m <= min(p.get("to", cut[:7]), cut[:7])  # noqa: E731
    keep = any(k in p for k in ("labels", "keys", "words")) and not p.get("share_of")
    groups, hit, left, whole = {}, [], {"rows": 0, "cents": 0}, {}
    if p["group_by"] == "month":
        groups = {m: [0, 0] for m in months if inside(m)}
    for e in rows:
        if e["key"] in cancelled:
            continue
        parts = [(m, c) for m, c in placed(e, spreads)[0] if inside(m)]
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
            name = {"category": e["label"], "payee": e["name"], "type": e["tx_type"] or "-"}[
                p["group_by"]
            ]
            parts = [(name, sum(c for _, c in parts))]
        for g, c in parts:
            cell = groups.setdefault(g, [0, 0])
            cell[0] += c
            cell[1] += 1

    def value(c, n):
        return (
            n
            if p["measure"] == "count"
            else brl(c)
            if p["measure"] == "sum"
            else brl((2 * c + n) // (2 * n))
            if n
            else None
        )

    def share(c, g=None):
        w = whole.get(g, 0) if g in whole or p["group_by"] == "month" and g else sum(whole.values())
        return round(100.0 * c / w, 1) if w else None

    order = (
        sorted(groups)
        if p["group_by"] == "month"
        else sorted(groups, key=lambda g: (-groups[g][0], g))
    )
    out = {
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
    return out


def analyse(conn, rows, led):
    cut = led["cut"]
    cors = dec.corrections(conn, cut)
    cancelled = {k: c["id"] for c in cors if c["kind"] == "cancel" for k in c["params"]["tx"]}
    spreads = [c for c in cors if c["kind"] == "spread"]
    cells, later, gone, parts_of = {}, {"in": 0, "out": 0}, {"in": 0, "out": 0}, {}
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
    shown = {
        d: sum(sum(v.values()) for (x, _), v in cells.items() if x == d) for d in ("in", "out")
    }
    ok = all(
        brl(shown[d] + later[d] + gone[d]) == led["totals"][n]
        for d, n in (("in", "inflow"), ("out", "outflow"))
    )
    if not ok:
        raise AssertionError("category totals do not reconcile with the ledger")

    def share(pick):
        n, v = sum(1 for e in rows if pick(e)), sum(e["cents"] for e in rows if pick(e))
        total = sum(e["cents"] for e in rows)
        return {
            "rows": n,
            "value": brl(v),
            "rows_share": round(n / len(rows), 4) if rows else 0.0,
            "value_share": round(v / total, 4) if total else 0.0,
        }

    themes = []
    for c in cors:
        if c["kind"] == "track":
            hit = [
                e
                for e in rows
                if e["key"] not in cancelled
                and e["direction"] == "out"
                and any(jd.matches(p, e) for p in c["params"]["any"])
            ]
            by = {}
            for e in hit:
                by[e["month"]] = by.get(e["month"], 0) + e["cents"]
            themes.append(
                {
                    "theme": c["params"]["theme"],
                    "correction": c["id"],
                    "since_cut": c["cut"],
                    "rows": len(hit),
                    "total": brl(sum(by.values())),
                    "months": {m: brl(v) for m, v in sorted(by.items())},
                }
            )
    views = [
        dict(
            view(c["params"], rows, cancelled, spreads, cut, months),
            correction=c["id"],
            since_cut=c["cut"],
        )
        for c in cors
        if c["kind"] == "view"
    ]
    out = {
        "cut": cut,
        "user": led.get("user"),
        "months": months,
        "categories": [
            {
                "direction": d,
                "label": l,
                "internal_move": l in jd.INTERNAL,
                "total": brl(sum(v.values())),
                "months": {m: brl(x) for m, x in sorted(v.items())},
            }
            for (d, l), v in sorted(cells.items())
        ],
        "totals": {
            "inflow": brl(shown["in"]),
            "outflow": brl(shown["out"]),
            "inflow_without_internal_moves": brl(
                sum(
                    sum(v.values())
                    for (d, l), v in cells.items()
                    if d == "in" and l not in jd.INTERNAL
                )
            ),
            "outflow_without_internal_moves": brl(
                sum(
                    sum(v.values())
                    for (d, l), v in cells.items()
                    if d == "out" and l not in jd.INTERNAL
                )
            ),
        },
        "reconciles_with_ledger": ok,
        "spread_into_later_months": {k: brl(v) for k, v in later.items()},
        "cancelled": {k: brl(v) for k, v in gone.items()},
        "unknown": share(lambda e: e["label"] == "unknown"),
        "unknown_never_asked": share(lambda e: e["decision"] is None),
        "purpose_not_stated": share(lambda e: e["label"] == "transfer_person"),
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
    if views:  # absent without views, so output that has none is byte-identical
        out["views"] = views
    return out


def raw_id(conn, e, cut):
    """The raw response behind a row. Account and card rows carry it; for a loan payment it is the
    first response that lists it, for an exchange the last detail response up to the cut (the one
    the ledger reads)."""
    if e["raw_id"] is not None:
        return e["raw_id"]
    part = e["key"].split("|")
    if e["kind"] == "fx_op":
        return conn.execute(
            "SELECT MAX(id) FROM raw_responses WHERE endpoint='exchanges.detail' AND resource=? "
            "AND http_status=200 AND cut<=?",
            (part[1], cut),
        ).fetchone()[0]
    for i, body in conn.execute(
        "SELECT id, body FROM raw_responses WHERE endpoint=? AND resource=? AND http_status=200 "
        "AND cut<=? ORDER BY id",
        (part[1] + ".payments", part[2], cut),
    ):
        for r in json.loads(bytes(body))["data"].get("releases") or []:
            if [
                str(r.get(k)) for k in ("paymentId", "instalmentId", "paidDate", "paidAmount")
            ] == part[3:]:
                return i
    return None


def uncounted(conn, key):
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


def trace(conn, rows, an, label=None, month=None, tx=None, limit=20, view=None):
    """Printed lines: category total -> rows -> decision chain -> model call -> raw Open Finance
    response id."""
    out, cut = [], an["cut"]
    if tx:
        picked = [e for e in rows if e["key"] == tx]
        if not picked:
            out += uncounted(conn, tx)
    elif view:
        v = [x for x in an.get("views", ()) if x["correction"] == view]
        if not v:
            return ["no view with correction id %d at cut %s" % (view, cut)]
        v = v[0]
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
                *[
                    brl(sum(e["cents"] for e in picked if e["direction"] == d))
                    for d in ("in", "out")
                ],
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
                "  [cancelled by correction %d]" % f["cancelled_by"] if f["cancelled_by"] else "",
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

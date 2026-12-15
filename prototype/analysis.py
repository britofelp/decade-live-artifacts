"""The analysis at one cut, in plain code only: category x month totals, corrections, themes, unknown share, trace.

Every total is a sum of ledger rows; every row names its decision; a model decision names its call. Corrections that
restructure (spread, cancel) act here, on the view; the ledger and raw store never change, and the totals reconcile:
shown + cancelled + spread into months after the cut = ledger.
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
    shown = {d: sum(sum(v.values()) for (x, _), v in cells.items() if x == d) for d in ("in", "out")}
    ok = all(brl(shown[d] + later[d] + gone[d]) == led["totals"][n] for d, n in (("in", "inflow"), ("out", "outflow")))
    if not ok:
        raise AssertionError("category totals do not reconcile with the ledger")

    def share(pick):
        n, v = sum(1 for e in rows if pick(e)), sum(e["cents"] for e in rows if pick(e))
        total = sum(e["cents"] for e in rows)
        return {"rows": n, "value": brl(v), "rows_share": round(n / len(rows), 4) if rows else 0.0,
                "value_share": round(v / total, 4) if total else 0.0}

    themes = []
    for c in cors:
        if c["kind"] == "track":
            hit = [e for e in rows if e["key"] not in cancelled and e["direction"] == "out"
                   and any(jd.matches(p, e) for p in c["params"]["any"])]
            by = {}
            for e in hit:
                by[e["month"]] = by.get(e["month"], 0) + e["cents"]
            themes.append({"theme": c["params"]["theme"], "correction": c["id"], "since_cut": c["cut"], "rows": len(hit),
                           "total": brl(sum(by.values())), "months": {m: brl(v) for m, v in sorted(by.items())}})
    return {
        "cut": cut, "user": led.get("user"), "months": months,
        "categories": [{"direction": d, "label": l, "internal_move": l in jd.INTERNAL, "total": brl(sum(v.values())),
                        "months": {m: brl(x) for m, x in sorted(v.items())}} for (d, l), v in sorted(cells.items())],
        "totals": {"inflow": brl(shown["in"]), "outflow": brl(shown["out"]),
                   "inflow_without_internal_moves": brl(sum(sum(v.values()) for (d, l), v in cells.items()
                                                            if d == "in" and l not in jd.INTERNAL)),
                   "outflow_without_internal_moves": brl(sum(sum(v.values()) for (d, l), v in cells.items()
                                                             if d == "out" and l not in jd.INTERNAL))},
        "reconciles_with_ledger": ok,
        "spread_into_later_months": {k: brl(v) for k, v in later.items()},
        "cancelled": {k: brl(v) for k, v in gone.items()},
        "unknown": share(lambda e: e["label"] == "unknown"),
        "unknown_never_asked": share(lambda e: e["decision"] is None),
        "purpose_not_stated": share(lambda e: e["label"] == "transfer_person"),
        "themes": themes,
        "corrections": [{"id": c["id"], "kind": c["kind"], "cut": c["cut"]} for c in cors],
        "rows": [{"row": e["key"], "key": e["dkey"], "label": e["label"], "decision": e["decision"],
                  "source": e["source"], "month": e["month"], "direction": e["direction"], "cents": e["cents"],
                  "cancelled_by": cancelled.get(e["key"]), "spread_by": parts_of.get(e["key"])} for e in rows],
    }


def raw_id(conn, e, cut):
    """The raw response behind a row. Account and card rows carry it; for a loan payment it is the first response that
    lists it, for an exchange the last detail response up to the cut (the one the ledger reads)."""
    if e["raw_id"] is not None:
        return e["raw_id"]
    part = e["key"].split("|")
    if e["kind"] == "fx_op":
        return conn.execute("SELECT MAX(id) FROM raw_responses WHERE endpoint='exchanges.detail' AND resource=? AND "
                            "http_status=200 AND cut<=?", (part[1], cut)).fetchone()[0]
    for i, body in conn.execute("SELECT id, body FROM raw_responses WHERE endpoint=? AND resource=? AND http_status=200 "
                                "AND cut<=? ORDER BY id", (part[1] + ".payments", part[2], cut)):
        for r in json.loads(bytes(body))["data"].get("releases") or []:
            if [str(r.get(k)) for k in ("paymentId", "instalmentId", "paidDate", "paidAmount")] == part[3:]:
                return i
    return None


def trace(conn, rows, an, label=None, month=None, tx=None, limit=20):
    """Printed lines: category total -> rows -> decision chain -> model call -> raw Open Finance response id."""
    out, cut = [], an["cut"]
    if tx:
        picked = [e for e in rows if e["key"] == tx]
    else:
        picked = [e for e in rows if e["label"] == label and (not month or e["month"] == month)]
        for c in an["categories"]:
            if c["label"] == label:
                out.append("TOTAL %s %s %s: %s" % (c["direction"], label, month or "all months",
                                                   c["months"].get(month, "0.00") if month else c["total"]))
        out.append("rows booked: %d, sum in %s, sum out %s (a spread or cancelled row differs from the total, see flag)" % (
            len(picked), *[brl(sum(e["cents"] for e in picked if e["direction"] == d)) for d in ("in", "out")]))
    info = {r["row"]: r for r in an["rows"]}
    for e in picked[:limit]:
        f = info[e["key"]]
        out.append("ROW %s  %s %s %s  %s%s%s" % (e["key"], e["date"], e["direction"], brl(e["cents"]), e["name"],
                   "  [cancelled by correction %d]" % f["cancelled_by"] if f["cancelled_by"] else "",
                   "  [spread by correction %d]" % f["spread_by"] if f["spread_by"] else ""))
        rid = raw_id(conn, e, cut)
        raw = conn.execute("SELECT endpoint, cut, sha256 FROM raw_responses WHERE id=?", (rid,)).fetchone()
        out.append("  raw response %s: %s, synced at cut %s, sha256 %s" % ((rid,) + (raw[0], raw[1], raw[2][:16])
                                                                           if raw else (rid, "-", "-", "-")))
        out.append("  decision key %s%s" % (e["dkey"], " (not a payee: correct this row with --tx and its ledger key)"
                                            if e["dkey"].startswith(("label:", "row:")) else ""))
        for k in (e["dkey"], "tx:" + e["key"]):
            for d in dec.chain(conn, k):
                if d["cut"] > cut:
                    continue
                out.append("  decision %d%s: %s (%s) by %s at cut %s: %s" % (
                    d["id"], " supersedes %d" % d["supersedes"] if d["supersedes"] else "", d["label"], d["confidence"],
                    d["source"], d["cut"], d["reason"]))
                if d["llm_call"]:
                    m = conn.execute("SELECT model_id, items, fields_sent FROM llm_calls WHERE id=?",
                                     (d["llm_call"],)).fetchone()
                    out.append("    model call %d: %s, %d items, fields sent %s" % ((d["llm_call"],) + m))
    if len(picked) > limit:
        out.append("... %d more rows" % (len(picked) - limit))
    return out

"""Corrections (R4) as typed operations, appended once and honoured by every later cut. Follows D-001 (accepted 2026-12-14).

reclassify  rows of a payee (name words), key, MCC or transaction -> a label; a new label is allowed (say, rent).
            With --min-amount/--max-amount it applies row by row, so other transfers to the same person keep theirs.
spread      one payment shown over N months. Also applies to later rows that match the same target.
cancel      exactly two transactions of opposite direction and equal amount leave the totals.
track       a theme across categories: outflow rows matching any of the given words, MCCs or keys, past and future.
Not supported: free text is stored with the correction but not interpreted (the flags carry the meaning); undoing a
spread, cancel or track; cancelling amounts that differ; tracking spend the data cannot show (dog food inside a
supermarket purchase). The person's own words stay in the local store and are never sent to a model.
"""
import re

import decisions as dec
import judgment as jd
import privacy as pv
from util import cents


class CorrectionError(Exception):
    pass


def _need(ok, msg):
    if not ok:
        raise CorrectionError(msg)


def _target(a):
    p = {}
    if a.payee:
        words = pv.tokens(a.payee)
        _need(set(words) - pv.VOCAB, "--payee holds only generic words: it would hit unrelated payees")
        p["words"] = words
    if a.key:
        _need(not a.key.startswith(("label:", "row:")), "this key is a generic label, not a payee: use --payee or --tx")
        p["key"] = a.key
    if a.mcc:
        p["mcc"] = a.mcc.split(",")
    if a.tx:
        p["tx"] = a.tx
    _need(p, "say what to correct: --payee, --key, --mcc or --tx")
    if a.tx_type:
        p["type"] = a.tx_type
    if a.direction:
        p["direction"] = a.direction
    if a.min_amount:
        p["min_cents"] = cents(a.min_amount)
    if a.max_amount:
        p["max_cents"] = cents(a.max_amount)
    return p


def correct(conn, a):
    """Validate against the current ledger, append, and return a one-line summary without names."""
    last = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    _need(last, "run a cut first")
    _need(a.cut >= last, "the store is already at cut %s: a correction is given at or after it" % last)
    rows, kind = jd.counted_rows(conn), a.correct
    if kind == "track":
        any_of = [{"words": pv.tokens(w)} for w in (a.words or "").split(",") if pv.tokens(w)]
        any_of += [{"mcc": a.mcc.split(",")}] if a.mcc else []
        any_of += [{"key": a.key}] if a.key else []
        _need(a.theme and any_of, "track needs --theme and at least one of --words, --mcc, --key")
        p = {"theme": a.theme, "any": any_of}
        hit = [e for e in rows if e["direction"] == "out" and any(jd.matches(q, e) for q in any_of)]
    elif kind == "cancel":
        hit = [e for e in rows if e["key"] in (a.tx or [])]
        _need(len(a.tx or []) == 2 and len(hit) == 2, "cancel needs two --tx that are counted in the current ledger")
        _need({e["direction"] for e in hit} == {"in", "out"}, "the two transactions must go in opposite directions")
        _need(abs(hit[0]["cents"] - hit[1]["cents"]) <= 1, "the amounts differ: not supported, nothing was changed")
        p = {"tx": sorted(a.tx)}
    else:
        p = _target(a)
        if kind == "spread":
            _need(a.months and a.months >= 2, "spread needs --months of 2 or more")
            _need(not a.start or re.match(r"^\d{4}-(0[1-9]|1[0-2])$", a.start), "--start is YYYY-MM")
            p["months"] = a.months
            if a.start:
                p["start"] = a.start
        else:
            _need(a.label and re.match(r"^[a-z][a-z_]{1,30}$", a.label), "reclassify needs --label in lower_snake_case")
            p["label"] = a.label
        hit = [e for e in rows if jd.matches(p, e)]
        _need(hit or not a.tx, "no counted transaction matches --tx")
    cid = dec.add_correction(conn, a.cut, kind, p, a.text)
    return "correction #%d (%s) stored at cut %s; matches %d rows now%s. Run the cut to apply it." % (
        cid, kind, a.cut, len(hit), ", new label" if kind == "reclassify" and a.label not in jd.CATEGORIES else "")

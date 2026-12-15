"""Corrections (R4) as typed operations, appended once and honoured by every later cut. Follows D-001 (accepted 2026-12-14).

reclassify  rows of a payee (name words), key, MCC or transaction -> a label; a new label is allowed (say, rent).
            With --min-amount/--max-amount it applies row by row, so other transfers to the same person keep theirs.
spread      one payment shown over N months. Also applies to later rows that match the same target; each later row
            is anchored at its own month, and no part lands in a month before its row.
cancel      exactly two transactions of opposite direction and equal amount leave the totals.
track       a theme across categories: outflow rows matching any of the given words, MCCs or keys, past and future.
Not supported: free text is stored with the correction but not interpreted (the flags carry the meaning); undoing a
spread, cancel or track; cancelling amounts that differ; tracking spend the data cannot show (dog food inside a
supermarket purchase). With --correct the person's own words stay in the local store and are never sent to a model.

Text corrections (--correct-text): the words pass the same privacy filter as every prompt (holder masked, a name or
CPF refuses the request); the model sees only those words plus the decision keys under pseudonymous refs (K1, K2..)
with their masked names and labels, and the category list. It proposes one typed operation as JSON. The proposal is
validated as a dry run, stored as `proposed` and printed; only --confirm <id> stores it as a normal correction. An
invalid, ambiguous or unsupported proposal is refused and never applied.
"""
import argparse
import json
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


def correct(conn, a, dry=False):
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
    if dry:
        return "%s matching %d rows now" % (kind, len(hit))
    cid = dec.add_correction(conn, a.cut, kind, p, a.text)
    return "correction #%d (%s) stored at cut %s; matches %d rows now%s. Run the cut to apply it." % (
        cid, kind, a.cut, len(hit), ", new label" if kind == "reclassify" and a.label not in jd.CATEGORIES else "")


# ------------------------------------------------------------------------------------------ corrections as text
TEXT_SYSTEM = """You turn one person's request about their cashflow report into ONE typed correction, as JSON only.
Operations:
- {"op": "reclassify", "ref": "K<n>", "label": "<category or new lower_snake_case label>"}
- {"op": "spread", "ref": "K<n>", "months": <2 or more>, "start": "YYYY-MM" (optional)}
- {"op": "cancel", "refs": ["K<n>", "K<m>"], "amount": "<amount both rows share, e.g. 333.00>"}
- {"op": "track", "theme": "<lower_snake_case>", "ref": "K<n>" (optional), "words": ["<word>", ...] (optional)}
Use only refs from the list. If the request is unclear, matches several refs equally, or fits no operation, reply
{"op": "refuse", "reason": "<short>"}. Reply with the JSON object and nothing else."""
TEXT_LIMIT = 150  # refs listed, by value


def _proposals(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS correction_proposals (id INTEGER PRIMARY KEY, cut TEXT, text TEXT,"
                 " proposal TEXT, args TEXT, status TEXT, llm_call INTEGER)")


def _ns(cut, text, **kw):
    a = argparse.Namespace(**{k: None for k in ("payee", "key", "mcc", "tx", "tx_type", "direction", "min_amount",
                                                "max_amount", "months", "start", "theme", "words", "label")})
    a.cut, a.text = cut, text
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def _to_args(prop, refs, rows, cut, text):
    """Model proposal -> argparse-like namespace for correct(). Raises CorrectionError on anything off."""
    _need(isinstance(prop, dict), "the model reply is not a JSON object")
    op = prop.get("op")
    _need(op != "refuse", "the model found the request ambiguous: %s" % str(prop.get("reason", ""))[:120])
    _need(op in ("reclassify", "spread", "cancel", "track"), "unsupported operation")
    ref = prop.get("ref")
    _need(ref is None or ref in refs, "unknown ref %s" % ref)
    if op == "cancel":
        rs, amt = prop.get("refs"), cents(str(prop.get("amount", "")))
        _need(isinstance(rs, list) and len(rs) == 2 and all(r in refs for r in rs) and amt, "cancel needs 2 refs and an amount")
        tx = [[e["key"] for e in rows if e["dkey"] == refs[r] and abs(e["cents"] - amt) <= 1] for r in rs]
        _need(all(len(t) == 1 for t in tx), "cancel is ambiguous: each ref must hold exactly one row of that amount")
        return _ns(cut, text, correct="cancel", tx=[tx[0][0], tx[1][0]])
    if op == "track":
        words = prop.get("words") or []
        _need(isinstance(words, list) and all(isinstance(w, str) for w in words), "track words must be a list")
        return _ns(cut, text, correct="track", theme=prop.get("theme"), key=refs.get(ref),
                   words=",".join(words) or None)
    _need(ref, "%s needs a ref" % op)
    if op == "spread":
        return _ns(cut, text, correct="spread", key=refs[ref], months=prop.get("months") if isinstance(
            prop.get("months"), int) else None, start=prop.get("start"))
    return _ns(cut, text, correct="reclassify", key=refs[ref], label=prop.get("label"))


def propose(conn, cut, text, client):
    """Ask the model for one typed correction; store it as `proposed`. -> printable summary. Raises CorrectionError."""
    _need(client is not None, "--correct-text needs a model (--model claude or fake:<fixture>)")
    last = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
    _need(last, "run a cut first")
    rows = jd.counted_rows(conn)
    deny = pv.deny_words(conn)
    words = pv.mask_holder(text)
    try:
        pv.assert_clean(json.dumps(words), deny, words)
    except pv.PrivacyError as e:
        raise CorrectionError("the text holds %s: rephrase without it; nothing was sent" % str(e).replace(" in prompt", ""))
    groups = {}
    for e in rows:
        g = groups.setdefault(e["dkey"], {"value": 0, "rows": 0, "e": e})
        g["value"] += e["cents"]
        g["rows"] += 1
    top = sorted(groups, key=lambda k: (-groups[k]["value"], k))[:TEXT_LIMIT]
    refs, items = {}, []
    for n, k in enumerate(sorted(top), 1):
        e = groups[k]["e"]
        act = dec.active(conn, k, cut)
        refs["K%d" % n] = k
        items.append({"ref": "K%d" % n, "name": jd.display(conn, e, deny, cut), "direction": e["direction"],
                      "label": act["label"] if act else "unknown", "rows": groups[k]["rows"]})
    body = json.dumps({"request": words, "categories": sorted(jd.CATEGORIES), "refs": items}, ensure_ascii=False)
    pv.assert_clean(body, deny, " ".join([words] + [it["name"] for it in items]))
    r = client.call("haiku", TEXT_SYSTEM, body)
    call = conn.execute("INSERT INTO llm_calls (cut, tier, model_id, fields_sent, items, prompt, reply, ok, error,"
                        " tokens_in, tokens_out, cost_usd) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (cut, "haiku", r["model_id"], '["request", "refs", "categories"]', len(items), body, r["text"],
                         int(r["ok"]), r["error"], r["tokens_in"], r["tokens_out"], r["cost_usd"])).lastrowid
    _proposals(conn)
    try:
        _need(r["ok"], "the model call failed")
        m = re.search(r"\{.*\}", r["text"], re.S)
        prop = json.loads(m.group()) if m else None
        a = _to_args(prop, refs, rows, cut, text)
        summary = correct(conn, a, dry=True)
    except (CorrectionError, ValueError, TypeError) as e:
        conn.execute("INSERT INTO correction_proposals (cut, text, proposal, args, status, llm_call) VALUES"
                     " (?,?,?,?,?,?)", (cut, text, r["text"], None, "refused", call))
        conn.commit()
        raise CorrectionError("proposal refused, nothing applied: %s" % e)
    pid = conn.execute("INSERT INTO correction_proposals (cut, text, proposal, args, status, llm_call) VALUES"
                       " (?,?,?,?,?,?)", (cut, text, json.dumps(prop, sort_keys=True),
                                          json.dumps(vars(a), sort_keys=True), "proposed", call)).lastrowid
    conn.commit()
    shown = {k: v for k, v in prop.items() if k != "reason"}
    for k in ("ref",):
        if shown.get(k):
            shown[k] = "%s (%s)" % (shown[k], items[int(shown[k][1:]) - 1]["name"])
    return "proposal #%d: %s; %s. Store it with --confirm %d" % (pid, json.dumps(shown, ensure_ascii=False), summary, pid)


def confirm(conn, pid):
    """Store a proposal as a normal typed correction. Raises CorrectionError if it is not a pending proposal."""
    _proposals(conn)
    row = conn.execute("SELECT args, status FROM correction_proposals WHERE id=?", (pid,)).fetchone()
    _need(row and row[1] == "proposed", "no pending proposal #%s" % pid)
    out = correct(conn, argparse.Namespace(**json.loads(row[0])))
    conn.execute("UPDATE correction_proposals SET status='confirmed' WHERE id=?", (pid,))
    conn.commit()
    return out

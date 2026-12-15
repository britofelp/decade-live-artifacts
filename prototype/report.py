"""The generated analysis of one cut (D2): runs/u<N>/report/analysis.md and analysis.html.

Every number is computed here, in plain code, from the ledger, the decision log and the analysis of the cut; each
table row carries a trace id (T1, T2..) whose footnote gives the trace command or the decision ids behind it.
A model writes one short paragraph per section from that section's numbers only (the facts): it never sees rows,
descriptors or names, and _facts_ok refuses any fact string that is not a label, a month or a number. Haiku writes
the sections, Sonnet the summary. Paragraphs are cached in the store (prose_cache), keyed by sha256 of (facts,
prompt version, model tier), so a re-run with unchanged numbers makes 0 calls. Every number in a paragraph must be
one of the section's facts; if not, the model is asked once more, then a template sentence is used (and cached).
Names follow D-008: people are "Person A".. (stable pseudonyms from the store), merchants keep their names, the
holder is "Holder"; a possible person behind a company id is "Business A (name withheld)".
"""
import hashlib
import json
import os
import re
import statistics
from decimal import Decimal, InvalidOperation
from html import escape

import decisions as dec
import judgment as jd
import metrics
from analysis import _add_months, analyse
from ledger import build
from util import brl, canonical

PROMPT_VERSION = "prose-v1"
SYSTEM = """You write one short paragraph (two to four sentences, plain English) for one section of a person's cashflow report. You get only that section's computed numbers as JSON; a table after your paragraph shows them in full.
Rules: use only numbers that appear in the JSON, copied exactly as written (you may put "R$" before an amount and "%" after a value whose name ends in _pct). Never compute, round, convert or invent a number, and write no other digits. Amounts are in BRL; months are YYYY-MM. Labels are category names. Do not guess what transfers with people were for, and give no advice. Reply with the paragraph only: no heading, no list, no markdown."""
FACT_STR = re.compile(r"^[a-z][a-z0-9_]*$|^\d{4}-\d{2}(-\d{2})?$|^-?\d+(\.\d+)?$")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
SCHEMA = """CREATE TABLE IF NOT EXISTS prose_cache (key TEXT PRIMARY KEY, section TEXT NOT NULL, model TEXT NOT NULL,
  prompt_version TEXT NOT NULL, facts TEXT NOT NULL, text TEXT NOT NULL, source TEXT NOT NULL, calls INTEGER NOT NULL,
  tokens_in INTEGER NOT NULL, tokens_out INTEGER NOT NULL, cost_usd REAL NOT NULL)"""


# ------------------------------------------------------------------------------------------ prose
def _facts_ok(x):
    if isinstance(x, dict):
        return all(_facts_ok(k) and _facts_ok(v) for k, v in x.items())
    if isinstance(x, list):
        return all(_facts_ok(v) for v in x)
    if isinstance(x, str):
        return bool(FACT_STR.match(x))
    return x is None or isinstance(x, (int, float, bool))


def _norm(s):
    try:
        return str(Decimal(s.rstrip(",").replace(",", "")).normalize())
    except InvalidOperation:
        return s


def numbers_ok(text, facts):
    """Every number in the text is one of the numbers in the facts (thousands commas and leading zeros ignored)."""
    allowed = {_norm(n) for n in NUM.findall(json.dumps(facts, sort_keys=True))}
    return all(_norm(n) in allowed for n in NUM.findall(text))


def prose(conn, client, section, tier, facts, fallback):
    """-> (text, source, cache key). source: model, template (check failed twice) or template (model off)."""
    if not _facts_ok(facts):
        raise ValueError("a fact is not a label, month or number: refusing to build the prompt")
    conn.execute(SCHEMA)
    body = canonical(facts).decode("utf-8")
    key = hashlib.sha256(("%s|%s|%s" % (PROMPT_VERSION, tier, body)).encode("utf-8")).hexdigest()
    hit = conn.execute("SELECT text, source FROM prose_cache WHERE key=?", (key,)).fetchone()
    if hit:
        return hit[0], hit[1], key
    if client is None:
        return fallback, "template (model off)", key
    prompt = "Section: %s\nNumbers (JSON):\n%s" % (section, body)
    text, source, spent = fallback, "template (check failed twice)", {"calls": 0, "tokens_in": 0, "tokens_out": 0,
                                                                     "cost_usd": 0.0}
    for _ in range(2):
        r = client.call(tier, SYSTEM, prompt)
        spent["calls"] += 1
        for k in ("tokens_in", "tokens_out", "cost_usd"):
            spent[k] += r[k]
        t = " ".join(r["text"].split())
        if r["ok"] and t and numbers_ok(t, facts):
            text, source = t, "model (%s)" % r["model_id"]
            break
    conn.execute("INSERT INTO prose_cache VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                 (key, section, tier, PROMPT_VERSION, body, text, source, spent["calls"], spent["tokens_in"],
                  spent["tokens_out"], spent["cost_usd"]))
    conn.commit()
    return text, source, key


# ------------------------------------------------------------------------------------------ numbers
def pct(x):
    return "%.1f" % (100 * x)


def _instalments(conn, rows):
    """{ledger key: (instalment n, of total)} for card rows, from the raw response that carried the row."""
    bodies, out = {}, {}
    for e in rows:
        if e["kind"] != "card":
            continue
        if e["raw_id"] not in bodies:
            b = conn.execute("SELECT body FROM raw_responses WHERE id=?", (e["raw_id"],)).fetchone()
            bodies[e["raw_id"]] = {str(t.get("transactionId")): t for t in json.loads(bytes(b[0])).get("data", [])} if b else {}
        t = bodies[e["raw_id"]].get(e["key"].split("|", 2)[2], {})
        try:
            n, total = int(t.get("chargeIdentificator")), int(t.get("chargeNumber"))
        except (TypeError, ValueError):
            continue
        if total > 1:
            out[e["key"]] = (n, total)
    return out


def _at(conn, cut, user):
    led = build(conn, cut)
    led["user"] = user
    rows = jd.resolve(conn, cut, None)
    return led, rows, analyse(conn, rows, led)


class Report:
    def __init__(self, n, cut):
        self.n, self.cut, self.blocks, self.traces = n, cut, [], 0

    def cmd(self, *a):
        return "`python3 prototype/run.py --user %d %s`" % (self.n, " ".join(a))

    def t(self, notes, text):
        self.traces += 1
        notes.append(("T%d" % self.traces, text))
        return "T%d" % self.traces


def compute(conn, user, n, cut, out_root):
    """-> (report skeleton, {section: (title, facts, fallback, tier)}). Plain code only."""
    prev = _add_months(cut[:7], -1)
    prev_cut = conn.execute("SELECT MAX(cut) FROM sync_log WHERE cut<?", (cut,)).fetchone()[0]
    p_an = _at(conn, prev_cut, user)[2] if prev_cut else None
    led, rows, an = _at(conn, cut, user)  # built last, so the store's derived ledger is this cut's
    R, S = Report(n, cut), {}
    conf = dict(conn.execute("SELECT id, confidence FROM decisions"))
    live = [e for e in rows if e["key"] not in {r["row"] for r in an["rows"] if r["cancelled_by"]}]
    internal = set(jd.INTERNAL)
    cm = cut[:7]

    # headline
    by = {m: {"in": 0, "out": 0, "xin": 0, "xout": 0} for m in an["months"]}
    for c in an["categories"]:
        for m, v in c["months"].items():
            c_ = int(Decimal(v) * 100)
            by[m][c["direction"]] += c_
            if not c["internal_move"]:
                by[m]["x" + c["direction"]] += c_
    notes, trows = [], []
    for m in an["months"]:
        b = by[m]
        trows.append([m, brl(b["in"]), brl(b["out"]), brl(b["in"] - b["out"]), brl(b["xin"]), brl(b["xout"]),
                      brl(b["xin"] - b["xout"]), R.t(notes, "%s: sum of the %s column of the category tables; trace one "
                                                     "cell with %s" % (m, m, R.cmd("--cut", cut, "--trace --label <label> "
                                                                                   "--month", m)))])
    tot = {k: sum(b[k] for b in by.values()) for k in ("in", "out", "xin", "xout")}
    trows.append(["Total", brl(tot["in"]), brl(tot["out"]), brl(tot["in"] - tot["out"]), brl(tot["xin"]),
                  brl(tot["xout"]), brl(tot["xin"] - tot["xout"]), ""])
    neg = [m for m in an["months"] if by[m]["xin"] < by[m]["xout"]]
    facts = {"first_month": an["months"][0] if an["months"] else None, "last_month": cm, "months": len(an["months"]),
             "inflow": brl(tot["in"]), "outflow": brl(tot["out"]), "net": brl(tot["in"] - tot["out"]),
             "inflow_excluding_internal_moves": brl(tot["xin"]), "outflow_excluding_internal_moves": brl(tot["xout"]),
             "net_excluding_internal_moves": brl(tot["xin"] - tot["xout"]),
             "months_with_negative_net_excluding_internal_moves": len(neg)}
    S["headline"] = ("Headline cashflow", facts, "Over %d months, inflow excluding internal moves was R$%s and outflow "
                     "R$%s, a net of R$%s." % (facts["months"], facts["inflow_excluding_internal_moves"],
                                               facts["outflow_excluding_internal_moves"],
                                               facts["net_excluding_internal_moves"]), "haiku")
    R.blocks.append(("headline", [
        ("p", "Amounts in BRL, after the corrections listed below. Internal moves (own transfers, investment moves, "
              "card bills with no matching bill, currency exchange) are money moving between the holder's own pockets; "
              "the right-hand columns leave them out."),
        ("table", ["Month", "Inflow", "Outflow", "Net", "Inflow excl. internal", "Outflow excl. internal",
                   "Net excl. internal", "Trace"], trows)], notes))

    # spending by category
    spend = sorted((c for c in an["categories"] if c["direction"] == "out" and not c["internal_move"]),
                   key=lambda c: (-Decimal(c["total"]), c["label"]))
    st = sum(Decimal(c["total"]) for c in spend) or Decimal(1)
    notes, trows = [], []
    for c in spend:
        trows.append([c["label"], c["total"], pct(Decimal(c["total"]) / st), c["months"].get(cm, "0.00"),
                      R.t(notes, R.cmd("--cut", cut, "--trace --label", c["label"]))])
    facts = {"categories": len(spend), "spending_total": brl(int(st * 100)) if spend else "0.00",
             "top": [{"label": c["label"], "total": c["total"], "share_pct": pct(Decimal(c["total"]) / st)}
                     for c in spend[:5]]}
    S["spending"] = ("Spending by category", facts, "Spending outside internal moves totals R$%s across %d categories; "
                     "the table ranks them." % (facts["spending_total"], len(spend)), "haiku")
    R.blocks.append(("spending", [("table", ["Category", "Total", "Share of spending %", "In %s" % cm, "Trace"], trows)],
                     notes))

    # recurring commitments
    inst = _instalments(conn, live)
    last6 = [_add_months(cm, -i) for i in range(5, -1, -1)]
    plans = {}
    for e in live:
        if e["key"] in inst and e["direction"] == "out" and e["month"] in (cm, prev):
            k, (i, tot_n) = (e["dkey"], e["cents"], inst[e["key"]][1]), inst[e["key"]]
            if i < tot_n and (k not in plans or plans[k][0] < i):
                plans[k] = (i, tot_n, e)
    groups = {}
    for e in live:
        if (e["direction"] == "out" and e["label"] not in internal and e["key"] not in inst and e["month"] in last6
                and not e["dkey"].startswith(("row:", "label:"))):
            groups.setdefault(e["dkey"], []).append(e)
    notes, rec_rows, loans, fixed = [], [], [], []
    for k in sorted(groups):
        g = groups[k]
        months = {}
        for e in g:
            months[e["month"]] = months.get(e["month"], 0) + e["cents"]
        if len(months) < 3 or not ({cm, prev} & set(months)):
            continue
        med = int(statistics.median(months.values()))
        is_loan = g[0]["label"] == "loan_payment"
        if not is_loan and max(months.values()) > 1.2 * min(months.values()):
            continue
        ids = sorted({e["decision"] for e in g if e["decision"]})
        (loans if is_loan else fixed).append(med)
        rec_rows.append(["loan or financing" if is_loan else "fixed debit or subscription", g[0]["name"], g[0]["label"],
                         "%d of 6" % len(months), brl(med), brl(months.get(cm, 0)),
                         R.t(notes, "decision %s; %s" % (", ".join("#%d" % i for i in ids) or "none",
                                                        R.cmd("--cut", cut, "--trace --label", g[0]["label"], "--month",
                                                              cm)))])
    rec_rows.sort(key=lambda r: (r[0], -Decimal(r[4]), r[1]))
    plan_rows = []
    for k in sorted(plans, key=lambda k: (-(plans[k][1] - plans[k][0]) * k[1], k))[:15]:
        i, tot_n, e = plans[k]
        plan_rows.append(["card instalment", e["name"], e["label"], "%d of %d" % (i, tot_n), brl(e["cents"]),
                          brl((tot_n - i) * e["cents"]),
                          R.t(notes, "decision #%s; %s" % (e["decision"], R.cmd("--cut", cut, "--trace --label",
                                                                               e["label"], "--month", e["month"])))])
    facts = {"loans_or_financing": len(loans), "loans_monthly": brl(sum(loans)),
             "fixed_debits_or_subscriptions": len(fixed), "fixed_monthly": brl(sum(fixed)),
             "card_instalment_plans_open": len(plans), "card_instalments_monthly": brl(sum(k[1] for k in plans)),
             "card_instalments_still_to_pay": brl(sum((p[1] - p[0]) * k[1] for k, p in plans.items())),
             "total_monthly": brl(sum(loans) + sum(fixed) + sum(k[1] for k in plans))}
    S["recurring"] = ("Recurring commitments", facts, "Recurring commitments come to about R$%s a month: R$%s in loans "
                      "or financing, R$%s in fixed debits or subscriptions and R$%s in card instalments." % (
                          facts["total_monthly"], facts["loans_monthly"], facts["fixed_monthly"],
                          facts["card_instalments_monthly"]), "haiku")
    R.blocks.append(("recurring", [
        ("p", "Detected from the decision keys: a payee paid in at least 3 of the last 6 months (%s to %s), still paid in "
              "the last two, with month totals within 20%% of each other (loans: any amount). Card instalments come "
              "from the instalment fields of the card rows (instalment n of total) with instalments still to come; the "
              "15 largest by amount still to pay are shown, of %d open plans." % (last6[0], cm, len(plans))),
        ("table", ["Kind", "Payee", "Label", "Months paid", "Typical month", "In %s" % cm, "Trace"], rec_rows),
        ("table", ["Kind", "Merchant", "Label", "Instalment", "Monthly", "Still to pay", "Trace"], plan_rows)], notes))

    # person transfers
    people = {}
    for e in live:
        if e["label"] == "transfer_person":
            p = people.setdefault(e["name"], {"in": 0, "out": 0, "rows": 0, "months": set(), "dec": set()})
            p[e["direction"]] += e["cents"]
            p["rows"] += 1
            p["months"].add(e["month"])
            p["dec"].add(e["decision"])
    notes, trows = [], []
    order = sorted(people, key=lambda k: (-(people[k]["in"] + people[k]["out"]), k))
    for name in order[:15]:
        p = people[name]
        trows.append([name, brl(p["in"]), brl(p["out"]), p["rows"], len(p["months"]),
                      R.t(notes, "decision %s; %s" % (", ".join("#%d" % i for i in sorted(x for x in p["dec"] if x)),
                                                      R.cmd("--cut", cut, "--trace --label transfer_person")))])
    pn = an["purpose_not_stated"]
    facts = {"people": len(people), "rows": pn["rows"], "value": pn["value"], "value_share_pct": pct(pn["value_share"]),
             "inflow": brl(sum(p["in"] for p in people.values())), "outflow": brl(sum(p["out"] for p in people.values()))}
    S["people"] = ("Transfers with people", facts, "Transfers with %d people total R$%s (%s%% of all value); the data "
                   "does not say what they were for." % (len(people), pn["value"], facts["value_share_pct"]), "haiku")
    R.blocks.append(("people", [
        ("p", "Purpose not stated: the bank data names the person but not why money moved, so these rows are not "
              "called rent, loans or family support unless a correction says so. Largest %d of %d people shown."
         % (min(15, len(people)), len(people))),
        ("table", ["Person", "Received from", "Sent to", "Rows", "Months", "Trace"], trows)], notes))

    # unknown share
    notes = []
    u, un = an["unknown"], an["unknown_never_asked"]
    kinds = {}
    for e in rows:
        if e["label"] == "unknown":
            k = kinds.setdefault(e["kind"], [0, 0])
            k[0] += 1
            k[1] += e["cents"]
    total_v = sum(e["cents"] for e in rows) or 1
    trows = [[k, v[0], brl(v[1]), pct(v[1] / total_v), R.t(notes, R.cmd("--cut", cut, "--trace --label unknown"))]
             for k, v in sorted(kinds.items())]
    trows.append(["all", u["rows"], u["value"], pct(u["value_share"]), ""])
    facts = {"unknown_rows": u["rows"], "unknown_value": u["value"], "unknown_rows_pct": pct(u["rows_share"]),
             "unknown_value_pct": pct(u["value_share"]), "unknown_rows_where_no_model_was_available": un["rows"]}
    S["unknown"] = ("What we could not label", facts, "%s rows worth R$%s (%s%% of value) are labelled unknown." % (
        u["rows"], u["value"], facts["unknown_value_pct"]), "haiku")
    R.blocks.append(("unknown", [
        ("p", "Unknown is a deliberate label: when the evidence does not say what money was for, the row stays "
              "unknown rather than guessed (R3). A counterparty whose name is withheld "
              "from the model for privacy is judged from its type, MCC and amount pattern only, and often stays "
              "unknown."),
        ("table", ["Source", "Rows", "Value", "Share of value %", "Trace"], trows)], notes))

    # what changed since the last cut
    notes, blocks = [], []
    if p_an:
        common = [m for m in an["months"] if m <= prev_cut[:7]]
        cat_now = {(c["direction"], c["label"]): c for c in an["categories"]}
        cat_old = {(c["direction"], c["label"]): c for c in p_an["categories"]}
        diffs = []
        for k in sorted(set(cat_now) | set(cat_old)):
            a = sum(Decimal(cat_old[k]["months"].get(m, "0")) for m in common) if k in cat_old else Decimal(0)
            b = sum(Decimal(cat_now[k]["months"].get(m, "0")) for m in common) if k in cat_now else Decimal(0)
            if a != b:
                diffs.append((k, a, b))
        diffs.sort(key=lambda d: (-abs(d[2] - d[1]), d[0]))
        fl = metrics.flips(p_an, an)
        new_rows = len({r["row"] for r in an["rows"]} - {r["row"] for r in p_an["rows"]})
        new_keys = len({r["key"] for r in an["rows"]} - {r["key"] for r in p_an["rows"]})
        rest = led["restated_closed_months"]
        facts = {"previous_cut": prev_cut, "new_rows": new_rows, "new_decision_keys": new_keys,
                 "rows_compared": fl["compared"], "label_flips": len(fl["flips"]),
                 "labels_changed_by_correction": fl["changed_by_correction"],
                 "labels_changed_with_new_rows_on_key": len(fl["changed_with_new_rows_on_key"]),
                 "closed_months_restated": len(rest),
                 "categories_whose_earlier_months_changed": len(diffs),
                 "new_month_inflow": brl(sum(int(Decimal(c["months"].get(cm, "0")) * 100)
                                                              for c in an["categories"] if c["direction"] == "in")),
                 "new_month_outflow": brl(sum(int(Decimal(c["months"].get(cm, "0")) * 100)
                                              for c in an["categories"] if c["direction"] == "out"))}
        blocks.append(("table", ["What", "Count"], [
            ["new rows since %s" % prev_cut, new_rows], ["new decision keys", new_keys],
            ["rows compared with the previous cut", fl["compared"]],
            ["label changed with no new evidence (flip)", len(fl["flips"])],
            ["label changed by a correction", fl["changed_by_correction"]],
            ["label changed with a new row on the same key", len(fl["changed_with_new_rows_on_key"])]]))
        blocks.append(("p", "Restatements: closed months whose ledger totals moved since the previous cut (rows seen "
                            "late, or rows that turned out to be mirrors of a bill payment). Disclosed, never silent."))
        blocks.append(("table", ["Month", "Inflow before", "Inflow now", "Outflow before", "Outflow now", "Why (rows)",
                                 "Trace"],
                       [[r["month"], r["inflow_before"], r["inflow_after"], r["outflow_before"], r["outflow_after"],
                         "; ".join("%s: %d" % kv for kv in sorted(r["causes"].items())),
                         R.t(notes, "runs/u%d/cut-%s/ledger.json#restated_closed_months" % (n, cut))] for r in rest]
                       or [["none", "", "", "", "", "", ""]]))
        blocks.append(("p", "Category totals over the months both cuts cover (to %s) that changed, largest first: "
                            "restatements and corrections show up here." % prev_cut[:7]))
        blocks.append(("table", ["Direction", "Category", "At %s" % prev_cut, "Now", "Trace"],
                       [[d, l, brl(int(a * 100)), brl(int(b * 100)),
                         R.t(notes, "%s vs %s" % (R.cmd("--cut", prev_cut, "--trace --label", l),
                                                  R.cmd("--cut", cut, "--trace --label", l)))]
                        for (d, l), a, b in diffs[:12]] or [["none", "", "", "", ""]]))
        fb = "Since %s, %d rows arrived and %d settled labels changed without new evidence." % (
            prev_cut, new_rows, len(fl["flips"]))
    else:
        facts, fb = {"previous_cut": None}, "This is the first cut in the store, so nothing is compared."
        blocks.append(("p", fb))
    S["changes"] = ("What changed since the last cut", facts, fb, "haiku")
    R.blocks.append(("changes", blocks, notes))

    # corrections
    notes, trows = [], []
    user_dec = {}
    for i, c in conn.execute("SELECT id, correction FROM decisions WHERE correction IS NOT NULL AND cut<=?", (cut,)):
        user_dec.setdefault(c, set()).add(i)
    texts = dict(conn.execute("SELECT id, COALESCE(text, '') FROM corrections"))
    params = {c["id"]: c["params"] for c in dec.corrections(conn, cut)}
    for c in an["corrections"]:
        p = params[c["id"]]
        if c["kind"] == "reclassify":
            hit = [e for e in rows if e["decision"] in user_dec.get(c["id"], ())]
            what = "relabel as %s" % p["label"]
        elif c["kind"] == "spread":
            hit = [r for r in an["rows"] if r["spread_by"] == c["id"]]
            what = "spread over %d months" % p["months"]
        elif c["kind"] == "cancel":
            hit = [r for r in an["rows"] if r["cancelled_by"] == c["id"]]
            what = "two opposite transactions cancel out"
        else:
            th = [t for t in an["themes"] if t["correction"] == c["id"]][0]
            hit, what = [None] * th["rows"], "track theme %s (total %s)" % (th["theme"], th["total"])
        val = brl(sum(x["cents"] for x in hit if x)) if c["kind"] != "track" else ""
        trows.append(["#%d" % c["id"], c["kind"], what, c["cut"],
                      "demonstration (script)" if texts.get(c["id"], "").startswith("demo:") else "user",
                      len(hit), val, R.t(notes, "correction #%d; decisions %s" % (
                          c["id"], ", ".join("#%d" % i for i in sorted(user_dec.get(c["id"], ()))) or "none (acts on "
                          "the view)"))])
    facts = {"corrections": len(an["corrections"]), "kinds": sorted({c["kind"] for c in an["corrections"]}),
             "cancelled_value": an["cancelled"], "spread_into_later_months": an["spread_into_later_months"]}
    S["corrections"] = ("Corrections applied", facts, "%d corrections are in force; each holds at every later cut "
                        "without being restated." % len(an["corrections"]), "haiku")
    R.blocks.append(("corrections", [
        ("p", "Typed corrections, stored once and honoured by every later cut. A demonstration was chosen by a script "
              "from the data, not given by the account holder."),
        ("table", ["#", "Kind", "What", "Given at cut", "Given by", "Rows now", "Value", "Trace"], trows)
        if trows else ("p", "No corrections.")], notes))

    # how sure are we
    notes = []
    low = [e for e in rows if e["decision"] and conf.get(e["decision"]) == "low"]
    model = [e for e in rows if e["source"] not in ("rule", "user", "none")]
    cold_p = os.path.join(out_root, "cold-check", "cut-%s" % cut, "result.json")
    cold = None
    if os.path.exists(cold_p):
        with open(cold_p, encoding="utf-8") as f:
            cold = json.load(f)
    facts = {"unknown_value_pct": pct(u["value_share"]), "low_confidence_rows": len(low),
             "low_confidence_value_pct": pct(sum(e["cents"] for e in low) / total_v),
             "model_decided_value_pct": pct(sum(e["cents"] for e in model) / total_v),
             "cold_rows_differing": cold and cold["rows_differing"], "cold_rows": cold and cold["rows"],
             "cold_value_differing_pct": cold and pct(cold["value_share_differing"])}
    trows = [["unknown, share of value %", facts["unknown_value_pct"], R.t(notes, R.cmd("--cut", cut, "--trace --label unknown"))],
             ["low-confidence decisions, share of value %", facts["low_confidence_value_pct"],
              R.t(notes, "decisions with confidence low (first 30): %s" % (", ".join(
                  "#%d" % i for i in sorted({e["decision"] for e in low})[:30]) or "none"))],
             ["decided by a model, share of value %", facts["model_decided_value_pct"],
              R.t(notes, "runs/u%d/cut-%s/analysis.json#rows (source = model id)" % (n, cut))],
             ["cold re-run from an empty store: rows labelled differently",
              "%s of %s" % (cold["rows_differing"], cold["rows"]) if cold else "not measured",
              R.t(notes, "runs/u%d/cold-check/cut-%s/result.json" % (n, cut))],
             ["cold re-run: share of value labelled differently %", facts["cold_value_differing_pct"] or "not measured",
              ""]]
    S["sure"] = ("How sure are we", facts, "%s%% of value is unknown and %s%% rests on low-confidence decisions." % (
        facts["unknown_value_pct"], facts["low_confidence_value_pct"]), "haiku")
    R.blocks.append(("sure", [
        ("p", "Warm re-runs replay stored decisions, so a settled label does not move unless new data or a correction "
              "says so. A cold re-run (empty store, the model asked again) shows how much the stored decisions protect."
              + ("" if cold else " The cold check has not been run for this cut.")
              + (" The cold check ran on an earlier build of this cut (%d rows then, %d now), so it is indicative only."
                 % (cold["rows"], len(rows)) if cold and cold["rows"] != len(rows) else "")),
        ("table", ["Measure", "Value", "Trace"], trows)], notes))

    s = S
    facts = {"months": s["headline"][1]["months"], "last_month": cm,
             "inflow_excluding_internal_moves": s["headline"][1]["inflow_excluding_internal_moves"],
             "outflow_excluding_internal_moves": s["headline"][1]["outflow_excluding_internal_moves"],
             "net_excluding_internal_moves": s["headline"][1]["net_excluding_internal_moves"],
             "top_spending": s["spending"][1]["top"][:3], "recurring_monthly": s["recurring"][1]["total_monthly"],
             "person_transfers_value_pct": s["people"][1]["value_share_pct"],
             "unknown_value_pct": s["unknown"][1]["unknown_value_pct"], "corrections": len(an["corrections"])}
    S["summary"] = ("Summary", facts, "Over %d months to %s, spending outside internal moves was R$%s; R$%s a month is "
                    "committed to recurring payments, and %s%% of value is unknown." % (
                        facts["months"], cm, facts["outflow_excluding_internal_moves"], facts["recurring_monthly"],
                        facts["unknown_value_pct"]), "sonnet")
    return R, S


ORDER = ("summary", "headline", "spending", "recurring", "people", "unknown", "changes", "corrections", "sure")


def _md_cell(x):
    return str(x).replace("|", "\\|")


def render(R, S, paras, user, cut):
    md = ["# Cashflow analysis: %s, cut %s" % (user, cut), "",
          "Generated by `prototype/report.py`. Every number is computed by plain code from the ledger and the decision "
          "log; each table row has a trace id (T1, T2..) listed under its section. Paragraphs are written by a model "
          "from that section's numbers only and checked: every number in a paragraph is one of the section's numbers. "
          "People appear as Person A, B..; the account holder as Holder; merchants keep their names.", ""]
    html = ['<!DOCTYPE html>', '<html lang="en"><head><meta charset="utf-8"><title>Cashflow analysis %s, cut %s</title>'
            '<style>body{font-family:system-ui,sans-serif;margin:2rem;color:#222;max-width:64rem}table{border-collapse:'
            'collapse;margin:0.5rem 0 1rem}th,td{border:1px solid #ccc;padding:0.2rem 0.5rem}th{background:#f3f3f3;'
            'text-align:left}.muted{color:#666;font-size:0.85rem}.prose{background:#f8f8f4;padding:0.5rem 0.8rem}'
            '</style></head><body>' % (escape(user), escape(cut)),
            "<h1>Cashflow analysis: %s, cut %s</h1>" % (escape(user), escape(cut)), "<p>%s</p>" % escape(md[2])]
    blocks = dict((k, (b, n)) for k, b, n in R.blocks)
    for sec in ORDER:
        title = S[sec][0]
        text, source, key = paras[sec]
        md += ["## " + title, "", text, "", "_Paragraph: %s, cache %s._" % (source, key[:12]), ""]
        html += ["<h2>%s</h2>" % escape(title), '<p class="prose">%s</p>' % escape(text),
                 '<p class="muted">Paragraph: %s, cache %s.</p>' % (escape(source), key[:12])]
        b, notes = blocks.get(sec, ([], []))
        for blk in b:
            if blk[0] == "p":
                md += [blk[1], ""]
                html.append("<p>%s</p>" % escape(blk[1]))
            elif blk[2]:
                md += ["| " + " | ".join(_md_cell(h) for h in blk[1]) + " |", "|" + "---|" * len(blk[1])]
                md += ["| " + " | ".join(_md_cell(x) for x in r) + " |" for r in blk[2]] + [""]
                html.append("<table><tr>%s</tr>" % "".join("<th>%s</th>" % escape(str(h)) for h in blk[1]))
                html += ["<tr>%s</tr>" % "".join(
                    '<td>%s</td>' % ('<a href="#%s">%s</a>' % (x, x) if re.match(r"^T\d+$", str(x)) else escape(str(x)))
                    for x in r) for r in blk[2]]
                html.append("</table>")
        if notes:
            md += ["Traces:", ""] + ["- %s: %s" % (i, t) for i, t in notes] + [""]
            html.append('<ol class="muted">%s</ol>' % "".join(
                '<li id="%s" value="%s">%s: %s</li>' % (i, i[1:], i, escape(t)) for i, t in notes))
    html += ["</body></html>", ""]
    return "\n".join(md), "\n".join(html)


def write(conn, user, n, cut, out_root, client):
    """Compute, write the prose (cached), render. -> summary line with calls and cost of this run."""
    dec.init(conn)
    if cut not in {r[0] for r in conn.execute("SELECT DISTINCT cut FROM sync_log")}:
        raise SystemExit("run cut %s first" % cut)
    before = client.snapshot() if client else None
    R, S = compute(conn, user, n, cut, out_root)
    paras = {sec: prose(conn, client, S[sec][0], S[sec][3], S[sec][1], S[sec][2]) for sec in ORDER}
    md, html = render(R, S, paras, user, cut)
    d = os.path.join(out_root, "report")
    os.makedirs(d, exist_ok=True)
    out = {}
    for name, body in (("analysis.md", md), ("analysis.html", html)):
        b = body.encode("utf-8")
        with open(os.path.join(d, name), "wb") as f:
            f.write(b)
        out[name] = hashlib.sha256(b).hexdigest()
    calls, cost = 0, 0.0
    if client:
        now = client.snapshot()
        calls = sum(now["calls"].values()) - sum(before["calls"].values())
        cost = now["cost_usd"] - before["cost_usd"]
    rec = {"user": user, "cut": cut, "calls": calls, "cost_usd": round(cost, 6),
           "paragraphs": {sec: paras[sec][1] for sec in ORDER}, "sha256": out}
    with open(os.path.join(d, "runs.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    return "report %s cut %s: %d model calls, US$%.4f; analysis.md sha256 %s" % (user, cut, calls, cost,
                                                                                 out["analysis.md"][:16])

"""Q-008 measures M0-M8: how much of a user's outflow is double-counted across Open Finance lists
(card-bill payments, loan instalments, FX operations, card list vs bill list), and how stable the
matching is across windows/tolerances.

Spec version: 2026-12-11 (scratchpad q008/spec.md, condensed by the main loop from the scientist's spec).

Run (from the project root):
    python3 -I "docs/research/scripts/q008_measures.py" "data/openfinance"

Inputs : <root>/openfinance-{1,2,3}/connection_raw_snapshot/<type>/<uuid>/<uuid>/{accounts,credit_cards,
         credit_operations,exchanges}.json  -> U1, U2, U3. customer_data.json is never opened.
Outputs: stdout = compact summary (Markdown). Full results (Markdown tables) are written to
         /private/tmp/claude-501/s/447169820793/scratchpad/q008/out_full.txt (a 2nd CLI argument overrides
         the path; keep it outside the repo). Runtime goes to stderr. Aggregates only:
         counts, cents sums, percentages, histograms. No names, documents, IDs or free text.
Deterministic: no randomness, everything sorted; tie-break (container key, array index), never printed.
Money is integer cents parsed from the strings (Decimal, half away from zero); no floats.

Grid actually run (nothing reduced for M3; limits stated):
  M3: w in {0,3,7,15} x tol in {exact,1c,1pct,R1} x anchor in {paymentDate,billPostDate,dueDate}
      x asymmetry in {(w,w),(w,0),(0,w)} = 144 settings, each also with placebo shifts +45 d and +90 d.
  M4: w in {0,3,7,15,30} x tol in {exact,1c,1pct,5pct} x V0..V3, plus placebo +45/+90 d.
  M5: w in {0,3,7,15,30} x tol in {exact,1c,1pct} x direction {DEBITO, any} x ACC set {all, OPERACAO_CREDITO},
      plus placebo +45/+90 d.
  Many-to-one (k<=3) is a greedy first-fit subset search over at most 60 nearest candidates per node:
  not exhaustive.
Interpretations are listed in the "Interpretations" section of the full output.
"""
import importlib.util
import os
import sys
import time

_spec = importlib.util.spec_from_file_location(
    "q008_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "q008_common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

FULL_OUT_DEFAULT = "runs/research/q008_out_full.txt"  # git-ignored (D-008); relative to the project root
W3 = (0, 3, 7, 15)
ANCHORS = ("paymentDate", "billPostDate", "dueDate")
ASYMS = ("sym", "before", "after")  # (w,w), (w,0) = a up to w days before, (0,w) = a up to w days after
SHIFTS = (0, 45, 90)
DEFAULT = {"w": 7, "tol": "1c", "anchor": "paymentDate", "asym": "sym", "shift": 0}
PAY_SIGN = {"DEBITO": 1, "CREDITO": -1}

INTERPRETATIONS = [
    "Amounts: card rows are compared in BRL cents = amount if currency BRL else brazilianAmount (CC/CUR/BT "
    "each use their own brazilianAmount for their own sums; M6 cross-list values use the CC brazilianAmount). "
    "All amounts in the exports are non-negative, so matching uses raw cents (direction is a separate field).",
    "M0 ACC overlap: current rows whose (account, transactionId) is already in transactions are dropped; "
    "fingerprint overlap = (account, cents, day, type, direction) among the remaining current rows.",
    "M1 flags computed for every card row; (c) uses any ACC DEBITO of the user (all accounts).",
    "M1 median = lower median. M2 'excl. M1 payment rows' drops BT rows flagged (a) or (b).",
    "M2 export-date proxy = max day over ACC (both lists) and CC (transactions list). Bills with P present but "
    "Pay = 0 or not covered by Cls1-4 are counted as 'other'.",
    "M3 stage-1 (type learning) = candidate a-p edge with exact cents and |day(a) - paymentDate| <= 7 on a_all. "
    "typeAdditionalInfo is free text in these exports: it is printed only as null / code-like (value shown if it "
    "is [A-Z0-9_]{1,40}) / free text (value hidden).",
    "M3 anchors for p-c/p-b: paymentDate = |day(row) - paymentDate| <= w; billPostDate = |billPostDate(row) - "
    "paymentDate| <= w; dueDate = |day(row) - dueDate of p's bill| <= w. Asymmetry applies to a-p and a-c "
    "(window on day(a) relative to paymentDate / day(c)); p-c and p-b windows are symmetric.",
    "M3 c-b: identity edges (same card, same transactionId) are accepted directly; fallback (same card, amount "
    "within tol, same direction, day +-3) runs mutual-best on c and b left without an identity partner.",
    "M3 a-c direct edges are built only for c nodes that have no p-c candidate edge in that setting.",
    "M3 merge (1 a vs <=3 p) uses any P of the user: one connection = one institution, so 'same bank' holds "
    "for every card.",
    "M3/M4/M5 mutual-best: computed as greedy over edges sorted by (|dcents|, |ddays|, keys); with a strict "
    "total order this equals iterated mutual-best. Contested = node with initial degree >= 1 left unmatched.",
    "Tolerance 1pct/5pct is relative to max(|x|,|y|). Placebo shifts ACC dates forward by +45/+90 d; "
    "coincidence rate = matched_ap / n_p (M3), matched events / n_events (M4), matched releases / n_rel (M5).",
    "Stability: pair set = all accepted 1:1 edges (a-p, p-c, p-b, c-b, a-c) of a setting; adjacent = next w "
    "(same tol/anchor/asym) and next tol (same w/anchor/asym).",
    "M4 X = sum of detail localCurrencyOperationValue for operationType VENDA (client pays BRL); other types "
    "shown separately. D_B = ACC DEBITO rows matched to events at default (w=7, 1c, V0), after precedence. "
    "V3 = round(foreignOperationValue x vetAmount) using the event's values (Decimal).",
    "M4 op-level: op value = detail localCurrencyOperationValue (and, separately, sum of event V0) vs one ACC "
    "row (mutual-best) or <=3 ACC rows (greedy subset), window on operationDate.",
    "M5 default = w 7, tol 1c, DEBITO-only, ACC set all. Disbursement mirror: each disbursementDates[] entry "
    "with contractAmount vs ACC CREDITO, w 7, counts per tol.",
    "M6 duplicate transactionIds within a list are paired in array order; surplus rows count as only-in-list. "
    "Day diffs use calendar dates. value_dup uses the BT row value for BRL rows and the CC brazilianAmount for "
    "non-BRL rows.",
    "M7 D_A = ACC DEBITO a_typed nodes in a component with >=1 p/c/b + all c nodes with DEBITO. Lower = a in "
    "a-p/a-c pairs whose both ends had initial degree 1 (+ c DEBITO); upper = a with >=1 candidate a-p or a-c "
    "edge (+ c DEBITO). Min/max over the 144 non-placebo M3 settings (D_C, D_B held at their defaults).",
    "Revision 2026-12-11 (scientist review): D_A_clean = ACC DEBITO rows in 1:1 a-p pairs at default (no c-nodes, "
    "no many-to-one). Lower = pairs with both ends of initial degree 1; upper = D_A_clean + every contested a node "
    "(initial degree >= 1, unmatched), each counted once at its own cents. Valid range = w in {3,7,15} x tol in "
    "{exact,1c} x 3 anchors x 3 asymmetries (54 settings). H_all is reported at default only: D_C and D_B are not "
    "recomputed per M3 setting, so no H_all range is given. D_C/D_B for H_all_clean apply precedence against "
    "the D_A_clean rows.",
    "M2 shifted pairing: per card, bills ordered by billClosingDate (fallback dueDate, then array index); bill k's "
    "payments vs bill k-1's T and Min; Cls0/Cls5 use bill k-1's dueDate. First bill of each card has no pair.",
    "M1 'rows passing ONLY (c)' are not c/b-nodes (nodes need (a) or (b)); the c-node DEBITO mass in old D_A is "
    "shown split by the admitting test ((a) only, (b) only, both).",
]


# ====================================================================== build
def tai_cat(v):
    import re
    if v is None:
        return "null"
    if re.fullmatch(r"[A-Z0-9_]{1,40}", v):
        return "code:" + v
    return "free-text"


def build(udir):
    acc_js = C.load(udir, "accounts") or []
    cards_js = C.load(udir, "credit_cards") or []
    ops_js = C.load(udir, "credit_operations") or {}
    ex_js = C.load(udir, "exchanges") or []
    U = {"stats": {}}
    st = U["stats"]
    # ---------------- ACC
    acc, seen = [], set()
    ov_id = ov_fp = n_cur = 0
    dup_exact = {"ACC.transactions": 0, "ACC.transactions_current": 0}
    acc_cur_hist = {}
    import json as _j
    for ai, a in enumerate(acc_js):
        fps = set()
        for li, lname in enumerate(("transactions", "transactions_current")):
            rows = a.get(lname) or []
            dumps = {}
            for r in rows:
                s = _j.dumps(r, sort_keys=True)
                dumps[s] = dumps.get(s, 0) + 1
            dup_exact["ACC." + lname] += sum(v - 1 for v in dumps.values())
            for ri, r in enumerate(rows):
                c, cur = C.amt(r.get("transactionAmount"))
                acc_cur_hist[cur] = acc_cur_hist.get(cur, 0) + 1
                d = C.day(r.get("transactionDateTime"))
                fp = (c, d, r.get("type"), r.get("creditDebitType"))
                idk = (ai, r.get("transactionId"))
                if li == 1:
                    n_cur += 1
                    if idk in seen:
                        ov_id += 1
                        continue
                    if fp in fps:
                        ov_fp += 1
                seen.add(idk)
                if li == 0:
                    fps.add(fp)
                acc.append({"key": ("a", ai, li, ri), "c": c, "day": d, "dir": r.get("creditDebitType"),
                            "type": r.get("type") or "NULL", "tai": tai_cat(r.get("typeAdditionalInfo"))})
    U["acc"] = acc
    st["acc_cur_n"] = n_cur
    st["acc_cur_overlap_id"] = ov_id
    st["acc_cur_overlap_fp"] = ov_fp
    st["acc_currency"] = acc_cur_hist
    # ---------------- cards
    rows, bills, pays = [], {}, []
    sentinel = 0
    cards_cc_null = 0
    cur_hist = {}
    per_card = []
    for ci, card in enumerate(cards_js):
        if card.get("transactions") is None:
            cards_cc_null += 1
        nb = {"CC": 0, "BT": 0, "CUR": 0, "bills": 0, "P": 0}

        def mk(r, lst, key, bi):
            nonlocal sentinel
            c0, cur = C.amt(r.get("amount"))
            ba, _ = C.amt(r.get("brazilianAmount"))
            for f in ("transactionDateTime", "billPostDate", "billForecastDate"):
                if (r.get(f) or "")[:4] == "0001":
                    sentinel += 1
            miss = cur != "BRL" and ba is None
            c = c0 if cur == "BRL" or ba is None else ba
            cur_hist[(lst, cur)] = cur_hist.get((lst, cur), 0) + 1
            return {"key": key, "lst": lst, "card": ci, "bill": bi, "c": c, "c0": c0, "cur": cur, "ba": ba,
                    "ba_missing": miss, "day": C.day(r.get("transactionDateTime")),
                    "bpd": C.day(r.get("billPostDate")), "dir": r.get("creditDebitType"),
                    "ttype": r.get("transactionType") or "NULL", "mcc_null": r.get("payeeMCC") is None,
                    "tid": r.get("transactionId"), "raw": r}

        for lst, lname in (("CC", "transactions"), ("CUR", "transactions_current")):
            lr = card.get(lname) or []
            dumps = {}
            for r in lr:
                s = _j.dumps(r, sort_keys=True)
                dumps[s] = dumps.get(s, 0) + 1
            k = lst
            dup_exact[k] = dup_exact.get(k, 0) + sum(v - 1 for v in dumps.values())
            for ri, r in enumerate(lr):
                rows.append(mk(r, lst, ("cc" if lst == "CC" else "cu", ci, 0, ri), None))
                nb[lst] += 1
        for bi, b in enumerate(card.get("bills") or []):
            bd = b.get("bill") or {}
            nb["bills"] += 1
            T, _ = C.amt(bd.get("billTotalAmount"))
            Mn, _ = C.amt(bd.get("billMinimumAmount"))
            fin = sum((C.cents(f.get("amount"))[0] or 0) for f in (bd.get("financeCharges") or []))
            bill = {"card": ci, "bill": bi, "T": T, "Min": Mn, "Fin": fin, "due": C.day(bd.get("dueDate")), "close": C.day(bd.get("billClosingDate")),
                    "pays": [], "bt": []}
            for pi, p in enumerate(bd.get("payments") or []):
                pc, pcur = C.cents(p.get("amount"))[0], p.get("currency")
                pn = {"key": ("p", ci, bi, pi), "card": ci, "bill": bi, "c": pc, "cur": pcur,
                      "day": C.day(p.get("paymentDate")), "due": bill["due"]}
                bill["pays"].append(pn)
                pays.append(pn)
                nb["P"] += 1
            lr = b.get("transactions") or []
            dumps = {}
            for r in lr:
                s = _j.dumps(r, sort_keys=True)
                dumps[s] = dumps.get(s, 0) + 1
            dup_exact["BT"] = dup_exact.get("BT", 0) + sum(v - 1 for v in dumps.values())
            for ri, r in enumerate(lr):
                n = mk(r, "BT", ("bt", ci, bi, ri), bi)
                rows.append(n)
                bill["bt"].append(n)
                nb["BT"] += 1
            bills[(ci, bi)] = bill
        per_card.append(nb)
    U["rows"], U["bills"], U["pays"] = rows, bills, pays
    st.update({"sentinel": sentinel, "cards_cc_null": cards_cc_null, "card_currency": cur_hist,
               "per_card": per_card, "dup_exact": dup_exact})
    # ---------------- credit operations
    rel, contracts = [], []
    for k, kname in enumerate(("loans", "financings")):
        for ci, x in enumerate(ops_js.get(kname) or []):
            d = ((x.get("identification") or {}).get("data") or {})
            cls = (kname, d.get("productType") or "NULL", d.get("productSubType") or "NULL")
            rs = (((x.get("payments") or {}).get("data") or {}).get("releases") or [])
            contracts.append({"cls": cls, "n_rel": len(rs), "amount": C.cents(d.get("contractAmount"))[0],
                              "disb": [C.day(z) for z in (d.get("disbursementDates") or [])]})
            for ri, r in enumerate(rs):
                rel.append({"key": ("r", k, ci, ri), "cls": cls, "c": C.cents(r.get("paidAmount"))[0],
                            "day": C.day(r.get("paidDate")), "over": bool(r.get("isOverParcelPayment")),
                            "cur": r.get("currency")})
    U["rel"], U["contracts"] = rel, contracts
    # ---------------- exchanges
    from decimal import Decimal, ROUND_HALF_UP
    ops, evs = [], []
    for oi, x in enumerate(ex_js):
        d = ((x.get("detail") or {}).get("data") or {})
        v0, _ = C.amt(d.get("localCurrencyOperationValue"))
        tx, _ = C.amt(d.get("localCurrencyOperationTax"))
        op = {"key": ("o", oi, 0, 0), "otype": d.get("operationType") or "NULL",
              "cat": d.get("operationCategoryCode") or "NULL",
              "fcur": (d.get("foreignOperationValue") or {}).get("currency") or "NULL",
              "c": v0, "tax": tx, "day": C.day(d.get("operationDate")), "events": []}
        for ei, e in enumerate(x.get("events") or []):
            e0, _ = C.amt(e.get("localCurrencyOperationValue"))
            et, _ = C.amt(e.get("localCurrencyOperationTax"))
            fv = (e.get("foreignOperationValue") or {}).get("amount")
            vt = (e.get("vetAmount") or {}).get("amount")
            v3 = None
            if fv is not None and vt is not None:
                v3 = int((Decimal(fv) * Decimal(vt) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
            ev = {"key": ("e", oi, ei, 0), "op": oi, "otype": op["otype"], "etype": e.get("eventType") or "NULL",
                  "cat": e.get("operationCategoryCode") or "NULL", "day": C.day(e.get("eventDate")),
                  "V0": e0, "V1": None if e0 is None else e0 + (et or 0),
                  "V2": None if e0 is None else e0 - (et or 0), "V3": v3, "tax": et}
            op["events"].append(ev)
            evs.append(ev)
        op["sumev"] = sum(e["V0"] or 0 for e in op["events"])
        ops.append(op)
    U["ops"], U["evs"] = ops, evs
    return U


# ====================================================================== M0 / M1 / M2
def m1_flags(U):
    pay_idx = {}
    for p in U["pays"]:
        pay_idx.setdefault((p["card"], p["c"]), []).append(p["day"])
    tot = set((b["card"], b["T"]) for b in U["bills"].values())
    acc_deb = {}
    for a in U["acc"]:
        if a["dir"] == "DEBITO" and a["day"] is not None:
            acc_deb.setdefault(a["c"], []).append(a["day"])
    for r in U["rows"]:
        d = r["day"]
        r["fa"] = d is not None and any(pd is not None and abs(d - pd) <= 30 for pd in pay_idx.get((r["card"], r["c"]), []))
        r["fb"] = (r["card"], r["c"]) in tot
        r["fc"] = d is not None and any(abs(d - ad) <= 7 for ad in acc_deb.get(r["c"], []))
        r["pay"] = r["fa"] or r["fb"]


def m0(U, out, summ, u):
    st = U["stats"]
    acc = U["acc"]
    out.append("### M0 %s universe/hygiene" % u)
    rows = []
    for dname in ("DEBITO", "CREDITO"):
        xs = [a["c"] for a in acc if a["dir"] == dname]
        rows.append(("ACC " + dname, len(xs), C.brl(sum(xs))))
    other = [a for a in acc if a["dir"] not in PAY_SIGN]
    rows.append(("ACC other direction", len(other), C.brl(sum(a["c"] or 0 for a in other))))
    cr = [r for r in U["rows"] if r["dir"] not in PAY_SIGN]
    rows.append(("card rows other direction", len(cr), "-"))
    out += C.table(("item", "n", "BRL"), rows)
    out.append("")
    out.append("ACC current rows %d; overlap by (account,id) %d; additional overlap by fingerprint %d; ACC currency %s"
               % (st["acc_cur_n"], st["acc_cur_overlap_id"], st["acc_cur_overlap_fp"], C.hist_str(st["acc_currency"])))
    out += C.table(("card#", "n_cc", "n_bt", "n_cur", "bills", "P"),
                   [(i + 1, x["CC"], x["BT"], x["CUR"], x["bills"], x["P"]) for i, x in enumerate(st["per_card"])])
    out.append("")
    out.append("cards %d; cards with CC null %d; bills %d; P %d; sentinel 0001-01-01 dates %d"
               % (len(st["per_card"]), st["cards_cc_null"], len(U["bills"]), len(U["pays"]), st["sentinel"]))
    out.append("card currency (list,currency): " + C.hist_str(st["card_currency"]))
    out.append("exact duplicate rows within a list: " + C.hist_str(st["dup_exact"]))
    out.append("")


def m1(U, out, summ, u):
    out.append("### M1 %s card-row profile (BRL-equivalent cents)" % u)
    g = {}
    for r in U["rows"]:
        g.setdefault((r["lst"], r["ttype"], r["dir"] or "NULL"), []).append(r)
    trs = []
    for k in sorted(g):
        xs = [r["c"] for r in g[k] if r["c"] is not None]
        trs.append(k + (len(g[k]), C.brl(sum(xs)), C.brl(min(xs) if xs else None), C.brl(C.median(xs)),
                        C.brl(max(xs) if xs else None), sum(r["mcc_null"] for r in g[k])))
    out += C.table(("list", "transactionType", "dir", "n", "sum", "min", "median", "max", "MCC null"), trs)
    out.append("")
    out.append("PAGAMENTO probe: (a) = P.amount same card +-30 d; (b) = billTotalAmount same card; (c) = ACC DEBITO +-7 d")
    prs = []
    for lst in ("CC", "BT", "CUR"):
        for dname in ("DEBITO", "CREDITO"):
            xs = [r for r in U["rows"] if r["lst"] == lst and r["ttype"] == "PAGAMENTO" and r["dir"] == dname]
            ys = [r for r in U["rows"] if r["lst"] == lst and r["ttype"] != "PAGAMENTO" and r["dir"] == dname]
            allr = [r for r in U["rows"] if r["lst"] == lst and r["dir"] == dname]
            if not allr:
                continue
            f = lambda s: sum(1 for r in xs if s(r))
            prs.append((lst, dname, len(xs), f(lambda r: r["fa"]), f(lambda r: r["fb"]), f(lambda r: r["fc"]),
                        f(lambda r: r["fa"] and r["fb"]), f(lambda r: r["fa"] and r["fc"]),
                        f(lambda r: r["fb"] and r["fc"]), f(lambda r: r["fa"] and r["fb"] and r["fc"]),
                        f(lambda r: not (r["fa"] or r["fb"] or r["fc"])), len(ys), sum(r["fa"] for r in ys),
                        sum(r["pay"] for r in allr), C.brl(sum(r["c"] for r in allr if r["pay"]))))
    hdr = ("list", "dir", "n PAGAMENTO-label", "a", "b", "c", "a&b", "a&c", "b&c", "a&b&c", "PAGAMENTO-label none", "n nonPAG",
           "nonPAG a", "payment rows (a|b, any label)", "payment rows BRL")
    t = C.table(hdr, prs)
    out += t
    out.append("")
    summ.append("**M1 %s PAGAMENTO probe**" % u)
    summ += t
    oc = []
    for lst in ("CC", "BT", "CUR"):
        xs = [r for r in U["rows"] if r["lst"] == lst and r["fc"] and not r["fa"] and not r["fb"]]
        cn = [r for r in U["rows"] if r["lst"] == lst and r["pay"] and r["dir"] == "DEBITO"]
        oc.append((lst, len(xs), C.brl(sum(r["c"] for r in xs)),
                   sum(1 for r in cn if r["fa"] and not r["fb"]), sum(1 for r in cn if r["fb"] and not r["fa"]),
                   sum(1 for r in cn if r["fa"] and r["fb"]), C.brl(sum(r["c"] for r in cn if r["fb"] and not r["fa"]))))
    t2 = C.table(("list", "rows passing ONLY (c)", "BRL only-(c)", "DEBITO payment rows (a) only",
                  "DEBITO (b) only", "DEBITO (a)&(b)", "BRL DEBITO (b) only"), oc)
    out.append("M1 %s rows passing only test (c) (not c/b-nodes) and DEBITO payment rows by the test that admitted them" % u)
    out += t2
    out.append("")
    summ += [""] + t2
    summ.append("")


def m2(U, out, summ, u, proxy):
    out.append("### M2 %s bill reconciliation (export-date proxy %s)" % (u, C.iso(proxy)))
    cls = {}
    eq = {"all": 0, "exPAG": 0, "exPay": 0}
    hist = {v: {"0": 0, "<=1": 0, "<=100": 0, ">100": 0} for v in eq}
    nonbrl_p = sum(1 for p in U["pays"] if p["cur"] != "BRL")
    no_bt = 0
    for k in sorted(U["bills"]):
        b = U["bills"][k]
        T, Mn = b["T"] or 0, b["Min"]
        Pay = sum(p["c"] or 0 for p in b["pays"])
        hasP = bool(b["pays"])
        if not hasP and b["due"] is not None and b["due"] > proxy:
            c = "Cls0 no P, due future"
        elif hasP and Pay == T:
            c = "Cls1 Pay=T"
        elif hasP and Mn is not None and Mn <= Pay < T:
            c = "Cls2 Min<=Pay<T"
        elif hasP and Mn is not None and 0 < Pay < Mn:
            c = "Cls3 0<Pay<Min"
        elif hasP and Pay > T:
            c = "Cls4 Pay>T"
        elif not hasP:
            c = "Cls5 no P, due past"
        else:
            c = "other"
        b["cls"] = c
        e = cls.setdefault(c, [0, 0])
        e[0] += 1
        e[1] += T
        if not b["bt"]:
            no_bt += 1
        for v, keep in (("all", lambda r: True), ("exPAG", lambda r: r["ttype"] != "PAGAMENTO"),
                        ("exPay", lambda r: not r["pay"])):
            S = sum(PAY_SIGN.get(r["dir"], 0) * r["c"] for r in b["bt"] if keep(r))
            if S == T:
                eq[v] += 1
            dlt = abs(T - S - b["Fin"])
            hist[v]["0" if dlt == 0 else "<=1" if dlt <= 1 else "<=100" if dlt <= 100 else ">100"] += 1
    t = C.table(("class", "bills", "sum T"), [(k, cls[k][0], C.brl(cls[k][1])) for k in sorted(cls)])
    out += t
    out.append("")
    out += C.table(("S_bt variant", "T = S_bt", "|T-S-FinCharges|=0", "<=1c", "<=100c", ">100c"),
                   [(v, eq[v], hist[v]["0"], hist[v]["<=1"], hist[v]["<=100"], hist[v][">100"]) for v in eq])
    out.append("")
    out.append("bills %d; bills without BT rows %d; non-BRL P %d" % (len(U["bills"]), no_bt, nonbrl_p))
    alt = sum(b["T"] or 0 for b in U["bills"].values() if b["cls"] == "Cls1 Pay=T")
    out.append("D_A_alt (unshifted, not a cross-check) = sum T of Cls1 bills: %s" % C.brl(alt))
    out.append("")
    # shifted pairing: Pay_k (payments of bill k) vs T_{k-1} (previous closed bill, same card)
    bycard = {}
    for k in sorted(U["bills"]):
        b = U["bills"][k]
        bycard.setdefault(b["card"], []).append(b)
    scls, nopred, ex, w1 = {}, 0, 0, 0
    for ci in sorted(bycard):
        bl = sorted(bycard[ci], key=lambda b: (b["close"] if b["close"] is not None else (b["due"] or 0), b["bill"]))
        nopred += 1
        for prev, b in zip(bl, bl[1:]):
            T, Mn = prev["T"] or 0, prev["Min"]
            Pay = sum(p["c"] or 0 for p in b["pays"])
            hasP = bool(b["pays"])
            if hasP and Pay == T:
                ex += 1
            if hasP and abs(Pay - T) <= 1:
                w1 += 1
            if not hasP and prev["due"] is not None and prev["due"] > proxy:
                c = "Cls0 no P, due future"
            elif hasP and Pay == T:
                c = "Cls1 Pay=T"
            elif hasP and Mn is not None and Mn <= Pay < T:
                c = "Cls2 Min<=Pay<T"
            elif hasP and Mn is not None and 0 < Pay < Mn:
                c = "Cls3 0<Pay<Min"
            elif hasP and Pay > T:
                c = "Cls4 Pay>T"
            elif not hasP:
                c = "Cls5 no P, due past"
            else:
                c = "other"
            e = scls.setdefault(c, [0, 0])
            e[0] += 1
            e[1] += T
    allc = sorted(set(cls) | set(scls))
    t3 = C.table(("class", "unshifted bills", "unshifted sum T", "shifted pairs", "shifted sum T_{k-1}"),
                 [(k, cls.get(k, [0, 0])[0], C.brl(cls.get(k, [0, 0])[1]), scls.get(k, [0, 0])[0],
                   C.brl(scls.get(k, [0, 0])[1])) for k in allc])
    line = ("shifted pairing (bills ordered by billClosingDate, fallback dueDate, per card): pairs %d, first bills "
            "without predecessor %d; Pay_k = T_{k-1} exact %d, within 1c %d" % (sum(v[0] for v in scls.values()), nopred, ex, w1))
    out.append(line)
    out += t3
    out.append("")
    summ.append("**M2 %s bill classes** (proxy %s; non-BRL P %d; T=S_bt all/exPAG/exPay %d/%d/%d of %d)"
                % (u, C.iso(proxy), nonbrl_p, eq["all"], eq["exPAG"], eq["exPay"], len(U["bills"])))
    summ.append(line)
    summ += t3
    summ.append("")


# ====================================================================== M3
def windows(s):
    w = s["w"]
    return {"sym": (w, w), "before": (w, 0), "after": (0, w)}[s["asym"]]


def run_m3(U, a_nodes, s):
    tol, shift, w = s["tol"], s["shift"], s["w"]
    wb, wa = windows(s)
    P = U["P_nodes"]
    cN, bN = U["c_nodes"], U["b_nodes"]
    aidx = C.DayIndex(a_nodes, shift)
    # a-p: day(a)+shift in [pd - wb, pd + wa]
    e_ap = C.edges_by_window(P, aidx, -wb, wa, tol)
    m_ap = C.one_to_one(e_ap)

    def anchored(nodes):
        if s["anchor"] == "billPostDate":
            return [dict(n, day=n["bpd"]) for n in nodes]
        return nodes

    tday = "due" if s["anchor"] == "dueDate" else "day"
    same_card = lambda x, t: x["card"] == t["card"]
    e_pc = C.edges_by_window(P, C.DayIndex(anchored(cN)), -w, w, tol, tday=tday, same=same_card)
    e_pb = C.edges_by_window(P, C.DayIndex(anchored(bN)), -w, w, tol, tday=tday, same=same_card)
    m_pc, m_pb = C.one_to_one(e_pc), C.one_to_one(e_pb)
    # c-b identity + fallback
    bid = {}
    for b in bN:
        bid.setdefault((b["card"], b["tid"]), []).append(b)
    cb_id, cb_used_b, cb_used_c = [], set(), set()
    for c in cN:
        for b in bid.get((c["card"], c["tid"]), []):
            if b["key"] not in cb_used_b and c["key"] not in cb_used_c:
                cb_id.append((c["key"], b["key"]))
                cb_used_b.add(b["key"])
                cb_used_c.add(c["key"])
    lb = [b for b in bN if b["key"] not in cb_used_b]
    lc = [c for c in cN if c["key"] not in cb_used_c]
    e_cb = C.edges_by_window(lc, C.DayIndex(lb), -3, 3, tol,
                             same=lambda x, t: x["card"] == t["card"] and x["dir"] == t["dir"])
    m_cb = C.one_to_one(e_cb)
    # a-c direct for c without any p-c candidate
    with_p = set(l for _, l, _ in e_pc)
    c_nop = [c for c in cN if c["key"] not in with_p]
    e_ac = C.edges_by_window(c_nop, aidx, -wb, wa, tol)
    # a already used in a-p cannot take a c
    e_ac = [e for e in e_ac if e[1] not in m_ap["used_l"]]
    m_ac = C.one_to_one(e_ac)
    # many-to-one on a-p leftovers
    used_a = m_ap["used_l"] | m_ac["used_l"]
    left_p = [p for p in P if p["key"] not in m_ap["used_r"] and p["c"] is not None and p["day"] is not None]
    left_a = [a for a in a_nodes if a["key"] not in used_a and a["day"] is not None]

    def win_pa(p, a):
        dd = a["day"] + shift - p["day"]
        return -wb <= dd <= wa

    split = C.many_to_one(left_p, left_a, win_pa, tol)
    used_split_a = set(a["key"] for _, combo in split for a in combo)
    used_split_p = set(p["key"] for p, _ in split)
    left_a2 = [a for a in left_a if a["key"] not in used_split_a]
    left_p2 = [p for p in left_p if p["key"] not in used_split_p]
    merge = C.many_to_one(left_a2, left_p2, lambda a, p: win_pa(p, a), tol)
    # clusters
    uf = C.UF()
    for n in list(a_nodes) + P + cN + bN:
        uf.add(n["key"])
    edges = []
    for m in (m_ap, m_pc, m_pb, m_cb, m_ac):
        for l, r, _ in m["pairs"]:
            edges.append((l, r))
    edges += cb_id
    for s_, combo in split + merge:
        for x in combo:
            edges.append((s_["key"], x["key"]))
    for l, r in edges:
        uf.union(l, r)
    comp = {}
    for k in uf.p:
        comp.setdefault(uf.find(k), []).append(k)
    sig = {}
    linked_a = set()
    for root, ks in comp.items():
        cnt = {"a": 0, "p": 0, "c": 0, "b": 0}
        for k in ks:
            cnt[{"a": "a", "p": "p", "cc": "c", "bt": "b"}[k[0]]] += 1
        key = (cnt["a"], cnt["p"], cnt["c"], cnt["b"])
        sig[key] = sig.get(key, 0) + 1
        if cnt["a"] and (cnt["p"] or cnt["c"] or cnt["b"]):
            linked_a.update(k for k in ks if k[0] == "a")
    byk = {n["key"]: n for n in list(a_nodes) + P + cN + bN}
    csum = lambda keys: sum(byk[k]["c"] or 0 for k in keys)
    c_deb = sum(c["c"] for c in cN if c["dir"] == "DEBITO")
    D_A = csum(linked_a) + c_deb
    # lower/upper
    lo = set(l for l, r, _ in m_ap["pairs"] if m_ap["deg_l"][l] == 1 and m_ap["deg_r"][r] == 1)
    lo |= set(l for l, r, _ in m_ac["pairs"] if m_ac["deg_l"][l] == 1 and m_ac["deg_r"][r] == 1)
    up = set(m_ap["deg_l"]) | set(m_ac["deg_l"])
    matched_a = [l for l, _, _ in m_ap["pairs"]]
    matched_p = [r for _, r, _ in m_ap["pairs"]]
    pc_c = set(l for l, _, _ in m_pc["pairs"])
    ac_c = set(r for _, r, _ in m_ac["pairs"])
    res = {
        "n_p": len(P), "n_a": len(a_nodes), "n_c": len(cN), "n_b": len(bN),
        "matched_ap": len(m_ap["pairs"]), "unmatched_p": len(P) - len(m_ap["pairs"]),
        "unmatched_a": len(a_nodes) - len(m_ap["pairs"]),
        "matched_pc": len(m_pc["pairs"]), "matched_pb": len(m_pb["pairs"]),
        "unmatched_c": sum(1 for c in cN if c["key"] not in pc_c and c["key"] not in ac_c),
        "unmatched_b": len(bN) - len(m_pb["pairs"]), "matched_cb_id": len(cb_id),
        "matched_cb_fb": len(m_cb["pairs"]), "matched_ac": len(m_ac["pairs"]),
        "cents_ap_a": csum(matched_a), "cents_ap_p": csum(matched_p),
        "cents_unmatched_p": sum(p["c"] or 0 for p in P) - csum(matched_p),
        "cents_pc": csum(l for l, _, _ in m_pc["pairs"]), "cents_pb": csum(l for l, _, _ in m_pb["pairs"]),
        "gap": csum(matched_a) - csum(matched_p),
        "amb": {"a-p": C.ambiguity(m_ap), "p-c": C.ambiguity(m_pc), "p-b": C.ambiguity(m_pb),
                "c-b fb": C.ambiguity(m_cb), "a-c": C.ambiguity(m_ac)},
        "split": {k: sum(1 for _, cb in split if len(cb) == k) for k in (2, 3)},
        "merge": {k: sum(1 for _, cb in merge if len(cb) == k) for k in (2, 3)},
        "sig": sig, "D_A": D_A, "D_A_lo": csum(lo) + c_deb, "D_A_up": csum(up) + c_deb,
        "linked_a": linked_a, "pairs": frozenset(edges), "c_deb": c_deb,
        "clean": csum(matched_a),
        "clean_lo": csum(l for l, r, _ in m_ap["pairs"] if m_ap["deg_l"][l] == 1 and m_ap["deg_r"][r] == 1),
        "clean_up": csum(matched_a) + csum(k for k in m_ap["deg_l"] if k not in m_ap["used_l"]),
        "clean_keys": set(matched_a),
        "ap_pairs": [(l, r) for l, r, _ in m_ap["pairs"]],
    }
    return res


def m3(U, out, summ, u):
    a_all = [a for a in U["acc"] if a["dir"] == "DEBITO" and a["c"] is not None]
    P = [p for p in U["pays"] if p["c"] is not None]
    U["P_nodes"] = P
    U["c_nodes"] = [r for r in U["rows"] if r["lst"] == "CC" and r["pay"]]
    U["b_nodes"] = [r for r in U["rows"] if r["lst"] == "BT" and r["pay"]]
    # stage 1: learn types
    e1 = C.edges_by_window(P, C.DayIndex(a_all), -7, 7, "exact")
    hit = set(l for _, l, _ in e1)
    th = {}
    for a in a_all:
        if a["key"] in hit:
            th[(a["type"], a["tai"])] = th.get((a["type"], a["tai"]), 0) + 1
    types = sorted(set(t for t, _ in th))
    a_typed = [a for a in a_all if a["type"] in types]
    U["a_typed_types"] = types
    out.append("### M3 %s family A (card-bill payment)" % u)
    out.append("stage-1 exact a-p hits on a_all (+-7 d): %d rows; learned types: %s" % (len(hit), ", ".join(types) or "none"))
    out += C.table(("type", "typeAdditionalInfo", "n"), [(k[0], k[1], th[k]) for k in sorted(th)])
    out.append("")
    grid = []
    for anchor in ANCHORS:
        for asym in ASYMS:
            for w in W3:
                for tol in C.TOLS:
                    grid.append({"w": w, "tol": tol, "anchor": anchor, "asym": asym})
    R = {}
    for g in grid:
        for sh in SHIFTS:
            s = dict(g, shift=sh)
            R[(g["anchor"], g["asym"], g["w"], g["tol"], sh)] = run_m3(U, a_typed, s)
    dk = (DEFAULT["anchor"], DEFAULT["asym"], DEFAULT["w"], DEFAULT["tol"], 0)
    d = R[dk]
    d_all = run_m3(U, a_all, dict(DEFAULT))
    U["m3"] = R
    U["m3_default"] = d
    # default table
    out.append("Default setting (w 7 symmetric, tol 1c, anchor paymentDate), a = a_typed; a_all shown for contrast")
    keys = ("n_p", "n_a", "n_c", "n_b", "matched_ap", "unmatched_p", "unmatched_a", "matched_pc", "matched_pb",
            "unmatched_c", "unmatched_b", "matched_cb_id", "matched_cb_fb", "matched_ac")
    ck = ("cents_ap_a", "cents_ap_p", "cents_unmatched_p", "cents_pc", "cents_pb", "gap", "D_A", "D_A_lo", "D_A_up")
    out += C.table(("metric", "a_typed", "a_all"), [(k, d[k], d_all[k]) for k in keys] +
                   [(k + " (BRL)", C.brl(d[k]), C.brl(d_all[k])) for k in ck])
    out.append("")
    out.append("ambiguity at default (side L = first node type, R = second):")
    arows = []
    for et in sorted(d["amb"]):
        for side in ("L", "R"):
            x = d["amb"][et][side]
            arows.append((et, side, x["amb"], x["resolved"], x["contested"], C.hist_str(x["hist"])))
    out += C.table(("edge", "side", "ambiguous_initial", "resolved_by_mutual_best", "contested", "degree hist"), arows)
    out.append("")
    out.append("many-to-one at default (greedy, not exhaustive): 1:1 a-p %d; p1:a2 %d; p1:a3 %d; a1:p2 %d; a1:p3 %d"
               % (d["matched_ap"], d["split"][2], d["split"][3], d["merge"][2], d["merge"][3]))
    sig_rows = [("%d,%d,%d,%d" % k, d["sig"][k]) for k in sorted(d["sig"])]
    st = C.table(("signature (#a,#p,#c,#b)", "components"), sig_rows)
    out += st
    out.append("")
    summ.append("**M3 %s default (w7 sym, 1c, paymentDate)**: n_p %d, n_a_typed %d, n_c %d, n_b %d; matched_ap %d "
                "(unmatched_p %d), matched_pc %d, matched_pb %d, cb_id %d, a-c %d; gap %s; ambiguous a-p L/R %d/%d; "
                "learned types: %s"
                % (u, d["n_p"], d["n_a"], d["n_c"], d["n_b"], d["matched_ap"], d["unmatched_p"], d["matched_pc"],
                   d["matched_pb"], d["matched_cb_id"], d["matched_ac"], C.brl(d["gap"]),
                   d["amb"]["a-p"]["L"]["amb"], d["amb"]["a-p"]["R"]["amb"], ", ".join(types) or "none"))
    summ += st
    summ.append("")
    # sweep tables
    out.append("Sweep (a_typed). placebo = matched_ap / n_p with ACC dates shifted +45 / +90 d.")
    srows = []
    for anchor in ANCHORS:
        for asym in ASYMS:
            for w in W3:
                for tol in C.TOLS:
                    r = R[(anchor, asym, w, tol, 0)]
                    p45, p90 = R[(anchor, asym, w, tol, 45)], R[(anchor, asym, w, tol, 90)]
                    srows.append((anchor, asym, w, tol, r["matched_ap"], r["unmatched_p"], r["matched_pc"],
                                  r["matched_pb"], r["matched_ac"], r["amb"]["a-p"]["L"]["amb"],
                                  r["amb"]["a-p"]["R"]["amb"], C.brl(r["gap"]), C.brl(r["D_A"]),
                                  C.pct(r["matched_ap"], r["n_p"]), C.pct(p45["matched_ap"], r["n_p"]),
                                  C.pct(p90["matched_ap"], r["n_p"])))
    out += C.table(("anchor", "asym", "w", "tol", "ap", "unm_p", "pc", "pb", "ac", "amb a", "amb p", "gap",
                    "D_A", "ap rate", "placebo+45", "placebo+90"), srows)
    out.append("")
    # stability
    out.append("Stability between adjacent settings (pairs = all accepted 1:1 + identity edges)")
    st_rows = []
    jmin = None
    for anchor in ANCHORS:
        for asym in ASYMS:
            for tol in C.TOLS:
                for w0, w1 in zip(W3, W3[1:]):
                    a0, a1 = R[(anchor, asym, w0, tol, 0)]["pairs"], R[(anchor, asym, w1, tol, 0)]["pairs"]
                    st_rows.append(("w %d->%d" % (w0, w1), anchor, asym, tol, len(a1 - a0), len(a0 - a1),
                                    C.pct(len(a0 & a1), len(a0 | a1))))
            for w in W3:
                for t0, t1 in zip(C.TOLS, C.TOLS[1:]):
                    a0, a1 = R[(anchor, asym, w, t0, 0)]["pairs"], R[(anchor, asym, w, t1, 0)]["pairs"]
                    st_rows.append(("tol %s->%s" % (t0, t1), anchor, asym, w, len(a1 - a0), len(a0 - a1),
                                    C.pct(len(a0 & a1), len(a0 | a1))))
    out += C.table(("step", "anchor", "asym", "fixed", "added", "lost", "Jaccard"), st_rows)
    out.append("")
    return a_all


# ====================================================================== M4
def m4(U, out, summ, u):
    ops, evs, acc = U["ops"], U["evs"], [a for a in U["acc"] if a["c"] is not None]
    out.append("### M4 %s family B (exchanges)" % u)
    res = {"D_B_keys": set(), "D_B_any": set(), "X": 0}
    if not ops:
        out.append("n_exchanges 0, n_events 0 (nothing to match)")
        out.append("")
        summ.append("M4 %s: n_exchanges 0, n_events 0, matched 0" % u)
        U["m4"] = res
        return res
    h = {}
    for o in ops:
        for k, v in (("operationType", o["otype"]), ("operationCategoryCode", o["cat"]), ("foreign currency", o["fcur"]),
                     ("events per op", str(len(o["events"])))):
            h.setdefault(k, {})
            h[k][v] = h[k].get(v, 0) + 1
    for e in evs:
        h.setdefault("eventType", {})
        h["eventType"][e["etype"]] = h["eventType"].get(e["etype"], 0) + 1
    out.append("n_exchanges %d; n_events %d" % (len(ops), len(evs)))
    out += C.table(("histogram", "values"), [(k, C.hist_str(h[k])) for k in sorted(h)])
    out.append("")
    pet = {}
    for e in evs:
        x = pet.setdefault(e["etype"], [0, 0, 0])
        x[0] += 1
        x[1] += e["V0"] or 0
        x[2] += e["tax"] or 0
    out += C.table(("eventType", "n", "sum local value", "sum tax"), [(k, v[0], C.brl(v[1]), C.brl(v[2])) for k, v in sorted(pet.items())])
    ratios = sorted((e["V3"] * 10000) // e["V0"] for e in evs if e["V0"] and e["V3"] is not None)
    out.append("units check V3/V0 (basis points): min %s median %s max %s"
               % (ratios[0] if ratios else "-", C.median(ratios), ratios[-1] if ratios else "-"))
    X = sum(o["c"] or 0 for o in ops if o["otype"] == "VENDA")
    Xo = sum(o["c"] or 0 for o in ops if o["otype"] != "VENDA")
    res["X"] = X
    out.append("X (VENDA op local value) %s; other operationTypes %s; ops sum of event V0 %s"
               % (C.brl(X), C.brl(Xo), C.brl(sum(o["sumev"] for o in ops))))
    out.append("")
    srows = []
    defres = {}
    for V in ("V0", "V1", "V2", "V3"):
        for w in (0, 3, 7, 15, 30):
            for tol in ("exact", "1c", "1pct", "5pct"):
                row = []
                for sh in SHIFTS:
                    e = C.edges_by_window(evs, C.DayIndex(acc, sh), -w, w, tol, cval=V)
                    m = C.one_to_one(e)
                    row.append(m)
                m = row[0]
                byk = {a["key"]: a for a in acc}
                mc = sum(byk[l]["c"] for l, _, _ in m["pairs"])
                amb = C.ambiguity(m)
                srows.append((V, w, tol, len(m["pairs"]), len(evs) - len(m["pairs"]), amb["R"]["amb"], amb["L"]["amb"],
                              C.brl(mc), C.pct(len(row[1]["pairs"]), len(evs)), C.pct(len(row[2]["pairs"]), len(evs))))
                if w == 7 and tol == "1c":
                    defres[V] = m
    out += C.table(("V", "w", "tol", "matched_event", "unmatched", "amb events", "amb ACC", "ACC cents",
                    "placebo+45", "placebo+90"), srows)
    out.append("")
    byk = {a["key"]: a for a in acc}
    evk = {e["key"]: e for e in evs}
    xt = {}
    th = {}
    for V in ("V0", "V1", "V2", "V3"):
        for l, r, _ in defres[V]["pairs"]:
            a, e = byk[l], evk[r]
            k = (V, a["dir"], e["otype"], e["etype"])
            xt[k] = xt.get(k, 0) + 1
            th[(V, a["type"])] = th.get((V, a["type"]), 0) + 1
    out.append("default (w 7, 1c) cross-tab ACC direction x operationType x eventType, per V")
    out += C.table(("V", "ACC dir", "operationType", "eventType", "n"), [k + (v,) for k, v in sorted(xt.items())])
    out += C.table(("V", "ACC type", "n"), [k + (v,) for k, v in sorted(th.items())])
    out.append("")
    # op-level
    orow = []
    for val in ("c", "sumev"):
        for w in (0, 3, 7, 15, 30):
            for tol in ("exact", "1c", "1pct", "5pct"):
                e = C.edges_by_window(ops, C.DayIndex(acc), -w, w, tol, cval=val)
                m = C.one_to_one(e)
                left_o = [o for o in ops if o["key"] not in m["used_r"] and o[val] is not None and o["day"] is not None]
                left_a = [a for a in acc if a["key"] not in m["used_l"] and a["day"] is not None]
                sp = C.many_to_one([dict(o, c=o[val]) for o in left_o], left_a,
                                   lambda o, a: abs(a["day"] - o["day"]) <= w, tol)
                orow.append(("detail value" if val == "c" else "sum events V0", w, tol, len(m["pairs"]),
                             sum(1 for _, cb in sp), len(ops) - len(m["pairs"]) - len(sp)))
    out.append("op-level matching (1 ACC row mutual-best; <=3 rows greedy)")
    out += C.table(("op value", "w", "tol", "matched 1:1", "matched 1:k", "unmatched"), orow)
    out.append("")
    # overlap with non-BRL card rows
    nb = [r for r in U["rows"] if r["cur"] != "BRL" and r["day"] is not None]
    same_day = sum(1 for r in nb if any(e["day"] == r["day"] for e in evs))
    near = sum(1 for r in nb if any(e["day"] is not None and abs(e["day"] - r["day"]) <= 7 and
                                    any(e[V] is not None and C.tol_ok(r["c"], e[V], "1pct") for V in ("V0", "V1", "V2", "V3"))
                                    for e in evs))
    out.append("non-BRL card rows %d; same day as an event %d; within 7 d and 1pct of some V_i %d" % (len(nb), same_day, near))
    out.append("")
    m = defres["V0"]
    res["D_B_keys"] = set(l for l, _, _ in m["pairs"] if byk[l]["dir"] == "DEBITO")
    res["D_B_any"] = set(l for l, _, _ in m["pairs"])
    summ.append("M4 %s: n_exchanges %d, n_events %d; default (w7,1c) matched events V0/V1/V2/V3 = %s; "
                "X %s; non-BRL card rows near events %d"
                % (u, len(ops), len(evs), "/".join(str(len(defres[V]["pairs"])) for V in ("V0", "V1", "V2", "V3")),
                   C.brl(X), near))
    U["m4"] = res
    return res


# ====================================================================== M5
def m5(U, out, summ, u):
    rel = [r for r in U["rel"] if r["c"] is not None]
    acc = [a for a in U["acc"] if a["c"] is not None]
    out.append("### M5 %s family C (loans/financings)" % u)
    prof = {}
    for ct in U["contracts"]:
        p = prof.setdefault(ct["cls"], {"n": 0, "rel": 0, "paid": 0, "over": 0, "dmin": None, "dmax": None})
        p["n"] += 1
    for r in U["rel"]:
        p = prof[r["cls"]]
        p["rel"] += 1
        p["paid"] += r["c"] or 0
        p["over"] += r["over"]
        if r["day"] is not None:
            p["dmin"] = r["day"] if p["dmin"] is None else min(p["dmin"], r["day"])
            p["dmax"] = r["day"] if p["dmax"] is None else max(p["dmax"], r["day"])
    out += C.table(("list", "productType", "productSubType", "contracts", "releases", "sum paid", "isOverParcel",
                    "paidDate min", "paidDate max"),
                   [k + (v["n"], v["rel"], C.brl(v["paid"]), v["over"], C.iso(v["dmin"]), C.iso(v["dmax"]))
                    for k, v in sorted(prof.items())])
    opc = [a for a in acc if a["type"] == "OPERACAO_CREDITO"]
    out.append("ACC OPERACAO_CREDITO: " + ", ".join("%s n %d BRL %s" % (dn, sum(1 for a in opc if a["dir"] == dn),
                                                                         C.brl(sum(a["c"] for a in opc if a["dir"] == dn)))
                                                     for dn in ("DEBITO", "CREDITO")))
    R_ = sum(r["c"] for r in rel)
    out.append("R (sum paidAmount) %s; non-BRL releases %d" % (C.brl(R_), sum(1 for r in rel if r["cur"] != "BRL")))
    out.append("")
    res = {"R": R_, "D_C_keys": set()}
    srows = []
    byk = {a["key"]: a for a in acc}
    for aset in ("all", "OPERACAO_CREDITO"):
        for dr in ("DEBITO", "any"):
            pool = [a for a in acc if (dr == "any" or a["dir"] == "DEBITO") and (aset == "all" or a["type"] == "OPERACAO_CREDITO")]
            for w in (0, 3, 7, 15, 30):
                for tol in ("exact", "1c", "1pct"):
                    ms = []
                    for sh in SHIFTS:
                        ms.append(C.one_to_one(C.edges_by_window(rel, C.DayIndex(pool, sh), -w, w, tol)))
                    m = ms[0]
                    amb = C.ambiguity(m)
                    left_r = [r for r in rel if r["key"] not in m["used_r"] and r["day"] is not None]
                    left_a = [a for a in pool if a["key"] not in m["used_l"] and a["day"] is not None]
                    win = lambda x, y: abs(x["day"] - y["day"]) <= w
                    sp = C.many_to_one(left_r, left_a, win, tol)
                    ua = set(a["key"] for _, cb in sp for a in cb)
                    ur = set(r["key"] for r, _ in sp)
                    mg = C.many_to_one([a for a in left_a if a["key"] not in ua],
                                       [r for r in left_r if r["key"] not in ur], win, tol)
                    mdiff = sum(1 for l, r, _ in m["pairs"]
                                if C.month(byk[l]["day"]) != C.month(next(x for x in rel if x["key"] == r)["day"]))
                    srows.append((aset, dr, w, tol, len(rel), len(m["pairs"]), amb["R"]["amb"], amb["L"]["amb"],
                                  len(sp), len(mg), C.brl(sum(byk[l]["c"] for l, _, _ in m["pairs"])),
                                  C.pct(mdiff, len(m["pairs"])), C.pct(len(ms[1]["pairs"]), len(rel)),
                                  C.pct(len(ms[2]["pairs"]), len(rel))))
                    if aset == "all" and dr == "DEBITO" and w == 7 and tol == "1c":
                        res["D_C_keys"] = set(l for l, _, _ in m["pairs"]) | set(a["key"] for _, cb in sp for a in cb) \
                            | set(a["key"] for a, _ in mg)
                        dflt = (len(m["pairs"]), len(sp), len(mg))
    out += C.table(("ACC set", "dir", "w", "tol", "n_rel", "matched 1:1", "amb rel", "amb ACC", "rel1:accK",
                    "acc1:relK", "ACC cents 1:1", "month differs", "placebo+45", "placebo+90"), srows)
    out.append("")
    opc_deb = [a for a in opc if a["dir"] == "DEBITO"]
    rc = [a for a in opc_deb if a["key"] not in res["D_C_keys"]]
    out.append("reverse coverage (default): ACC OPERACAO_CREDITO debits matching no release: %d of %d (BRL %s)"
               % (len(rc), len(opc_deb), C.brl(sum(a["c"] for a in rc))))
    dis = []
    for ct in U["contracts"]:
        for dd in ct["disb"]:
            if dd is not None and ct["amount"] is not None:
                dis.append({"key": ("d", len(dis), 0, 0), "day": dd, "c": ct["amount"]})
    cred = [a for a in acc if a["dir"] == "CREDITO"]
    mir = []
    for tol in ("exact", "1c", "1pct"):
        mir.append("%s %d" % (tol, len(C.one_to_one(C.edges_by_window(dis, C.DayIndex(cred), -7, 7, tol))["pairs"])))
    out.append("disbursement mirror vs ACC CREDITO (w 7): disbursements %d; matched %s" % (len(dis), ", ".join(mir)))
    out.append("")
    summ.append("M5 %s: contracts %d, releases %d, R %s; default (all ACC, DEBITO, w7, 1c) 1:1 %d, rel1:accK %d, "
                "acc1:relK %d; OPERACAO_CREDITO debits unmatched %d of %d"
                % (u, len(U["contracts"]), len(rel), C.brl(R_), dflt[0] if rel else 0, dflt[1] if rel else 0,
                   dflt[2] if rel else 0, len(rc), len(opc_deb)))
    U["m5"] = res
    return res


# ====================================================================== M6
def m6(U, out, summ, u):
    out.append("### M6 %s family D (CC list vs bill transactions)" % u)
    res = {"dup_debit": 0}
    cc = [r for r in U["rows"] if r["lst"] == "CC"]
    bt = [r for r in U["rows"] if r["lst"] == "BT"]
    cu = [r for r in U["rows"] if r["lst"] == "CUR"]

    def group(rs):
        g = {}
        for r in sorted(rs, key=lambda x: x["key"]):
            g.setdefault((r["card"], r["tid"]), []).append(r)
        return g

    gc, gb = group(cc), group(bt)
    dup_c = sum(1 for k, v in gc.items() if len(v) > 1)
    dup_b = sum(1 for k, v in gb.items() if len(v) > 1)
    pairs = []
    for k in sorted(set(gc) & set(gb), key=lambda k: (k[0], str(k[1]))):
        pairs += list(zip(gc[k], gb[k]))
    pc = set(c["key"] for c, _ in pairs)
    pb = set(b["key"] for _, b in pairs)
    c_only = [r for r in cc if r["key"] not in pc]
    b_only = [r for r in bt if r["key"] not in pb]
    fields = ("amount", "brazilianAmount", "creditDebitType", "transactionType", "paymentType", "transactionName",
              "transactionDateTime", "billId", "billPostDate", "billForecastDate", "chargeIdentificator",
              "chargeNumber", "identificationNumber")
    conc = []
    for f in fields:
        eq = df = 0
        hist = {}
        for c, b in pairs:
            x, y = c["raw"].get(f), b["raw"].get(f)
            if f in ("amount", "brazilianAmount"):
                x, y = C.amt(x)[0], C.amt(y)[0]
            if x == y:
                eq += 1
            else:
                df += 1
            if f in ("amount", "brazilianAmount") and x is not None and y is not None:
                dd = abs(x - y)
                k = "0" if dd == 0 else "<=1c" if dd <= 1 else "<=100c" if dd <= 100 else ">100c"
                hist[k] = hist.get(k, 0) + 1
            if f == "billForecastDate":  # YYYY-MM in these exports: month difference
                mx_, my_ = (x or "")[:7], (y or "")[:7]
                if len(mx_) < 7 or len(my_) < 7:
                    k = "null"
                else:
                    dm = abs((int(mx_[:4]) * 12 + int(mx_[5:7])) - (int(my_[:4]) * 12 + int(my_[5:7])))
                    k = "0m" if dm == 0 else "1m" if dm == 1 else ">1m"
                hist[k] = hist.get(k, 0) + 1
            elif f in ("transactionDateTime", "billPostDate"):
                dx, dy = C.day(x), C.day(y)
                if dx is None or dy is None:
                    k = "null/sentinel"
                else:
                    dd = abs(dx - dy)
                    k = "0d" if dd == 0 else "1d" if dd == 1 else "2-3d" if dd <= 3 else "4-7d" if dd <= 7 else ">7d"
                hist[k] = hist.get(k, 0) + 1
        conc.append((f, eq, df, C.hist_str(hist) if hist else "-"))
    out.append("joined by (card, transactionId): n_both %d; n_cc_only %d; n_bt_only %d; ids repeated within CC %d, BT %d"
               % (len(pairs), len(c_only), len(b_only), dup_c, dup_b))
    out += C.table(("field", "equal", "different", "diff histogram"), conc)
    out.append("")
    vt = [(c, b) for c, b in pairs if c["c0"] == b["c0"] and c["dir"] == b["dir"]]
    vf = len(pairs) - len(vt)
    # fallback join
    fb_edges = []
    bi = {}
    for b in b_only:
        bi.setdefault((b["card"], b["c0"], b["dir"], b["raw"].get("chargeIdentificator"), b["raw"].get("chargeNumber")), []).append(b)
    for c in c_only:
        for b in bi.get((c["card"], c["c0"], c["dir"], c["raw"].get("chargeIdentificator"), c["raw"].get("chargeNumber")), []):
            if c["day"] is not None and b["day"] is not None and abs(c["day"] - b["day"]) <= 3:
                fb_edges.append(((0, abs(c["day"] - b["day"]), c["key"], b["key"]), c["key"], b["key"]))
    fm = C.one_to_one(fb_edges)
    fa = C.ambiguity(fm)
    out.append("fallback join (card, cents, direction, day +-3, chargeIdentificator, chargeNumber) on unjoined: "
               "matches %d; ambiguous CC %d, BT %d" % (len(fm["pairs"]), fa["L"]["amb"], fa["R"]["amb"]))
    ids_c = set((r["card"], r["tid"]) for r in cc)
    ids_b = set((r["card"], r["tid"]) for r in bt)
    cin = sum(1 for r in cu if (r["card"], r["tid"]) in ids_c)
    bin_ = sum(1 for r in cu if (r["card"], r["tid"]) in ids_b)
    nei = sum(1 for r in cu if (r["card"], r["tid"]) not in ids_c and (r["card"], r["tid"]) not in ids_b)
    out.append("CUR rows %d: id in CC %d, id in BT %d, in neither %d" % (len(cu), cin, bin_, nei))

    def val(c, b):  # BT side value; non-BRL -> CC brazilianAmount
        return b["c0"] if b["cur"] == "BRL" else (c["ba"] if c["ba"] is not None else c["c0"])

    dd = sum(val(c, b) for c, b in vt if b["dir"] == "DEBITO")
    dc = sum(val(c, b) for c, b in vt if b["dir"] == "CREDITO")
    cc_deb = sum(r["c"] for r in cc if r["dir"] == "DEBITO")
    bt_deb = sum(r["c"] for r in bt if r["dir"] == "DEBITO")
    out.append("V true %d, V false %d; value_dup_debit %s, value_dup_credit %s, net %s; share = %s of (CC DEBITO %s + "
               "BT DEBITO %s)" % (len(vt), vf, C.brl(dd), C.brl(dc), C.brl(dd - dc), C.pct(dd, cc_deb + bt_deb),
                                  C.brl(cc_deb), C.brl(bt_deb)))
    out.append("BT-only rows: debit %s (n %d), credit %s (n %d)"
               % (C.brl(sum(r["c"] for r in b_only if r["dir"] == "DEBITO")), sum(1 for r in b_only if r["dir"] == "DEBITO"),
                  C.brl(sum(r["c"] for r in b_only if r["dir"] == "CREDITO")), sum(1 for r in b_only if r["dir"] == "CREDITO")))
    out.append("")
    summ.append("M6 %s: n_both %d, cc_only %d, bt_only %d; V true %d / false %d; value_dup_debit %s (%s of CC+BT debits); "
                "fallback %d; CUR in CC %d / BT %d / neither %d"
                % (u, len(pairs), len(c_only), len(b_only), len(vt), vf, C.brl(dd), C.pct(dd, cc_deb + bt_deb),
                   len(fm["pairs"]), cin, bin_, nei))
    res.update({"dup_debit": dd, "bt_deb": bt_deb})
    U["m6"] = res
    return res


# ====================================================================== M7 / M8
def m7_m8(U, out, summ, u, a_all):
    acc = U["acc"]
    N_acc = sum(a["c"] for a in acc if a["dir"] == "DEBITO" and a["c"] is not None)
    cc = [r for r in U["rows"] if r["lst"] == "CC"]
    N_card = sum(r["c"] for r in cc if r["dir"] == "DEBITO")
    miss = sum(1 for r in cc if r["ba_missing"])
    bt_deb = U["m6"]["bt_deb"]
    N_base = N_acc + N_card
    N_base_bt = N_acc + bt_deb
    byk = {a["key"]: a for a in acc}
    d = U["m3_default"]
    A = set(d["linked_a"])
    Ck = set(U["m5"]["D_C_keys"]) - A
    Bk = set(U["m4"]["D_B_keys"]) - A - Ck
    D_A = d["D_A"]
    D_C = sum(byk[k]["c"] for k in Ck)
    D_B = sum(byk[k]["c"] for k in Bk)
    D_D = U["m6"]["dup_debit"]
    R_, X = U["m5"]["R"], U["m4"]["X"]
    N_extended = N_base + R_ + X
    allr = [v for k, v in U["m3"].items() if k[4] == 0]
    mn = min(r["D_A"] for r in allr)
    mx = max(r["D_A"] for r in allr)
    # key = (anchor, asym, w, tol, shift); valid range: w in {3,7,15}, tol in {exact,1c}
    valid = [v for k, v in U["m3"].items() if k[4] == 0 and k[2] in (3, 7, 15) and k[3] in ("exact", "1c")]
    cmn = min(r["clean"] for r in valid)
    cmx = max(r["clean"] for r in valid)
    cmn_all = min(r["clean"] for r in allr)
    cmx_all = max(r["clean"] for r in allr)
    clean = d["clean"]
    Ck2 = set(U["m5"]["D_C_keys"]) - d["clean_keys"]
    Bk2 = set(U["m4"]["D_B_keys"]) - d["clean_keys"] - Ck2
    D_C2 = sum(byk[k]["c"] for k in Ck2)
    D_B2 = sum(byk[k]["c"] for k in Bk2)
    rows = [
        ("N_acc", C.brl(N_acc), ""), ("N_card (CC DEBITO)", C.brl(N_card), "non-BRL rows missing brazilianAmount: %d" % miss),
        ("N_base", C.brl(N_base), ""), ("N_base_bt (BT instead of CC)", C.brl(N_base_bt), ""),
        ("D_A_clean default (ACC DEBITO in 1:1 a-p pairs)", C.brl(clean), C.pct(clean, N_base)),
        ("D_A_clean lower (a-p pairs, both ends degree 1)", C.brl(d["clean_lo"]), C.pct(d["clean_lo"], N_base)),
        ("D_A_clean upper (+ contested a nodes)", C.brl(d["clean_up"]), C.pct(d["clean_up"], N_base)),
        ("D_A_clean valid-range min (w 3/7/15, tol exact/1c, %d settings)" % len(valid), C.brl(cmn), C.pct(cmn, N_base)),
        ("D_A_clean valid-range max", C.brl(cmx), C.pct(cmx, N_base)),
        ("D_A_clean min/max, all settings incl. invalid", "%s / %s" % (C.brl(cmn_all), C.brl(cmx_all)),
         "%s / %s" % (C.pct(cmn_all, N_base), C.pct(cmx_all, N_base))),
        ("D_A old (components + c-node DEBITO)", C.brl(D_A), C.pct(D_A, N_base)),
        ("D_A lower (unambiguous 1:1)", C.brl(d["D_A_lo"]), C.pct(d["D_A_lo"], N_base)),
        ("D_A upper (all candidates)", C.brl(d["D_A_up"]), C.pct(d["D_A_up"], N_base)),
        ("D_A old min / max, all settings incl. invalid", "%s / %s" % (C.brl(mn), C.brl(mx)),
         "%s / %s" % (C.pct(mn, N_base), C.pct(mx, N_base))),
        ("of which c-node DEBITO", C.brl(d["c_deb"]), ""),
        ("D_C", C.brl(D_C), "rows %d" % len(Ck)), ("D_B", C.brl(D_B), "rows %d" % len(Bk)),
        ("D_D (value_dup_debit)", C.brl(D_D), ""),
        ("D_C / D_B after precedence vs D_A_clean", "%s / %s" % (C.brl(D_C2), C.brl(D_B2)),
         "rows %d / %d" % (len(Ck2), len(Bk2))),
        ("R", C.brl(R_), ""), ("X", C.brl(X), ""), ("N_extended", C.brl(N_extended), ""),
        ("H_strict_clean = D_A_clean/N_base", C.pct(clean, N_base),
         "valid-range %s .. %s" % (C.pct(cmn, N_base), C.pct(cmx, N_base))),
        ("H_strict old = D_A/N_base", C.pct(D_A, N_base), "all settings %s .. %s" % (C.pct(mn, N_base), C.pct(mx, N_base))),
        ("H_all_clean = (D_A_clean+D_C+D_B)/N_extended", C.pct(clean + D_C2 + D_B2, N_extended),
         "default only (no sweep range)"),
        ("H_all old = (D_A+D_C+D_B)/N_extended", C.pct(D_A + D_C + D_B, N_extended), "default only (no sweep range)"),
        ("H_lists = D_D/(N_acc+N_card+BT DEBITO)", C.pct(D_D, N_acc + N_card + bt_deb), ""),
    ]
    t = C.table(("M7 %s" % u, "BRL", "note"), rows)
    out.append("### M7 %s headline" % u)
    out += t
    out.append("")
    summ.append("**M7 %s headline** (default w7 sym, 1c, paymentDate, one-to-one)" % u)
    summ += t
    summ.append("")
    # M8
    m4k = U["m4"]["D_B_any"]
    m5k = U["m5"]["D_C_keys"]
    out.append("### M8 %s consistency" % u)
    out.append("ACC rows in >1 family before precedence: A&C %d, A&B %d, C&B %d, A&C&B %d"
               % (len(A & m5k), len(A & m4k), len(m5k & m4k), len(A & m5k & m4k)))
    matched = A | Ck | Bk
    cand_types = set(["CARTAO", "OPERACAO_CREDITO"]) | set(U["a_typed_types"])
    deb = [a for a in acc if a["dir"] == "DEBITO" and a["c"] is not None]
    rows = []
    for t_ in sorted(cand_types):
        xs = [a for a in deb if a["type"] == t_ and a["key"] not in matched]
        n_t = [a for a in deb if a["type"] == t_]
        rows.append((t_, len(n_t), len(xs), C.brl(sum(a["c"] for a in xs))))
    out += C.table(("candidate type", "ACC DEBITO n", "matched in no family", "BRL unmatched"), rows)
    tot = sum(a["c"] for a in deb)
    m_c = sum(a["c"] for a in deb if a["key"] in matched)
    cu_ = sum(a["c"] for a in deb if a["key"] not in matched and a["type"] in cand_types)
    out.append("ACC DEBITO cents: matched %s (%s), unmatched %s (%s), of which candidate-type unmatched %s (%s)"
               % (C.brl(m_c), C.pct(m_c, tot), C.brl(tot - m_c), C.pct(tot - m_c, tot), C.brl(cu_), C.pct(cu_, tot)))
    out.append("")
    return (mn, mx)


# ====================================================================== M9 / M10
def _union_rows(U):
    """CC and BT rows united by (card, transactionId); CC copy wins. Repeated ids within a list are paired in
    array order (as M6): BT row j of an id is replaced by CC row j if it exists. Rows without id are kept as is.
    Returns (union list, dict BT key -> row that stands for it)."""
    gc, gb = {}, {}
    for r in sorted((r for r in U["rows"] if r["lst"] in ("CC", "BT")), key=lambda x: x["key"]):
        if r["tid"] is not None:
            (gc if r["lst"] == "CC" else gb).setdefault((r["card"], r["tid"]), []).append(r)
    rep = {}
    for k, bl in gb.items():
        cl = gc.get(k, [])
        for j, b in enumerate(bl):
            rep[b["key"]] = cl[j] if j < len(cl) else b
    union = [r for r in U["rows"] if r["lst"] == "CC"] + [r for r in U["rows"] if r["lst"] == "BT" and rep.get(r["key"], r) is r]
    return union, rep


def m9_m10(U):
    acc = U["acc"]
    N_acc = sum(a["c"] for a in acc if a["dir"] == "DEBITO" and a["c"] is not None)
    N_base = N_acc + sum(r["c"] for r in U["rows"] if r["lst"] == "CC" and r["dir"] == "DEBITO")
    union, rep = _union_rows(U)
    N_union = N_acc + sum(r["c"] for r in union if r["dir"] == "DEBITO" and r["c"] is not None)
    ad = [a["day"] for a in acc if a["day"] is not None]
    lo, hi = min(ad), max(ad)
    clean = U["m3_default"]["clean"]
    # in-window card purchase debits per bill (BT rows of the bill, CC copy substituted when the id is shared)
    inwin = {}
    for k, b in U["bills"].items():
        tot = 0
        for r in b["bt"]:
            x = rep.get(r["key"], r)
            if x["dir"] == "DEBITO" and x["c"] is not None and x["day"] is not None and lo <= x["day"] <= hi:
                tot += x["c"]
        inwin[k] = tot
    bycard = {}
    for k in sorted(U["bills"]):
        bycard.setdefault(U["bills"][k]["card"], []).append(U["bills"][k])
    prev = {}
    for bl in bycard.values():
        bl = sorted(bl, key=lambda b: (b["close"] if b["close"] is not None else (b["due"] or 0), b["bill"]))
        for pb, b in zip(bl, bl[1:]):
            prev[(b["card"], b["bill"])] = (pb["card"], pb["bill"])
    pc = {p["key"]: p for p in U["pays"]}
    pairs = sorted(U["m3_default"]["ap_pairs"], key=lambda x: x[1])
    rows = []
    for conv in ("(i) same bill", "(ii) previous closed bill"):
        left = dict(inwin)
        n_found = tot = 0
        for _, pk in pairs:
            p = pc[pk]
            bk = (p["card"], p["bill"]) if conv.startswith("(i)") else prev.get((p["card"], p["bill"]))
            if bk is None:
                continue
            n_found += 1
            dc = min(p["c"], left[bk])
            left[bk] -= dc
            tot += dc
        rows.append((conv, len(pairs), n_found, C.brl(tot), C.pct(tot, N_base), C.pct(tot, N_union)))
    cn = []
    for lst, rs in (("CC", [r for r in U["rows"] if r["lst"] == "CC"]), ("BT", [r for r in U["rows"] if r["lst"] == "BT"]),
                    ("CC+BT union by id", union)):
        vals = []
        for r in rs:
            v = r["raw"].get("chargeNumber")
            try:
                vals.append(None if v is None else int(v))
            except (TypeError, ValueError):
                vals.append(None)
        cn.append((lst, len(rs), sum(1 for v in vals if v is not None), sum(1 for v in vals if v is not None and v > 1)))
    return {"window": (lo, hi), "N_base": N_base, "N_union": N_union, "clean": clean, "m9": rows, "m10": cn}


# ====================================================================== main
def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: q008_measures.py <export root> [full output path]")
    root = sys.argv[1]
    full_path = sys.argv[2] if len(sys.argv) > 2 else FULL_OUT_DEFAULT
    t0 = time.monotonic()
    out, summ = [], []
    out.append("# Q-008 measures (spec 2026-12-11) - full output")
    out.append("")
    summ.append("# Q-008 measures (spec 2026-12-11) - compact summary")
    summ.append("Full grid run (M3 144 settings x 3 shifts; M4 80 x 3; M5 60 x 3). Many-to-one k<=3 greedy, not "
                "exhaustive (<=60 nearest candidates per node). Amounts BRL from integer cents.")
    summ.append("")
    sweep = []
    m9res = []
    for u, udir in C.find_users(root):
        U = build(udir)
        proxy = max([a["day"] for a in U["acc"] if a["day"] is not None] +
                    [r["day"] for r in U["rows"] if r["lst"] == "CC" and r["day"] is not None])
        out.append("## %s" % u)
        summ.append("## %s" % u)
        m0(U, out, summ, u)
        m1_flags(U)
        m1(U, out, summ, u)
        m2(U, out, summ, u, proxy)
        a_all = m3(U, out, summ, u)
        m4(U, out, summ, u)
        m5(U, out, summ, u)
        m6(U, out, summ, u)
        mn, mx = m7_m8(U, out, summ, u, a_all)
        sweep.append((u, mn, mx))
        m9res.append((u, m9_m10(U)))
    summ.append("Sweep D_A old min/max (all 144 M3 settings incl. invalid): " + "; ".join("%s %s..%s" % (u, C.brl(a), C.brl(b)) for u, a, b in sweep))
    out.append("## Interpretations")
    out += ["- " + x for x in INTERPRETATIONS]
    out.append("")
    m9 = []
    m9.append("## M9 true double count")
    m9.append("D_A_clean = ACC DEBITO rows in 1:1 a-p pairs at default (w7 sym, 1c, paymentDate). Each such payment P settles "
              "a bill: (i) the bill containing P, (ii) the previous closed bill of the same card (M2 ordering: billClosingDate, "
              "fallback dueDate, then bill index; first bill of a card has none and contributes 0). Bill purchases = DEBITO rows of "
              "the bill's BT list, CC copy substituted for shared (card, transactionId), own date inside the ACC window (min..max "
              "ACC transaction date). Double count per payment = min(payment, bill in-window purchases not yet consumed by an "
              "earlier payment on that bill; payments taken in key order). N_base_union = ACC DEBITO + CC/BT DEBITO united by "
              "(card, transactionId), CC copy wins, all dates.")
    m9.append("")
    for u, r in m9res:
        m9.append("**%s** ACC window %s .. %s; N_base %s; N_base_union %s; D_A_clean %s; D_A_clean/N_base %s; "
                  "D_A_clean/N_base_union %s" % (u, C.iso(r["window"][0]), C.iso(r["window"][1]), C.brl(r["N_base"]),
                                                C.brl(r["N_union"]), C.brl(r["clean"]), C.pct(r["clean"], r["N_base"]),
                                                C.pct(r["clean"], r["N_union"])))
        m9 += C.table(("M9 %s convention" % u, "matched payments", "with a bill", "sum double count BRL",
                       "share of N_base", "share of N_base_union"), r["m9"])
        m9.append("")
    m9.append("## M10 installments")
    m9.append("chargeNumber non-null and > 1 (installment purchases), all directions, all dates.")
    m9.append("")
    m10rows = [(u,) + x for u, r in m9res for x in r["m10"]]
    m9 += C.table(("user", "list", "rows", "chargeNumber non-null", "chargeNumber > 1"), m10rows)
    m9.append("")
    out += m9
    summ += m9
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    sys.stdout.write("\n".join(summ) + "\n")
    sys.stderr.write("runtime %.1f s\n" % (time.monotonic() - t0))


if __name__ == "__main__":
    main()

"""Final submission review: recompute, from the stores and run outputs, every number the review cites.

  python3 docs/research/scripts/final_review_checks.py

Reads runs/u<N>/ only. The stores are opened read-only and copied in memory (report.without), so nothing is written
and no model is called. Prints counts, shares, labels and months: never a name, an id or a key.
"""
import collections
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "prototype"))
import judgment as jd  # noqa: E402
import privacy as pv  # noqa: E402
import report as rp  # noqa: E402
import run  # noqa: E402

CUT, PREV = "2026-08-31", "2026-07-31"


def pc(a, b):
    return "%.1f%%" % (100.0 * a / b) if b else "n/a"


def val(rows):
    return sum(e["cents"] for e in rows)


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


for u in (1, 2, 3):
    root = os.path.join(ROOT, "runs", "u%d" % u)
    pv.load_holder(os.path.join(run.find_export(os.path.join(ROOT, "data", "openfinance"), u), "customer_data.json"))
    src = sqlite3.connect("file:%s?mode=ro" % os.path.join(root, "store.sqlite").replace(" ", "%20"), uri=True)
    base = rp.without(src, rp.demo_ids(src))
    old = {e["key"] for e in rp._at(base, PREV, "U")[1]}
    led, rows, an = rp._at(base, CUT, "U%d" % u)
    print("== U%d" % u)

    total, unk = val(rows), [e for e in rows if e["label"] == "unknown"]
    ext = [e for e in rows if e["label"] not in jd.INTERNAL]
    ppl = [e for e in ext if e["label"] == "transfer_person"]
    print("unknown, all money: %s; excluding internal moves: unknown %s, people %s, together %s" % (
        pc(val(unk), total), pc(val(unk), val(ext)), pc(val(ppl), val(ext)), pc(val(unk) + val(ppl), val(ext))))

    by = collections.defaultdict(list)
    for e in unk:
        by[e["dkey"]].append(e)
    top = sorted(by, key=lambda k: (-val(by[k]), k))
    left = val(unk)
    for i, k in enumerate(top[:5], 1):
        left -= val(by[k])
        print("  unknown key %d: %d rows, %s, %s of unknown; unknown share if the first %d are answered %s" % (
            i, len(by[k]), by[k][0]["direction"], pc(val(by[k]), val(unk)), i, pc(left, total)))
    kind = collections.Counter()
    for e in unk:
        kind["name withheld" if "withheld" in e["name"] or e["name"].startswith("Person ") else "name not withheld"] \
            += e["cents"]
    for k, v in sorted(kind.items()):
        print("  unknown value, %s: %s (largest key left out: %s)" % (k, pc(v, val(unk)), pc(
            v - sum(e["cents"] for e in by[top[0]] if ("withheld" in e["name"] or e["name"].startswith("Person "))
                    == (k == "name withheld")), val(unk) - val(by[top[0]]))))

    hid = [e for e in ext if "withheld" in e["name"] or e["name"].startswith("Person ")]
    hid = [e for e in hid if e["label"] != "transfer_person"]
    shown = [e for e in ext if e not in hid and e["label"] != "transfer_person"]
    print("  of the money left after internal moves and people transfers: unknown is %s where the name is withheld, %s "
          "where it is not" % (pc(val([e for e in hid if e["label"] == "unknown"]), val(hid)),
                               pc(val([e for e in shown if e["label"] == "unknown"]), val(shown))))

    c = led["counts"]
    print("bank records %d, new %d, pending %d; counted %d, new counted %d" % (
        c["transactions_total"], c["new_since_previous_cut"], c["pending"], len(rows),
        len({e["key"] for e in rows} - old)))

    cold = os.path.join(root, "cold-check", "cut-" + CUT)
    res = load(os.path.join(cold, "result.json"))
    print("cold runs against each other: %d of %d rows, %s" % (res["rows_differing"], res["rows"], pc(
        res["value_share_differing"], 1)))
    main, runs = {e["key"]: e for e in rows}, []
    for n in ("run-1", "run-2"):
        runs.append({r["row"]: r for r in load(os.path.join(cold, n, "cut-" + CUT, "analysis.json"))["rows"]})
        both = [r for k, r in runs[-1].items() if k in main]
        diff = [r for r in both if r["label"] != main[r["row"]]["label"]]
        print("cold %s against the report: %d of %d shared rows, %s" % (n, len(diff), len(both), pc(val(diff),
                                                                                                val(both))))
    a, b = runs
    diff = [r for k, r in a.items() if b[k]["label"] != r["label"]]
    who = {e["key"]: e["cp_id"] or e["dkey"] for e in rows}  # one payee may have several keys (PIX, TED)
    g = collections.defaultdict(list)
    for r in diff:
        g[(who.get(r["row"]), r["label"], b[r["row"]]["label"])].append(r)
    for (k, l1, l2), v in sorted(g.items(), key=lambda kv: -val(kv[1]))[:2]:
        for n, x in (("run-1", a), ("run-2", b)):
            lab = {"run-1": l1, "run-2": l2}[n]
            same = [r for r in x.values() if r["label"] == lab]
            print("  largest disagreement: one payee, %d rows, %s of the differing value; %s says %s, where it is %s "
                  "of that category" % (len(v), pc(val(v), val(diff)), n, lab, pc(val(v), val(same))))
        inrep = [main[r["row"]] for r in v if r["row"] in main]
        rep = inrep[0]["label"] if inrep else "absent"
        print("    in the report: %s, %d rows, %s of that category" % (rep, len(inrep), pc(val(inrep), val(
            [e for e in rows if e["label"] == rep]))))

    for cut in ("2026-06-30", PREV, CUT):
        rows_c = rp._at(base, cut, "U")[1]
        m = cut[:7]
        plans = rp.open_plans(rows_c, rp._instalments(base, rows_c), (m, rp._add_months(m, -1)))
        seen = collections.Counter((e["dkey"], t, e["cents"]) for _, t, e in plans)
        print("open plans at %s: %d; same payee, total and amount more than once: %s" % (
            cut, len(plans), sorted((n, k[1]) for k, n in seen.items() if n > 1)))

    for line in open(os.path.join(root, "ledger.jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if sum(r["model_calls"].values()) and r["mode"] == "all-cuts":
            print("  paid run %s: %d calls, US$%.4f, unknown %s" % (r["cut"], sum(r["model_calls"].values()),
                                                                    r["cost_usd"], pc(r["unknown"]["value_share"], 1)))

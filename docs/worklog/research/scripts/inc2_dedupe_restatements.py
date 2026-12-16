"""Increment 2: cross-id CC/BT duplicate counts and restatements per user and cut (aggregates only).

  python3 docs/worklog/research/scripts/inc2_dedupe_restatements.py dedupe        # pure read of runs/u<N>/store.sqlite
  python3 docs/worklog/research/scripts/inc2_dedupe_restatements.py restatements  # reads runs/u<N>/cut-*/ledger.json

`dedupe` recomputes each cut's ledger from the raw store (ledger.compute, no writes) and prints the pairs the
cross-id rule finds, the posted value it removes and the rows with more than one candidate. Run it before the
re-run to get the counts the fix will apply. `restatements` prints, per cut, the closed months whose totals changed
against the previous cut: the largest absolute outflow change, the sum of absolute outflow changes and the largest
absolute inflow change.
"""
import glob
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow import paths  # noqa: E402
from cashflow.ingest.ledger import compute
from cashflow.util import brl, cents


def cuts(u):
    return sorted(os.path.basename(p)[4:] for p in glob.glob(os.path.join(paths.RUNS.output(u), "cut-*")))


def dedupe(u):
    conn = sqlite3.connect(paths.RUNS.main(u))
    for c in cuts(u):
        led = compute(conn, c)[0]
        d = led["counts"]["card_cross_id_duplicates"]
        print("U%d %s pairs %4d removed %12s ambiguous %3d outflow %s" % (
            u, c, d["pairs"], d["posted_value_removed"], d["ambiguous_rows"], led["totals"]["outflow"]))


def restatements(u):
    grand = 0
    for c in cuts(u):
        led = json.load(open(os.path.join(paths.RUNS.output(u), "cut-" + c, "ledger.json")))
        rm = led.get("restated_closed_months", [])
        ch = [abs(cents(m["outflow_change"])) for m in rm]
        ci = [abs(cents(m["inflow_change"])) for m in rm]
        grand = max([grand] + ch)
        print("U%d %s restated months %2d max |outflow change| %11s total |outflow change| %11s"
              " max |inflow change| %11s" % (u, c, len(ch), brl(max(ch) if ch else 0), brl(sum(ch)),
                                             brl(max(ci) if ci else 0)))
    print("U%d max over cuts %s" % (u, brl(grand)))


if __name__ == "__main__":
    fn = {"dedupe": dedupe, "restatements": restatements}[sys.argv[1]]
    for u in (1, 2, 3):
        fn(u)

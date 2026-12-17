#!/usr/bin/env python3
"""Increment 4: the conversation on one real person, with the real model, on a throwaway copy.

  python3 docs/worklog/research/scripts/inc4_chat_check.py [--runs-root .] [--data-root data/openfinance] [--max-calls 15]

Seven messages about U1 at August 2026, two of them follow-ups. At most --max-calls model calls, counted in the shared
budget of the runs root; it does not start with fewer than 20 + --max-calls left. Each reply is printed with masked names
next to the same figures added up here from the ledger rows, without the code that answers questions.
"""
import argparse
import collections
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow.decide import judgment as jd
from cashflow import llm
from cashflow import paths
from cashflow.web import server as ui

CUT = "2026-08"
ASKED = [
    ("education by month", "dentro dos gastos do mes, o que foi mais gasto em educação? tem alguma trend ali? por exemplo, vai ser 5200 p/ proximo ano todo ?"),
    ("restaurants by month", "e em restaurantes?"),
    ("payees of July", "para quem foi mais dinheiro em julho?"),
    ("payees of June", "e em junho?"),
    ("instalments", "até quando vão as parcelas do cartão e quanto ainda falta pagar?"),
    ("none: advice", "vale a pena trocar de escola para economizar?"),
    ("groceries by month and share", "quanto por cento da minha despesa vai para mercado? está subindo?"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-root", default=paths.ROOT, help="the folder that holds storage/ and outputs/")
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--max-calls", type=int, default=15)
    ap.add_argument("--only", nargs="+", type=int, help="numbers of the messages to send, from 1; all by default")
    a = ap.parse_args()
    budget = paths.under(a.runs_root).budget

    def used():
        with open(budget) as f:
            return json.load(f)["calls"]
    start = used()
    if start + a.max_calls > 300 - 20:
        sys.exit("only %d calls left in the budget" % (300 - start))
    with tempfile.TemporaryDirectory() as tmp:
        app = ui.App(paths.under(a.runs_root), a.data_root, ui_root=tmp, client=llm.ClaudeCodeClient(budget), model="claude")
        app.page(1, CUT)
        v = next(x for (u, c), x in app.views.items() if c[:7] == CUT)
        out = [e for e in v.rows if e["direction"] == "out" and e["label"] not in jd.INTERNAL]
        for what, text in [x for i, x in enumerate(ASKED, 1) if not a.only or i in a.only]:
            if used() - start > a.max_calls - 3:
                print("stopped: %d calls used" % (used() - start))
                break
            m = app.chat(1, CUT, text)["chat"][-1]
            print("\n>> %s\n%s%s" % (text, m["status"], ", words by " + m["by"] if "by" in m else ""))
            print(m.get("text") or m.get("reason") or m.get("question"))
            for n in m.get("numbers", ()):
                print("   %s: %s" % (n["name"], n["value"]))
            if m.get("suggest"):
                print("   suggested: " + m["suggest"]["title"])
            print("   rows: %s" % m.get("filter"))
            own = collections.Counter()
            for lab in ("education", "restaurants", "groceries"):
                if what.startswith(lab):
                    for e in out:
                        own[e["month"]] += e["cents"] * (e["label"] == lab)
                    print("   own sum:", {k: c / 100 for k, c in sorted(own.items())}, "of all spending %.1f%%" % (
                        100 * sum(own.values()) / sum(e["cents"] for e in out)))
            for mon, k in (("July", "2026-07"), ("June", "2026-06")):
                if what.endswith(mon):
                    for e in out:
                        own[e["name"]] += e["cents"] * (e["month"] == k)
                    print("   own sum:", [(x, c / 100) for x, c in own.most_common(5)])
            if what == "instalments":
                print("   own sum: %d open, %.2f left" % (len(v.plans), sum((t - i) * e["cents"] for i, t, e in v.plans) / 100))
        print("\ncalls used: %d" % (used() - start))
        for x in app.views.values():
            x.conn.close()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Increment 4: does answering a question move only the rows the question lists? Every open question, on copies, no model.

  python3 docs/research/scripts/inc4_answer_scope.py [--runs-root runs] [--data-root data/openfinance] [--months 2026-04 2026-08]

For U1 to U3 at each month, every payee and direction with open rows (the page asks about the ten largest) is answered on
its own fresh copy. Then every row is compared with the copy before the answer, at that month and at the latest one.
Prints counts only, and exits 1 if a listed row stays open, a settled row changes, or any other row moves at that month.
  mixed     questions about a payee that also has rows with a category, in the same direction
  settled   rows with a category those payees have: none may move
  listed    rows the questions list; moved: rows that changed at that month; wrong: rows in one set and not in the other
  later     rows that also follow the answer at the latest month; settled moved there: rows with a category that changed
"""
import argparse
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "prototype"))
import judgment as jd  # noqa: E402
import ui  # noqa: E402
import ui_data as ud  # noqa: E402
from ledger import build  # noqa: E402


def labels(store, cut):
    ws = ud.as_of(store, cut)
    try:
        build(ws, cut)
        return {e["key"]: e["label"] for e in jd.resolve(ws, cut, None)}
    finally:
        ws.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-root", default=os.path.join(ROOT, "runs"))
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--months", nargs="+", default=["2026-04", "2026-08"])
    a = ap.parse_args()
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        app = ui.App(a.runs_root, a.data_root, ui_root=tmp)
        for n in (1, 2, 3):
            for month in a.months:
                app.page(n, month)
                v = next(x for (u, c), x in app.views.items() if u == n and c[:7] == month)
                disk = sqlite3.connect(app._path(n))
                last = ud.cuts_of(disk)[-1]
                now = {cut: labels(disk, cut) for cut in {v.cut, last}}
                t = dict.fromkeys(("questions", "mixed", "settled", "listed", "moved", "wrong", "later", "settled moved"), 0)
                unk, ppl = ud.asks(v)
                for k, g in unk + ppl:
                    store = sqlite3.connect(":memory:")
                    disk.backup(store)
                    ud.answer(store, v, ud.ref(k), "Outras receitas" if g[0]["direction"] == "in" else "Moradia")
                    listed = {e["key"] for e in g}
                    new = {cut: labels(store, cut) for cut in now}
                    store.close()
                    moved = {x for x, lab in new[v.cut].items() if lab != now[v.cut][x]}
                    after = {x for x, lab in new[last].items() if lab != now[last][x]}
                    rest = [e for e in v.rows if e["party"] == k and e["key"] not in listed]
                    for name, x in (("questions", 1), ("mixed", bool(rest)), ("settled", len(rest)), ("listed", len(listed)),
                                    ("moved", len(moved)), ("wrong", len(moved ^ listed)), ("later", len(after - listed)),
                                    ("settled moved", sum(now[last][x] not in ud.OPEN for x in after))):
                        t[name] += x
                disk.close()
                bad += t["wrong"] + t["settled moved"]
                print("U%d %s |" % (n, month), " | ".join("%s %d" % x for x in t.items()), flush=True)
        for v in app.views.values():
            v.conn.close()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

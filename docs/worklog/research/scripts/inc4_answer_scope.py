#!/usr/bin/env python3
"""Increment 4: does answering a question move only the rows the question lists? Every open question, on copies, no model.

  python3 docs/worklog/research/scripts/inc4_answer_scope.py [--runs-root .] [--data-root data/openfinance] [--months 2026-04 2026-08] [--users 1 2 3]

For U1 to U3 at each month, every payee and direction with open rows (the page asks about the ten largest) is answered on
its own fresh copy. Then every row is compared with the copy before the answer, at that month and at the latest one.
Two more scenarios run on every one of those questions:
  - the model settles the payee after the answer: a decision for each of its decision keys is written to the store with the
    first month's date, as a replay of the main store writes it;
  - the question is first answered at the latest month (as another category), then at the earlier one.
Prints counts only, and exits 1 if a listed row stays open, a settled row changes, or any other row moves at that month.
  mixed     questions about a payee that also has rows with a category, in the same direction
  settled   rows with a category those payees have: none may move
  listed    rows the questions list; moved: rows that changed at that month; wrong: rows in one set and not in the other
  lost      listed rows that do not keep the answer after the late model run, at that month and at the latest
  uncounted listed rows the ledger no longer counts at the latest month (a debit since matched to a card bill)
  unlisted  rows not listed at the earlier month that its answer moves, when a later month's answer had settled them
  later     rows that also follow the answer at the latest month; settled moved there: rows with a category that changed
"""
import argparse
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow import paths
from cashflow.web import server as ui
from cashflow.web import ui_data as ud
from cashflow.ingest.ledger import build


def labels(store, cut):
    ws = ud.as_of(store, cut)
    try:
        build(ws, cut)
        return {e["key"]: e["label"] for e in jd.resolve(ws, cut, None)}
    finally:
        ws.close()


def later_model_run(store, v, listed):
    """Decisions about the listed payee keys that a rule or the model had left open, dated at the first month."""
    first = ud.cuts_of(store)[0]
    for k in sorted({e["dkey"] for e in v.rows if e["key"] in listed}):
        cur = dec.active(store, k, "9999")
        dec.record(store, k, "fx_remittance", "high", "simulated late model run", [], "simulated", first, cur and cur["id"])
    store.commit()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-root", default=paths.ROOT, help="the folder that holds storage/ and outputs/")
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--months", nargs="+", default=["2026-04", "2026-08"])
    ap.add_argument("--users", nargs="+", type=int, default=[1, 2, 3])
    a = ap.parse_args()
    bad = 0
    with tempfile.TemporaryDirectory() as tmp:
        app = ui.App(paths.under(a.runs_root), a.data_root, ui_root=tmp)
        for n in a.users:
            for month in a.months:
                app.page(n, None)
                app.page(n, month)
                v = next(x for (u, c), x in app.views.items() if u == n and c[:7] == month)
                disk = sqlite3.connect(app._path(n))
                last = ud.cuts_of(disk)[-1]
                now = {cut: labels(disk, cut) for cut in {v.cut, last}}
                t = dict.fromkeys(("questions", "mixed", "settled", "listed", "moved", "wrong", "lost", "uncounted", "unlisted", "later", "settled moved"), 0)
                unk, ppl = ud.asks(v)
                for k, g in unk + ppl:
                    store = sqlite3.connect(":memory:")
                    disk.backup(store)
                    assert ud.answer(store, v, ud.ref(k), "Outras receitas" if g[0]["direction"] == "in" else "Moradia")
                    listed = {e["key"] for e in g}
                    new = {cut: labels(store, cut) for cut in now}
                    later_model_run(store, v, listed)
                    late = {cut: labels(store, cut) for cut in now}
                    store.close()
                    lost = sum(x in late[cut] and late[cut][x] != new[v.cut][x] for cut in late for x in listed)
                    unlisted = 0
                    if v.cut != last:
                        store = sqlite3.connect(":memory:")
                        disk.backup(store)
                        end = next(x for (u, c), x in app.views.items() if u == n and c == last)
                        assert ud.answer(store, end, ud.ref(k), "Outras receitas" if g[0]["direction"] == "in" else "Compras")
                        was = labels(store, last)
                        assert ud.answer(store, v, ud.ref(k), "Reembolsos e cashback" if g[0]["direction"] == "in" else "Moradia")
                        then = labels(store, last)
                        store.close()
                        unlisted = sum(then[x] != was[x] for x in then if x not in listed)
                    moved = {x for x, lab in new[v.cut].items() if lab != now[v.cut][x]}
                    after = {x for x, lab in new[last].items() if lab != now[last][x]}
                    rest = [e for e in v.rows if e["party"] == k and e["key"] not in listed]
                    for name, x in (("questions", 1), ("mixed", bool(rest)), ("settled", len(rest)), ("listed", len(listed)),
                                    ("moved", len(moved)), ("wrong", len(moved ^ listed)), ("lost", lost), ("uncounted", sum(x not in now[last] for x in listed)), ("unlisted", unlisted), ("later", len(after - listed)),
                                    ("settled moved", sum(now[last][x] not in ud.OPEN for x in after))):
                        t[name] += x
                disk.close()
                bad += t["wrong"] + t["lost"] + t["unlisted"] + t["settled moved"]
                print("U%d %s |" % (n, month), " | ".join("%s %d" % x for x in t.items()), flush=True)
        for v in app.views.values():
            v.conn.close()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Increment 4: the checks on real data behind the page's build doc. Works on a copy; prints counts and amounts, never a name.

  python3 docs/worklog/research/scripts/inc4_ui_check.py --ui-root <empty dir> [--runs-root .] [--data-root data/openfinance]
      [--model claude]

requests  U1 at 2026-04-30: a correction that names a person, a view and a sentence answer, confirmed; then the rows each
          covers at 2026-03, 2026-04 and 2026-07 after a restart with the model off. --model claude makes 3 real calls;
          by default the replies are fixed here, so the counts can be reproduced for free.
payees    U1 to U3 at the latest cut: payees paid by more than one means, and questions asked per payee and direction. Then one
          answer, given when the payee had been paid by one means only, the open rows it covers once there are more, and the settled ones it leaves.
classes   the part of "Assinaturas e débitos fixos" that comes from a kind of shop, not from a payee.
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow.decide import privacy as pv
from cashflow import paths
from cashflow.web import server as ui
from cashflow.web import ui_data as ud
from cashflow.llm import ClaudeCodeClient


class Fixed:
    """The replies Claude gave to the three requests, computed from the list it is sent."""

    def call(self, tier, system, body):
        b = json.loads(body)
        if "restaurantes" in b["request"]:
            r = {"op": "view", "title": "Gastos com restaurantes por mês", "filter": {"direction": "out", "labels": ["restaurants"]},
                 "group_by": "month", "measure": "sum"}
        else:
            who = [i for i in b["refs"] if i["direction"] == "out" and (i["name"] in b["request"] or len(b["refs"]) == 1)]
            r = {"op": "reclassify", "ref": who[0]["ref"], "label": "housing" if "aluguel" in b["request"] else "education"}
        return {"ok": True, "text": json.dumps(r), "model_id": "fixed", "error": "", "tokens_in": 0, "tokens_out": 0, "cost_usd": 0}


def view(app, n, month):
    page = app.page(n, month)
    return page, app.views[(n, page["cut"])]


def requests(a, client):
    app = ui.App(paths.under(a.runs_root), a.data_root, ui_root=a.ui_root, client=client, model="on")
    page, v = view(app, 1, "2026-04")
    paid = {}
    for e in v.rows:
        if e["label"] == "transfer_person" and e["direction"] == "out":
            paid.setdefault(e["party"], []).append(e)
    rank = sorted(paid, key=lambda k: (-len(paid[k]), -sum(e["cents"] for e in paid[k])))
    raw = dict(v.conn.execute("SELECT key, descriptor FROM ledger_entries"))
    word = next(t for t in pv.unknown_words(pv.tokens(raw[paid[rank[1]][0]["key"]])) if len(t) > 2)
    asked = [q for q in page["questions"]["open"] if q["ref"] == ud.ref(rank[0])][0]
    for name, r in (("named person", app.ask(1, "2026-04", "os pix para %s são aula de música" % word)),
                    ("view", app.ask(1, "2026-04", "quero ver quanto gasto com restaurantes por mês")),
                    ("sentence", app.answer(1, "2026-04", asked["ref"], "é meu aluguel"))):
        assert r["status"] == "proposed", (name, r["status"], r.get("code"))
        again = app.decide(1, r["id"], r["token"], True)
        print(name, "| proposed:", r["rows_total"], "rows |", "previewed again after the change before it, then" if again.get("changed") else "", end=" ")
        if again.get("changed"):
            again = app.decide(1, again["id"], again["token"], True)
        print(again["status"])
    back = ui.App(paths.under(a.runs_root), a.data_root, ui_root=a.ui_root)  # restarted, model off
    for m in ("2026-03", "2026-04", "2026-07"):
        p, _ = view(back, 1, m)
        print(m, "answers", sorted((x["label"], x["rows"]) for x in p["questions"]["answered"]), "views",
              [(len(b["groups"]), b["rows"]) for b in p["requests"]["views"]], "calls", p["requests"]["calls"],
              "US$%.4f" % p["requests"]["usd"])


def payees(a):
    app = ui.App(paths.under(a.runs_root), a.data_root, ui_root=a.ui_root)
    for n in (1, 2, 3):
        page, v = view(app, n, None)
        by = {}
        for e in v.rows:
            if e["label"] in ud.OPEN and not e["dkey"].startswith(("row:", "label:")):
                by.setdefault(e["party"], []).append(e)
        many = {k for k, g in by.items() if len({e["dkey"] for e in g}) > 1}
        refs = [q["ref"] for q in page["questions"]["open"]]
        print("U%d" % n, "open payees and directions:", len(by), "| by more than one means:", len(many), "| questions:", len(refs),
              "| asked twice:", len(refs) - len(set(refs)))
        best = None  # the answer covering most rows of a type first seen later
        for k in many:
            first = {}
            for e in by[k]:
                first[e["dkey"]] = min(first.get(e["dkey"], "9999"), e["month"])
            start, later = min(first.values()), [e for e in by[k] if first[e["dkey"]] > min(first.values())]
            if later and by[k][0]["direction"] == "out" and (not best or len(later) > best[0]):
                best = (len(later), k, start)
        if best:
            _, k, m = best
            app.answer(n, m, ud.ref(k), "Moradia")
            _, v = view(app, n, None)
            g = [e for e in v.rows if e["party"] == k]
            was = {e["key"] for e in by[k]}
            print("   answered in", m, "| open rows at the latest cut:", len(was), "by", len({e["tx_type"] for e in by[k]}),
                  "means, covered:", sum(e["label"] == "housing" for e in g if e["key"] in was), "| rows that had a category:",
                  len(g) - len(was), "changed:", sum(e["label"] == "housing" for e in g if e["key"] not in was))


def classes(a):
    app = ui.App(paths.under(a.runs_root), a.data_root, ui_root=a.ui_root)
    for n in (1, 2, 3):
        s = app.page(n, None)["subscriptions"]
        print("U%d" % n, "monthly total", ud.brl_pt(s["total"]), "| from kinds of shop", ud.brl_pt(s["classes"]), "in",
              sum(i["kind"] for i in s["items"]), "lines")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ui-root", required=True)
    ap.add_argument("--runs-root", default=paths.ROOT, help="the folder that holds storage/ and outputs/")
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--model", choices=("fixed", "claude"), default="fixed")
    args = ap.parse_args()
    if os.path.isdir(args.ui_root) and os.listdir(args.ui_root):
        ap.error("--ui-root must be empty: the checks add answers to it")
    classes(args)
    requests(args, ClaudeCodeClient(paths.under(args.runs_root).budget) if args.model == "claude" else Fixed())
    payees(args)

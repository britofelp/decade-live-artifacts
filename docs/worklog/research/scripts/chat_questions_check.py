#!/usr/bin/env python3
"""The question set of the conversation, with the real model, on a throwaway copy of one person.

  python3 docs/worklog/research/scripts/chat_questions_check.py [--user 1]    # only counts the calls
  python3 docs/worklog/research/scripts/chat_questions_check.py --talk [pt|en] [--yes] [--words]  # help, views, days
  python3 docs/worklog/research/scripts/chat_questions_check.py --yes [--words] [--twins] [--only 1 24 42]

It prints how many model calls the run needs and stops there unless --yes is given. One call plans
each question. --twins asks each question in the other language. --words also makes the calls that word each answer (one more, two at worst).
Each plan is scored twice: the facts the model chose by itself, and those used after the code's own
corrections (intent.py). A question passes if every needed fact, the direction, the category and the
period are right. Calls count in the shared budget of the runs root.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from typing import Any

ROOT = os.path.abspath(__file__)
for _ in range(5):
    ROOT = os.path.dirname(ROOT)
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

from cashflow.chat import conversation
from cashflow.chat import intent
from cashflow import llm
from cashflow.chat import picture
from cashflow import paths
from cashflow.web import server as ui
from chat_questions import QUESTIONS, TALK, came_to, twin

Item = dict[str, Any]


class PlansOnly:
    """The real client for the planning call. Unless asked, a wording call is not sent."""

    def __init__(self, real: Any, words: bool) -> None:
        self.real, self.words = real, words
        self.plans: list[str] = []

    def call(self, tier: str, system: str, body: str) -> Item:
        planning = "facts" not in json.loads(body)
        if not planning and not self.words:
            return dict(NOTHING, ok=False, text="", model_id="none", error="not sent")
        reply: Item = self.real.call(tier, system, body)
        if planning:
            self.plans.append(reply["text"])
        return reply


def facts_of(args: Item) -> set[str]:
    got = set(args.get("facts") or ())
    return got | (set(picture.COSTS) if "costs" in got else set())


def score(item: Item, args: Item) -> list[str]:
    """What is wrong with a plan for a question; empty if it is right."""
    got, bad = facts_of(args), []
    for need in item["needs"]:
        ways = [need] if isinstance(need, str) else need
        if not any(set(picture.COSTS) <= got if w == "costs" else w in got for w in ways):
            bad.append("no " + " or ".join(ways))
    view = args.get("view") or args.get("filter") or {}
    way = "both" if args.get("also") else view.get("direction")
    if item.get("direction") and way != item["direction"]:
        bad.append("direction %s" % way)
    if item.get("labels") and item["labels"] not in view.get("labels", ()):
        bad.append("category %s" % view.get("labels"))
    month = args.get("month") or view.get("from")
    named = intent.named_months(item["text"])
    if named and (not month or int(month[5:]) not in named):
        bad.append("month %s" % month)
    if not item.get("month") and month and not intent.ONE_MONTH.search(intent.fold(item["text"])):
        bad.append("a month nobody named: %s" % month)
    if item.get("cannot") and item["cannot"] not in (args.get("cannot") or ()):
        bad.append("does not say it cannot: " + item["cannot"])
    return bad


def parsed(text: str) -> Item:
    try:
        plan = json.loads(text[text.index("{") : text.rindex("}") + 1])
    except ValueError:
        return {}
    return plan if isinstance(plan, dict) else {}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--runs-root", default=paths.ROOT, help="the folder that holds storage/ and outputs/")
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--user", type=int, default=1)
    ap.add_argument("--cut", default="2026-08")
    ap.add_argument("--only", nargs="+", type=int, help="numbers of the questions, from 1")
    ap.add_argument("--twins", action="store_true", help="each question in the other language")
    ap.add_argument("--talk", choices=["pt", "en"], help="the turns that do not end in an answer")
    ap.add_argument("--words", action="store_true", help="also word each answer with the model")
    ap.add_argument("--limit", type=int, default=300, help="ceiling of the shared budget")
    ap.add_argument("--yes", action="store_true", help="make the calls")
    a = ap.parse_args()
    items = [x for n, x in enumerate(TALK if a.talk else QUESTIONS, 1) if not a.only or n in a.only]
    if a.twins:
        items = [twin(x) for x in items]
    befores = sum(1 for x in items if x.get("after"))
    plans = len(items) + befores
    if a.talk:  # help and views of an answer need no call; a question back needs one more
        asks = sum(1 for x in items if x["want"] == "which_one")
        plans = befores + sum(1 for x in items if x["reply"]) + asks
    print("%d questions, %d of them after another one" % (len(items), befores))
    print("model calls: %d to plan" % plans, end="")
    print(", %d to %d to word the answers" % (plans, 2 * plans) if a.words else ", none to word")
    worst = plans * (3 if a.words else 1)
    budget = paths.under(a.runs_root).budget
    used = 0
    if os.path.exists(budget):
        with open(budget, encoding="utf-8") as f:
            used = json.load(f)["calls"]
    print("shared budget: %d of %d used" % (used, a.limit))
    if not a.yes:
        print("nothing was sent; add --yes to run")
        return
    if used + worst > a.limit:
        sys.exit("not enough calls left for the worst case, %d" % worst)
    with tempfile.TemporaryDirectory() as tmp:
        client = PlansOnly(llm.ClaudeCodeClient(budget, max_calls=a.limit), a.words)
        app = ui.App(paths.under(a.runs_root), a.data_root, ui_root=tmp, client=client, model="claude")
        (run_talk if a.talk else run)(app, client, items, a)
        for v in app.views.values():
            v.conn.close()


def run(app: Any, client: PlansOnly, items: list[Item], a: argparse.Namespace) -> None:
    alone = after = seen = 0
    for item in items:
        app.clear(a.user)
        if "after" in item:
            app.chat(a.user, a.cut, item["after"])
        m = app.chat(a.user, a.cut, item["text"])["chat"][-1]
        store, _ = app._view(app._user(a.user), a.cut)
        last = conversation.turns(store)
        refused = store.execute(
            "SELECT error, reply FROM llm_calls WHERE error LIKE 'rejected: %'"
        ).fetchall()
        store.close()
        plan = parsed(client.plans[-1]) if client.plans else {}
        if item.get("bare"):
            first = second = [] if m["status"] == "no_answer" else ["answered: " + m["status"]]
        elif item.get("advice"):
            ok = m["status"] == "answer" and "não dá conselhos" in m["text"]
            first = (
                [] if plan.get("why") == "advice" or "advice" in plan.get("cannot", ()) else ["no"]
            )
            second = [] if ok else ["advice not declined"]
        else:
            first = score(item, plan)
            second = score(item, last[-1]["args"]) if m["status"] == "answer" else [m["status"]]
        alone, after = alone + (not first), after + (not second)
        print("\n%s %s" % ("ok  " if not second else "MISS", item["text"]))
        print("     model: %s" % ("; ".join(first) or "right"))
        print("     after the code: %s" % ("; ".join(second) or "right"))
        print("     counted: %s" % m.get("filter"))
        if a.words:
            for why, text in refused[seen:]:
                print("     %s\n       in: %s" % (why, " ".join(text.split())))
            print("     %s: %s" % (m.get("by"), m.get("text") or m.get("reason")))
        seen = len(refused)
    n = len(items)
    print(
        "\nright facts: %d of %d by the model alone, %d of %d after the code" % (alone, n, after, n)
    )


def run_talk(app: Any, client: PlansOnly, items: list[Item], a: argparse.Namespace) -> None:
    right = 0
    for item in items:
        app.clear(a.user)
        if item["after"]:
            before = next(x for x in QUESTIONS if x["text"] == item["after"])
            before = before["text"] if a.talk == "pt" else twin(before)["text"]
            m = app.chat(a.user, a.cut, before)["chat"][-1]
            print("\n     before: %s\n     %s" % (before, m.get("text") or m.get("reason")))
        m = app.chat(a.user, a.cut, item[a.talk])["chat"][-1]
        right += came_to(m) == item["want"]
        print("\n%s %s" % ("ok  " if came_to(m) == item["want"] else "MISS", item[a.talk]))
        show(m)
        if m["status"] == "which_one":
            first = m["candidates"][0]
            print("     picked: %s" % first["name"])
            show(app.chat(a.user, a.cut, None, m["n"], first["choice"])["chat"][-1])
    print("\nas wanted: %d of %d" % (right, len(items)))


def show(m: Item) -> None:
    print("     " + came_to(m))
    for k in ("by", "question", "intro", "text", "reason", "next", "more", "filter", "limits"):
        if m.get(k):
            print("     %s: %s" % (k, m[k]))
    if m.get("candidates"):
        print("     choices: %s" % "; ".join(c["name"] for c in m["candidates"]))
    if m.get("examples"):
        print("     examples: %s" % " | ".join(m["examples"]))


NOTHING = {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}

if __name__ == "__main__":
    main()

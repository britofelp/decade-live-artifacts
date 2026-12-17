"""One invented person: an export to build row by row, months to run, and the page to ask and correct on.

Everything goes through what a person uses: the command line (cashflow.cli.main) and the page's own calls (App). Claude is
played by Claude below, which answers from what the test wrote and keeps every request it gets.
"""

import json
import os
import shutil
from unittest import mock

from cashflow import llm, paths
from cashflow.web import server
from tests.helpers.builders import quiet_main

USER = 7


class Claude(llm.Client):
    """Sorts payees by `labels` (else `other`; money in is always other_income), and turns a request on the page into `plan`."""

    def __init__(self, labels=None, other="services"):
        super().__init__()
        self.labels, self.other = dict(labels or {}), other
        self.plan = None  # an operation, or a function of the request that gives one
        self.sorted, self.requests, self.calls = [], [], 0

    def _send(self, model, system, body):
        self.calls += 1
        if "[" in body and '"descriptor"' in body:
            items = json.loads(body[body.index("[") :])
            self.sorted += [i["descriptor"] for i in items]
            text = json.dumps(
                {
                    "items": [
                        {
                            "i": i["i"],
                            "label": self._label(i),
                            "confidence": "high",
                            "reason": "invented",
                        }
                        for i in items
                    ]
                }
            )
        elif "refs" not in json.loads(body):  # the facts of an answer, to put into words
            text = "Here is the answer."  # no figure, so the product writes its own sentence
        else:
            self.requests.append(json.loads(body))
            text = json.dumps(self.plan(self.requests[-1]) if callable(self.plan) else self.plan)
        return {
            "ok": True,
            "text": text,
            "model_id": "fake-" + model,
            "tokens_in": 10,
            "tokens_out": 5,
            "cost_usd": 0.01,
            "tokens_new": 10,
            "tokens_cache_write": 0,
            "tokens_cache_read": 0,
        }

    def _label(self, item):
        other = self.other if item["direction"] == "out" else "other_income"
        return next((v for k, v in self.labels.items() if k in item["descriptor"]), other)


def ref(request, name, direction="out"):
    """The code the request gives a payee, found by the start of the name it shows."""
    return next(
        i["ref"]
        for i in request["refs"]
        if i["direction"] == direction and i["name"].lower().startswith(name.lower())
    )


class Person:
    def __init__(self, root, claude=None):
        self.root, self.export = str(root), os.path.join(str(root), "export")
        os.makedirs(self.export)
        self.claude = claude or Claude()
        self.account, self.card = [], []
        self.folders = paths.under(self.root)
        self._app = None

    # ---- what the bank holds
    def pix(self, day, who, amount, direction="DEBITO", doc=None, kind="PIX"):
        self.account.append(
            {
                "transactionId": "a-%d" % len(self.account),
                "transactionName": who,
                "type": kind,
                "creditDebitType": direction,
                "transactionDateTime": day + "T12:00:00Z",
                "transactionAmount": {"amount": amount, "currency": "BRL"},
                "partieCnpjCpf": doc,
                "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
            }
        )
        return "a-%d" % (len(self.account) - 1)

    def buy(self, day, shop, amount, mcc):
        self.card.append(
            {
                "transactionId": "c-%d" % len(self.card),
                "transactionName": shop,
                "transactionType": "PAGAMENTO",
                "creditDebitType": "DEBITO",
                "transactionDateTime": day + "T12:00:00Z",
                "billPostDate": day,
                "payeeMCC": mcc,
                "amount": {"amount": amount, "currency": "BRL"},
                "brazilianAmount": {"amount": amount, "currency": "BRL"},
            }
        )

    # ---- runs
    def run(self, cut, *options):
        """Run one month, as `python3 -m cashflow --user 7 --cut <cut>` -> its line in ledger.jsonl."""
        for name, rows in (
            ("accounts", [{"id": "A", "transactions": self.account}]),
            ("credit_cards", [{"id": "K", "transactions": self.card, "bills": []}]),
        ):
            with open(os.path.join(self.export, name + ".json"), "w", encoding="utf-8") as f:
                json.dump(rows, f)
        argv = [
            "--user",
            str(USER),
            "--export-dir",
            self.export,
            "--runs-root",
            self.root,
            "--model",
            "fake:" + self._replies(),
        ]
        with mock.patch.object(llm.FakeClient, "_send", lambda _, *a: self.claude._send(*a)):
            code, out = quiet_main(argv + ["--cut", cut, *options])
        assert code == 0, out
        with open(os.path.join(self.folders.output(USER), "ledger.jsonl"), encoding="utf-8") as f:
            return json.loads(f.read().splitlines()[-1])

    def _replies(self):
        path = os.path.join(self.root, "unused.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"default": "unknown"}, f)
        return path

    def file(self, cut, name):
        with open(os.path.join(self.folders.output(USER), "cut-" + cut, name), "rb") as f:
            return f.read()

    def labels(self, cut):
        """{row id: category} at that month."""
        return {
            r["row"].rsplit("|", 1)[1]: r["label"]
            for r in json.loads(self.file(cut, "analysis.json"))["rows"]
        }

    # ---- the page
    @property
    def app(self):
        if self._app is None:
            self._app = server.App(
                self.folders,
                os.path.join(self.root, "no-data"),
                self.export,
                client=self.claude,
                model="fake",
            )
        return self._app

    def say(self, cut, text, plan):
        """Type a request on the page; plan is what Claude makes of it -> the page's reply."""
        self.claude.plan = plan
        return self.app.chat(USER, cut, text)["chat"][-1]

    def correct(self, cut, text, plan):
        """Type a correction and confirm the preview."""
        reply = self.say(cut, text, plan)
        assert reply["status"] == "proposed", reply
        assert self.app.decide(USER, reply["id"], reply["token"], True)["status"] == "confirmed"

    def figure(self, cut, scope, month):
        """Cents of a figure, checked against the rows it opens to."""
        d = self.app.detail(USER, cut, scope, month)
        assert sum(r["cents"] for r in d["rows"]) == d["cents"]
        return d["cents"]

    def close(self):
        for v in self._app.views.values() if self._app else ():
            v.conn.close()
        shutil.rmtree(self.root)

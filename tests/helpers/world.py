"""The invented person most tests use: an export, the fake model's replies, and the command line run over them."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from unittest import mock

import pytest

from cashflow import llm
from cashflow.analyse import oneoff
from cashflow.paths import under
from tests.helpers.builders import FIX, quiet_main

REPLIES = os.path.join(FIX, "model_replies.json")
CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]
CPF, CNPJ = "11122233344", "11222333000144"
PERSON = "ZEFERINO QUIMBY"  # invented
MEI = "MARIA WOBBLESON"  # invented sole trader: a company id behind a person's name


def acc(tid, day, name, amount="100.00", typ="PIX", direction="DEBITO", cp=None):
    return {
        "transactionId": tid,
        "transactionName": name,
        "type": typ,
        "creditDebitType": direction,
        "transactionDateTime": day + "T00:00:00Z",
        "transactionAmount": {"amount": amount, "currency": "BRL"},
        "partieCnpjCpf": cp,
        "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
    }


def card(tid, day, name, mcc, amount="50.00"):
    return {
        "transactionId": tid,
        "transactionName": name,
        "transactionType": "PAGAMENTO",
        "creditDebitType": "DEBITO",
        "transactionDateTime": day + "T00:00:00Z",
        "billPostDate": day,
        "payeeMCC": mcc,
        "amount": {"amount": amount, "currency": "BRL"},
        "brazilianAmount": {"amount": amount, "currency": "BRL"},
    }


def export():
    tx = []
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [
            acc("rent-%d" % n, m + "-05", "Pix enviado %s %s" % (PERSON, CPF), "1500.00", cp=CPF),
            acc("gift-%d" % n, m + "-09", "Pix enviado " + PERSON, "80.00", cp=CPF),
            acc("shop-%d" % n, m + "-10", "Pix enviado ZORBLAT PAGAMENTOS LTDA", cp=CNPJ),
            acc("bare-%d" % n, m + "-11", "Pix", "20.00"),
        ]
    tx += [
        acc("mei-0", "2026-01-12", "Pix enviado %s 99988877766" % MEI, cp="99888777000166"),
        acc("low-0", "2026-01-13", "Pix enviado FLIMFLAM SERVICOS LTDA", cp="22333444000155"),
        acc("low-1", "2026-01-14", "Pix enviado GNARL SOLUCOES LTDA", cp="33444555000166"),
        acc(
            "tax-0",
            "2026-01-15",
            "Pagamento IPTU PREFEITURA",
            "1200.01",
            "OUTROS",
            cp="44555666000177",
        ),
        acc("new-2", "2026-03-15", "Pix enviado QUUXMART COMERCIO LTDA", cp="55666777000188"),
        acc("off-a", "2026-02-20", "Pix enviado ZORBLAT PAGAMENTOS LTDA", "333.00", cp=CNPJ),
        acc(
            "off-b",
            "2026-02-21",
            "Pix recebido ZORBLAT PAGAMENTOS LTDA",
            "333.00",
            direction="CREDITO",
            cp=CNPJ,
        ),
    ]
    cards = [card("vet-%d" % n, c[:7] + "-08", "Saude", "742") for n, c in enumerate(CUTS)]
    cards += [
        card("pet-1", "2026-02-09", "PETZ", "5995"),
        card("mk-1", "2026-02-09", "Mercado", "5411"),
    ]
    return tx, cards


class World:
    """One synthetic person (user 7) with an export and a runs folder under root, driven through the command line. Every
    prompt the fake model gets is kept in prompts. The env fixture (conftest.py) builds it and cleans it up."""

    fetched = None  # the day the bank was asked, as its responses say; none: the export has no day

    def build(self, root):
        self.root, self.prompts, self.opened = str(root), [], []
        self.dir = os.path.join(self.root, "export")
        os.makedirs(self.dir)
        tx, cards = export()
        account = {"id": "A", "transactions": tx}
        if self.fetched:
            account["balances"] = {"meta": {"requestDateTime": self.fetched + "T15:00:00Z"}}
        self.write("accounts", [account])
        self.write("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])
        return self

    def write(self, name, data):
        with open(os.path.join(self.dir, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def recording(self):
        """A patch, to start and stop: the fake model answers as usual and the prompt is kept."""
        real = llm.FakeClient._send
        return mock.patch.object(
            llm.FakeClient,
            "_send",
            lambda s, m, sy, p: (self.prompts.append((m, p)), real(s, m, sy, p))[1],
        )

    def main(self, *a, model="fake:" + REPLIES):
        return quiet_main(
            ["--user", "7", "--export-dir", self.dir, "--runs-root", self.root, "--model", model]
            + list(a)
        )

    def cut(self, c, **kw):
        rc, out = self.main("--cut", c, **kw)
        assert rc == 0, out
        return self.analysis(c)

    def analysis(self, c):
        with open(
            os.path.join(under(self.root).output(7), "cut-" + c, "analysis.json"), encoding="utf-8"
        ) as f:
            return json.load(f)

    def label(self, an, tid):
        return [r for r in an["rows"] if r["row"].endswith("|" + tid)][0]["label"]

    def html(self, c):
        with open(
            os.path.join(under(self.root).output(7), "cut-" + c, "index.html"), encoding="utf-8"
        ) as f:
            return f.read()

    def db(self):
        c = sqlite3.connect(under(self.root).work(7))
        self.opened.append(c)
        return c

    def close(self):
        for c in self.opened:
            c.close()


class Env(World):
    """The same world for test classes: a new one for
    each test, with what addCleanup was given run after it, last one first."""

    @pytest.fixture(autouse=True)
    def _each_test(self):
        self.setUp()
        yield
        self.tearDown()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.build(self.tmp.name)
        patcher = self.recording()
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.close)
        self.addCleanup(oneoff.load_user, None)  # the CLI loaded this export's holder and dates

    def addCleanup(self, f, *args):  # a class may call it before this setUp
        self.cleanups = getattr(self, "cleanups", []) + [(f, args)]

    def tearDown(self):
        self.tmp.cleanup()
        while self.cleanups:
            f, args = self.cleanups.pop()
            f(*args)

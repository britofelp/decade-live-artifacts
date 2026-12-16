"""The conversation on the page, over an export with tuition and food, with a fake model for both calls."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from unittest import mock

from tests.helpers import page_world as tu
import pytest
from tests.helpers import world as tj
from tests.helpers.world import CUTS, card

PLAIN = tj.export
FEES = ("900.00", "5200.00", "5300.00", "5250.00", "5210.00")


def export():
    """Tuition every month, about equal from the second on, and food that varies; each month has a row on its last day."""
    tx, cards = PLAIN()
    cards.append(card("start", "2026-01-01", "Mercado", "5411", "10.00"))
    for n, c in enumerate(CUTS):
        cards += [
            card("edu-%d" % n, c, "COLEGIO ZUMBRELA", "8211", FEES[n]),
            card("eat-%d" % n, c[:7] + "-03", "Restaurante", "5812", "%d.00" % (100 * (n + 1))),
        ]
    return tx, cards


ASK = {
    "op": "ask",
    "filter": {"direction": "out", "labels": ["education"]},
    "facts": ["by_month", "average", "stability", "projection"],
}
GOOD = (
    "Em maio de 2026 foram R$ 5.210,00. Se o nível recente continuar, 12 meses somam R$ 62.880,00."
)


class Two:
    """Fake Claude for both calls: plan is the reply to a request, words the replies to the facts, in order."""

    def __init__(self):
        self.plan, self.words, self.bodies, self.facts, self.systems = ASK, [GOOD], [], [], []

    def call(self, tier, system, body):
        b = json.loads(body)
        if "facts" in b:
            self.facts.append(b)
            text = self.words[min(len(self.facts), len(self.words)) - 1]
        else:
            self.bodies.append(b)
            self.systems.append(system)
            text = json.dumps(self.plan(b) if callable(self.plan) else self.plan)
        return {
            "ok": True,
            "text": text,
            "model_id": "fake",
            "error": "",
            "tokens_in": 10,
            "tokens_out": 5,
            "cost_usd": 0.01,
        }


class Chat(tu.Ui):
    def setUp(self):
        p = mock.patch.object(tj, "export", export)
        p.start()
        self.addCleanup(p.stop)
        super().setUp()
        self.claude = self.app.client = Two()
        self.app.model = "fake"

    def say(self, text, cut=CUTS[4]):
        return self.app.chat(7, cut, text)["chat"][-1]

    def thread(self, app=None, cut=CUTS[4]):
        return (app or self.app).page(7, cut)["chat"]

    def stored(self, sql):
        with closing(sqlite3.connect(self.app._path(7))) as c:
            return c.execute(sql).fetchall()

    def number(self, m, start):
        return [x["value"].replace(" ", " ") for x in m["numbers"] if x["name"].startswith(start)]


@pytest.fixture
def chat():
    """The page's app over the synthetic export, with a fake model for both calls."""
    c = Chat()
    c.setUp()
    c.claude.words = ["Os números estão abaixo."]
    yield c
    c.tearDown()

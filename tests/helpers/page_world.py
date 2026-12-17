"""That person behind the page's server: the app itself, and a server with no data."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from contextlib import closing

from cashflow.analyse import oneoff
from cashflow.decide import privacy as pv
from cashflow.paths import under
from cashflow.web import server as ui
from tests.helpers.world import CUTS, Env


class Ui(Env):
    ran = CUTS  # cuts the main store holds when the page is first opened

    def setUp(self):
        super().setUp()
        for c in self.ran:
            self.cut(c)
        self.store = under(self.tmp.name).work(7)
        with closing(sqlite3.connect(self.store)) as c:
            assert not c.execute("SELECT COUNT(*) FROM corrections").fetchone()[0]
        self.before = self.sha()
        self.asked = len(self.prompts)
        self.app = ui.App(under(self.tmp.name), "/nonexistent", self.dir)
        self.addCleanup(lambda: [v.conn.close() for v in self.app.views.values()])
        self.addCleanup(pv.load_holder, None)
        self.addCleanup(oneoff.load_user, None)

    def sha(self):
        with open(self.store, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    def question(self, cut, person=False):
        return [q for q in self.app.page(7, cut)["questions"]["open"] if q["person"] == person][0]


class Asker:
    """Fake Claude: the reply is computed from the body it was sent; every body is kept."""

    def __init__(self, reply=None):
        self.reply, self.bodies, self.hold, self.asked = reply, [], None, threading.Event()

    def call(self, tier, system, body):
        self.bodies.append(body)
        self.asked.set()
        if self.hold:
            self.hold.wait(20)
        r = self.reply(json.loads(body)) if callable(self.reply) else self.reply
        return {
            "ok": True,
            "text": json.dumps(r),
            "model_id": "fake",
            "error": "",
            "tokens_in": 10,
            "tokens_out": 5,
            "cost_usd": 0.01,
        }

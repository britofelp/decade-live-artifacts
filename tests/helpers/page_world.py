"""That person behind the page's server: the app itself, and a server with no data."""

from __future__ import annotations

import hashlib
import http.client
import json
import sqlite3
import threading
from contextlib import closing

import pytest
from tests.helpers.world import CUTS, Env

from cashflow.decide import privacy as pv
from cashflow.paths import under
from cashflow.web import server as ui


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


@pytest.fixture
def ask(tmp_path):
    """ask(method, path, body, **headers) -> (status, text, headers); the server has no data."""
    app = ui.App(under(str(tmp_path / "runs")), str(tmp_path / "data"))
    srv = ui.serve(app, 0)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.005})
    thread.start()

    def call(method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
        sent = {"Host": "127.0.0.1:%d" % port}
        if method == "POST":
            sent.update(
                {"Origin": "http://127.0.0.1:%d" % port, "Content-Type": "application/json"}
            )
        sent.update({k.replace("_", "-"): v for k, v in headers.items()})
        c.request(method, path, json.dumps(body) if body is not None else None, sent)
        r = c.getresponse()
        out = r.status, r.read().decode("utf-8"), dict(r.getheaders())
        c.close()
        return out

    call.app, call.root = app, tmp_path
    yield call
    srv.shutdown()
    thread.join()
    srv.server_close()

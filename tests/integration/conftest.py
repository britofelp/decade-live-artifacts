"""Shared by the integration tests: a running server, the conversation, and the three users, their months run from an empty store, and their pages over a copy of the committed stores."""

import http.client
import json
import os
import shutil
import sqlite3
import threading
from unittest import mock

import pytest
from bank import ROOT

from cashflow import paths
from cashflow.web import server
from tests.helpers import conversation, question_page
from tests.helpers.builders import quiet_main


@pytest.fixture(scope="session", params=[1, 2, 3], ids=["U1", "U2", "U3"])
def user(request):
    return request.param


@pytest.fixture(scope="session")
def ledger(user, tmp_path_factory):
    """The newest ledger.json, after all 13 months are synced and counted from nothing. No model: it does not count money."""
    root = str(tmp_path_factory.mktemp("ledger"))
    code, out = quiet_main(["--user", str(user), "--all-cuts", "--runs-root", root])
    assert code == 0, out
    with open(
        os.path.join(paths.under(root).output(user), "cut-2026-08-31", "ledger.json"),
        encoding="utf-8",
    ) as f:
        return json.load(f)


@pytest.fixture(scope="session")
def stores(tmp_path_factory):
    """A copy of storage/main/, so nothing a test does reaches the committed stores."""
    root = tmp_path_factory.mktemp("stores")
    shutil.copytree(os.path.join(ROOT, "storage", "main"), str(root / "storage" / "main"))
    return paths.under(str(root))


@pytest.fixture(scope="session")
def app(stores):
    app = server.App(stores, os.path.join(ROOT, "data", "openfinance"))
    yield app
    for v in app.views.values():
        v.conn.close()


@pytest.fixture
def ask(tmp_path):
    """ask(method, path, body, **headers) -> (status, text, headers); the server has no data."""
    app = server.App(paths.under(str(tmp_path / "runs")), str(tmp_path / "data"))
    srv = server.serve(app, 0)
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


@pytest.fixture
def new_chat():
    """A page of its own for one test: an invented export, and a fake model for both calls."""
    c = conversation.Chat()
    c.setUp()
    c.claude.words = ["Os números estão abaixo."]
    yield c
    c.tearDown()


@pytest.fixture
def conn():
    conn = sqlite3.connect(":memory:")
    yield conn
    conn.close()


@pytest.fixture(scope="module")
def talk():
    """The page of the question set, one for the whole file."""
    with mock.patch.object(conversation, "export", question_page.export):
        c = conversation.Chat()
        c.setUp()
    yield c
    c.tearDown()


@pytest.fixture
def chat(talk):
    """That page, its conversation emptied."""
    talk.app.clear(7)
    talk.claude.__init__()
    talk.claude.words = ["Os números estão abaixo."]
    return talk

"""The three users: their months run from an empty store, and their pages over a copy of the committed stores."""
import json
import os
import shutil

import pytest
from bank import ROOT
from tests.helpers.builders import quiet_main

from cashflow import paths
from cashflow.web import server


@pytest.fixture(scope="session", params=[1, 2, 3], ids=["U1", "U2", "U3"])
def user(request):
    return request.param


@pytest.fixture(scope="session")
def ledger(user, tmp_path_factory):
    """The newest ledger.json, after all 13 months are synced and counted from nothing. No model: it does not count money."""
    root = str(tmp_path_factory.mktemp("ledger"))
    code, out = quiet_main(["--user", str(user), "--all-cuts", "--runs-root", root])
    assert code == 0, out
    with open(os.path.join(paths.under(root).output(user), "cut-2026-08-31", "ledger.json"), encoding="utf-8") as f:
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

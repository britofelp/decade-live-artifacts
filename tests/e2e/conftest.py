"""A real browser in front of the real server. Without Chrome these tests are skipped here, and fail in CI."""

import os
import shutil
import threading

import browser
import pytest

from cashflow import paths
from cashflow.web import server
from tests.helpers.person import Claude, Person

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]


@pytest.fixture
def page(tmp_path):
    chrome = browser.find()
    if not chrome:
        why = "no Chrome found: install it, or set CHROME to its path"
        if os.environ.get("CI"):
            pytest.fail(why + ". In CI the pages must be tested, not skipped.")
        pytest.skip(why)
    p = browser.Page(chrome, tmp_path / "chrome")
    try:
        p.width(1280)
        yield p
    finally:
        p.close()
    assert not p.errors, "the page threw: %s" % p.errors


def serving(app):
    srv = server.serve(app, 0)
    thread = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.005})
    thread.start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()
    srv.server_close()
    thread.join()
    for v in app.views.values():
        v.conn.close()


@pytest.fixture
def person(tmp_path):
    """Four months of an invented person, all run."""
    p = Person(tmp_path / "person", Claude({"zorblat": "shopping"}))
    for n, c in enumerate(CUTS):
        m = c[:7]
        p.pix(
            m + "-01",
            "Salario ACME LTDA",
            "5000.00",
            "CREDITO",
            "66777888000199",
            "FOLHA_PAGAMENTO",
        )
        p.pix(m + "-05", "Pix enviado Zeferino Quimby", "1500.00", doc="11122233344")
        p.pix(m + "-06", "Pix enviado ZORBLAT LTDA", "%d.00" % (200 + n), doc="11222333000144")
        p.buy(c, "Restaurante", "60.00", "5812")
    for c in CUTS:
        p.run(c)
    return p


@pytest.fixture
def site(person):
    """The address of a server over that person, with the fake Claude on."""
    yield from serving(person.app)


@pytest.fixture
def real_site(tmp_path):
    """The address of a server over a copy of the three committed stores, with the model off: what a fresh clone shows."""
    shutil.copytree(os.path.join(ROOT, "storage", "main"), str(tmp_path / "storage" / "main"))
    yield from serving(
        server.App(paths.under(str(tmp_path)), os.path.join(ROOT, "data", "openfinance"))
    )

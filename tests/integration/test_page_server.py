"""The three pages and how they hand over: addresses, headers, routing of a typed message.

The server here has no store and no export: the opening and the exploration must work without them.
"""

import json
import re

import pytest
from tests.helpers.page_world import ask  # noqa: F401 - fixtures


@pytest.mark.parametrize("path", ["/", "/app", "/explore"])
def test_each_page_is_served_locked_down_and_asks_nothing_outside(ask, path):
    status, html, headers = ask("GET", path)
    assert status == 200
    policy = headers["Content-Security-Policy"]
    assert "default-src 'none'" in policy and "connect-src 'self'" in policy
    nonce = re.search(r"script-src 'nonce-([^']+)'", policy).group(1)
    assert "{{nonce}}" not in html and html.count('nonce="%s"' % nonce) >= 4
    assert not [
        u for u in re.findall(r"[a-z]+://[^\s\"'`]+", html) if "www.w3.org/2000/svg" not in u
    ]
    assert "innerHTML" not in html


@pytest.mark.parametrize(
    "path, ctype",
    [("/page.css", "text/css"), ("/page.js", "text/javascript"), ("/texts.js", "text/javascript")],
)
def test_shared_files_have_the_same_host_check(ask, path, ctype):
    status, _, headers = ask("GET", path)
    assert status == 200 and headers["Content-Type"].startswith(ctype)
    assert ask("GET", path, Host="evil.example")[0] == 403


@pytest.mark.parametrize(
    "path", ["/ui.html", "/ui.py", "/engine_results.json", "/page.css/../ui.py"]
)
def test_no_other_file_is_served(ask, path):
    assert ask("GET", path)[0] == 404


@pytest.mark.parametrize(
    "old, new",
    [
        ("/?u=1&m=2026-04", "/app?u=1&m=2026-04"),
        ("/?u=2", "/app?u=2"),
        ("/?m=2026-04&u=3&x=secret", "/app?u=3&m=2026-04"),
        ("/?u=1&m=2026-04%0d%0aSet-Cookie:a=b", "/app?u=1"),
    ],
)
def test_old_links_forward_to_the_product(ask, old, new):
    status, _, headers = ask("GET", old)
    assert (status, headers["Location"]) == (302, new)
    assert "Set-Cookie" not in headers


@pytest.mark.parametrize("path", ["/", "/?text=quanto+gastei", "/?u=evil"])
def test_the_opening_stays_put_without_a_user_or_month(ask, path):
    assert ask("GET", path)[0] == 200


def test_the_opening_and_the_exploration_work_with_no_database_and_make_none(ask):
    assert json.loads(ask("GET", "/api/home")[1]) == {"users": [1, 2, 3], "model": "none"}
    data = json.loads(ask("GET", "/api/explore")[1])
    assert data["results"]["engines"]["ours"]["U1"]["2026-04-30"]["status"] == "measured"
    assert not data["live"]["on"]
    assert list(ask.root.iterdir()) == []


def test_without_a_model_the_live_test_is_refused_and_says_so(ask):
    live = json.loads(ask("GET", "/api/explore")[1])["live"]
    assert not live["on"] and live["why"] == "live.off.model"
    for path, body in (
        ("/api/live/estimate", {"case": "c01-relabel-a-payee", "engine": "ours"}),
        ("/api/live/run", {"token": "x"}),
    ):
        code, said = ask("POST", path, body)[:2]
        assert code == 422 and "--model claude" in json.loads(said)["error"]


def test_the_exploration_never_opens_a_store(ask, monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("a database was opened")

    monkeypatch.setattr("sqlite3.connect", refuse)
    assert ask("GET", "/api/explore")[0] == 200


def test_a_typed_message_is_routed_by_post_only(ask):
    body = {"text": "quanto gastei com mercado?"}
    assert json.loads(ask("POST", "/api/route", body)[1])["to"] == "app"
    assert ask("GET", "/api/route?text=quanto")[0] == 404
    assert ask("POST", "/api/route", body, Origin="http://evil.example")[0] == 403
    assert ask("POST", "/api/route", {"text": ["x"]})[0] == 400
    assert ask("POST", "/api/route", {"text": "  "})[0] == 422


def test_live_test_addresses_take_only_what_they_name(ask):
    assert (
        ask("POST", "/api/live/estimate", {"case": "a", "engine": "ours"})[0] == 422
    )  # switched off
    assert ask("POST", "/api/live/run", {"token": "x"})[0] == 422
    extra = {"case": "a", "engine": "ours", "code": "import os"}
    assert ask("POST", "/api/live/estimate", extra)[0] == 400
    assert ask("POST", "/api/live/run", {"token": "x"}, Origin="http://evil.example")[0] == 403

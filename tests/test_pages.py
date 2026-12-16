"""The three pages and how they hand over: addresses, headers, routing of a typed message.

The server here has no store and no export: the opening and the exploration must work without them.
"""

import http.client
import json
import os
import re
import sys
import threading

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]

import explore  # noqa: E402
from paths import under  # noqa: E402
import ui  # noqa: E402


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


def test_the_pages_never_put_typed_text_in_an_address():
    with open(os.path.join(os.path.dirname(HERE), "home.html"), encoding="utf-8") as f:
        home = f.read()
    jumps = re.findall(r"location\.(?:assign|href)[^;]*;", home)
    assert jumps == [
        'location.assign("/app?u=" + n);',
        'location.assign("/explore" + (section ? "#" + section : ""));',
    ]


def test_live_test_addresses_take_only_what_they_name(ask):
    assert (
        ask("POST", "/api/live/estimate", {"case": "a", "engine": "ours"})[0] == 422
    )  # switched off
    assert ask("POST", "/api/live/run", {"token": "x"})[0] == 422
    extra = {"case": "a", "engine": "ours", "code": "import os"}
    assert ask("POST", "/api/live/estimate", extra)[0] == 400
    assert ask("POST", "/api/live/run", {"token": "x"}, Origin="http://evil.example")[0] == 403


@pytest.mark.parametrize(
    "text, to, section",
    [
        ("quanto gastei com mercado em julho?", "app", None),
        ("qual a minha taxa de poupança?", "app", None),
        ("quanto custou o aluguel", "app", None),
        ("How much did I spend on groceries", "app", None),
        ("quanto custa cada motor?", "explore", "found"),
        ("o custo", "explore", "found"),
        ("qual é mais estável?", "explore", "measures"),
        ("benchmark", "explore", "benchmark"),
        ("quero ver os motores", "explore", "engines"),
        ("compare as abordagens", "explore", "engines"),
        ("onde o motor de vocês perde?", "explore", "breaks"),
        ("quais os limites", "explore", "limits"),
        ("posso rodar um teste ao vivo", "explore", "live-test"),
        ("explorar", "explore", None),
        ("a IA erra meus gastos?", "which", None),
        ("quanto foi?", "which", None),
        ("oi", "which", None),
    ],
)
def test_where_a_message_goes(text, to, section):
    got = explore.route(text)
    assert (got["to"], got["section"]) == (to, section)


@pytest.mark.parametrize(
    "text, user, asks",
    [
        ("U2", 2, False),
        ("2", 2, False),
        ("usuário 3: quanto recebi?", 3, True),
        ("quero ver a análise do usuário 2", 2, False),
        ("usar a análise", None, False),
        ("quanto recebi?", None, True),
    ],
)
def test_the_user_is_read_from_the_message_and_only_a_question_is_asked(text, user, asks):
    got = explore.route(text)
    assert (got["to"], got["user"], got["ask"]) == ("app", user, asks)


def test_a_greeting_is_not_kept_as_a_question():
    assert not explore.route("Olá!")["ask"]
    assert explore.route("quanto foi?")["ask"]


def test_every_link_into_the_exploration_has_a_place_to_land():
    with open(os.path.join(os.path.dirname(explore.__file__), "explore.html")) as f:
        page = f.read()
    places = set(re.findall(r'(?:id: |section\(|fold\()"([a-z-]+)"', page))
    asked = set(json.loads(re.search(r'(\["found", "requests", "loses".*?\])\.map', page).group(1)))
    assert asked | {name for name, _ in explore.TOPICS} <= places

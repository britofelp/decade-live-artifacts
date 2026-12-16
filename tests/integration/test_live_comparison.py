"""The live test over the benchmark's own cases and engines, with its stand-in model. No real call."""

import http.client
import json
import os
import threading
import time

import pytest

from cashflow import llm
from cashflow.engines import engines, live
from cashflow.paths import under
from cashflow.web import explore
from cashflow.web import server as ui

ONE = "c01-relabel-a-payee"
REQUEST = {"case": ONE, "engine": "ours"}


def spend(tmp_path, calls=0, cost=0.0):
    used = {"calls": calls, "cost_usd": cost, "tokens_in": 0, "tokens_out": 0}
    (tmp_path / "budget.json").write_text(json.dumps(used))


def model(tmp_path, **faults):
    path = tmp_path / "fake.json"
    path.write_text(json.dumps(faults))
    return "fake:%s" % path


def made(tmp_path, cases):
    """With the real client and a budget of its own; the child uses the stand-in model."""
    client, folder = (
        llm.ClaudeCodeClient(str(tmp_path / "budget.json")),
        str(tmp_path / "live"),
    )
    return explore.LiveTest(client, "claude", threading.Lock(), folder, cases)


def test_only_small_invented_cases_are_listed():
    ids = {c["id"] for c in live.BenchmarkCases("fake:good").listing()}
    assert {ONE, "b06-messy-pending-posts-later"} <= ids
    every = [explore.read(os.path.join(live.CASES, f)) for f in os.listdir(live.CASES)]
    assert ids and not ids & {c["id"] for c in every if c["part"] == "provided"}
    assert all(len(c["steps"]) <= 5 for c in every if c["id"] in ids)


@pytest.mark.parametrize("engine", engines.ENGINES)
def test_every_listed_case_has_an_estimate(engine):
    cases = live.BenchmarkCases("fake:good")
    for c in cases.listing():
        got = cases.estimate(c["id"], engine)
        assert got["calls"] == 2 * got["usual_calls"]
        assert (engine == "rules_only") == (got["calls"] == 0)
        assert got["cost_usd"] >= got["usual_cost_usd"]


@pytest.mark.parametrize("engine", engines.ENGINES)
def test_one_case_is_run_scored_and_kept_apart(tmp_path, engine):
    before = {p: os.path.getmtime(p) for p in files(live.RESULTS)}
    test = made(tmp_path, live.BenchmarkCases("fake:good"))
    record = test.run(test.estimate(ONE, engine)["token"])
    r = record["result"]
    assert r["status"] == "ok" and record["official"] is False
    assert r["checks"][0]["measures"]["requests"]["asked_of_engine"] == 1
    first = r["checks"][0]["lines"][0]
    assert first["expected"] == ["done"] and first["given"] in ("done", "partly", "refused", "asked")
    assert len(list((tmp_path / "live").iterdir())) == 1
    assert {p: os.path.getmtime(p) for p in files(live.RESULTS)} == before


def files(root):
    return [os.path.join(d, f) for d, _, names in os.walk(root) for f in names]


def test_counted_events_are_shown_beside_what_was_expected(tmp_path):
    test = made(tmp_path, live.BenchmarkCases("fake:good"))
    token = test.estimate("b06-messy-pending-posts-later", "rules_only")["token"]
    lines = [x for c in test.run(token)["result"]["checks"] for x in c["lines"]]
    assert [x["expected"] for x in lines] == [0, 0, 48800, 32000]
    assert [x["given"] for x in lines] == [0, 0, 48800, 32000]


@pytest.mark.parametrize("fault", [{"outage_at": 1}, {"timeouts": [1, 2]}, {"unusable": [1, 2]}])
def test_a_model_error_is_said_and_saved_and_the_next_test_can_start(tmp_path, fault):
    test = made(tmp_path, live.BenchmarkCases(model(tmp_path, **fault)))
    r = test.run(test.estimate(ONE, "ai_code")["token"])["result"]
    assert r["status"] != "ok" and r["why"]
    assert r["checks"][0]["lines"] == []
    assert r["checks"][0]["measures"] != {"requests": {"done": 0}}
    assert not test.busy.locked()
    assert len(list((tmp_path / "live").iterdir())) == 1


def test_a_run_stops_at_its_own_ceiling(tmp_path, monkeypatch):
    cases = live.BenchmarkCases("fake:good")
    usual = cases.estimate(ONE, "regenerate")
    monkeypatch.setattr(cases, "estimate", lambda *a: dict(usual, calls=1))
    r = cases.run(ONE, "regenerate", None)
    assert r["status"] == "not_run" and "limit" in r["why"] and r["used"]["calls"] == 1


def test_a_run_that_takes_too_long_is_stopped(tmp_path):
    cases = live.BenchmarkCases("fake:good", minutes=0.0001)
    assert cases.run(ONE, "ours", None)["why"] == "took too long"


def test_the_shared_limit_stops_it_before_and_after_the_estimate(tmp_path):
    spend(tmp_path, calls=1199)
    test = made(tmp_path, live.BenchmarkCases("fake:good"))
    with pytest.raises(explore.Refused, match="live.error.limit"):
        test.estimate(ONE, "ours")
    spend(tmp_path)
    token = test.estimate(ONE, "ours")["token"]
    spend(tmp_path, cost=11.999)  # spent by something else meanwhile
    with pytest.raises(explore.Refused, match="live.error.limit"):
        test.run(token)
    assert not (tmp_path / "live").exists() and not test.busy.locked()


def test_without_a_saved_run_there_is_no_estimate_and_no_test(tmp_path):
    test = made(tmp_path, live.BenchmarkCases("fake:good", results=str(tmp_path)))
    with pytest.raises(explore.Refused, match="live.error.estimates"):
        test.estimate(ONE, "ours")


# ------------------------------------------------------------ over HTTP
@pytest.fixture
def page(tmp_path):
    app = ui.App(under(str(tmp_path)), str(tmp_path), client=object(), model="fake")
    srv = ui.serve(app, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    app.port = srv.server_address[1]
    yield app
    srv.shutdown()
    srv.server_close()


def post(app, path, body, read=True, **headers):
    c = http.client.HTTPConnection("127.0.0.1", app.port, timeout=60)
    own = {"Content-Type": "application/json", "Origin": "http://127.0.0.1:%d" % app.port}
    c.request("POST", path, json.dumps(body), dict(own, **headers))
    if not read:
        c.sock.close()
        return c.close()
    r = c.getresponse()
    return r.status, json.loads(r.read())


def test_text_code_and_other_origins_are_refused(page):
    for body in (dict(REQUEST, text="x"), dict(REQUEST, code="import os"), {"case": ONE}):
        assert post(page, "/api/live/estimate", body)[0] == 400
    assert post(page, "/api/live/estimate", REQUEST, Origin="http://evil.example")[0] == 403
    assert post(page, "/api/live/estimate", REQUEST, Host="evil.example")[0] == 403
    for other in ({"case": "../x", "engine": "ours"}, {"case": ONE, "engine": "fakes"}):
        assert post(page, "/api/live/estimate", other)[0] == 422
    assert post(page, "/api/live/run", {"token": "guess"})[0] == 422


def test_a_closed_tab_loses_nothing_and_frees_the_model(page, capfd):
    token = post(page, "/api/live/estimate", REQUEST)[1]["token"]
    post(page, "/api/live/run", {"token": token}, read=False)
    until, folder = time.time() + 60, os.path.join(page.folders.outputs, "live")
    while time.time() < until and not (os.path.isdir(folder) and os.listdir(folder)):
        time.sleep(0.05)
    assert len(os.listdir(folder)) == 1
    while time.time() < until and page.asking.locked():
        time.sleep(0.05)
    again = post(page, "/api/live/estimate", REQUEST)
    assert again[0] == 200
    assert post(page, "/api/live/run", {"token": again[1]["token"]})[1]["result"]["status"] == "ok"
    assert "Traceback" not in capfd.readouterr().err


def test_the_page_opens_with_the_real_client_and_shows_what_is_left(tmp_path):
    spend(tmp_path, calls=825, cost=6.0)
    client = llm.ClaudeCodeClient(str(tmp_path / "budget.json"))
    app = ui.App(under(str(tmp_path)), str(tmp_path), client=client, model="claude")
    status = app.live.status()
    assert status["on"] and status["left"] == {"calls": 375, "cost_usd": 6.0}
    assert app.live.cases.model == "claude" and app.live.cases.budget == client.budget_path

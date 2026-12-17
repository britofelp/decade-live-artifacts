"""The live test's limits: which cases it lists, their estimates, and the shared budget."""

from __future__ import annotations

import json
import os
import threading

import pytest

from cashflow import llm
from cashflow.engines import compare, live
from cashflow.paths import under
from cashflow.web import explore
from cashflow.web import server as ui

ONE = "c01-relabel-a-payee"


def spend(tmp_path, calls=0, cost=0.0):
    used = {"calls": calls, "cost_usd": cost, "tokens_in": 0, "tokens_out": 0}
    (tmp_path / "budget.json").write_text(json.dumps(used))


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


@pytest.mark.parametrize("engine", compare.ENGINES)
def test_every_listed_case_has_an_estimate(engine):
    cases = live.BenchmarkCases("fake:good")
    for c in cases.listing():
        got = cases.estimate(c["id"], engine)
        assert got["calls"] == 2 * got["usual_calls"]
        assert (engine == "rules_only") == (got["calls"] == 0)
        assert got["cost_usd"] >= got["usual_cost_usd"]


def test_the_shared_limit_stops_it_before_and_after_the_estimate(tmp_path):
    spend(tmp_path, calls=4299)
    test = made(tmp_path, live.BenchmarkCases("fake:good"))
    with pytest.raises(explore.Refused, match="live.error.limit"):
        test.estimate(ONE, "ours")
    spend(tmp_path)
    token = test.estimate(ONE, "ours")["token"]
    spend(tmp_path, cost=14.999)  # spent by something else meanwhile
    with pytest.raises(explore.Refused, match="live.error.limit"):
        test.run(token)
    assert not (tmp_path / "live").exists() and not test.busy.locked()


def test_without_a_saved_run_there_is_no_estimate_and_no_test(tmp_path):
    test = made(tmp_path, live.BenchmarkCases("fake:good", results=str(tmp_path)))
    with pytest.raises(explore.Refused, match="live.error.estimates"):
        test.estimate(ONE, "ours")


def test_the_page_opens_with_the_real_client_and_shows_what_is_left(tmp_path):
    spend(tmp_path, calls=825, cost=6.0)
    client = llm.ClaudeCodeClient(str(tmp_path / "budget.json"))
    app = ui.App(under(str(tmp_path)), str(tmp_path), client=client, model="claude")
    status = app.live.status()
    assert status["on"] and status["left"] == {"calls": 3475, "cost_usd": 9.0}
    assert app.live.cases.model == "claude" and app.live.cases.budget == client.budget_path

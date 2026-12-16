"""The five real adapters, with no model or a fake one. No test here looks at a case's answer."""

from __future__ import annotations

import json
import os
import shutil
from typing import Any

import pytest
from benchmark import adapters, paid, run
from benchmark.adapters import _ai, _shared
from benchmark.contract import RULES, LimitReached, Step, problems
from benchmark.data import export_for

ENGINES = ("regenerate", "ai_code", "resolve_once", "rules_only", "ours")
CENTS = {"unit": "cents", "keys": "one per month so far, as YYYY-MM"}


def told(
    tmp_path: Any, do: str = "first_run", cut: str = "2026-01-31", user: str = "easy", **more: Any
) -> Step:
    work = tmp_path / "step" / "work"
    work.mkdir(parents=True, exist_ok=True)
    return Step(
        **{
            "do": do,
            "cut": cut,
            "export_dir": export_for(user),
            "workdir": str(work),
            "run": 1,
            "model": "fake:good",
            **more,
        }
    )


def plan(tmp_path: Any, **what: Any) -> str:
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(what))
    return "fake:" + str(path)


@pytest.mark.parametrize("name", ENGINES)
def test_three_months_and_a_request_keep_to_the_contract_and_the_same_rows(
    name: str, tmp_path: Any
) -> None:
    engine, outputs = adapters.load(name), []
    for do, cut in (
        ("first_run", "2026-01-31"),
        ("new_month", "2026-02-28"),
        ("request", "2026-02-28"),
        ("new_month", "2026-03-31"),
    ):
        step = told(tmp_path, do, cut)
        if do == "request":
            step.request_id, step.text, step.answer_shape = "r1", "quanto gastei por mês?", CENTS
        outputs.append(engine.step(step))
        assert problems(outputs[-1], do) == []
        moved = tmp_path / "elsewhere"  # the folder may be copied to another path between steps
        shutil.copytree(tmp_path / "step" / "work", moved)
        shutil.rmtree(tmp_path / "step")
        shutil.copytree(moved, tmp_path / "step" / "work")
        shutil.rmtree(moved)
    rules = adapters.load("rules_only")
    other = rules.step(told(tmp_path / "rules", "first_run", "2026-03-31"))
    facts = [
        {(r["id"], r["month"], r["direction"], r["cents"]) for r in o["rows"]}
        for o in (outputs[-1], other)
    ]
    assert facts[0] == facts[1]
    assert outputs[-1]["totals"] == other["totals"]
    assert outputs[2]["request"]["outcome"] == "refused"


def test_what_an_engine_cannot_give_is_none_and_not_filled_in(tmp_path: Any) -> None:
    traces = {n: adapters.load(n).step(told(tmp_path / n))["trace"] for n in ENGINES}
    assert traces["regenerate"] is None and traces["ai_code"] is None
    assert all(traces[n] for n in ("resolve_once", "rules_only", "ours"))


def test_without_a_model_the_ai_engines_are_not_run_and_the_rest_answer(tmp_path: Any) -> None:
    for name in ENGINES:
        step = told(tmp_path / name, model="none")
        if name in ("regenerate", "ai_code"):
            with pytest.raises(LimitReached, match="the model is off"):
                adapters.load(name).step(step)
        else:
            assert adapters.load(name).step(step)["usage"]["calls"] == 0


def test_both_ai_engines_get_the_same_rules_categories_and_model(tmp_path: Any) -> None:
    for name in ("regenerate", "ai_code"):
        engine = adapters.load(name)
        seen: list[Any] = []
        step = told(tmp_path / name)
        engine.inner, engine.model = _shared.client("fake:good"), step.model
        send = engine.inner.call
        engine.inner.call = lambda *a, send=send, seen=seen: seen.append(a) or send(*a)
        engine.step(step)
        model, system, _ = seen[0]
        assert model == _ai.DEFAULT_MODEL and RULES in system and "billPostDate" in system
        assert all("- %s (" % c in system for c in _shared.CATEGORIES)
        assert engine.tier(told(tmp_path / name, model="claude:haiku")) == "haiku"


def test_names_in_a_request_are_masked_before_an_ai_engine_stores_or_sends_them(
    tmp_path: Any,
) -> None:
    engine = adapters.load("regenerate")
    engine.step(told(tmp_path))
    engine.step(
        told(tmp_path, "request", request_id="r1", text="o pix para Zuleide Quaresma é aluguel")
    )
    memory = (tmp_path / "step" / "work" / "requests.json").read_text()
    assert "Zuleide" not in memory and "Quaresma" not in memory


def test_everyday_words_reach_the_ai_engines_as_typed(tmp_path: Any) -> None:
    engine = adapters.load("regenerate")
    engine.step(told(tmp_path))
    text = "Resumindo: a limpeza do carro, em quatro fatias, é serviço"
    engine.step(told(tmp_path, "request", request_id="r1", text=text))
    memory = json.loads((tmp_path / "step" / "work" / "requests.json").read_text())
    assert memory[0]["text"] == text


def row(key: str = "acc|a|1", cents: int = 100) -> dict[str, Any]:
    return {
        "key": key,
        "dkey": "id:x",
        "date": "2026-01-05",
        "month": "2026-01",
        "direction": "out",
        "cents": cents,
    }


def shown(**more: Any) -> dict[str, Any]:
    return {
        "labels": {"acc|a|1": "housing"},
        "month_totals": {"2026-01": {"in": 0, "out": 100}},
        "tables": {},
        "not_done": [],
        **more,
    }


def test_an_engines_numbers_pass_unrepaired_and_its_changes_move_the_row(tmp_path: Any) -> None:
    from benchmark.adapters.regenerate import changes

    raw = {"row_changes": [["K1", "2026-01-05", 1.00, {"2026-01": 0.5, "2026-02": 0.5}]]}
    moved = changes(raw, {"K1": "id:x"}, [row()])
    wrong = shown(month_totals={"2026-01": {"in": 0, "out": 77}})
    got = adapters.load("regenerate").translate(
        told(tmp_path), [row()], _ai.Answer(wrong, raw, moved), []
    )
    assert got["totals"][1]["cents"] == 77
    assert [(r["month"], r["cents"]) for r in got["rows"]] == [("2026-01", 50), ("2026-02", 50)]
    with pytest.raises(ValueError, match="not in the data"):
        changes(raw, {"K1": "id:other"}, [row()])


def test_a_made_up_category_is_said_to_be_unknown_and_noted(tmp_path: Any) -> None:
    answer = _ai.Answer(shown(labels={"acc|a|1": "boat"}), {}, {})
    got = adapters.load("ai_code").translate(told(tmp_path), [row()], answer, [])
    assert got["rows"][0]["category"] == "unknown" and "boat" in got["notes"][0]


@pytest.mark.parametrize(
    "raw, not_done, outcome",
    [
        ({"request_outcomes": {"1": {"outcome": "asked", "message": "qual?"}}}, [], "asked"),
        ({}, ["1: cannot"], "refused"),
        ({}, ["12: cannot"], "done"),
        ({}, [], "done"),
    ],
)
def test_the_outcome_is_the_engines_own_word(raw: Any, not_done: list[str], outcome: str) -> None:
    assert _ai.said(_ai.Answer(shown(not_done=not_done), raw, {}), "1")["outcome"] == outcome


def test_a_figure_is_keyed_as_asked_and_never_completed() -> None:
    months = {"id": "r1", "shape": CENTS}
    table = {"2026-01": {"value": 5}, "2026-02": {"a": 1, "b": 2}, "total": {"value": 8}}
    assert _ai.figure(months, table) == {"request_id": "r1", "values": {"2026-01": 5}}
    ratio = {"id": "r1", "shape": {"unit": "ratio, 0 to 1", "keys": "total"}}
    assert _ai.figure(ratio, {"total": {"value": 1234}}) == {
        "request_id": "r1",
        "values": {"total": 0.1234},
    }
    assert _ai.figure(months, {}) is None


def test_a_loan_payment_gets_the_contracts_id() -> None:
    assert _shared.row_id("rel|loans|C1|P|3|2026-01-10|99.00") == "rel|C1|2026-01-10"
    assert _shared.row_id("card|c|t") == "card|c|t"


# ------------------------------------------------------------------------------------ paid replies
def go(
    engine: str, out: Any, model: str, *more: str, case: str = "b01-easy-four-months"
) -> tuple[dict[str, Any], Any]:
    run.main(
        [
            "--engine",
            engine,
            "--case",
            case,
            "--runs",
            "1",
            "--model",
            model,
            "--out",
            str(out),
            *more,
        ]
    )
    base = next((out / engine).iterdir())
    return json.loads((base / "summary.json").read_text()), base


def replies(base: Any) -> list[dict[str, Any]]:
    return [json.loads(p.read_text()) for p in sorted(base.glob("run-1/steps/*/calls/*.json"))]


def test_a_limit_inside_a_step_keeps_what_was_paid_and_the_next_command_goes_on(
    tmp_path: Any,
) -> None:
    whole, base = go("ours", tmp_path / "whole", "fake:good")
    asked = len(replies(base))
    assert asked >= 2  # January alone needs two calls: both models
    first, base = go("ours", tmp_path / "cut", "fake:good", "--max-calls", "1")
    assert first["not_run"] and len(replies(base)) == 1
    then, base = go("ours", tmp_path / "cut", "fake:good")
    assert not then["not_run"] and len(replies(base)) == asked  # nothing was asked twice
    for summary in (whole, then):
        for do in summary["usage"]["1"].values():
            del do["seconds"]
    assert whole == then


def test_a_cost_limit_stops_before_the_call_that_may_pass_it(tmp_path: Any) -> None:
    summary, base = go("ai_code", tmp_path, "fake:good", "--max-cost", "0.005")
    assert "cost limit" in summary["not_run"][0][1] and replies(base) == []


def test_a_crash_after_paying_keeps_the_reply(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    from benchmark.adapters import regenerate

    good = regenerate.ENGINE.translate

    def stopped(*a: Any) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(regenerate.ENGINE, "translate", stopped)
    with pytest.raises(KeyboardInterrupt):
        go("regenerate", tmp_path, "fake:good")
    monkeypatch.setattr(regenerate.ENGINE, "translate", good)
    summary, base = go("regenerate", tmp_path, "fake:good")
    assert not summary["not_run"] and len(replies(base)) == 4  # four months, four calls


def test_a_timeout_is_counted_apart_and_never_paid_again(tmp_path: Any, capsys: Any) -> None:
    model = plan(tmp_path, timeouts=[1])
    summary, base = go("regenerate", tmp_path, model)
    used = summary["usage"]["1"]["first_run"]
    assert used["calls"] == 2 and "1 of them timed out" in capsys.readouterr().out
    step = next(
        json.loads(p.read_text())
        for p in base.glob("run-1/steps/*/step.json")
        if json.loads(p.read_text())["do"] == "first_run"
    )
    assert step["output"]["usage"]["timeouts"] == step["output"]["usage"]["without_cost"] == 1
    go("regenerate", tmp_path, model, "--redo")
    assert len(replies(base)) == 5


def test_when_the_model_cannot_be_reached_nothing_is_scored(tmp_path: Any) -> None:
    summary, base = go("ours", tmp_path, plan(tmp_path, outage_at=2))
    assert "could not be reached" in summary["not_run"][0][1] and not summary["errors"]
    assert [r["error"] for r in replies(base)] == ["", "no answer"]
    (tmp_path / "plan.json").write_text("{}")
    assert not go("ours", tmp_path, "fake:" + str(tmp_path / "plan.json"))[0]["not_run"]


def test_two_unusable_replies_are_a_failure_and_still_count_towards_the_limit(
    tmp_path: Any, capsys: Any
) -> None:
    summary, base = go("regenerate", tmp_path, plan(tmp_path, unusable=[1, 2]))
    assert "no complete analysis" in summary["errors"][0][1]
    assert len(replies(base)) == 2 and "2 model calls" in capsys.readouterr().out


def test_a_call_cut_off_half_way_is_on_record(tmp_path: Any) -> None:
    class Dies:
        def call(self, *a: str) -> None:
            raise KeyboardInterrupt

    client = paid.PaidCalls(str(tmp_path), Dies(), None, None)
    with pytest.raises(KeyboardInterrupt):
        client.call("haiku", "s", "p")
    assert paid.total(paid.records(str(tmp_path)))["without_cost"] == 1


def test_the_shared_budget_stops_the_run_without_a_trace(tmp_path: Any) -> None:
    from cashflow import llm

    budget = tmp_path / "budget.json"
    budget.write_text(json.dumps({"calls": 7, "cost_usd": 0.0, "tokens_in": 0, "tokens_out": 0}))
    client = paid.PaidCalls(
        str(tmp_path / "calls"), llm.ClaudeCodeClient(str(budget), max_calls=7), None, None
    )
    with pytest.raises(LimitReached, match="shared budget"):
        client.call("haiku", "s", "p")
    assert paid.records(str(tmp_path / "calls")) == []


def test_a_real_run_needs_the_shared_budget_file(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    monkeypatch.setenv(_shared.BUDGET, os.path.join(str(tmp_path), "absent.json"))
    with pytest.raises(SystemExit, match="no shared budget file"):
        _shared.client("claude")


@pytest.mark.parametrize("name", ["regenerate", "ai_code", "resolve_once", "ours"])
def test_an_unusable_reply_to_a_request_is_asked_once_more(name: str, tmp_path: Any) -> None:
    engine = adapters.load(name)
    engine.step(told(tmp_path))
    asks = {"do": "request", "request_id": "r1", "text": "Mostre o total de mercado por mês"}
    before = len(paid.records(str(tmp_path / "step" / "calls")))
    engine.step(told(tmp_path, **asks, model=plan(tmp_path, unusable=[1])))
    asked = [r["sha256"] for r in paid.records(str(tmp_path / "step" / "calls"))[before:]]
    assert len(asked) == 2


def test_every_paid_result_names_the_commit_it_ran_on(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    monkeypatch.setattr(run, "frozen_code", lambda: "abc")
    monkeypatch.setattr(_shared, "client", lambda model: _shared.FakeModel("good"))
    args = ["--engine", "ours", "--case", "b02-easy-same-input", "--model", "claude"]
    run.main([*args, "--only-run", "2", "--out", str(tmp_path)])
    folder = tmp_path / "ours" / "claude"
    assert [p.name for p in folder.glob("run-*")] == ["run-2"]
    for path in (folder / "run-2").glob("*/*.json"):
        assert json.loads(path.read_text())["code"] == ["abc"]
    for path in (folder / "run-2").glob("steps/*/step.json"):
        assert json.loads(path.read_text())["code"] == "abc"


def test_the_ai_engines_are_not_told_that_a_request_starts_on_the_day_it_was_given() -> None:
    from cashflow.engines import engines

    asked = [{"id": "1", "given": "2026-02-28", "text": "Mude isto"}]
    assert engines.request_text(asked) == (
        "\n\nRequests from the person, in the order given, all still in force:\n"
        "1. (given on 2026-02-28) Mude isto"
    )

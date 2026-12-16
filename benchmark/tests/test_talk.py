"""The conversation runner and its engines, on fakes: no model is ever asked."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import pytest
from benchmark import data
from benchmark.conversations import cases
from benchmark.conversations.contract import problems
from benchmark.paid import LimitReached
from benchmark.talk import ai, ours, pages, pipeline, run
from benchmark.talk.base import FAILED, NOT_SUPPORTED, Capped, amounts
from benchmark.talk.fake import CODE, REPLY, FakeTalk

JUNE, JULY = "2026-06-30", "2026-07-31"


class Scripted(FakeTalk):
    """Gives these replies in order, then the fake's own."""

    def __init__(self, *replies: Any) -> None:
        super().__init__()
        self.replies, self.prompts = list(replies), []

    def _send(self, model: str, system: str, prompt: str) -> Any:
        self.prompts.append(prompt)
        got = super()._send(model, system, prompt)
        if self.replies:
            got["text"] = self.replies.pop(0)
        return got


def settings(**more: Any) -> argparse.Namespace:
    base = {"engines": list(run.ENGINES), "runs": 1, "workers": 1, "model": "fake"}
    return argparse.Namespace(**{**base, "max_calls": 10**4, "max_cost": 100.0, "main": "", **more})


@pytest.fixture(scope="session")
def stores(tmp_path_factory: pytest.TempPathFactory) -> str:
    folder = str(tmp_path_factory.mktemp("talk") / "stores")
    some = [c for c in run.blind() if c.user == "casa"][:1]
    run.prepare(settings(stores=folder), some)
    return folder


def talk(engine: Any, folder: Path, *turns: tuple[Any, ...]) -> list[Any]:
    """turns: (do, text, today, conversation)"""
    told = [dict(zip(("do", "text", "today", "conversation"), t), user="casa") for t in turns]
    return run.play(engine, run.Blind("x", told, "casa", turns[0][2]), str(folder), 1)


@pytest.mark.parametrize("engine", list(run.ENGINES))
def test_every_case_runs_dry(engine: str, stores: str, tmp_path: Path) -> None:
    played = 0
    for case in run.blind():
        try:
            for t in case.turns:
                cases.export_dir(t["user"])
        except data.DataMissing:
            continue
        if any(not os.path.exists(os.path.join(stores, t["user"])) for t in case.turns):
            continue
        replies = run.play(
            run.ENGINES[engine](stores, FakeTalk()), case, str(tmp_path / case.id), 1
        )
        assert len(replies) == len(case.turns)
        for r, t in zip(replies, case.turns):
            assert r["outcome"] in (NOT_SUPPORTED, FAILED) or problems(r, t["do"]) == []
        played += 1
    assert played


def test_the_engines_are_told_nothing_of_the_answers() -> None:
    assert all(
        set(t) == {"do", "user", "today", "conversation", "text"}
        for c in run.blind()
        for t in c.turns
    )


def test_ours_previews_confirms_and_keeps_it_in_a_later_month(stores: str, tmp_path: Path) -> None:
    change = json.dumps({"op": "reclassify", "ref": "K1", "label": "housing"})
    engine = ours.ENGINE(stores, Scripted(change))
    first, done, moved, later = talk(
        engine,
        tmp_path,
        ("say", "Os pagamentos no supermercado são moradia", JUNE, 1),
        ("confirm", "", JUNE, 1),
        ("month", "", JULY, 1),
        ("say", "Quanto gastei em junho?", JULY, 2),
    )
    assert first["outcome"] == "preview", first["text"]
    assert first["rows_changed"]
    assert done["outcome"] == moved["outcome"] == "done"
    assert done["usage"]["calls"] == 0
    assert later["outcome"] == "answer"
    assert later["figures"][0]["rows"]
    assert later["page"]["cut"] == JULY


def test_confirming_nothing_is_no_usable_reply(stores: str, tmp_path: Path) -> None:
    for make in (ours.ENGINE, ai.Regenerate, ai.AiCode):
        got = talk(make(stores, FakeTalk()), tmp_path / make.name, ("confirm", "", JUNE, 1))
        assert got[0]["outcome"] == FAILED


def test_regenerate_is_told_what_was_said_and_confirmed(stores: str, tmp_path: Path) -> None:
    preview = dict(REPLY, outcome="preview", text="P1 becomes housing.", rows_changed=["P1"])
    model = Scripted(json.dumps(preview))
    got = talk(
        ai.Regenerate(stores, model),
        tmp_path,
        ("say", "Muda isso para moradia", JUNE, 1),
        ("confirm", "", JUNE, 1),
        ("say", "Quanto gastei?", JUNE, 1),
        ("say", "Quanto gastei?", JUNE, 2),
    )
    assert got[0]["rows_changed"]
    assert "Conversation so far" in model.prompts[1]
    assert "P1 becomes housing." in model.prompts[2]  # a change holds in a new conversation
    assert "Conversation so far" not in model.prompts[2]
    assert [r["usage"]["calls"] for r in got] == [1, 0, 1, 1]  # it never uses an answer again


def test_a_function_is_used_again_for_the_same_question_only(stores: str, tmp_path: Path) -> None:
    got = talk(
        ai.AiCode(stores, FakeTalk()),
        tmp_path,
        ("say", "Quanto gastei?", JUNE, 1),
        ("say", "quanto gastei", JUNE, 2),
        ("say", "Qual foi o meu gasto?", JUNE, 2),
        ("month", "", JULY, 2),
        ("say", "Quanto gastei?", JULY, 2),
    )
    assert [r["usage"]["calls"] for r in got] == [1, 0, 1, 0, 0]
    assert got[4]["reused"]
    assert got[4]["figures"][0]["cents"] > got[0]["figures"][0]["cents"]  # run on the new rows


def test_a_function_that_leans_on_the_conversation_is_not_kept(stores: str, tmp_path: Path) -> None:
    model = Scripted(CODE.replace("alone: yes", "alone: no"))
    turns = [("say", "E em abril?", JUNE, 1)] * 2
    assert [r["usage"]["calls"] for r in talk(ai.AiCode(stores, model), tmp_path, *turns)] == [1, 1]


def test_generated_code_cannot_leave_the_sandbox(stores: str, tmp_path: Path) -> None:
    bad = "```python\nimport os\ndef answer(data):\n    return os.environ\n```"
    got = talk(ai.AiCode(stores, Scripted(bad, bad)), tmp_path, ("say", "Quanto gastei?", JUNE, 1))
    assert got[0]["outcome"] == FAILED
    assert got[0]["usage"]["calls"] == 2  # one retry, like the other engines


def test_one_category_per_payee_takes_that_change_only(stores: str, tmp_path: Path) -> None:
    move = json.dumps({"op": "reclassify", "ref": "K1", "label": "housing"})
    view = json.dumps(
        {
            "op": "view",
            "title": "t",
            "filter": {"direction": "out"},
            "group_by": "month",
            "measure": "sum",
        }
    )
    got = talk(
        pipeline.ResolveOnce(stores, Scripted(move, view)),
        tmp_path,
        ("say", "Quanto gastei?", JUNE, 1),
        ("say", "Muda isso para moradia", JUNE, 1),
        ("confirm", "", JUNE, 1),
        ("month", "", JULY, 1),
        ("say", "Quero uma tabela por mês", JULY, 1),
    )
    said = [r["outcome"] for r in got]
    assert said == [NOT_SUPPORTED, "preview", "done", "done", NOT_SUPPORTED]
    assert got[0]["usage"]["calls"] == 0
    assert got[1]["rows_changed"]


def test_an_outage_is_never_scored_and_the_case_goes_on_later(stores: str, tmp_path: Path) -> None:
    turns = [("say", "Quanto gastei?", JUNE, 1), ("say", "E em abril?", JUNE, 1)]
    with pytest.raises(LimitReached):
        talk(ai.Regenerate(stores, FakeTalk({"outage_at": 2})), tmp_path, *turns)
    model = FakeTalk()
    got = talk(ai.Regenerate(stores, model), tmp_path, *turns)
    assert model.made == 1  # the first answer is replayed
    assert [r["usage"]["calls"] for r in got] == [1, 1]


def test_a_campaign_stops_at_its_limit_and_goes_on(stores: str, tmp_path: Path) -> None:
    some = [c for c in run.blind() if c.user == "casa"][:2]
    a = settings(stores=stores, max_calls=3)
    assert run.campaign(a, some, str(tmp_path / "x"), "fake")[0]["stopped"]
    spent = json.loads((tmp_path / "x" / "budget.json").read_text())
    assert spent["calls"] == 3
    with pytest.raises(SystemExit, match="max_calls"):
        run.campaign(settings(stores=stores), some, str(tmp_path / "x"), "fake")
    with pytest.raises(SystemExit, match="code"):
        run.campaign(a, some, str(tmp_path / "x"), "other")
    a = settings(stores=stores, runs=2)
    assert run.campaign(a, some, str(tmp_path / "y"), "fake")[0] == {"done": 20, "stopped": None}
    assert run.campaign(a, some, str(tmp_path / "y"), "fake")[0]["done"] == 0


def test_the_campaign_limit_holds_before_the_shared_one(tmp_path: Path) -> None:
    inner = FakeTalk()
    capped = Capped(str(tmp_path / "b.json"), 1, 1.0, inner)
    system = ai.REGENERATE
    assert capped.call("haiku", system, "x")["ok"]
    with pytest.raises(Exception, match="budget"):
        capped.call("haiku", system, "x")
    assert inner.made == 1


def test_the_pages_keep_what_is_not_supported_apart(stores: str, tmp_path: Path) -> None:
    folder = str(tmp_path / "z")
    some = [c for c in run.blind() if c.user == "casa"]
    run.campaign(settings(stores=stores), some, folder, "fake")

    def judge(case: Any, replies: list[Any]) -> list[bool | None]:
        return [False for _ in replies]

    written = pages.write_all(folder, cases.load_all(), judge)
    assert len(written) == 5
    c = pages.Campaign(folder, cases.load_all(), judge)
    for prop in cases.PROPERTIES:
        assert c.agreement("rules_only", prop) == "-"
        assert c.costs("rules_only", prop) == ([], [])
        for kind in cases.KINDS:
            assert c.correct("rules_only", prop, kind).startswith("-")
    assert "not supported" in Path(written[0]).read_text()


def test_amounts_are_read_in_both_languages() -> None:
    assert amounts("de R$ 1.234,56 para R$ 1,234.56, -R$ 10 e R$ 7.") == [
        123456,
        123456,
        -1000,
        700,
    ]

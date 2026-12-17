"""The conversation runner and its engines, on fakes: no model is ever asked."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

import pytest
from benchmark import data
from benchmark.conversations import cases, fakes
from benchmark.conversations.contract import NO_REPLY, NOT_SUPPORTED, Turn, problems
from benchmark.paid import LimitReached
from benchmark.talk import ai, ours, pages, pipeline, run
from benchmark.talk.base import Capped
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
    base = {
        "engines": list(run.ENGINES),
        "do": "run",
        "runs": 1,
        "more": None,
        "more_runs": 0,
        "workers": 1,
        "model": "fake",
    }
    return argparse.Namespace(**{**base, "max_calls": 10**4, "max_cost": 100.0, "main": "", **more})


@pytest.fixture(scope="session")
def stores(tmp_path_factory: pytest.TempPathFactory) -> str:
    folder = str(tmp_path_factory.mktemp("talk") / "stores")
    some = [c for c in run.blind() if {t["user"] for t in c.turns} == {"casa"}][:1]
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
            assert problems(r, t["do"]) == []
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
        assert got[0]["outcome"] == NO_REPLY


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
    assert "THE PERSON HAS CONFIRMED IT" in model.prompts[2]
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


def test_a_function_that_leans_on_the_conversation_needs_the_same_one(
    stores: str, tmp_path: Path
) -> None:
    leaning = CODE.replace("alone: yes", "alone: no")
    turns = [
        ("say", "E em abril?", JUNE, 1),
        ("say", "E em abril?", JUNE, 1),  # twice in a row: the same context
        ("say", "Quanto gastei?", JUNE, 1),
        ("say", "E em abril?", JUNE, 1),
    ]
    got = talk(ai.AiCode(stores, Scripted(leaning)), tmp_path, *turns)
    assert [r["usage"]["calls"] for r in got] == [1, 0, 1, 1]


def test_generated_code_cannot_leave_the_sandbox(stores: str, tmp_path: Path) -> None:
    bad = "```python\nimport os\ndef answer(data):\n    return os.environ\n```"
    got = talk(ai.AiCode(stores, Scripted(bad, bad)), tmp_path, ("say", "Quanto gastei?", JUNE, 1))
    assert got[0]["outcome"] == NO_REPLY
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
        ("say", "Crie uma tabela por mês", JULY, 1),
        ("say", "me diz quanto foi maio", JULY, 1),
    )
    said = [r["outcome"] for r in got]
    assert said == [NOT_SUPPORTED, "preview", "done", "done", "refusal", NOT_SUPPORTED]
    assert [r["usage"]["calls"] for r in got if r["outcome"] == NOT_SUPPORTED] == [0, 0]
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


ASKED = [
    ("say", "Quanto gastei em maio?", JUNE, 1),
    ("say", "quanto gastei em maio", JUNE, 2),
    ("say", "Qual foi o meu gasto com mercado?", JUNE, 2),
    ("month", "", JULY, 2),
    ("say", "Qual foi o meu gasto com mercado?", JULY, 2),
]


def test_ours_reuses_in_a_new_session_but_not_in_another_case(stores: str, tmp_path: Path) -> None:
    engine = ours.ENGINE(stores, FakeTalk())
    for folder in ("run-1/one", "run-1/two", "run-2/one"):  # each starts cold, in one process
        got = talk(engine, tmp_path / folder, *ASKED)
        assert [r["usage"]["calls"] for r in got[:3]] == [2, 0, 2], folder
        assert got[1]["page"]["reused"]
        assert got[1]["figures"] == got[0]["figures"]
        assert got[4]["usage"]["calls"] == 1, folder  # read before; new figures need new words


@pytest.mark.parametrize("make", [ours.ENGINE, ai.AiCode])
def test_two_people_in_one_case_share_nothing(make: Any, stores: str, tmp_path: Path) -> None:
    engine = make(stores, FakeTalk())
    told = {"today": JUNE, "conversation": 1, "workdir": str(tmp_path)}
    both = []
    for user in ("casa", "other"):
        here = Path(stores) / user
        if user == "other":
            here.symlink_to(Path(stores) / "casa")
        try:
            export = cases.export_dir("casa")
            engine.reply(Turn(do="start", user=user, export_dir=export, **told))
            both.append(
                engine.reply(Turn(do="say", text=ASKED[0][1], user=user, export_dir=export, **told))
            )
        finally:
            if user == "other":
                here.unlink()
    assert both[0]["usage"]["calls"] == both[1]["usage"]["calls"] > 0


def test_nothing_said_before_is_in_a_prepared_store(stores: str) -> None:
    path = ours.ENGINE(stores).store("casa", JUNE)
    with contextlib.closing(sqlite3.connect(path)) as store:
        there = {n for (n,) in store.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert not there & {"chat_messages", "readings", "wordings", "reused"}


@pytest.mark.parametrize("make", [ours.ENGINE, ai.Regenerate, ai.AiCode])
def test_wherever_it_stops_no_paid_call_is_made_twice(
    make: Any, stores: str, tmp_path: Path
) -> None:
    whole = FakeTalk()
    want = talk(make(stores, whole), tmp_path / "whole", *ASKED)
    for at in range(1, whole.made + 1):
        folder = tmp_path / str(at)
        with pytest.raises(LimitReached):
            talk(make(stores, FakeTalk({"outage_at": at})), folder, *ASKED)
        rest = FakeTalk()
        got = talk(make(stores, rest), folder, *ASKED)
        assert rest.made == whole.made - (at - 1)
        assert [(r["text"], r["figures"]) for r in got] == [(r["text"], r["figures"]) for r in want]


def test_the_run_takes_over_what_the_pilot_paid_for(stores: str, tmp_path: Path) -> None:
    some = [c for c in run.blind() if c.id in (*run.PILOT, "d01-same-question-twice")]
    some = [c for c in some if {t["user"] for t in c.turns} == {"casa"}]
    folder = str(tmp_path)
    pilot = [c for c in some if c.id in run.PILOT]
    run.campaign(settings(stores=stores, do="pilot", max_calls=100), pilot, folder, "fake")
    paid = json.loads((tmp_path / "budget.json").read_text())["calls"]
    done = run.campaign(settings(stores=stores), some, folder, "fake")
    assert done == [{"done": len(run.ENGINES) * (len(some) - len(pilot)), "stopped": None}]
    both = json.loads((tmp_path / "budget.json").read_text())["calls"]
    alone = run.dry(settings(stores=stores), some)
    assert paid < both == sum(calls for calls, _ in alone.values())


def test_the_pilot_has_every_property_and_kind() -> None:
    some = [c for c in cases.load_all() if c.id in run.PILOT]
    assert {c.property for c in some} == set(cases.PROPERTIES)
    assert {c.kind for c in some} == set(cases.KINDS)
    assert len(some) == len(cases.PROPERTIES)


def test_what_is_said_when_a_month_arrives_is_kept_and_not_scored(
    stores: str, tmp_path: Path
) -> None:
    for make in run.ENGINES.values():
        got = talk(make(stores, FakeTalk()), tmp_path / make.name, ("month", "", JULY, 1))[0]
        assert got["text"] == ""
        assert bool(got["on_arrival"]["all"]) == (make.name == "ours")
        assert len(got["on_arrival"]["new"]) <= len(got["on_arrival"]["all"])


def test_more_runs_of_one_property_only(stores: str, tmp_path: Path) -> None:
    some = [
        c for c in run.blind() if c.id in ("c01-repeat-straight-away", "d01-same-question-twice")
    ]
    a = settings(stores=stores, engines=["rules_only"], more="determinism", more_runs=2)
    run.campaign(a, some, str(tmp_path), "fake")
    found = sorted((r, c[:3]) for r, c, _ in pages.results(str(tmp_path), "rules_only"))
    assert found == [(1, "c01"), (1, "d01"), (2, "d01"), (3, "d01")]


def test_a_campaign_stops_at_its_limit_and_goes_on(stores: str, tmp_path: Path) -> None:
    some = [c for c in run.blind() if {t["user"] for t in c.turns} == {"casa"}][:2]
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
    some = [c for c in run.blind() if {t["user"] for t in c.turns} == {"casa"}]
    run.campaign(settings(stores=stores), some, folder, "fake")

    written = pages.write_all(folder, cases.load_all())
    assert len(written) == 5
    c = pages.Campaign(folder, cases.load_all())
    for prop in cases.PROPERTIES:
        assert c.tally("rules_only", prop, "wordings_agree") == "-"
        assert c.cost("rules_only", prop) == "-"
        for kind in cases.KINDS:
            assert c.leads("rules_only", prop, kind) == "-"
            assert c.right("rules_only", prop, kind).startswith("-")
    assert "not supported" in Path(written[0]).read_text()


def test_listing_every_amount_is_not_leading_with_the_answer(tmp_path: Path) -> None:
    """The author's own fakes, as if an engine had replied."""
    some = cases.load_all()
    for engine, fake in (("ours", "perfect"), ("regenerate", "lists_all")):
        for case in some:
            path = tmp_path / "run-1" / engine / case.id / "replies.json"
            run.write(str(path), fakes.play(fake, case))
    c = pages.Campaign(str(tmp_path), some)

    def counts(engine: str) -> list[int]:
        cells = [c.leads(engine, p, k) for p in cases.PROPERTIES for k in cases.KINDS]
        found = [[int(n) for n in re.findall(r"\d+", x)] for x in cells if x != "-"]
        return [sum(x) for x in zip(*found)]

    led, due, stated = counts("ours")
    assert led == due == stated
    led, due, stated = counts("regenerate")
    assert led < due / 2 < stated


def test_what_the_page_folds_is_not_in_the_text() -> None:
    answer = {"status": "answer", "text": "Foi R$ 10,00.", "filter": "maio", "limits": []}
    assert ours.words({**answer, "numbers": [{"name": "x", "value": "R$ 99,00"}]}) == [
        "Foi R$ 10,00.",
        "maio",
    ]


def test_the_added_cases_are_the_36_written_after_the_first_results(tmp_path: Path) -> None:
    """LOCK-HISTORY.md: the ten of 2026-12-16 came before any run and count with the first 82."""
    with open(os.path.join(cases.HERE, "answers-3.json"), encoding="utf-8") as f:
        later = set(json.load(f))
    added = pages.added()
    assert len(added) == 36 and later <= added
    assert not added & {"d23-offset-does-not-spread", "f18-rent-then-an-odd-payment"}
    assert {"d30-u2-wordings-month-not-come", "v26-u3-instalment-that-has-not-come"} <= added

    some = cases.load_all()
    for case in some:
        run.write(
            str(tmp_path / "run-1" / "ours" / case.id / "replies.json"), fakes.play("perfect", case)
        )
    pages.write_all(str(tmp_path), some)
    summary = (tmp_path / "pages" / "summary.md").read_text()
    assert "Provided people in these conversations: U1, U2, U3." in summary
    assert "**36 cases were added after the first results were seen**" in summary
    first = pages.Campaign(str(tmp_path), [c for c in some if c.id not in added])
    assert len(first.played["ours"]) == 82

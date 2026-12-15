"""The runner: shared openings without leaks, resuming, limits, failures, and what an adapter is told."""

from __future__ import annotations

import json
import os
from typing import Any

import pytest
from benchmark import adapters, run
from benchmark.cases import load_all
from benchmark.contract import LimitReached, Step


class Diary:
    """Writes down everything it is told in its folder, and answers with what the folder holds."""

    name = "diary"
    uses_model = True
    cost = 0.5

    def __init__(self) -> None:
        self.made: list[tuple[str, str | None]] = []
        self.told: list[Step] = []

    def step(self, step: Step) -> dict[str, Any]:
        self.made.append((step.do, step.text))
        self.told.append(step)
        path = os.path.join(step.workdir, "diary.json")
        known = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []  # noqa: SIM115
        known.append(step.text or step.do)
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(known, handle)
        return {
            "totals": [],
            "rows": [],
            "request": {"outcome": "refused", "message": json.dumps(known)},
            "usage": {"calls": 1, "cost_usd": self.cost},
        }


@pytest.fixture
def diary(monkeypatch: pytest.MonkeyPatch) -> Diary:
    engine = Diary()
    monkeypatch.setattr(adapters, "load", lambda name: engine)
    return engine


EASY = "c01-relabel-a-payee,c05-theme-the-dog,c07-date-range"


def go(out: Any, *more: str, cases: str = EASY) -> dict[str, Any]:
    run.main(["--engine", "diary", "--case", cases, "--out", str(out), *more])
    with open(os.path.join(str(out), "diary", "none", "summary.json"), encoding="utf-8") as handle:
        return json.load(handle)


def test_cases_with_the_same_opening_share_it_and_no_request_leaks(
    diary: Diary, tmp_path: Any
) -> None:
    go(tmp_path, "--runs", "1")
    assert [do for do, _ in diary.made].count("first_run") == 1  # three cases, one shared January
    texts = {c["id"]: [s["text"] for s in c["steps"] if "text" in s] for c in load_all()}
    results = tmp_path / "diary" / "none" / "run-1"
    for case_id in EASY.split(","):
        result = json.loads((results / "results" / (case_id + ".json")).read_text())
        for opening in result["steps"]:
            remembered = json.loads(
                (results / "steps" / opening / "work" / "diary.json").read_text()
            )
            foreign = {t for other, ts in texts.items() if other != case_id for t in ts}
            assert not foreign & set(remembered)
        assert texts[case_id][0] in remembered  # its own request is still there at the last step


def test_the_same_input_again_is_a_real_second_run(diary: Diary, tmp_path: Any) -> None:
    go(tmp_path, "--runs", "1", cases="b02-easy-same-input")
    assert [do for do, _ in diary.made] == ["first_run", "new_month", "same_again"]


def test_runs_are_independent_and_a_second_command_resumes(diary: Diary, tmp_path: Any) -> None:
    go(tmp_path, "--runs", "2")
    made = len(diary.made)
    assert [do for do, _ in diary.made].count("first_run") == 2
    go(tmp_path, "--runs", "2")
    assert len(diary.made) == made


def test_it_stops_at_the_call_limit_reports_not_run_and_continues_later(
    diary: Diary, tmp_path: Any
) -> None:
    summary = go(tmp_path, "--runs", "1", "--max-calls", "3")
    assert len(diary.made) == 3
    assert len(summary["not_run"]) == 3 and not summary["errors"]
    assert go(tmp_path, "--runs", "1")["not_run"] == []


def test_it_stops_at_the_cost_limit(diary: Diary, tmp_path: Any) -> None:
    go(tmp_path, "--runs", "1", "--max-cost", "1")
    assert len(diary.made) == 2


def test_an_engine_that_stops_itself_at_the_limit_is_not_run(
    diary: Diary, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    def stop(step: Step) -> dict[str, Any]:
        raise LimitReached("needs 4 calls, has 1")

    monkeypatch.setattr(diary, "step", stop)
    summary = go(tmp_path, "--runs", "1")
    assert len(summary["not_run"]) == 3 and not summary["errors"]


def test_a_crash_or_a_broken_output_is_a_failure_not_a_score(
    diary: Diary, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(diary, "step", lambda step: {"totals": "?"})
    summary = go(tmp_path, "--runs", "1")
    assert len(summary["errors"]) == 3
    assert "breaks the contract" in summary["errors"][0][1]
    assert summary["buckets"]["all"]["runs"]["1"]["requests"] == {"checks_not_run": 3}


def test_a_real_adapter_is_never_told_the_case_the_bucket_or_the_answers(
    diary: Diary, tmp_path: Any
) -> None:
    diary.answers = None  # type: ignore[attr-defined]  # would fail if called: only fakes ask for answers
    go(tmp_path, "--runs", "1")
    for step in diary.told:
        told = json.dumps(
            {k: v for k, v in vars(step).items() if k not in ("workdir", "export_dir")}
        )
        assert not any(word in told for word in ("c01", "c05", "happy", "expect", "accept"))


def test_missing_provided_data_is_not_run_and_says_which_setting(
    diary: Diary, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("BENCHMARK_DATA", str(tmp_path / "nowhere"))
    summary = go(tmp_path, "--runs", "1", cases="a02-u1-same-input")
    assert "BENCHMARK_DATA" in summary["not_run"][0][1]


def test_an_unknown_engine_is_refused_by_name() -> None:
    with pytest.raises(SystemExit, match="no engine nobody"):
        adapters.load("nobody")


def test_an_engine_without_a_model_runs_once(tmp_path: Any) -> None:
    run.main(
        [
            "--engine",
            "perfect",
            "--case",
            "b01-easy-four-months",
            "--runs",
            "3",
            "--out",
            str(tmp_path),
        ]
    )
    assert (
        os.listdir(tmp_path / "perfect" / "none")
        and not (tmp_path / "perfect" / "none" / "run-2").exists()
    )

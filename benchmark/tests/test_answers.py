"""The cases are well formed, the key holds on two other routes, and nothing changed since the lock."""

from __future__ import annotations

import copy
import re

import pytest
from benchmark import lock
from benchmark.authoring import check_key
from benchmark.cases import load_all, load_key, order_problems, read, violations

CASES = load_all()


def test_there_are_30_to_45_cases_over_every_user_bucket_and_property() -> None:
    assert 30 <= len(CASES) <= 45
    assert {c["user"] for c in CASES} == {"u1", "u2", "u3", "easy", "messy", "tricky"}
    assert {c["bucket"] for c in CASES if c["part"] == "provided"} == {"happy", "sad", "edge"}
    assert {p for c in CASES for p in c["properties"]} == {"P1", "P2", "P3", "P4"}


def test_at_least_ten_requests_cover_every_bucket() -> None:
    asked = [c for c in CASES if c["part"] == "request"]
    assert len(asked) >= 10
    assert {c["bucket"] for c in asked} == {"happy", "sad", "edge"}


@pytest.mark.parametrize(
    "break_it",
    [
        lambda c: c.pop("why"),
        lambda c: c.update(bucket="medium"),
        lambda c: c.update(extra=1),
        lambda c: c.update(tolerance_cents="1"),
        lambda c: c.update(steps=[]),
    ],
)
def test_schema_rejects_a_malformed_case(break_it) -> None:
    case = copy.deepcopy(CASES[0])
    break_it(case)
    assert violations(case, read("case.schema.json"))


def test_a_check_on_a_step_that_does_not_exist_is_rejected() -> None:
    case = copy.deepcopy(CASES[0])
    case["expect"][0]["at"] = "m9"
    assert order_problems(case) == ["no step m9"]


@pytest.mark.parametrize("user", check_key.INVENTED)
def test_hand_tags_raw_files_and_ledger_agree_on_an_invented_user(user: str) -> None:
    assert check_key.invented(user) == []


@pytest.mark.parametrize("user", check_key.INVENTED)
def test_an_invented_user_has_100_to_200_rows_and_a_rule_for_every_label(user: str) -> None:
    key = load_key(user)
    assert key is not None
    assert 100 <= len(key["rows"]) <= 200
    assert all(r["accept"] and r["rule"] in key["rules"] for r in key["rows"] if r["counted"])


def test_request_answers_are_found_again_by_name_and_amount() -> None:
    assert check_key.requests() == []


def test_the_key_check_notices_a_wrong_number(monkeypatch: pytest.MonkeyPatch) -> None:
    cases = copy.deepcopy(CASES)
    view = next(c for c in cases if c["id"] == "c07-date-range")["expect"][0]["effects"]["m3"][0]
    view["values"]["total"] += 1
    monkeypatch.setattr(check_key, "load_all", lambda: cases)
    assert len(check_key.requests()) == 1


def test_categories_are_the_project_list() -> None:
    assert check_key.categories_match() == []


@pytest.mark.parametrize("user", ["u1", "u2", "u3"])
def test_the_ledger_agrees_with_the_key_on_a_provided_user(user: str, provided_data: str) -> None:
    assert check_key.provided(user) == []


def test_no_personal_id_or_name_from_the_exports_is_in_a_case(provided_data: str) -> None:
    from benchmark.authoring.second_route import load
    from benchmark.data import provided_export

    everything = " ".join(str(c) for c in CASES)
    for user in ("u1", "u2", "u3"):
        data = load(provided_export(user))
        rows = [r for a in data["accounts"] for r in a["transactions"]]
        names = {r["transactionName"] for r in rows if len(r.get("transactionName") or "") > 12}
        people = {re.sub(r"\D", "", r.get("partieCnpjCpf") or "") for r in rows} - {""}
        assert not [n for n in names if n in everything]
        assert not [p for p in people if p in everything]


def test_answers_have_not_changed_since_the_lock() -> None:
    assert lock.differences(lock.answers(), "answers") == []


def test_provided_exports_are_the_ones_the_key_was_made_from(provided_data: str) -> None:
    assert lock.differences(lock.provided(), "provided") == []


def test_the_lock_notices_a_changed_file() -> None:
    now = lock.answers()
    now["keys/easy.json"] = "0" * 64
    assert lock.differences(now, "answers") == ["keys/easy.json"]

"""The conversation benchmark checks itself: cases, answers, lock, and scoring tried on fake engines."""

from __future__ import annotations

import datetime as dt
import glob
import os
import re
import unicodedata
from collections import Counter

import pytest

from benchmark.authoring.second_route import Book, load
from benchmark.conversations import fakes, lock
from benchmark.conversations.cases import (
    HERE,
    KINDS,
    PROPERTIES,
    Figure,
    load_all,
    load_answers,
    page,
    parse,
)
from benchmark.conversations.report import page as report_page
from benchmark.conversations.contract import NO_REPLY, NOT_SUPPORTED, problems
from benchmark.conversations.scoring import MEASURES, amounts, detail, language, score, turns

CASES = load_all()
PLAYED = {name: {(c.id, 1): fakes.play(name, c) for c in CASES} for name in fakes.NAMES}
SCORED = {name: score(CASES, played)["all"] for name, played in PLAYED.items()}
OWNERS = (
    "como estao minhas financas?",
    "custos esporadicos? que nao terei nos prox meses?",
    "com o que mais gasto dinheiro?",
    "vai continuar 5200 de escola ano q vem?",
    "como cortar custos?",
    "consegue montar uma visao pra isso?",
    "quais visoes voce pode fazer pra mim?",
    "arruma aquela transferencia",
    "quanto gastei de 10 a 20 de abril?",
)


def plain(text: str) -> str:
    letters = "".join(
        c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c)
    )
    return " ".join(re.findall(r"\w+", letters))


def loses(name: str) -> set[str]:
    return {m for m, t in SCORED[name]["measures"].items() if t.lost}


def test_every_case_reads_back_as_the_page_it_came_from() -> None:
    answers = load_answers()
    for case in CASES:
        with open(os.path.join(HERE, case.property, case.id + ".md"), encoding="utf-8") as handle:
            text = handle.read()
        assert page(parse(text, case.property, answers)) == text


@pytest.mark.parametrize("prop", PROPERTIES)
def test_every_property_has_happy_sad_and_edge(prop: str) -> None:
    assert {c.kind for c in CASES if c.property == prop} == set(KINDS)


def test_determinism_is_the_largest_property() -> None:
    assert Counter(c.property for c in CASES).most_common(1)[0][0] == "determinism"


def test_at_least_eight_wording_groups_of_four_to_six() -> None:
    groups = Counter((c.id, t.group) for c in CASES for t in c.turns if t.group)
    assert len(groups) >= 8 and set(groups.values()) <= {4, 5, 6}


def test_none_of_the_owners_questions_is_reused() -> None:
    assert not {plain(t.text) for c in CASES for t in c.turns} & {plain(q) for q in OWNERS}


def test_nothing_changed_since_the_lock() -> None:
    assert lock.changes() == []


@pytest.mark.parametrize("today", ["2026-04-30", "2026-06-30", "2026-07-31", "2026-08-31"])
def test_hand_tags_match_a_second_reading_of_the_raw_files(today: str) -> None:
    from benchmark.conversations.authoring.book import KEY

    tagged = {
        r["id"]: (r["day"], r["bought"], r["cents"], r["way"])
        for r in KEY
        if r["seen"] <= today and r["group"] != "bill"
    }
    read = Book(load(os.path.join(HERE, "users", "casa", "export")), today).counted()
    assert tagged == {
        k: (r["day"].isoformat(), r["bought"].isoformat(), r["cents"], r["direction"])
        for k, r in read.items()
    }


def test_every_row_behind_a_figure_exists_by_that_day_and_adds_up() -> None:
    from benchmark.conversations.authoring.book import KEY

    key = {r["id"]: r for r in KEY}
    for case in CASES:
        for turn in (t for t in case.turns if t.user == "casa"):
            for figure in turn.figures:
                rows = [key[r["id"]] for r in figure.rows]
                assert len({r["id"] for r in rows}) == len(rows)
                assert all(r["bought"] <= turn.today for r in rows), case.id
                whole = sum(r["cents"] for r in figure.rows)
                averaged = " a month" in figure.label
                assert figure.cents == (round(whole / 7) if averaged else whole), case.id


def test_weekend_figures_use_real_weekends() -> None:
    from benchmark.conversations.authoring.book import KEY

    bought = {r["id"]: r["bought"] for r in KEY}
    figures = [f for c in CASES for t in c.turns for f in t.figures if "Saturdays" in f.label]
    assert figures and all(
        dt.date.fromisoformat(bought[r["id"]]).weekday() >= 5 for f in figures for r in f.rows
    )


def test_pages_carry_no_document_number() -> None:
    for path in glob.glob(os.path.join(HERE, "*", "*.md")):
        with open(path, encoding="utf-8") as handle:
            assert not re.search(r"\d{11}|\d{3}\.\d{3}\.\d{3}-\d{2}", handle.read()), path


@pytest.mark.parametrize("name", [n for n in fakes.NAMES if n not in ("not_supported", "no_reply")])
def test_fakes_keep_the_contract(name: str) -> None:
    assert (
        SCORED[name][NO_REPLY] == []
        and SCORED[name][NOT_SUPPORTED] == []
        and SCORED[name]["not_run"] == 0
    )


def test_perfect_engine_loses_nothing() -> None:
    assert loses("perfect") == set()


def test_perfect_engine_is_measured_on_everything_one_run_can_show() -> None:
    assert {m for m in MEASURES if not SCORED["perfect"]["measures"][m].of} == {"runs_agree"}


@pytest.mark.parametrize(
    ("name", "only"),
    [
        (
            "changes_answer",
            {
                "correct",
                "outcome",
                "figures",
                "changed",
                "repeats",
                "still_stands",
                "wordings_agree",
                "wordings_right",
            },
        ),
        ("cent_off", {"correct", "figures", "still_stands", "wordings_right"}),
        ("wrong_rows", {"rows"}),
        ("wrong_language", {"language"}),
        ("refuses", {"correct", "outcome", "honest", "still_stands", "wordings_right"}),
        ("asks", {"correct", "outcome", "honest", "still_stands", "wordings_right"}),
        ("buries", {"leads"}),
        ("lists_all", {"correct", "figures", "leads"}),
        ("not_supported", {"correct", "outcome", "still_stands", "wordings_right"}),
        ("no_reply", {"correct", "outcome", "still_stands", "wordings_right"}),
        ("old_answer", {"correct", "figures", "not_fooled", "told_apart", "still_stands"}),
    ],
)
def test_broken_engine_loses_only_where_it_should(name: str, only: set[str]) -> None:
    assert loses(name) == only


def test_a_stable_wrong_answer_agrees_but_is_not_right() -> None:
    measures = SCORED["cent_off"]["measures"]
    assert measures["wordings_agree"].right == measures["wordings_agree"].of
    assert measures["wordings_right"].right < measures["wordings_right"].of


def test_an_old_answer_that_is_cheaper_gets_no_credit() -> None:
    pairs = {p["where"]: p for p in SCORED["old_answer"]["cost"]}
    assert pairs["c06-same-category-other-month run 1 turn 2"]["credit"] is False
    assert all(p["credit"] for p in SCORED["perfect"]["cost"])


@pytest.mark.parametrize("case_id", ["c14", "c15", "c16", "c17", "c18", "c19"])
def test_an_old_answer_fails_every_false_economy(case_id: str) -> None:
    lost = SCORED["old_answer"]["measures"]["correct"].lost
    assert any(where.startswith(case_id) for where in lost)


def test_a_dearer_repeat_is_caught() -> None:
    played = {
        k: [dict(r, usage=dict(r["usage"], calls=9)) if i else r for i, r in enumerate(v)]
        for k, v in PLAYED["perfect"].items()
    }
    assert score(CASES, played)["all"]["measures"]["repeat_not_dearer"].right < 2


def test_usage_that_is_not_reported_is_not_zero() -> None:
    played = {k: [dict(r, usage={}) for r in v] for k, v in PLAYED["perfect"].items()}
    got = score(CASES, played)["all"]
    assert got["usage"]["calls"]["reported"] == 0 and got["measures"]["repeat_not_dearer"].of == 0
    assert "| calls | not reported |" in report_page(score(CASES, played), "silent")


def test_turns_not_run_are_left_out() -> None:
    half = {k: v for k, v in PLAYED["perfect"].items() if k[0].startswith("d")}
    got = score(CASES, half)
    assert (
        got["determinism"]["measures"]
        and got["flexibility"]["measures"]["correct"].of == 0
        and got["flexibility"]["not_run"] > 0
    )


def test_runs_that_differ_are_caught() -> None:
    played = {**PLAYED["perfect"], **{(k[0], 2): v for k, v in PLAYED["cent_off"].items()}}
    runs = score(CASES, played)["all"]["measures"]["runs_agree"]
    assert 0 < runs.right < runs.of


def test_contract_rejects_a_malformed_reply() -> None:
    assert (
        problems("no", "say")
        and problems({"outcome": "done"}, "say")
        and problems(
            {"outcome": "answer", "text": "", "figures": [{"cents": 1.5}], "usage": {}}, "say"
        )
    )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Você gastou R$ 10,00 no mês de julho", "pt"),
        ("You spent R$ 10.00 in the month", "en"),
        ("R$ 10,00", None),
    ],
)
def test_language_is_told_from_common_words(text: str, expected: str | None) -> None:
    assert language(text) == expected


def reply(text: str, outcome: str = "answer", **more: object) -> dict:
    return {
        "outcome": outcome,
        "text": text,
        "figures": [],
        "rows_changed": None,
        "usage": {},
        **more,
    }


def turn_of(case_id: str, number: int):
    return next(c for c in CASES if c.id.startswith(case_id)).turns[number - 1]


def test_turns_gives_one_verdict_per_turn_and_none_where_nothing_is_scored() -> None:
    case = next(c for c in CASES if c.id.startswith("c14"))
    right = fakes.play("perfect", case)
    assert turns(case, right) == [True, True, None, True]
    assert turns(case, [*right[:3], None]) == [True, True, None, None]
    assert turns(case, [*right[:3], reply("O total foi R$ 620,00")])[3] is False
    assert len(detail(case, right)) == len(case.turns)


def test_not_supported_is_not_right_and_costs_nothing() -> None:
    got = SCORED["not_supported"]
    assert got[NOT_SUPPORTED] and not got[NO_REPLY] and got["measures"]["correct"].right == 0
    assert (
        got["cost"] == []
        and got["usage"]["calls"]["reported"] == got["usage"]["calls"]["missing"] == 0
    )


def test_no_usable_reply_is_not_right_and_its_cost_still_counts() -> None:
    got = SCORED["no_reply"]
    assert got[NO_REPLY] and not got[NOT_SUPPORTED] and got["measures"]["correct"].right == 0
    assert got["usage"]["calls"]["missing"] == got["turns"]


def test_a_malformed_reply_is_no_usable_reply() -> None:
    played = dict(PLAYED["perfect"])
    played[CASES[0].id, 1] = [{"nonsense": 1} for _ in CASES[0].turns]
    got = score(CASES, played)["all"]
    assert len(got[NO_REPLY]) == len(CASES[0].turns) and got["measures"]["correct"].lost


def test_figures_are_read_from_the_text_and_not_from_the_list() -> None:
    from benchmark.conversations.scoring import judge

    turn = turn_of("d01", 1)
    silent = reply(
        "Não sei dizer o que foi", figures=[{"cents": turn.figures[0].cents, "rows": None}]
    )
    assert judge(turn, silent)["figures"] is False


def test_naming_the_tempting_total_on_the_way_to_the_right_one_is_fine() -> None:
    from benchmark.conversations.scoring import judge

    turn = turn_of("f14", 1)
    whole, right = turn.tempting[0].cents, turn.figures[0].cents
    text = "Foram R$ %.2f no mês, e sem o colégio R$ %.2f" % (whole / 100, right / 100)
    assert judge(turn, reply(text))["correct"] is True
    assert judge(turn, reply("Foram R$ %.2f no mês" % (whole / 100)))["not_fooled"] is False


def test_an_amount_the_person_wrote_is_an_echo_and_not_the_answer() -> None:
    from benchmark.conversations.scoring import judge

    turn = turn_of("v10", 1)
    text = "Na verdade não foram R$ 5.000, foram R$ %.2f em julho" % (turn.figures[0].cents / 100)
    assert judge(turn, reply(text))["leads"] is True


def test_a_forbidden_figure_is_wrong_even_beside_the_right_one() -> None:
    from benchmark.conversations.scoring import judge

    turn = turn_of("c16", 2)
    text = "Foram R$ %.2f e R$ %.2f" % (
        turn.figures[0].cents / 100,
        turn.must_not_give[0].cents / 100,
    )
    assert judge(turn, reply(text))["figures"] is False


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("R$ 1.234,56 and R$ 1,234.57, em 2026, 3 compras, 12/07/2026, 45%", [123456, 123457]),
        ("R$ 1.950 de aluguel e 620 reais de condomínio.", [195000, 62000]),
        ("(R$2.570,00).", [257000]),
        ("cerca de R$ 2,6 mil", []),
    ],
)
def test_amounts_are_read_as_a_person_reads_them(text: str, expected: list[int]) -> None:
    assert amounts(text) == expected

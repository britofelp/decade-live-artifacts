"""The cases about the three provided users: every one is covered, and every figure is the bank's own rows."""
# ruff: noqa: S101

from __future__ import annotations

import json
import os
import re

import pytest
from benchmark.authoring.second_route import Book, load
from benchmark.conversations.cases import HERE, KINDS, PROPERTIES, Case, export_dir, load_all
from benchmark.data import DataMissing

PROVIDED = ("u1", "u2", "u3")
CASES = load_all()
ADDED = [
    c
    for c in CASES
    if c.user in PROVIDED and int(c.id[1:3]) >= {"d": 25, "c": 20, "f": 22, "v": 19}[c.id[0]]
]


def exported(user: str) -> str:
    try:
        return export_dir(user)
    except DataMissing:
        pytest.skip("the provided exports are not here")


def test_thirty_six_cases_were_added() -> None:
    assert len(ADDED) == 36


@pytest.mark.parametrize("user", PROVIDED)
@pytest.mark.parametrize("prop", PROPERTIES)
def test_every_provided_user_has_a_happy_a_sad_and_an_edge_case_in_every_property(
    user: str, prop: str
) -> None:
    mine: list[Case] = [c for c in ADDED if c.user == user and c.property == prop]
    assert {c.kind for c in mine} == set(KINDS)


def test_every_row_behind_a_provided_figure_counts_by_that_day_and_adds_up() -> None:
    books: dict[tuple[str, str], dict] = {}
    checked = 0
    for case in ADDED:
        for turn in case.turns:
            for figure in turn.figures:
                key = (turn.user, turn.today)
                if key not in books:
                    books[key] = Book(load(exported(turn.user)), turn.today).counted()
                counted = books[key]
                assert figure.rows, case.id
                assert all(counted[r["id"]]["cents"] == r["cents"] for r in figure.rows), case.id
                assert sum(r["cents"] for r in figure.rows) == figure.cents, case.id
                checked += 1
    assert checked > 40


def test_rows_a_correction_changes_exist_by_that_day() -> None:
    for case in ADDED:
        for turn in case.turns:
            if turn.changed:
                counted = Book(load(exported(turn.user)), turn.today).counted()
                assert set(turn.changed) <= set(counted), case.id


@pytest.mark.parametrize("user", PROVIDED)
def test_pages_name_nobody_the_person_sent_money_to_or_got_money_from(user: str) -> None:
    with open(os.path.join(exported(user), "accounts.json"), encoding="utf-8") as handle:
        rows = [t for a in json.load(handle) for t in a["transactions"] or []]
    prefix = r"^(pix (enviado|recebido)|transfer[êe]ncia (enviada|recebida)\|?|ted (enviada|recebida)|pagamento de pix qr code)\s*-?\s*"
    names = {
        re.sub(prefix, "", t["transactionName"].strip().lower()).strip()
        for t in rows
        if t["type"] in ("PIX", "TED")
    }
    names = {n for n in names if len(n) >= 6 and " " in n}
    pages = []
    for case in (c for c in ADDED if c.user == user):
        with open(os.path.join(HERE, case.property, case.id + ".md"), encoding="utf-8") as handle:
            pages.append(handle.read().lower())
    assert names and pages
    assert not [n for n in names if any(n in page for page in pages)]

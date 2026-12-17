"""The AI engines must see the bank's mark for the person's own account, as our rule does."""

import pytest

from cashflow.engines import compare

OWN = {"cp_id": "11122233344", "descriptor": "PIX ENVIADO MESMA TITULARIDADE"}
BARE = {"cp_id": "111.222.333-44", "descriptor": "PIX ENVIADO"}
OTHER = {"cp_id": "99988877766", "descriptor": "PIX ENVIADO"}


def row(n, who, **more):
    base = {
        "kind": "account", "cp_person": True, "name": more.get("name", "Person X"),
        "dkey": more.get("dkey", str(who["cp_id"])), "date": "2026-06-0%d" % n, "month": "2026-06", "direction": "out",
        "cents": 80000, "tx_type": "PIX", "mcc": None,
    }  # fmt: skip
    return dict(base, **who, **more)


@pytest.fixture
def rows():
    return [row(1, OWN), row(2, BARE), row(3, OTHER)]


def test_code_is_given_the_mark_on_every_row_of_that_account(rows):
    shown = [compare.OWN in r["payee"] for r in compare.code_rows(rows, set())]
    assert shown == [True, True, False]


def test_the_engine_that_reads_everything_is_given_it_too(rows):
    text, _, _ = compare.compact(rows, set())
    assert text.count(compare.OWN) == 2
    assert "111" not in text and "999" not in text


def test_a_card_row_is_never_marked():
    card = row(1, OWN, kind="card")
    assert compare.OWN not in compare.describe(card, set(), compare.own_ids([card]))


def test_without_a_number_only_the_row_that_says_so_is_marked():
    rows = [
        row(1, dict(OWN, cp_id=None), dkey="a", name="Person A"),
        row(2, dict(OTHER, cp_id=None), dkey="b", name="Person B"),
    ]
    assert [compare.OWN in r["payee"] for r in compare.code_rows(rows, set())] == [True, False]

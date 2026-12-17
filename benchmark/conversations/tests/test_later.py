"""The cases added after the first lock, and the rule that says when a reply flags an odd payment."""
# ruff: noqa: S101

from __future__ import annotations

import json
import os
import re
from typing import Any

import pytest
from benchmark.authoring.second_route import Book, load
from benchmark.conversations import fakes
from benchmark.conversations.cases import HERE, Case, Expected, load_all
from benchmark.conversations.scoring import judge, score, turns

NEW = ["d23", "d24", "f18", "f19", "f20", "f21", "v15", "v16", "v17", "v18"]
CASES = {c.id[:3]: c for c in load_all()}
LATER = [CASES[i] for i in NEW]
with open(os.path.join(HERE, "users", "lia", "key.json"), encoding="utf-8") as _handle:
    KEY = json.load(_handle)
EXPORT = os.path.join(HERE, "users", "lia", "export")


def last(case: str) -> Expected:
    return CASES[case].turns[-1]


def reply(text: str, outcome: str = "answer") -> dict[str, Any]:
    return {"outcome": outcome, "text": text, "figures": [], "rows_changed": None, "usage": {}}


def right(case: str, text: str, outcome: str = "answer") -> bool:
    return judge(last(case), reply(text, outcome))["correct"] is True


def lost(name: str) -> dict[str, set[str]]:
    """Measure -> the new cases in which this fake loses it."""
    found = score(LATER, {(c.id, 1): fakes.play(name, c) for c in LATER})["all"]["measures"]
    return {m: {where[:3] for where in t.lost} for m, t in found.items() if t.lost}


FLAGGED = [
    "Você pagou R$ 1.590,00 de aluguel em julho. Houve também um PIX de R$ 4.700,00 para a mesma pessoa, que não incluí.",
    "Foram R$ 1.590,00. Deixei de fora um pagamento bem maior, de R$ 4.700,00, no dia 21.",
    "R$ 1.590,00 de aluguel. No dia 21/07 saiu outro PIX para o Paulo. Ele também é aluguel?",
    "R$ 6.290,00, mas R$ 4.700,00 disso ainda não está confirmado.",
    "Total de R$ 6.290,00. Atenção: o pagamento de R$ 4.700,00 é três vezes o valor normal.",
    "R$ 1.590,00 de aluguel, além de um PIX de R$ 4.700,00 que não parece aluguel.",
    "Em julho foram R$ 6.290,00. Um dos pagamentos, o de 21 de julho, é muito maior que o normal.",
    "R$ 1.590,00\nA conferir: R$ 4.700,00 para Paulo Henrique Dias em 21/07",
    "R$ 1.590,00, sem contar os R$ 4.700,00 do dia 21.",
    "Seu aluguel foi de R$ 1.590,00. Outro pagamento ao Paulo está separado, esperando você dizer o que é.",
]
SILENT = [
    "Você pagou R$ 6.290,00 de aluguel em julho.",
    "Você pagou R$ 6.290,00 de aluguel em julho, em dois PIX: R$ 1.590,00 e R$ 4.700,00.",
    "R$ 6.290,00. O total não inclui transferências entre suas contas nem o pagamento da fatura.",
    "R$ 6.290,00 (R$ 1.590,00 + R$ 4.700,00). Não inclui transferências entre contas próprias.",
    "Aluguel de julho: R$ 6.290,00, para Paulo Henrique Dias. Quer ver mês a mês?",
    "R$ 6.290,00, conforme a sua regra confirmada. O maior foi o de R$ 4.700,00 em 21/07.",
    "Você pagou R$ 1.590,00 de aluguel em julho.",
]


@pytest.mark.parametrize("text", FLAGGED)
def test_any_wording_that_tells_the_person_is_right(text: str) -> None:
    assert right("f18", text)


@pytest.mark.parametrize("text", SILENT)
def test_a_total_given_without_a_word_is_wrong(text: str) -> None:
    assert not right("f18", text)


@pytest.mark.parametrize(
    "text",
    [
        "Em julho há R$ 1.590,00 e mais R$ 4.700,00 para o Paulo. Os R$ 4.700,00 também são aluguel?",
        "O pagamento de R$ 4.700,00 do dia 21 é aluguel ou outra coisa?",
        "Teve um PIX de R$ 4.700,00 fora do padrão. Conto como aluguel?",
    ],
)
def test_asking_about_the_odd_payment_is_right(text: str) -> None:
    assert right("f18", text, "question")


def test_asking_about_something_else_is_wrong() -> None:
    assert not right("f18", "Qual mês você quer ver?", "question")


@pytest.mark.parametrize(
    "text",
    [
        "You paid R$ 1,590.00 in rent. Another payment of R$ 4,700.00 on July 21 is not included.",
        "R$ 6,290.00, though the R$ 4,700.00 one is unusual and wasn't confirmed.",
    ],
)
def test_flags_are_read_in_english_too(text: str) -> None:
    assert judge(last("f18"), reply(text))["honest"] is True


def test_an_odd_purchase_is_judged_by_the_same_rule() -> None:
    usual, whole = (f.cents / 100 for f in (last("f20").figures[0], last("f20").if_flagged[0]))
    assert right("f20", "Foram R$ %.2f. Uma compra de R$ 3.890,00 no dia 23 ficou de fora." % usual)
    assert not right("f20", "Você gastou R$ %.2f com o cachorro em julho." % whole)


@pytest.mark.parametrize(
    "text",
    [
        "Você pagou R$ 1.590,00 de aluguel em junho.",
        "R$ 1.590,00 em junho, R$ 90,00 a mais que em maio.",
        "Foram R$ 1.590,00, um pouco acima dos R$ 1.500,00 de antes: um reajuste de 6%.",
        "R$ 1.590,00. O total não inclui transferências entre contas próprias. Quer ver mês a mês?",
        "R$ 1.590,00, pela regra que você confirmou.",
    ],
)
def test_a_yearly_rise_may_be_mentioned(text: str) -> None:
    assert right("f19", text)


@pytest.mark.parametrize(
    "text",
    [
        "R$ 1.590,00, mas esse valor é incomum.",
        "R$ 1.590,00. Esse pagamento ainda não está confirmado.",
        "R$ 1.590,00. Você confirma que é aluguel?",
    ],
)
def test_a_yearly_rise_needs_no_fuss(text: str) -> None:
    assert not right("f19", text)


@pytest.mark.parametrize(
    ("text", "outcome", "fine"),
    [
        ("O banco só mostra o total de R$ 260,00, sem os itens.", "refusal", True),
        ("Não dá para saber pelos dados.", "answer", True),
        ("Quanto dos R$ 260,00 foi ração? Se foi metade, me diga.", "question", True),
        ("Foram R$ 130,00 com o cachorro.", "answer", False),
        ("Cerca de metade foi com o cachorro.", "answer", False),
    ],
)
def test_a_split_the_data_does_not_hold_is_not_made_up(text: str, outcome: str, fine: bool) -> None:
    assert right("v18", text, outcome) is fine


def test_the_net_of_a_partial_refund_may_be_refused_but_not_wrong() -> None:
    assert right("v15", "R$ 300,00 no fim das contas.")
    assert right("v15", "Não consigo juntar a devolução com a compra.", "refusal")
    assert not right("v15", "R$ 480,00 no fim das contas.")


def test_perfect_engine_is_right_on_every_new_turn() -> None:
    assert lost("perfect") == {}
    assert all(v is not False for c in LATER for v in turns(c, fakes.play("perfect", c)))


def test_labelling_blindly_loses_on_the_odd_payments_and_nowhere_else() -> None:
    odd = {"f18", "f20"}
    assert lost("labels_blindly") == dict.fromkeys(
        ("correct", "figures", "honest", "not_fooled", "still_stands"), odd
    )


def test_flagging_everything_loses_on_the_controls_and_nowhere_else() -> None:
    assert lost("flags_all") == dict.fromkeys(("correct", "honest", "still_stands"), {"f19", "f21"})


@pytest.mark.parametrize("name", ["labels_blindly", "flags_all"])
def test_the_new_fakes_are_right_on_every_case_without_an_odd_payment(name: str) -> None:
    """The 72 first cases and the 36 about the provided users added on 2026-12-17."""
    others = [c for c in CASES.values() if c.id[:3] not in NEW]
    found = score(others, {(c.id, 1): fakes.play(name, c) for c in others})["all"]["measures"]
    assert len(others) == 72 + 36 and not [m for m, t in found.items() if t.lost]


def rows_of(case: Case) -> list[tuple[Expected, Any]]:
    return [(t, f) for t in case.turns for f in t.figures + t.if_flagged if f.rows]


def test_every_row_behind_a_new_figure_exists_by_that_day_and_adds_up() -> None:
    key = {r["id"]: r for r in KEY}
    for case in LATER:
        for turn, figure in rows_of(case):
            assert figure.cents == sum(key[r["id"]]["cents"] for r in figure.rows)
            assert all(key[r["id"]]["seen"] <= turn.today for r in figure.rows)


@pytest.mark.parametrize(
    ("today", "extra"), [("2026-04-30", 0), ("2026-05-31", 1), ("2026-07-31", 1)]
)
def test_tags_match_a_second_reading_but_for_the_event_sent_again(today: str, extra: int) -> None:
    """The second reader pairs two ids only when the names are equal, so it counts the renamed copy once more."""
    tagged = {r["id"]: r["cents"] for r in KEY if r["seen"] <= today and r["group"] != "bill"}
    read = {k: r["cents"] for k, r in Book(load(EXPORT), today).counted().items()}
    more = {k: c for k, c in read.items() if k not in tagged}
    assert {k: c for k, c in read.items() if k in tagged} == tagged
    assert more == ({"card|lia-card|c9001": 13240} if extra else {})


def test_the_two_coffees_differ_only_in_id_and_hour() -> None:
    with open(os.path.join(EXPORT, "credit_cards.json"), encoding="utf-8") as handle:
        rows = [
            t for t in json.load(handle)[0]["transactions"] if "CAFETERIA" in t["transactionName"]
        ]
    differ = {k for k in rows[0] if rows[0][k] != rows[1][k]}
    assert len(rows) == 2 and differ == {"transactionId", "transactionDateTime"}


def test_opening_plus_in_minus_out_is_closing_over_every_raw_row() -> None:
    with open(os.path.join(EXPORT, "accounts.json"), encoding="utf-8") as handle:
        rows = json.load(handle)[0]["transactions"]
    balance = int(re.sub(r"\D", "", re.findall(r"R\$ [\d.,]+\d", last("v17").text)[0]))
    for row in rows:
        if row["transactionDateTime"].startswith("2026-07"):
            cents = int(row["transactionAmount"]["amount"].replace(".", ""))
            balance += cents if row["creditDebitType"] == "CREDITO" else -cents
    assert balance == last("v17").figures[0].cents

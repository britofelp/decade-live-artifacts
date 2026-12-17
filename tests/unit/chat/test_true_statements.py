"""True statements of kinds the checks once turned down, each beside a false one of the same shape."""

from __future__ import annotations

import pytest

from cashflow.chat import wording
from cashflow.web import texts

MOVED = "closed_months_moved_by_new_bank_data"
CHANGES = {
    "period": {"from": "2025-08", "to": "2026-08"},
    "changes": {
        "answers": 1,
        "other_changes": 0,
        "latest": [{"name": "Business K", "category": "Housing", "transactions": 7}],
        MOVED: {"months": ["2026-07"], "cause": "new data from the bank, not the person's changes"},
    },
}
FLOW = {
    "period": {"from": "2026-01", "to": "2026-06"},
    "cash_flow": {
        "months_with_more_spending_than_income": {"count": 2, "months": ["2026-02", "2026-04"]}
    },
}
NO_PLANS = {"period": {"from": "2026-01", "to": "2026-06"}, "open_instalments": {"purchases": 0}}
PLANS = {"period": {"from": "2026-01", "to": "2026-06"}, "open_instalments": {"purchases": 3}}

ENDS = {"period": {"from": "2026-01", "to": "2026-08", "data_ends": "2026-08-10"}}


def check(lang, text, known):
    with texts.use(lang):
        return wording.rejected(text, known, ["Business K"])


@pytest.mark.parametrize("lang, fine, bad, known", [
    # a month that stands in a list of the facts
    ("en", "Spending was above income in 2 months: February 2026 and April 2026.",
     "Spending was above income in 2 months: February 2026 and May 2026.", FLOW),
    ("pt", "A saída passou da entrada em 2 meses: fevereiro de 2026 e abril de 2026.",
     "A saída passou da entrada em 2 meses: fevereiro de 2026 e maio de 2026.", FLOW),
    # a closed month moves with the bank's data, never with what the person said
    ("en", "The total of July 2026 changed because the bank sent new data.",
     "Those changes moved the closed month of July 2026.", CHANGES),
    ("pt", "O total de julho de 2026 mudou porque chegaram dados novos do banco.",
     "Suas mudanças alteraram o mês fechado de julho de 2026.", CHANGES),
    ("en", "New bank data moved July 2026.", "July 2026 moved because of your changes, not the bank.", CHANGES),
    ("en", "July 2026 changed because the bank sent new data, not because of your correction.",
     "New bank data arrived and your correction moved July 2026.", CHANGES),
    ("en", "You gave 1 answer.", "Your answer raised the total of July 2026.", CHANGES),
    ("pt", "Você deu 1 resposta.", "Sua resposta aumentou julho de 2026.", CHANGES),
    ("en", "New bank data moved July 2026.", "July 2026 went up after your correction.", CHANGES),
    # a day of the facts without its year
    ("en", "The data goes only up to 10 August.", "The data goes only up to 12 August.", ENDS),
    ("en", "The data goes only up to August 10.", "The data goes only up to July 10.", ENDS),
    ("pt", "Os dados vão só até 10/08.", "Os dados vão só até 11/08.", ENDS),
    ("pt", "Os dados vão só até 10 de agosto.", "Os dados vão só até 8 de outubro.", ENDS),
    # why the person did something is in no data
    ("en", "The data does not say why you chose it.", "The data does not say how much you spent.", CHANGES),
    ("en", "The data does not say why you put it in that category.",
     "The data does not say why you put it there, nor your income.", CHANGES),
    ("pt", "Os dados não dizem por que você escolheu essa categoria.",
     "Os dados não dizem quanto você gastou nessa categoria.", CHANGES),
    ("pt", "Os dados não informam o motivo da sua escolha.", "Os dados não informam o valor da sua renda.", CHANGES),
    ("en", "The facts do not give the reason for your choice.", "The facts do not give your subscriptions.", CHANGES),
    # what a payment bought is in none either
    ("en", "The bank does not say what the payment was for.", "The bank does not say what the total was.", CHANGES),
    ("en", "The data does not show what was bought.", "The data does not show what was spent.", CHANGES),
    ("pt", "Os dados não mostram o que foi comprado.", "Os dados não mostram o que foi gasto.", CHANGES),
    # nothing there: true where the facts count zero
    ("en", "No other changes are recorded.", "No answers are recorded.", CHANGES),
    ("pt", "Não há outras mudanças registradas.", "Não há respostas registradas.", CHANGES),
    ("en", "There are no open installments in the data.", "There is no income in the data.", NO_PLANS),
])  # fmt: skip
def test_the_true_one_passes_and_the_false_one_does_not(lang, fine, bad, known):
    assert check(lang, fine, known) is None
    assert check(lang, bad, known)


def test_nothing_there_is_false_when_there_is_something():
    for lang, text in (("en", "There are no open installments in the data."),
                       ("pt", "Não há parcelas em aberto nos dados.")):  # fmt: skip
        assert check(lang, text, NO_PLANS) is None
        assert check(lang, text, PLANS)
    more = dict(CHANGES, changes=dict(CHANGES["changes"], other_changes=2))
    assert check("en", "No other changes are recorded.", more)

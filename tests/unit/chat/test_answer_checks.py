"""Replies the real model gave on 2026-12-15: some wrongly turned down, some wrong."""

import pytest

from cashflow.chat import intent, wording
from cashflow.web import texts
from cashflow.web import ui_data as ud

AVERAGE = "average_of_all_spending_one_offs_included_per_month_from_2025-09_to_2026-07"
COSTS = {
    "period": {"from": "2025-08", "to": "2026-08"},
    "costs": {
        "above_average": {
            "month": "2026-07",
            "categories": [
                {"category": "Seguros", "sum_of_month": "281.50", "average_per_month": "50.79"}
            ],
        },
        "subscriptions": {"total_per_month": "5182.51"},
        "all_spending": {AVERAGE: "78883.79"},
        "fees": {"sum_of_period": "9644.36", "interest": {"sum_of_period": "15.42"}},
    },
}
FLOW = {
    "cash_flow": {"average_per_month": {"income": "90000.00", "spending": "70000.00"}},
    "overview": {"spending": {"sum_of_month": "50000.00", "average_per_month": "81000.00"}},
}
SCHOOL = {
    "figures_are_only_of_categories": [{"category": "Educação"}],
    "recent_average": {"average_per_month": "5288.82", "from": "2026-04", "to": "2026-07"},
    "projection": {
        "from": "2026-09",
        "to": "2027-08",
        "per_month": "5288.82",
        "sum_of_months_ahead": "63465.84",
    },
}
PEOPLE = {
    "period": {"from": "2025-09", "to": "2026-07"},
    "total": {"sum_of_period": "205256.59"},
    "average_of_complete_months": {"average_per_month": "18560.53", "months": 11},
}
TOP = {
    "period": {"from": "2025-08", "to": "2026-08"},
    "largest_categories": [
        {"name": n, "sum_of_period": x}
        for n, x in (
            ("Transferências pessoais", "205256.59"),
            ("Transporte", "182040.82"),
            ("Serviços", "147800.51"),
        )
    ],
}


@pytest.mark.parametrize(
    "known, text",
    [
        (
            COSTS,
            "Em julho de 2026, Seguros ficou acima da média mensal (R$ 281,50, contra média de"
            " R$ 50,79 por mês). As assinaturas somam R$ 5.182,51 por mês, e a média de todas"
            " as despesas é R$ 78.883,79 por mês. Os juros somaram R$ 15,42, e tudo somou"
            " R$ 9.644,36 de agosto de 2025 a agosto de 2026.",
        ),
        (
            TOP,
            "No período de agosto de 2025 a agosto de 2026, a maior saída foi em transferências"
            " pessoais, com R$ 205.256,59, mas o banco não informa a finalidade desse dinheiro"
            " enviado a pessoas. Depois vêm transporte, com R$ 182.040,82, e serviços, com"
            " R$ 147.800,51.",
        ),
        (PEOPLE, "Em média, foram R$ 18.560,53 por mês, e o total foi R$ 205.256,59."),
        (
            dict(PEOPLE, figures_are_only_of_categories=[]),
            "A média por mês foi de R$ 18.560,53 entre setembro de 2025 e julho de 2026, e o banco"
            " não informa a finalidade desses valores, que se referem somente a essa categoria.",
        ),
        (PEOPLE, "Foram R$ 205.256,59, e o banco não informa a finalidade delas."),
        (
            SCHOOL,
            "Se o nível recente continuar, a Educação fica em média R$ 5.288,82 por mês. Esses"
            " números valem só para a categoria Educação, não para todos os gastos.",
        ),
        (PEOPLE, "O total mensal médio foi R$ 18.560,53."),
        (SCHOOL, "Se o nível recente continuar, 12 meses de Educação somam R$ 63.465,84."),
    ],
)
def test_a_right_reply_is_accepted(known, text):
    if "12 meses" in text:
        known = dict(known, projection=dict(known["projection"], months_ahead=12))
    assert wording.rejected(text, known, []) is None


@pytest.mark.parametrize(
    "known, text, why",
    [
        (
            PEOPLE,
            "Nos pagamentos que se repetiram de setembro de 2025 a julho de 2026, essa categoria"
            " somou R$ 18.560,53.",
            "18560.53 is an amount per month, not a sum",
        ),
        (PEOPLE, "A média foi de R$ 205.256,59.", "205256.59 is a sum"),
        (PEOPLE, "Foram R$ 205.256,59 por mês.", "205256.59 is a sum"),
        (PEOPLE, "Foram R$ 205.256,60.", "not in the facts: 205256.60"),
        (
            SCHOOL,
            "Não há valor de Educação separado nos dados. A média recente é R$ 5.288,82 por mês.",
            "says the data lacks",
        ),
        (SCHOOL, "A média recente de todas as saídas é R$ 5.288,82 por mês.", "not of all"),
        (PEOPLE, "O banco não informa a finalidade nem a renda.", "says the data lacks"),
        (COSTS, "Vale a pena cortar Seguros.", "advice"),
        # the sentence a real reply had, and others that say the same
        (COSTS, "O gasto recorrente foi de R$ 78.883,79.", "one-offs included"),
        (COSTS, "A média de gastos recorrentes é R$ 78.883,79 por mês.", "one-offs included"),
        (COSTS, "Em um mês típico saíram R$ 78.883,79.", "one-offs included"),
        (COSTS, "Saem R$ 78.883,79 por mês em gastos fixos.", "one-offs included"),
        (FLOW, "Num mês típico entram R$ 90.000,00 e saem R$ 70.000,00.", "one-offs included"),
        (COSTS, "Uma. Duas. Três. Quatro. Cinco.", "too long"),
    ],
)
def test_a_wrong_reply_is_rejected_with_its_reason(known, text, why):
    assert why in (wording.rejected(text, known, []) or "")


def test_a_ranking_needs_every_entry():
    text = (
        "Primeiro vêm transferências pessoais, com R$ 205.256,59, e transporte, com R$ 182.040,82."
    )
    full = [x["sum_of_period"] for x in TOP["largest_categories"]]
    assert "not complete" in wording.rejected(text, TOP, [], full)
    assert wording.rejected(text[:-1] + ", e serviços, com R$ 147.800,51.", TOP, [], full) is None


@pytest.mark.parametrize(
    "text, words, want",
    [
        ("quanto gastei com mercado e qual meu saldo na conta?", "mercado", ["groceries"]),
        ("how much on groceries?", "groceries", ["groceries"]),
        ("gastos com restaurante", "restaurante", ["restaurants"]),
        ("quanto paguei de escola", "escola", ["education"]),
        ("how much did school cost", "school", ["education"]),
        ("gastos com mercado na descrição", "mercado", []),
        ("quanto paguei ao favorecido mercado", "mercado", []),
        ("payee called school", "school", []),
        ("quanto gastei com drone", "drone", []),
        ("outras coisas", "outras", []),
    ],
)
def test_a_word_that_names_a_category_means_the_category(text, words, want):
    assert intent.categories(text, [[words]], ud.LABELS) == want


# ---------------------------------------------------------------- what a total leaves out

EVERY = {"left_out": "x", "sum_of_period": "10.00"}


@pytest.mark.parametrize(
    "lang, text",
    [
        ("pt", "Esse total é de todo o dinheiro que saiu da sua conta."),
        ("pt", "Foi tudo o que saiu em julho de 2026."),
        ("pt", "É todo o dinheiro que entrou no período."),
        ("en", "This is all the money that left your account."),
        ("en", "It covers everything that went out."),
        ("en", "That is all of the money that came in."),
    ],
)
def test_a_total_is_not_all_the_money(lang, text):
    with texts.use(lang):
        assert wording.not_all(text, EVERY)
        assert "own accounts" in wording.rejected(text, EVERY, [])
        assert wording.not_all(text, {"figures_are_only_of_categories": [1]})
        assert not wording.not_all(text, {})  # all that went to one payee can be true


@pytest.mark.parametrize(
    "lang, text",
    [
        ("pt", "Isso não é todo o dinheiro que saiu da sua conta."),
        ("pt", "Ficam de fora movimentos entre contas próprias, investimentos e câmbio."),
        ("pt", "O valor não inclui movimentos entre contas próprias, aplicações e câmbio."),
        ("en", "Not all the money that left your account is counted."),
        (
            "en",
            "This does not include moves between own accounts, investments and currency exchange.",
        ),
        (
            "en",
            "Moves between your own accounts, investments and currency exchange are not included.",
        ),
    ],
)
def test_what_it_leaves_out_can_be_said(lang, text):
    with texts.use(lang):
        assert wording.rejected(text, EVERY, []) is None


def test_the_data_has_currency_exchange_so_it_cannot_be_called_missing():
    with texts.use("en"):
        assert wording.rejected("The data does not include currency exchange.", EVERY, [])

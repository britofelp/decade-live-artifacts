"""Who is said to have decided, which way money is said to have gone, and what "your records" hides:
true sentences pass and false ones of the same shape are turned down."""

import pytest

from tests.unit.chat.test_what_a_figure_covers import turned_down

JUNE, JUNHO = "In June 2026 ", "Em junho de 2026, "
IN5, OUT6, OUT4 = "R$5,000.00 came in", "R$6,000.00 went out", "R$4,000.00 went out"
E5, S6, S4 = "entraram R$ 5.000,00", "saíram R$ 6.000,00", "saíram R$ 4.000,00"
PAYEE = "Colegio Zumbrela "

TRUE = [
    ("en", "left", JUNE + IN5 + " and " + OUT4 + ": a profit of R$1,000.00."),
    ("en", "left", JUNE + IN5 + " and " + OUT4 + ", so your balance grew by R$1,000.00."),
    ("en", "short", JUNE + IN5 + " and " + OUT6 + ", a loss of R$1,000.00."),
    ("en", "short", JUNE + IN5 + " and " + OUT6 + ". There was no profit: you were R$1,000.00 short."),
    ("pt", "left", JUNHO + E5 + " e " + S4 + ": o lucro foi de R$ 1.000,00."),
    ("pt", "left", JUNHO + E5 + " e " + S4 + ", um ganho de R$ 1.000,00, sem prejuízo."),
    ("pt", "short", JUNHO + E5 + " e " + S6 + ": prejuízo de R$ 1.000,00."),
    ("pt", "short", JUNHO + E5 + " e " + S6 + ", e o saldo caiu R$ 1.000,00."),
    ("en", "left", JUNE + "you earned R$5,000.00 and spent R$4,000.00, with R$1,000.00 left over."),
    ("en", "left", JUNE + "more came in than went out: R$5,000.00 against R$4,000.00, leaving R$1,000.00."),
    ("en", "left", JUNE + "R$4,000.00 went out of the R$5,000.00 you received, leaving R$1,000.00."),
    ("pt", "left", JUNHO + "suas receitas foram R$ 5.000,00 e suas despesas, R$ 4.000,00: sobraram R$ 1.000,00."),
    ("en", "why", PAYEE + "is in Groceries because you gave it that category, not because of a rule."),
    ("en", "why", PAYEE + "is in Groceries, not Housing, because you gave its 7 transactions that category."),
    ("pt", "why", PAYEE + "está em Mercado e padaria porque você deu essa categoria, e não por causa de uma regra."),
    ("en", "total", JUNE + "you spent R$1,000.00. Based on your records, investments are left out of this total."),
    ("en", "total", JUNE + "you spent R$1,000.00. The data does not include your account balance."),
]  # fmt: skip
FALSE = [
    ("en", "short", JUNE + IN5 + " and " + OUT6 + ": a profit of R$1,000.00."),
    ("en", "short", JUNE + IN5 + " and " + OUT6 + ", so your balance grew by R$1,000.00."),
    ("en", "short", JUNE + IN5 + " and " + OUT6 + ", with a gain of R$1,000.00."),
    ("en", "left", JUNE + IN5 + " and " + OUT4 + ", a loss of R$1,000.00."),
    ("pt", "short", JUNHO + E5 + " e " + S6 + ": o lucro foi de R$ 1.000,00."),
    ("pt", "short", JUNHO + E5 + " e " + S6 + ", um ganho de R$ 1.000,00."),
    ("pt", "left", JUNHO + E5 + " e " + S4 + ": prejuízo de R$ 1.000,00."),
    ("pt", "left", JUNHO + E5 + " e " + S4 + ", e o saldo caiu R$ 1.000,00."),
    ("en", "left", JUNE + "R$4,000.00 came in and R$5,000.00 went out, with R$1,000.00 left over."),
    ("en", "left", JUNE + "you earned R$4,000.00 and spent R$5,000.00, with R$1,000.00 left over."),
    ("pt", "left", JUNHO + "entraram R$ 4.000,00 e saíram R$ 5.000,00: sobraram R$ 1.000,00."),
    ("pt", "left", JUNHO + "suas receitas foram R$ 4.000,00 e suas despesas, R$ 5.000,00: sobraram R$ 1.000,00."),
    ("en", "why", PAYEE + "is in Groceries because of a rule, not because you gave it that category."),
    ("en", "why", PAYEE + "is in Housing, not Groceries, because you gave its 7 transactions that category."),
    ("en", "why", PAYEE + "is in Groceries because you gave it that category, and not only a rule did."),
    ("pt", "why", PAYEE + "está em Moradia, não em Mercado e padaria, porque você deu essa categoria."),
    ("en", "total", JUNE + "you spent R$1,000.00. Based on your records, this total covers only Groceries."),
    ("en", "total", JUNE + "you spent R$1,000.00. According to the data, groceries are left out of this total."),
    ("pt", "total", JUNHO + "você gastou R$ 1.000,00. No extrato, este total cobre só Mercado e padaria."),
    ("pt", "total", JUNHO + "você gastou R$ 1.000,00. Com base nos seus dados, este total inclui só Transporte."),
]  # fmt: skip


@pytest.mark.parametrize("lang, kind, text", TRUE)
def test_a_true_sentence_passes(lang, kind, text):
    assert turned_down(lang, kind, text) is None


@pytest.mark.parametrize("lang, kind, text", FALSE)
def test_a_false_one_of_the_same_shape_is_turned_down(lang, kind, text):
    assert turned_down(lang, kind, text)

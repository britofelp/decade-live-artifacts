"""Which months a figure is said of, what an overview says, and claims turned down by mistake.

The replies are the real model's of 2026-12-15, with other names for the payees."""

import pytest
import test_chat_questions as tq
from test_chat_answers import chat  # noqa: F401
from test_chat_languages import MONEY, put

from cashflow.chat import wording
from cashflow.web import texts

BEFORE = "_from_2025-09_to_2026-06"
ELEVEN = "_from_2025-09_to_2026-07"
PERIOD = {
    "from": "2025-08",
    "to": "2026-08",
    "first_month_complete": False,
    "data_starts": "2025-08-12",
    "last_month_complete": False,
    "data_ends": "2026-08-11",
}


def part(month, average):
    return {"sum_of_month": month, "average_per_month" + BEFORE: average}


ALL = {
    "period": PERIOD,
    "overview": {
        "month": "2026-07",
        "averages_cover": {"from": "2025-09", "to": "2026-06", "complete_months": 10},
        "income": part("265880.60", "104002.38"),
        "spending": part("50987.14", "81672.44"),
        "income_minus_spending": {
            "value": "214893.46",
            "average_per_month" + BEFORE: {"value": "22329.95", "is": "left over"},
        },
        "biggest_changes": [part("229865.04", "75844.46")],
    },
    "cash_flow": {
        "averages_cover": {"from": "2025-09", "to": "2026-07", "complete_months": 11},
        "average_per_month" + ELEVEN: {"income": "118718.59", "spending": "78882.87"},
    },
    "one_offs": {"sum_of_period": "185015.12", "average_per_month" + ELEVEN: {"x": "16446.95"}},
}
LEAD = (["265880.60", "50987.14"], ["104002.38", "81672.44"])
PT = (
    "Em julho de 2026, mês completo, entraram R$ 265.880,60 e saíram R$ 50.987,14, sobrando"
    " R$ 214.893,46. Em média por mês, de %s de 2025 a %s de 2026, as receitas somaram"
    " R$ 104.002,38 e os gastos R$ 81.672,44, deixando uma sobra média de R$ 22.329,95 por mês. O"
    " Salário de julho foi de R$ 229.865,04, bem acima da média mensal de R$ 75.844,46."
)
EN = (
    "In July 2026, the last complete month, R$265,880.60 came in and R$50,987.14 went out. On"
    " average per month from %s 2025 to %s 2026, R$104,002.38 came in and R$81,672.44 went out."
)


def check(lang, text, known=ALL, names=(), **more):
    with texts.use(lang):
        return wording.rejected(text, known, list(names), **more)


def test_an_average_is_not_said_of_the_whole_period():
    why = check("pt", PT % ("agosto", "agosto"))
    assert why == "104002.38 is the figure of 2025-09 to 2026-06, not of 2025-08 to 2026-08"
    assert check("pt", PT % ("setembro", "junho"), lead=LEAD, most=3) is None
    assert "104002.38 is the figure of" in check("en", EN % ("August", "August"))
    assert check("en", EN % ("September", "June"), lead=LEAD, most=3) is None


@pytest.mark.parametrize(
    "lang, text",
    [
        ("en", "On average, between August 2025 and August 2026, it was R$118,718.59 per month."),
        ("en", "Income averaged R$118,718.59 per month from September 2025 to June 2026."),
        ("en", "Income averaged R$118,718.59 per month from July to June 2026."),
        ("en", "One-offs came to R$16,446.95 per month, from August 2025 to August 2026."),
        ("en", "In June 2026, R$265,880.60 came in."),
        ("en", "From September 2025 to July 2026, one-offs came to R$185,015.12 in total."),
        ("pt", "Custos: em média R$ 16.446,95 por mês, de agosto de 2025 a agosto de 2026."),
        ("pt", "Em média, entre agosto de 2025 e agosto de 2026, entraram R$ 118.718,59 por mês."),
        ("pt", "Em junho de 2026 entraram R$ 265.880,60."),
    ],
)
def test_a_figure_of_other_months_is_turned_down(lang, text):
    assert "is the figure of" in check(lang, text)


@pytest.mark.parametrize(
    "lang, text",
    [
        ("en", "Income averaged R$118,718.59 per month from September 2025 to July 2026."),
        ("en", "From August 2025 to August 2026, one-offs came to R$185,015.12 in total."),
        ("en", "In July 2026, R$265,880.60 came in, against an average of R$104,002.38 a month."),
        ("pt", "De setembro de 2025 a julho de 2026, entraram em média R$ 118.718,59 por mês."),
        ("pt", "Em julho de 2026 entraram R$ 265.880,60, e a média por mês é de R$ 104.002,38."),
    ],
)
def test_a_figure_of_its_own_months_passes(lang, text):
    assert check(lang, text) is None


def test_an_overview_starts_with_the_last_complete_month_and_compares():
    late = "On average R$104,002.38 came in per month. In July 2026, R$265,880.60 came in."
    assert "the first sentence" in check("en", late, lead=LEAD)
    alone = "In July 2026, R$265,880.60 came in and R$50,987.14 went out."
    assert "compare" in check("en", alone, lead=LEAD)


ASKED = ["como estao minhas financas?", "how are my finances?"]


@pytest.mark.parametrize("text", ASKED)
@pytest.mark.parametrize("extra", [[], ["cash_flow", "one_offs", "fees"]])
def test_an_overview_has_at_most_four_sentences(chat, text, extra):  # noqa: F811
    item = next(x for x in MONEY if x["text"] == text)
    plan = dict(tq.the_plan(item))
    plan["facts"] = ["overview"] + extra
    m = put(chat, item, "pt", plan)
    assert m["status"] == "answer"
    assert wording.sentences(m["text"]) <= 4
    last = texts.TEXTS[m["lang"]]["said.unexplained"].split("{unknown}")[0].split("({value})")[1]
    assert last in m["text"].split(". ")[-1]
    told = chat.claude.facts[-1]["facts"]
    assert not set(told) & {"cash_flow", "one_offs", "subscriptions", "fees", "unexplained"}
    assert not extra or len(m["numbers"]) > 20  # the rest is in the list


@pytest.mark.parametrize("item", MONEY, ids=lambda x: ascii(x["text"])[1:45])
def test_what_code_writes_says_each_figure_of_its_own_months(chat, item):  # noqa: F811
    chat.claude.words = ["."]  # turned down twice: code writes the answer
    m = put(chat, item, "pt")
    if chat.claude.facts:
        with texts.use(m["lang"]):
            assert wording.wrong_period(m["text"], chat.claude.facts[-1]["facts"], []) is None


JEWELLER = {
    "pt": "Joalheria (vários estabelecimentos, MCC 5944)",
    "en": "Joalheria (several shops, MCC 5944)",
}
TRUE = [
    ("pt", "O banco não informa a finalidade desses envios."),
    ("pt", "Pessoa AM (Transferências pessoais, dezembro de 2025, R$ 18.888,10, sem finalidade"
           " informada pelo banco) e Joalheria (vários estabelecimentos, MCC 5944; Compras, agosto"
           " de 2026, R$ 4.098,72)."),
    ("en", "Person AM R$18,888.10 (December 2025, purpose not given by the bank), and Joalheria"
           " R$4,098.72 (August 2026, a month covered only in part)."),
    ("en", "The largest are transfers with people (R$205,256.59, no purpose given by the bank),"
           " Transport (R$182,040.82), Services (R$147,800.51), No category (R$70,980.04, no"
           " purpose given by the bank), and Travel (R$60,697.85)."),
    ("en", "August 2026 is not fully covered by the data."),
    ("pt", "Os maiores são Pessoa AF e Pessoa AM, e o banco não informa a finalidade de nenhum"
           " deles."),
    ("en", "The largest are Transport (R$182,040.82), No category (R$70,980.04) and Travel"
           " (R$60,697.85), and the bank gives no purpose for Transfers with people or No"
           " category."),
    ("pt", "Agosto de 2026 não está coberto por inteiro nos dados."),
]  # fmt: skip
FALSE = [
    ("pt", "O banco não informa a finalidade das compras de supermercado."),
    ("pt", "O banco não informa os envios."),
    ("en", "There is no category for Travel in the data."),
    ("pt", "Nenhum salário aparece nos dados."),
    ("pt", "Os dados não mostram a renda (R$ 10,00 em agosto)."),
    ("pt", "Pessoa AM (R$ 18.888,10, sem renda informada nos dados) e Joalheria."),
    ("en", "The data does not show your salary (R$10.00, a month covered only in part)."),
    ("en", "Person AM (R$18,888.10, the salary is not in the data), and Transport (R$1.00)."),
    ("en", "The figure is not in the data (your salary)."),
    ("en", "July 2026 is not fully covered by the data."),
    ("pt", "Julho de 2026 não está coberto por inteiro nos dados."),
]


@pytest.mark.parametrize("lang, text", TRUE)
def test_a_true_gap_passes(lang, text):
    with texts.use(lang):
        assert wording.false_lack(text, ["2025-08", "2026-08"]) is None


@pytest.mark.parametrize("lang, text", FALSE)
def test_a_false_gap_does_not(lang, text):
    with texts.use(lang):
        assert wording.false_lack(text, ["2025-08", "2026-08"])


@pytest.mark.parametrize("lang", texts.LANGS)
def test_a_code_that_is_part_of_a_name_is_known_and_another_is_not(lang):
    known = {"period": PERIOD}
    assert check(lang, "Joalheria, MCC 5944.", known, [JEWELLER[lang]]) is None
    assert "5945" in check(lang, "Joalheria, MCC 5945.", known, [JEWELLER[lang]])
    assert "5944" in check(lang, "Joalheria, MCC 5944.", known, ["Joalheria"])


def test_days_that_cross_a_month_are_not_another_period():
    """The period of a range of days is written with its days, in the facts and in the text."""
    days = {"from": "2026-05-28", "to": "2026-06-03", "first_day": 28, "last_day": 3}
    known = {
        "period": days,
        "total": {"sum_of_period": "900.00"},
        "largest_payees": [{"name": "Mercado Azul", "sum_of_period": "300.00"}],
    }
    text = "De 28 de maio a 3 de junho de 2026, saíram R$ 900,00, e R$ 300,00 foram para Mercado Azul."
    assert check("pt", text, known, ["Mercado Azul"]) is None
    text = "From 28 May 2026 to 3 June 2026, R$300.00 went to Mercado Azul."
    assert check("en", text, known, ["Mercado Azul"]) is None

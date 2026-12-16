"""The checks of a worded answer, in English: right replies pass and wrong ones are turned down."""

from __future__ import annotations

from tests.helpers import chat_questions as cq
import pytest
from tests.helpers.question_page import PAIRS

from cashflow.chat import wording
from cashflow.web import texts


def test_the_set_has_every_question_in_both_languages():
    assert set(cq.TWINS) == {x["text"] for x in cq.QUESTIONS}
    unclear = {"iof ta quanto?", "ganho mais do q gasto?", "pra onde vai meu dinheiro"}
    for a, b in PAIRS:
        langs = {texts.language_of(x["text"]) for x in (a, b)} - {None}
        assert len(langs) == 2 or a["text"] in unclear or b["text"] in unclear, (
            a["text"],
            b["text"],
        )


PEOPLE = {
    "period": {"from": "2025-09", "to": "2026-07"},
    "total": {"sum_of_period": "205256.59"},
    "average_of_complete_months": {"average_per_month": "18560.53", "months": 11},
}
SCHOOL = {
    "figures_are_only_of_categories": [{"category": "Education"}],
    "recent_average": {"average_per_month": "5288.82", "from": "2026-04", "to": "2026-07"},
    "stable": {"spread_percent": "3.2", "counts_as_equal_up_to_percent": 10},
    "projection": {"months_ahead": 12, "sum_of_months_ahead": "63465.84"},
    "last_day_of_data": "2026-08-11",
}
AVERAGE = "average_of_all_spending_one_offs_included_per_month_from_2025-09_to_2026-07"
COSTS = {
    "period": {"from": "2025-08", "to": "2026-08"},
    "costs": {
        "above_average": {
            "month": "2026-07",
            "categories": [
                {"category": "Insurance", "sum_of_month": "281.50", "average_per_month": "50.79"}
            ],
        },
        "subscriptions": {"total_per_month": "5182.51"},
        "all_spending": {AVERAGE: "78883.79"},
        "fees": {"sum_of_period": "9644.36", "interest": {"sum_of_period": "15.42"}},
    },
}
RIGHT = [
    (
        COSTS,
        "In July 2026, Insurance was above its monthly average (R$281.50, against an average of"
        " R$50.79 per month). Subscriptions come to R$5,182.51 per month, and all"
        " spending averages R$78,883.79 a month. Interest came to R$15.42, and all the fees added up to"
        " R$9,644.36 from August 2025 to August 2026.",
    ),
    (PEOPLE, "On average it was R$18,560.53 per month, and the total was R$205,256.59."),
    (
        PEOPLE,
        "The monthly average was R$18,560.53 between September 2025 and July 2026, and the bank does"
        " not give the purpose of these amounts, which are for this category only.",
    ),
    (PEOPLE, "It was R$205,256.59, and the bank doesn’t say what it was for."),
    (PEOPLE, "The average monthly total was R$18,560.53."),
    (
        SCHOOL,
        "If the recent level continues, Education stays at R$5,288.82 per month on average. These"
        " figures are for Education only, not for all your spending.",
    ),
    (SCHOOL, "If the recent level continues, 12 months of Education come to R$63,465.84 in total."),
    (SCHOOL, "The data goes up to August 11, 2026, and the months varied by 3.2%."),
    (SCHOOL, "The data goes up to 11 August 2026; since Apr 2026 the level has been steady."),
]
WRONG = [
    (
        PEOPLE,
        "Payments from September 2025 to July 2026 added up to R$18,560.53.",
        "per month, not a sum",
    ),
    (PEOPLE, "The average was R$205,256.59.", "205256.59 is a sum"),
    (PEOPLE, "It was R$205,256.59 per month.", "205256.59 is a sum"),
    (PEOPLE, "It was R$205,256.60.", "not in the facts: 205256.60"),
    (PEOPLE, "It was R$ 205.256,59 in total.", "not in the facts"),
    (PEOPLE, "It was R$205,256.59 up to August 2026.", "not in the facts: 2026-08"),
    (SCHOOL, "The data goes up to 12 August 2026.", "not in the facts"),
    (SCHOOL, "The months varied by up to 10%.", "the rule of 10%"),
    (SCHOOL, "The months are within 10% of each other.", "the rule of 10%"),
    (
        SCHOOL,
        "There is no separate Education figure in the data. It is R$5,288.82 per month.",
        "lacks",
    ),
    (SCHOOL, "The recent average of all your spending is R$5,288.82 per month.", "not of all"),
    (PEOPLE, "The bank does not report the purpose or the income.", "lacks"),
    (PEOPLE, "The data covers an unknown period.", "period is unknown"),
    (PEOPLE, "The period is not specified in the data.", "period is unknown"),
    (COSTS, "It would be worth cutting Insurance.", "advice"),
    (COSTS, "A typical month had R$78,883.79.", "one-offs included"),
    (COSTS, "Recurring spending was R$78,883.79.", "one-offs included"),
    (COSTS, "You spent R$78,883.79 a month on recurring expenses.", "one-offs included"),
    (COSTS, "You should look at Insurance.", "advice"),
    (COSTS, "Consider cancelling a subscription.", "advice"),
    (COSTS, "You could save on fees.", "advice"),
    (COSTS, "One. Two. Three. Four. Five.", "too long"),
    (
        PEOPLE,
        "The total was R$205,256.59. O banco não informa o motivo.",
        "not every sentence is in English",
    ),
]


@pytest.mark.parametrize("known, text", RIGHT)
def test_a_right_english_reply_is_accepted(known, text):
    with texts.use("en"):
        assert wording.rejected(text, known, []) is None


@pytest.mark.parametrize("known, text, why", WRONG)
def test_a_wrong_english_reply_is_rejected_with_its_reason(known, text, why):
    with texts.use("en"):
        assert why in (wording.rejected(text, known, []) or "")


@pytest.mark.parametrize("text", [
    "The data does not include income.", "The statements don't show your subscriptions, only the spending.",
    "There's no information about the installments.", "Income is not in the data.", "The data lacks your categories.",
    "The data does not show the balance for the month.", "Your spending is not recorded.",
])  # fmt: skip
def test_a_false_claim_in_english_is_found(text):
    assert wording.false_lack(text)


@pytest.mark.parametrize("text", [
    "The data doesn't include account balances or the value of investments.", "No interest was charged in May 2026.",
    "The bank gives no purpose for money sent to people.", "The data shows nothing after 11 August 2026.",
    "The data for August 2026 does not include every day.", "No installment ends in May 2026.",
    "Spending did not exceed income in May 2026.", "The account balance is not in the data.",
])  # fmt: skip
def test_a_true_english_sentence_passes(text):
    assert wording.false_lack(text) is None

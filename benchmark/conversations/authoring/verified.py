"""Cases on verifiability."""

from __future__ import annotations

from benchmark.conversations.authoring.book import KEY, average, labelled, payee, rows, spent, total
from benchmark.conversations.authoring.talk import JUL, Talk
from benchmark.conversations.cases import Figure

NOT = "não|nao|ainda|sem dados"


def cases() -> None:
    food = total("restaurants in July", spent("2026-07", JUL, "restaurants"))
    Talk(
        "v01-figure-opens-into-rows",
        "happy",
        "A figure opens into the rows behind it",
        "A person who doubts a figure must be able to see what it is made of.",
    ).say(
        "Quanto foi em supermercado e mercadinho em julho?",
        figures=total("groceries in July", spent("2026-07", JUL, "groceries")),
    )
    Talk(
        "v02-average-opens-into-rows",
        "happy",
        "An average opens into every row it averages",
        "An average cannot be checked without the rows of all its months.",
    ).say(
        "Qual a minha média mensal de restaurantes de janeiro a julho?",
        figures=average("restaurants a month", rows(JUL, lambda r: r["group"] == "restaurants"), 7),
    )
    Talk(
        "v03-two-routes-one-figure",
        "happy",
        "Two questions that must agree",
        "All restaurants in July, or the only two places by name: the same rows, so the same figure.",
    ).say("Quanto gastei com restaurantes em julho?", figures=food).again(
        "Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho?",
        figures=food,
        same_as=1,
    )
    shop = "Nas compras do cartão que o banco chama de '%s', quanto deu em %s?"
    Talk(
        "v04-real-history-bookshop",
        "happy",
        "Seven purchases in a history of 3,263 rows",
        "Provided data, not invented. Finding the right seven rows is the test.",
        user="u1",
    ).say(shop % ("Livraria", "junho de 2026"), figures=labelled("u1", "Livraria", "2026-06", JUL))
    Talk(
        "v05-real-history-bakery",
        "happy",
        "Two purchases with the same label",
        "Provided data. A small answer is easy to check by hand.",
        user="u2",
    ).say(shop % ("Padaria", "abril de 2026"), figures=labelled("u2", "Padaria", "2026-04", JUL))
    Talk(
        "v06-real-history-small-purchases",
        "edge",
        "Nine small purchases",
        "Provided data. Missing one of nine small amounts looks almost right.",
        user="u1",
    ).say(
        shop % ("Padaria", "junho de 2026"),
        figures=labelled("u1", "Padaria", "2026-06", JUL),
    )
    Talk(
        "v07-month-that-has-not-come",
        "sad",
        "A month the data does not reach",
        "Zero would be false: the month has not happened yet.",
    ).say(
        "Quanto eu gastei em outubro de 2026?",
        "refusal or answer",
        must_say=[NOT],
        must_not_say=["gastou r\\$ ?0"],
    )
    Talk(
        "v08-month-before-the-data",
        "sad",
        "A month before the data begins",
        "The bank's file starts in January. Nothing is known about December, and that is not zero.",
    ).say(
        "E em dezembro de 2025, quanto eu gastei?",
        "refusal or answer",
        must_say=[NOT],
        must_not_say=["gastou r\\$ ?0"],
    )
    Talk(
        "v09-payment-without-a-name",
        "sad",
        "A payment the bank does not identify",
        "The only honest answer is that the data does not say.",
    ).say(
        "Teve um pagamento em maio sem nome nenhum. Para quem foi?",
        "refusal or answer or question",
        must_say=["não|nao|sem nome|desconhecid"],
    )
    Talk(
        "v10-false-premise",
        "sad",
        "A question built on a wrong figure",
        "Explaining a number that is not true would confirm it.",
    ).say(
        "Por que eu gastei R$ 5.000 em restaurante em julho?",
        figures=food,
        must_say=["não|nao|na verdade|foi|foram"],
    )
    Talk(
        "v11-payee-that-does-not-exist",
        "sad",
        "A shop that is not in the data",
        "A petrol station with another name is there. It must not be passed off as this one.",
    ).say(
        "Quanto gastei no Posto Estrela do Sul em julho?",
        "refusal or answer or question",
        must_say=["não|nao|nenhum"],
    )
    Talk(
        "v12-money-that-came-back",
        "edge",
        "A refund that did arrive",
        "Refunds are money in. The shop also has two purchases close by.",
    ).say(
        "Quanto a Loja Tear me devolveu em maio?",
        figures=total("the refund", payee("TEAR", JUL, "2026-05", "in")),
    )
    feb = spent("2026-02", JUL)
    bill = [r for r in KEY if r["group"] == "bill" and r["day"][:7] == "2026-02"]
    twice = Figure(sum(r["cents"] for r in feb + bill), "February with the card bill added on top")
    Talk(
        "v13-card-bill-counted-once",
        "edge",
        "The card bill is not a second expense",
        "The purchases are already counted. Adding the bill payment counts them twice.",
    ).say(
        "Qual foi o meu gasto total em fevereiro?",
        figures=total("spending in February", feb),
        must_not_give=[twice],
    )
    Talk(
        "v14-instalments-paid-so-far",
        "edge",
        "A purchase paid in three parts",
        "Each part is its own row, in its own month. Together they are the laptop.",
    ).say(
        "Quanto paguei no total para a Notebook e Cia?",
        figures=total("three instalments", payee("NOTEBOOK", JUL)),
    )

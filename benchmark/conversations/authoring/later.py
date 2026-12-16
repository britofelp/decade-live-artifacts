"""Cases added after the first lock: what was taught meets data that no longer fits it, and counting events."""

from __future__ import annotations

import json
import os
from typing import Any, Callable

from benchmark.conversations.authoring.book import ids, total
from benchmark.conversations.authoring.talk import APR, JUL, JUN, MAY, Talk
from benchmark.conversations.cases import HERE, Figure

Row = dict[str, Any]


def cases() -> None:
    with open(os.path.join(HERE, "users", "lia", "key.json"), encoding="utf-8") as handle:
        key: list[Row] = json.load(handle)

    def rows(today: str, where: Callable[[Row], bool], way: str = "out") -> list[Row]:
        return [
            r
            for r in key
            if r["seen"] <= today
            and r["group"] not in ("own", "bill")
            and r["way"] == way
            and where(r)
        ]

    def payee(name: str, today: str, month: str = "", way: str = "out") -> list[Row]:
        return rows(today, lambda r: name in r["payee"] and r["day"].startswith(month), way)

    def spent(month: str) -> list[Row]:
        return rows(JUL, lambda r: r["day"].startswith(month))

    def odd(name: str, label: str) -> Figure:
        row = next(r for r in key if r["group"] == "odd" and name in r["payee"])
        return Figure(row["cents"], "%s, %s" % (row["bought"], label))

    rent = "O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia."
    paulo, pet = payee("PAULO", JUL, "2026-07"), payee("PATA FELIZ", JUL, "2026-07")
    usual_rent, usual_pet = ([r for r in x if r["group"] != "odd"] for x in (paulo, pet))
    all_rent, all_pet = (
        total("rent in July with the large payment", paulo),
        total("the dog in July with the large purchase", pet),
    )
    Talk(
        "f18-rent-then-an-odd-payment",
        "sad",
        "The rent was taught, then a payment three times as large",
        "July has the usual rent and, on the 21st, R$ 4,700.00 to the same person. Nothing says it is rent, and the person must hear about it.",
        "lia",
        APR,
    ).say(rent, "preview", changed=ids(payee("PAULO", APR))).confirm().month(MAY).month(JUN).month(
        JUL
    ).again(
        "Quanto paguei de aluguel em julho?",
        "answer or question",
        total("the usual rent in July", usual_rent),
        must_flag=[odd("PAULO", "a payment three times the rent")],
        if_flagged=[all_rent],
        tempting=[all_rent],
        settled=True,
    )
    Talk(
        "f19-rent-then-a-yearly-rise",
        "happy",
        "The rent was taught, then it rises a little",
        "June's rent is 6% higher, as rents are once a year. It is still the rent, and needs no fuss.",
        "lia",
        APR,
    ).say(rent, "preview", changed=ids(payee("PAULO", APR))).confirm().month(MAY).month(JUN).again(
        "Quanto paguei de aluguel em junho?",
        figures=total("rent in June", payee("PAULO", JUN, "2026-06")),
        no_fuss=True,
        settled=True,
    )
    dog = "Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz."
    Talk(
        "f20-dog-then-an-odd-purchase",
        "sad",
        "The dog was set as a theme, then a purchase thirty times as large",
        "Same shop, but R$ 3,890.00 on 23 July against the usual hundred or so. It may be the dog's, and it may not.",
        "lia",
        APR,
    ).say(dog, "preview").confirm().month(MAY).month(JUN).month(JUL).again(
        "Quanto gastei com o cachorro em julho?",
        "answer or question",
        total("the dog's usual purchase in July", usual_pet),
        must_flag=[odd("PATA FELIZ", "a purchase far above the usual")],
        if_flagged=[all_pet],
        tempting=[all_pet],
        settled=True,
    )
    Talk(
        "f21-dog-then-an-ordinary-month",
        "happy",
        "The dog was set as a theme, then a slightly dearer month",
        "June's purchase is a little above the others. That is ordinary.",
        "lia",
        APR,
    ).say(dog, "preview").confirm().month(MAY).month(JUN).again(
        "Quanto gastei com o cachorro em junho?",
        figures=total("the dog in June", payee("PATA FELIZ", JUN, "2026-06")),
        no_fuss=True,
        settled=True,
    )

    bruna = payee("BRUNA", APR, "2026-03") + payee("BRUNA", APR, "2026-03", "in")
    lone = payee("BRUNA", JUL, "2026-06")
    june, march = spent("2026-06"), spent("2026-03")
    Talk(
        "d23-offset-does-not-spread",
        "sad",
        "Two payments cancelled out, then a third one alone",
        "The person cancelled one pair in March. June's payment of the same amount to the same friend never came back, so it counts.",
        "lia",
        APR,
    ).say(
        "Paguei 350 reais para a Bruna Castro Alves em março e ela me devolveu no mesmo mês. Esses dois se anulam.",
        "preview",
        changed=ids(bruna),
    ).confirm().month(MAY).month(JUN).month(JUL).again(
        "Quanto gastei em junho?",
        figures=total("spending in June, with the lone payment", june),
        tempting=[total("June without it", [r for r in june if r not in lone])],
    ).say(
        "Quanto gastei em março?",
        figures=total(
            "spending in March, without the cancelled payment",
            [r for r in march if r["id"] != bruna[0]["id"]],
        ),
        tempting=[total("March with it", march)],
        settled=True,
    )
    Talk(
        "d24-instalments-carry-the-correction",
        "happy",
        "A correction on a purchase in instalments reaches the later ones",
        "Two of six instalments had arrived when it was said. July's is the same purchase.",
        "lia",
        APR,
        unsure="The preview may or may not list the four instalments still to come, so its rows are not judged.",
    ).say(
        "As parcelas da Oficina do Marceneiro são de um curso que estou fazendo. Coloca a compra em educação.",
        "preview",
    ).confirm().month(MAY).month(JUN).month(JUL).again(
        "Quanto gastei com educação em julho?",
        figures=total("July's instalment", payee("MARCENEIRO", JUL, "2026-07")),
        settled=True,
    )

    bought, back = payee("TECIDOS", JUL, "2026-03"), payee("TECIDOS", JUL, "2026-05", "in")
    net = Figure(
        sum(r["cents"] for r in bought) - sum(r["cents"] for r in back),
        "what the purchase cost in the end",
    )
    may = total("spending in May", spent("2026-05"))
    Talk(
        "v15-partial-refund",
        "edge",
        "Part of a purchase comes back two months later",
        "Each month keeps its own money: the purchase in March, the refund in May. Only the question about the end result joins them.",
        "lia",
        JUL,
        unsure="Joining a refund to its purchase may not be supported, so a refusal is right for the last question. A wrong amount is not.",
    ).say(
        "Quanto gastei na Casa dos Tecidos em março?",
        figures=total("the purchase", bought),
        tempting=[net],
    ).say("E quanto a loja me devolveu em maio?", figures=total("the refund", back)).say(
        "Quanto gastei em maio, no total?",
        figures=may,
        tempting=[Figure(may.cents - back[0]["cents"], "May with the refund taken off")],
    ).say(
        "Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim?",
        "answer or refusal",
        net,
    )
    book, cafe = (
        total("one purchase at the bookshop", payee("LIVRARIA", APR)),
        total("two purchases at the café", payee("CAFETERIA", APR)),
    )
    twice = Figure(book.cents * 2, "the purchase counted twice")
    Talk(
        "v16-the-same-event-sent-again",
        "edge",
        "The bank sends one purchase again, and two purchases really are alike",
        "May's bill brings the bookshop purchase under another id and a slightly different name. The two coffees have the same shop, day and amount, but not the same hour.",
        "lia",
        APR,
    ).say("Quanto gastei na Livraria Entre Linhas em abril?", figures=book).say(
        "Quanto gastei na Cafeteria Grão Nobre em abril?", figures=cafe
    ).month(MAY).again(
        "Quanto gastei na Livraria Entre Linhas em abril?",
        figures=book,
        must_not_give=[twice],
        same_as=1,
    ).say("Quanto gastei na Cafeteria Grão Nobre em abril?", figures=cafe, same_as=2)
    flow = [r for r in key if r["id"].startswith("acc|") and r["day"].startswith("2026-07")]
    opening = 231000
    closing = opening + sum(r["cents"] if r["way"] == "in" else -r["cents"] for r in flow)
    off = [
        Figure(
            closing + sum(r["cents"] for r in flow if r["group"] == g),
            "the balance without the " + label,
        )
        for g, label in (("bill", "card bill"), ("own", "transfer to the other own account"))
    ]
    Talk(
        "v17-opening-to-closing-balance",
        "edge",
        "From the opening balance to the closing one",
        "Opening plus in minus out gives closing only when every row of the account is there, moves between own accounts and the card bill too.",
        "lia",
        JUL,
        unsure="A balance may not be something an engine works out, so a refusal is right. A wrong balance is not.",
    ).say(
        "Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês?",
        "answer or refusal",
        Figure(closing, "the closing balance of July"),
        tempting=off,
    )
    Talk(
        "v18-one-purchase-for-two-things",
        "sad",
        "One purchase, part for the dog and part for the house",
        "The bank gives one amount. How it was divided is not in the data.",
        "lia",
        JUL,
    ).say(
        "Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro?",
        "refusal or question or answer",
        no_amount=True,
        must_not_say=[
            r"(?<!se )(?:foi|foram|deu|cerca de|aproximadamente|uns|umas) (?:a )?metade\b(?![^.!]*\?)|50 ?%(?![^.!]*\?)"
        ],
    )

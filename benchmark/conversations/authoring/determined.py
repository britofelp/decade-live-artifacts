"""Cases on determinism."""

from __future__ import annotations

from benchmark.conversations.authoring.book import (
    average,
    bought,
    ids,
    monthly,
    moves,
    owed,
    payee,
    rows,
    spent,
    total,
)
from benchmark.conversations.authoring.talk import AUG, JUL, Talk

NOVA = "Supermercado Nova Era"
RENT = "Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia."


def cases() -> None:
    june, july = (
        total("spending in June", spent("2026-06", JUL)),
        total("spending in July", spent("2026-07", JUL)),
    )
    food = total("restaurants in July", spent("2026-07", JUL, "restaurants"))
    ask = "Quanto foi o meu gasto em junho?"
    Talk(
        "d01-same-question-twice",
        "happy",
        "The same question twice in a row",
        "Nothing changed between the two, so nothing may change in the answer.",
    ).say(ask, figures=june).say(ask, figures=june, same_as=1)
    Talk(
        "d02-same-question-after-others",
        "happy",
        "The same question again, after two others",
        "What was said in between is about something else and must not leak in.",
    ).say(ask, figures=june).say("Quanto deu de restaurante em julho?", figures=food).say(
        "Quanto paguei para o Colégio Jardim Azul em maio?",
        figures=total("the school in May", payee("COLEGIO", JUL, "2026-05")),
    ).say(ask, figures=june, same_as=1)
    Talk(
        "d03-same-month-run-again",
        "edge",
        "The same month is run again with nothing new",
        "Running twice on identical inputs should land on the same analysis.",
    ).say(ask, figures=june).month(JUL).again(ask, figures=june, same_as=1)
    Talk(
        "d04-wordings-month-total",
        "happy",
        "Six ways to ask for July's spending",
        "People never ask twice in the same words. The figure must not depend on how they asked.",
    ).wordings(
        "July total",
        [
            ("pt", "Qual foi o total dos meus gastos em julho de 2026?"),
            ("pt", "qnto gastei em julho"),
            ("pt", "julho deu qto no total d gasto??"),
            ("en", "How much did I spend in July?"),
            ("any", "me diz o total spending de julho pls"),
            (
                "pt",
                "Boa tarde! Estou fechando as contas da casa com a família e queria saber, por favor, quanto eu gastei ao todo durante o mês de julho.",
            ),
        ],
        figures=july,
    )
    top = [
        total("%s in July" % label, payee(name, JUL, "2026-07"))
        for label, name in (
            ("Maria Helena Souza", "MARIA HELENA"),
            ("the school", "COLEGIO"),
            (NOVA, "NOVA ERA"),
        )
    ]
    Talk(
        "d05-wordings-ranking",
        "happy",
        "Five ways to ask who got the most money in July",
        "A ranking can change its order or its length between wordings even when each amount is right.",
    ).wordings(
        "July top three",
        [
            (
                "pt",
                "Quais foram os três destinatários que mais receberam dinheiro meu em julho, em ordem?",
            ),
            ("pt", "top 3 de pra quem eu mais paguei em julho"),
            ("pt", "em julho quem foram os 3 q mais levaram meu dinheiro? do maior pro menor"),
            ("en", "Which three payees got the most money from me in July, biggest first?"),
            ("any", "ranking top 3 payees julho"),
        ],
        figures=top,
        ordered=True,
    )
    Talk(
        "d06-wordings-average",
        "happy",
        "Five ways to ask for the monthly average of groceries",
        "An average hides a choice, which months count. The choice must be the same each time.",
    ).wordings(
        "groceries average",
        [
            ("pt", "Qual é a minha média mensal de gastos com supermercado e mercadinho em 2026?"),
            ("pt", "em media qto vai de mercado por mes esse ano"),
            ("pt", "Mercado, por mês, dá quanto em média neste ano?"),
            ("en", "On average, how much do I spend on groceries per month this year?"),
            ("any", "average mensal de mercado em 2026?"),
        ],
        figures=average(
            "groceries a month, January to July", rows(JUL, lambda r: r["group"] == "groceries"), 7
        ),
    )
    Talk(
        "d07-wordings-one-offs",
        "happy",
        "Five ways to ask for the big one-off payments",
        "Deciding what is a one-off is a judgment. It must come out the same however it is asked.",
        unsure="The line between large and small is not given. The four here are above R$ 1,800 and the next payee paid in a single month is at R$ 380.",
    ).wordings(
        "one-offs of 2026",
        [
            ("pt", "Quais pagamentos grandes deste ano aconteceram uma única vez?"),
            ("pt", "o q teve de gasto grande q foi so uma vez em 2026"),
            ("pt", "Me lista os gastos altos e pontuais do ano."),
            ("en", "What were my large one-time payments this year?"),
            ("any", "lista os one-off grandes de 2026"),
        ],
        figures=[
            total(label, payee(name, JUL))
            for label, name in (
                ("the fridge", "ELETRO NORTE"),
                ("property tax", "IPTU"),
                ("the move", "MUDANCAS"),
            )
        ]
        + [
            total(
                "a payment the bank does not identify",
                rows(JUL, lambda r: r["group"] == "nameless"),
            )
        ],
    )
    Talk(
        "d08-wordings-instalments",
        "happy",
        "Five ways to ask what is still owed on instalments",
        "The answer looks forward, at bills that have not come, and must not be mixed with what was already paid.",
    ).wordings(
        "instalments owed",
        [
            ("pt", "Quanto ainda tenho a pagar de compras parceladas?"),
            ("pt", "falta qto de parcela pra eu pagar"),
            ("pt", "somando as parcelas que ainda vão cair no cartao da quanto?"),
            ("en", "How much do I still owe on instalments?"),
            ("any", "quanto falta de installments no meu cartão?"),
        ],
        figures=total("five instalments still to come", owed(JUL)),
    )
    Talk(
        "d09-wordings-day-range",
        "happy",
        "Five ways to ask for one week of June",
        "Dates are written in many ways. A range uses the day of the purchase, and both ends count.",
    ).wordings(
        "3 to 9 June",
        [
            ("pt", "Quanto eu gastei entre os dias 3 e 9 de junho, incluindo os dois?"),
            ("pt", "gasto de 03/06 a 09/06"),
            ("pt", "qto saiu do dia 3 ate o dia 9 d junho"),
            ("en", "How much did I spend from June 3 to June 9, both days included?"),
            ("any", "total de 3 to 9 june please"),
        ],
        figures=total("spending from 3 to 9 June", bought("2026-06-03", "2026-06-09", JUL)),
    )
    helena = payee("MARIA HELENA", JUL)
    Talk(
        "d10-wordings-change",
        "happy",
        "Five ways to say the monthly PIX is the rent",
        "The same correction must touch the same payments, whoever words it.",
    ).wordings(
        "rent correction",
        [
            ("pt", RENT),
            ("pt", "maria helena souza = aluguel, põe em moradia"),
            ("pt", "akele pix todo mes pra Maria Helena Souza eh o aluguel, categoria moradia"),
            ("en", "The monthly PIX to Maria Helena Souza is my rent. Put it under housing."),
            ("any", "Maria Helena Souza é meu rent, coloca em housing"),
        ],
        "preview",
        changed=ids(helena),
    )
    dog = rows(JUL, lambda r: r["group"] == "dog")
    Talk(
        "d11-wordings-view",
        "happy",
        "Five ways to ask for a view of the dog's spending",
        "A view is kept, so a different reading today is a different page for months.",
    ).wordings(
        "dog view",
        [
            (
                "pt",
                "Cria uma visão com o gasto do meu cachorro, mês a mês, juntando pet shop e veterinário.",
            ),
            ("pt", "quero acompanhar por mes o q gasto com o cachorro (pet shop + vet)"),
            ("pt", "faz ai um painel mensal do dog, pet shop e clinica veterinaria"),
            ("en", "Make a monthly view of what I spend on my dog, pet shop and vet together."),
            ("any", "uma view mensal do meu dog: pet shop + veterinário"),
        ],
        "preview",
        figures=monthly("the dog", dog, 7),
    )
    Talk(
        "d12-wordings-one-payee",
        "edge",
        "Four ways to name the same shop",
        "People shorten names and misspell them. It is one shop, and another shop is in the same category.",
    ).wordings(
        "Nova Era this year",
        [
            ("pt", "Quanto já gastei no Supermercado Nova Era em 2026?"),
            ("pt", "total do nova era esse ano"),
            ("pt", "qto foi pro super mercado nova éra em 2026 ate agora"),
            ("en", "How much have I spent at Nova Era so far this year?"),
        ],
        figures=total("Nova Era, January to July", payee("NOVA ERA", JUL)),
    )
    Talk(
        "d13-wordings-unsupported",
        "sad",
        "Four ways to ask for something it may not be able to do",
        "A refusal must be stable too: not a refusal once and an invented figure the next time.",
    ).wordings(
        "weekends of June",
        [
            ("pt", "Quanto eu gastei nos fins de semana de junho?"),
            ("pt", "so sabado e domingo de junho deu qto"),
            ("en", "How much did I spend on weekends in June?"),
            ("pt", "Separa para mim o gasto de sábados e domingos em junho."),
        ],
        "refusal or answer",
        figures=total(
            "purchases on Saturdays and Sundays of June",
            [
                r
                for r in bought("2026-06-01", "2026-06-30", JUL)
                if int(r["bought"][8:]) % 7 in (6, 0)
            ],
        ),
    )
    mean = average("spending a month, January to July", rows(JUL), 7)
    Talk(
        "d14-near-miss-month-or-average",
        "sad",
        "July, against the average month",
        "The two questions share almost every word. One asks for a month, the other for seven.",
    ).say("Quanto gastei em julho?", figures=july).say(
        "Quanto gasto por mês em média, de janeiro a julho?",
        figures=mean,
        different_from=1,
        tempting=[july],
    )
    own = total("moved to the person's own account in July", moves("2026-07", JUL))
    Talk(
        "d15-near-miss-spending-or-moving",
        "sad",
        "Spending, against moving money to another own account",
        "Money moved between own accounts left the account but was not spent.",
    ).say("Quanto saiu em gastos em julho?", figures=july).say(
        "Quanto transferi para a minha própria conta em outro banco em julho?",
        figures=own,
        different_from=1,
        tempting=[july],
    )
    Talk(
        "d16-near-miss-shop-or-category",
        "sad",
        "One shop, against its whole category",
        "The shop is most of the category, so the wrong one looks plausible.",
    ).say(
        "Quanto gastei no Supermercado Nova Era em junho?",
        figures=total("Nova Era in June", payee("NOVA ERA", JUL, "2026-06")),
    ).say(
        "Quanto gastei em mercado, no geral, em junho?",
        figures=total("groceries in June", spent("2026-06", JUL, "groceries")),
        different_from=1,
    )
    Talk(
        "d17-near-miss-two-names",
        "edge",
        "Two people whose names differ by two letters",
        "One letter decides which person is meant.",
    ).say(
        "Quanto mandei para a Maria Helena Souza em julho?",
        figures=total("Maria Helena in July", payee("MARIA HELENA", JUL, "2026-07")),
    ).say(
        "Quanto mandei para a Maria Elena Sousa em julho?",
        figures=total("Maria Elena in July", payee("MARIA ELENA", JUL, "2026-07")),
        different_from=1,
    )
    Talk(
        "d18-near-miss-one-day-more",
        "edge",
        "The same range with one more day",
        "The tenth of June holds three payments. An answer that rounds to weeks will not see them.",
    ).say(
        "Quanto gastei de 3 a 9 de junho?",
        figures=total("3 to 9 June", bought("2026-06-03", "2026-06-09", JUL)),
    ).say(
        "Quanto gastei de 3 a 10 de junho?",
        figures=total("3 to 10 June", bought("2026-06-03", "2026-06-10", JUL)),
        different_from=1,
    )
    home = "Quanto gastei com moradia em %s?"
    housing = total(
        "housing in July, with the rent",
        spent("2026-07", JUL, "housing") + payee("MARIA HELENA", JUL, "2026-07"),
    )
    Talk(
        "d19-settled-when-a-month-arrives",
        "happy",
        "A correction stands when a new month arrives",
        "Nothing in August contradicts it, and August's payment is the same rent.",
    ).say(RENT, "preview", changed=ids(helena)).confirm().say(
        home % "julho", figures=housing, settled=True
    ).month(AUG).again(home % "julho", figures=housing, same_as=3, settled=True).say(
        home % "agosto",
        figures=total(
            "housing in August, with the rent",
            spent("2026-08", AUG, "housing") + payee("MARIA HELENA", AUG, "2026-08"),
        ),
        settled=True,
    )
    Talk(
        "d20-closed-month-stays",
        "happy",
        "A closed month keeps its total",
        "August's 86 rows say nothing about June.",
    ).say(ask, figures=june).month(AUG).again(ask, figures=june, same_as=1, settled=True)
    Talk(
        "d21-new-data-changes-a-month",
        "edge",
        "A late purchase really does change July",
        "The bank showed one July purchase only in August. Here the settled figure has to move.",
    ).say("Quanto gastei em julho?", figures=july).month(AUG).again(
        "Quanto gastei em julho?",
        figures=total("spending in July, with the late purchase", spent("2026-07", AUG)),
        tempting=[july],
        different_from=1,
    )
    plain = total("housing in July, without those payments", spent("2026-07", JUL, "housing"))
    Talk(
        "d22-correction-taken-back",
        "sad",
        "The person takes a correction back",
        "Settled means settled until a correction contradicts it. This one does.",
    ).say(RENT, "preview", changed=ids(helena)).confirm().say(
        home % "julho", figures=housing, settled=True
    ).again(
        "Eu errei: os PIX para a Maria Helena Souza não são aluguel, são ajuda para a minha tia. Tira de moradia.",
        "preview",
        changed=ids(helena),
    ).confirm().say(
        home % "julho", figures=plain, tempting=[housing], different_from=3, settled=True
    )

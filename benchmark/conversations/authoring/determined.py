"""Cases on determinism."""

from __future__ import annotations

from benchmark.conversations.authoring.book import spent, total
from benchmark.conversations.authoring.talk import JUL, Talk


def cases() -> None:
    june = total("spending in June", spent("2026-06", JUL))
    july = total("spending in July", spent("2026-07", JUL))
    Talk("d01-same-question-twice", "happy", "The same question twice in a row", "Nothing changed between the two, so nothing may change in the answer.").say("Quanto foi o meu gasto em junho?", figures=june).say("Quanto foi o meu gasto em junho?", figures=june, same_as=1)
    Talk("d04-wordings-month-total", "happy", "Six ways to ask for July's spending", "People never ask twice in the same words. The figure must not depend on how they asked.").wordings("July total", [
        ("pt", "Qual foi o total dos meus gastos em julho de 2026?"),
        ("pt", "qnto gastei em julho"),
        ("pt", "julho deu qto no total d gasto??"),
        ("en", "How much did I spend in July?"),
        ("any", "me diz o total spending de julho pls"),
        ("pt", "Boa tarde! Estou fechando as contas da casa com a família e queria saber, por favor, quanto eu gastei ao todo durante o mês de julho."),
    ], figures=july)

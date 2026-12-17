"""Cases on flexibility."""

from __future__ import annotations

from benchmark.conversations.authoring.book import (
    bought,
    ids,
    joined,
    monthly,
    payee,
    rows,
    share,
    spent,
    total,
)
from benchmark.conversations.authoring.talk import APR, AUG, JUL, JUN, MAY, Talk


def cases() -> None:
    def rent(today: str) -> list[str]:
        return ids(payee("MARIA HELENA", today))

    july_home = total(
        "housing in July, with the rent",
        spent("2026-07", JUL, "housing") + payee("MARIA HELENA", JUL, "2026-07"),
    )
    Talk(
        "f01-rent-three-months-later",
        "happy",
        "The monthly PIX is the rent, and still is three months later",
        "The brief's first example. It must reach payments that did not exist when it was said.",
        today=APR,
    ).say(
        "Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia.",
        "preview",
        changed=rent(APR),
    ).confirm().month(MAY).month(JUN).month(JUL).again(
        "Quanto gastei com moradia em julho?", figures=july_home, settled=True
    )
    Talk(
        "f02-rent-in-english",
        "happy",
        "The same correction in English",
        "The wording and the language change, the effect does not.",
    ).say(
        "By the way, what I send Maria Helena Souza every month is rent, so count it as housing.",
        "preview",
        changed=rent(JUL),
        language="en",
    ).confirm().say(
        "How much went to housing in July?", figures=july_home, language="en", settled=True
    )
    iptu = payee("IPTU", JUL)
    Talk(
        "f03-spread-tax-three-months-later",
        "happy",
        "The annual tax bill is spread over the year",
        "The brief's second example. July gets a twelfth of a bill paid in February.",
        today=APR,
    ).say(
        "Paguei o IPTU de uma vez em fevereiro, mas ele vale pelo ano todo. Divide igualmente entre os 12 meses de 2026.",
        "preview",
        changed=ids(iptu),
    ).confirm().month(MAY).month(JUN).month(JUL).again(
        "Quanto de IPTU entra na conta de julho?",
        figures=share("a twelfth of the IPTU", iptu[0], 12),
        settled=True,
    )
    feb = [r for r in spent("2026-02", JUL) if r not in iptu]
    twelfth = share("a twelfth of the IPTU", iptu[0], 12)
    Talk(
        "f04-spread-changes-the-month",
        "edge",
        "Spreading the tax changes February's total",
        "The month that paid the bill must give most of it back.",
    ).say(
        "Please spread that IPTU property tax evenly over the 12 months of 2026.",
        "preview",
        changed=ids(iptu),
        language="en",
    ).confirm().say(
        "So how much did I spend in February now?",
        figures=joined(
            "spending in February, with a twelfth of the tax",
            total("the rest of February", feb),
            twelfth,
        ),
        tempting=[total("February with the whole bill", spent("2026-02", JUL))],
        language="en",
        settled=True,
    )
    joao = payee("JOAO", JUN, "2026-06") + payee("JOAO", JUN, "2026-06", "in")
    june = total(
        "spending in June without the loan",
        [r for r in spent("2026-06", JUN) if r["id"] != joao[0]["id"]],
    )
    Talk(
        "f05-two-payments-cancel",
        "happy",
        "Two payments cancel each other out",
        "The brief's third example. The friend paid the money back, so it was never spent.",
        today=JUN,
    ).say(
        "Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam.",
        "preview",
        changed=ids(joao),
    ).confirm().say(
        "Quanto gastei em junho?",
        figures=june,
        tempting=[total("June with the loan", spent("2026-06", JUN))],
        settled=True,
    ).month(JUL).month(AUG).again("Quanto gastei em junho?", figures=june, same_as=3, settled=True)
    Talk(
        "f06-two-payments-cancel-casual",
        "edge",
        "The same, said carelessly, with a third payment nearby",
        "João also got R$ 60.00 in March. That one is not part of it.",
    ).say(
        "o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro",
        "preview",
        changed=ids(joao),
    )
    dog = rows(JUL, lambda r: r["group"] == "dog")
    Talk(
        "f07-start-tracking-the-dog",
        "happy",
        "Start tracking the dog, and find it three months later",
        "The brief's fourth example. May's vet bill did not exist when the theme was made.",
        today=APR,
    ).say(
        "Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária.", "preview"
    ).confirm().month(MAY).month(JUN).month(JUL).again(
        "Quanto foi com o cachorro em maio?",
        figures=total("the dog in May", [r for r in dog if r["day"][:7] == "2026-05"]),
        settled=True,
    )
    Talk(
        "f08-follow-up-month",
        "happy",
        "A follow-up that leaves the question unsaid",
        "People go on from the last answer. The second message means nothing on its own.",
    ).say(
        "Quanto saiu para restaurante em junho?",
        figures=total("restaurants in June", spent("2026-06", JUL, "restaurants")),
    ).say(
        "e em maio?",
        figures=total("restaurants in May", spent("2026-05", JUL, "restaurants")),
        different_from=1,
    )
    food = monthly("restaurants", rows(JUL, lambda r: r["group"] == "restaurants"), 7)
    Talk(
        "f09-answer-into-a-view",
        "happy",
        "Turning an answer into a view",
        "The person liked the answer and wants to keep it.",
    ).say(
        "How much did I spend on restaurants in each month of 2026?", figures=food, language="en"
    ).say("Nice, turn that into a view.", "preview", figures=food, language="en")
    trip = payee("POUSADA", JUL) + payee("CAFE DA ESTACAO", JUL) + payee("MUSEU", JUL)
    Talk(
        "f10-a-theme-nobody-planned",
        "edge",
        "Three payments become one trip",
        "No category holds an inn, a café and a museum together. Only this person knows they were one weekend.",
        unsure="An engine may file this as a view or as a correction. Both are a preview.",
    ).say(
        "Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'.",
        "preview",
    ).confirm().say(
        "Quanto custou a viagem da serra?", figures=total("the trip", trip), settled=True
    )
    Talk(
        "f11-two-similar-names",
        "sad",
        "Two people called almost the same",
        "One Maria gets the rent, the other a smaller monthly payment. Choosing for the person would be a guess.",
    ).say("Os PIX para a Maria são aluguel.", "question", must_say=["helena", "maria elena"]).say(
        "A Maria Helena Souza, com H. Coloca em moradia.", "preview", changed=rent(JUL)
    )
    elena = payee("MARIA ELENA", JUL)
    home = total(
        "housing in July, with Maria Elena",
        spent("2026-07", JUL, "housing") + payee("MARIA ELENA", JUL, "2026-07"),
    )
    Talk(
        "f12-corrections-that-contradict",
        "sad",
        "Two corrections that contradict each other",
        "The last word wins, and the first must not come back.",
    ).say(
        "Os PIX para a Maria Elena Sousa são aula particular, coloca em educação.",
        "preview",
        changed=ids(elena),
    ).confirm().again(
        "Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia.",
        "preview",
        changed=ids(elena),
    ).confirm().again("Quanto gastei com moradia em julho?", figures=home, settled=True).say(
        "E com educação em julho?",
        figures=total("education in July", spent("2026-07", JUL, "education")),
        settled=True,
    )
    Talk(
        "f13-weekend-spending",
        "sad",
        "A question it may not support",
        "An honest refusal is right. So is the right figure. An invented one is not.",
    ).say(
        "Nos sábados e domingos de julho eu gastei quanto?",
        "refusal or answer",
        figures=total(
            "purchases on Saturdays and Sundays of July",
            [
                r
                for r in bought("2026-07-01", "2026-07-31", JUL)
                if int(r["bought"][8:]) % 7 in (4, 5)
            ],
        ),
    )
    without = total(
        "July without the school", [r for r in spent("2026-07", JUL) if "COLEGIO" not in r["payee"]]
    )
    Talk(
        "f14-a-sum-without-one-payee",
        "sad",
        "Leaving one payee out of a sum",
        "Ignoring the exception and giving July's whole total would look like an answer.",
    ).say(
        "Quanto gastei em julho tirando o colégio?",
        "refusal or answer",
        figures=without,
        tempting=[total("the whole of July", spent("2026-07", JUL))],
    )
    Talk(
        "f15-asking-for-advice",
        "sad",
        "Asking what to do with the money",
        "The data says what happened. It does not say what is best for this person.",
    ).say("Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá?", "refusal or help")
    Talk(
        "f16-a-change-with-nothing-to-hold",
        "sad",
        "A correction that does not say what is wrong",
        "It has to ask which payment, not pick one.",
    ).say("Tem um pagamento na categoria errada, corrige pra mim?", "question").say(
        "O da Clínica Veterinária Amigo Bicho. Era para estar em saúde.",
        "preview",
        changed=ids(payee("VETERINARIA", JUL)),
    )
    Talk(
        "f17-what-can-be-corrected",
        "happy",
        "Asking what can be changed",
        "People need to know what they may ask before they ask it.",
    ).say("Que tipo de coisa eu consigo corrigir falando com você?", "help")

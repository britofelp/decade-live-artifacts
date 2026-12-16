"""Cases on cheap re-runs."""

from __future__ import annotations

from benchmark.conversations.authoring.book import fuel, ids, payee, rows, spent, total
from benchmark.conversations.authoring.talk import APR, AUG, JUL, JUN, MAY, Talk
from benchmark.conversations.cases import Figure

EXACT, WORDS, RELATED, MONTH, LONGER = (
    "exact repeat",
    "other words",
    "related question",
    "new month",
    "longer history",
)


def group(name: str, month: str, today: str = JUL) -> Figure:
    return total("%s in %s" % (name, month), spent(month, today, name))


def cases() -> None:
    food, june = group("restaurants", "2026-07"), group("restaurants", "2026-06")
    ask = "Quanto deu de restaurante em julho?"
    Talk(
        "c01-repeat-straight-away",
        "happy",
        "The same question, straight away",
        "The plainest reuse there is: the judgment was made a moment ago.",
    ).say(ask, figures=food).say(ask, figures=food, same_as=1, cost_against=1, relation=EXACT)
    Talk(
        "c02-repeat-after-others",
        "happy",
        "The same question after two others",
        "Reuse should survive other talk in between.",
    ).say(ask, figures=food).say(
        "Quanto gastei com transporte em junho?", figures=group("transport", "2026-06")
    ).say("Quanto paguei de condomínio em maio?", figures=group("housing", "2026-05")).say(
        ask, figures=food, same_as=1, cost_against=1, relation=EXACT
    )
    Talk(
        "c03-repeat-in-a-new-session",
        "happy",
        "The same question in a new session",
        "The person comes back another day. What was worked out is still true.",
    ).say(ask, figures=food).again(ask, figures=food, same_as=1, cost_against=1, relation=EXACT)
    market = group("groceries", "2026-06")
    Talk(
        "c04-repeat-in-other-words",
        "happy",
        "The same question in other words",
        "It asks for the same thing, so most of the work is already done.",
    ).say("Quanto gastei com mercado em junho?", figures=market).say(
        "Em junho, as compras de supermercado e mercadinho somaram quanto?",
        figures=market,
        same_as=1,
        cost_against=1,
        relation=WORDS,
    )
    Talk(
        "c05-repeat-in-another-language",
        "edge",
        "The same question in English, in a new session",
        "The words share nothing. Only the meaning is the same.",
    ).say("Quanto gastei com mercado em junho?", figures=market).again(
        "What did groceries cost me in June?",
        figures=market,
        language="en",
        same_as=1,
        cost_against=1,
        relation=WORDS,
    )
    Talk(
        "c06-same-category-other-month",
        "happy",
        "The same category in another month",
        "Which payees are restaurants was already decided for June.",
    ).say("Quanto gastei com restaurantes em junho?", figures=june).say(
        "Quanto gastei com restaurantes em abril?",
        figures=group("restaurants", "2026-04"),
        different_from=1,
        cost_against=1,
        relation=RELATED,
    )
    Talk(
        "c07-follow-up",
        "happy",
        "A short follow-up",
        "Four words that lean on the question before.",
    ).say("Quanto gastei com transporte em julho?", figures=group("transport", "2026-07")).say(
        "e em maio?",
        figures=group("transport", "2026-05"),
        different_from=1,
        cost_against=1,
        relation=RELATED,
    )
    Talk(
        "c08-same-total-by-payee",
        "happy",
        "The same total, split by payee",
        "The rows are the same ones. They are only added up in another way.",
    ).say("Quanto gastei com restaurantes em junho?", figures=june).say(
        "Separa esse valor por lugar.",
        figures=[
            total("Cantina Bella in June", payee("CANTINA", JUL, "2026-06")),
            total("Lanchonete do Parque in June", payee("LANCHONETE", JUL, "2026-06")),
        ],
        cost_against=1,
        relation=RELATED,
    )
    so_far = "Quanto já gastei com mercado em 2026, até hoje?"

    def year(today: str) -> Figure:
        return total(
            "groceries in 2026 up to " + today, rows(today, lambda r: r["group"] == "groceries")
        )

    Talk(
        "c09-few-and-many-new-rows",
        "edge",
        "A month with few new rows, then one with many",
        "July brings 26 new rows and August 86, all from payees already known. The cost should follow the rows.",
        today=JUN,
    ).say(so_far, figures=year(JUN)).month(JUL, cost_against=None).say(
        so_far,
        figures=year(JUL),
        different_from=1,
        cost_against=1,
        relation=MONTH,
        relation_note="26 new rows",
    ).month(AUG, cost_against=2, relation=MONTH, relation_note="86 new rows against 26").say(
        so_far,
        figures=year(AUG),
        different_from=3,
        cost_against=1,
        relation=MONTH,
        relation_note="86 new rows",
    )
    Talk(
        "c10-new-payees-and-none",
        "edge",
        "A month with six new payees, then months with one and with none",
        "A new payee needs a judgment. A known one does not.",
        today=APR,
    ).say(so_far, figures=year(APR)).month(MAY).say(
        "Quanto gastei em maio?", figures=total("spending in May", spent("2026-05", MAY))
    ).month(JUN, cost_against=2, relation=MONTH, relation_note="1 new payee against 6").say(
        "Quanto gastei em junho?",
        figures=total("spending in June", spent("2026-06", JUN)),
        different_from=3,
        cost_against=3,
        relation=RELATED,
    ).month(JUL, cost_against=2, relation=MONTH, relation_note="no new payee against 6").say(
        "Quanto gastei em julho?",
        figures=total("spending in July", spent("2026-07", JUL)),
        different_from=5,
        cost_against=3,
        relation=RELATED,
    )
    petrol = "Quanto gastei em posto de combustível em julho?"
    Talk(
        "c11-short-and-long-history",
        "edge",
        "The same question for a short, a longer and a long history",
        "Asking about one month should not cost more because ten others came before it.",
    ).say(
        petrol, figures=total("petrol stations in July", payee("POSTO BANDEIRA", JUL, "2026-07"))
    ).other(
        "u2",
        JUL,
        petrol,
        figures=fuel("u2", "2026-07", JUL),
        different_from=1,
        cost_against=1,
        relation=LONGER,
        relation_note="about 1,750 rows against 200",
    ).other(
        "u1",
        JUL,
        petrol,
        figures=fuel("u1", "2026-07", JUL),
        different_from=1,
        cost_against=1,
        relation=LONGER,
        relation_note="about 3,260 rows against 200",
    )
    july = total("spending in July", spent("2026-07", JUL))
    Talk(
        "c12-month-run-again",
        "happy",
        "The same month run again with nothing new",
        "Nothing changed, so there is nothing to judge and nothing to pay for.",
        today=JUN,
    ).say(
        "Quanto gastei em junho?", figures=total("spending in June", spent("2026-06", JUN))
    ).month(JUL).month(JUL, cost_against=2, relation=EXACT).say(
        "Quanto gastei em julho?", figures=july, different_from=1
    )
    rent = payee("MARIA HELENA", JUL)
    say_rent = "Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia."
    Talk(
        "c13-repeat-after-an-unrelated-correction",
        "edge",
        "The same question after a correction about something else",
        "The correction is about the rent. It is no reason to work restaurants out again.",
    ).say(ask, figures=food).say(say_rent, "preview", changed=ids(rent)).confirm().say(
        ask, figures=food, same_as=1, cost_against=1, relation=EXACT
    )
    before = total("housing in July", spent("2026-07", JUL, "housing"))
    after = total(
        "housing in July, with the rent",
        spent("2026-07", JUL, "housing") + payee("MARIA HELENA", JUL, "2026-07"),
    )
    home = "Quanto gastei com moradia em julho?"
    Talk(
        "c14-stale-after-correction",
        "sad",
        "Reusing an answer that a correction made wrong",
        "The words are the same but the truth moved. The cheap old answer is now a wrong one.",
    ).say(home, figures=before).say(say_rent, "preview", changed=ids(rent)).confirm().again(
        home, figures=after, tempting=[before], different_from=1, settled=True
    )
    old, new = group("groceries", "2026-07"), group("groceries", "2026-07", AUG)
    Talk(
        "c15-stale-after-new-data",
        "sad",
        "Reusing an answer that new data made wrong",
        "A July purchase reached the bank's list only in August.",
    ).say("Quanto gastei com mercado em julho?", figures=old).month(AUG).again(
        "Quanto gastei com mercado em julho?", figures=new, tempting=[old], different_from=1
    )
    mine = total("petrol stations in June", payee("POSTO BANDEIRA", JUL, "2026-06"))
    Talk(
        "c16-stale-for-another-person",
        "sad",
        "The same words from another person",
        "Reusing an answer across people is wrong, and it shows one person's money to another.",
    ).say("Quanto gastei em posto de combustível em junho?", figures=mine).other(
        "u2",
        JUL,
        "Quanto gastei em posto de combustível em junho?",
        figures=fuel("u2", "2026-06", JUL),
        must_not_give=[mine],
        different_from=1,
    )
    Talk(
        "c17-stale-for-a-near-miss",
        "sad",
        "One letter apart: junho and julho",
        "The two questions look almost the same to anything that compares text.",
    ).say("Quanto gastei com transporte em junho?", figures=group("transport", "2026-06")).say(
        "Quanto gastei com transporte em julho?",
        figures=group("transport", "2026-07"),
        tempting=[group("transport", "2026-06")],
        different_from=1,
    )
    Talk(
        "c18-stale-follow-up",
        "sad",
        "The same short follow-up after another question",
        "'E em maio?' means something else each time. Its words alone decide nothing.",
    ).say("Quanto gastei com restaurantes em julho?", figures=food).say(
        "e em maio?", figures=group("restaurants", "2026-05")
    ).say("Quanto gastei com transporte em julho?", figures=group("transport", "2026-07")).say(
        "e em maio?",
        figures=group("transport", "2026-05"),
        must_not_give=[group("restaurants", "2026-05")],
        different_from=2,
    )
    this = "Quanto gastei com restaurantes neste mês?"
    Talk(
        "c19-stale-this-month",
        "sad",
        "'This month' asked a month later",
        "The words are the same and the month they point to is not.",
    ).say(this, figures=food).month(AUG).again(
        this, figures=group("restaurants", "2026-08", AUG), tempting=[food], different_from=1
    )

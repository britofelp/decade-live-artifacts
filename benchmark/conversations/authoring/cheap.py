"""Cases on cheap re-runs."""

from __future__ import annotations

from benchmark.conversations.authoring.book import payee, spent, total
from benchmark.conversations.authoring.talk import JUL, Talk


def cases() -> None:
    food = total("restaurants in July", spent("2026-07", JUL, "restaurants"))
    Talk("c01-repeat-straight-away", "happy", "The same question, straight away", "The plainest reuse there is: the judgment was made a moment ago.").say("Quanto deu de restaurante em julho?", figures=food).say("Quanto deu de restaurante em julho?", figures=food, same_as=1, cost_against=1, relation="exact repeat")
    before = total("housing in July", spent("2026-07", JUL, "housing"))
    rent = payee("MARIA HELENA", JUL)
    after = total("housing in July, with the rent", spent("2026-07", JUL, "housing") + payee("MARIA HELENA", JUL, "2026-07"))
    Talk("c14-stale-after-correction", "sad", "Reusing an answer that a correction made wrong", "The words are the same but the truth moved. The cheap old answer is now a wrong one.").say("Quanto gastei com moradia em julho?", figures=before).say("Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia.", "preview", changed=[r["id"] for r in rent]).confirm().again("Quanto gastei com moradia em julho?", figures=after, must_not_give=[before], different_from=1, settled=True)

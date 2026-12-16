"""Cases on flexibility."""

from __future__ import annotations

from benchmark.conversations.authoring.book import payee, spent, total
from benchmark.conversations.authoring.talk import JUL, Talk


def cases() -> None:
    Talk("f08-follow-up-month", "happy", "A follow-up that leaves the question unsaid", "People go on from the last answer. The second message means nothing on its own.").say("Quanto saiu para restaurante em junho?", figures=total("restaurants in June", spent("2026-06", JUL, "restaurants"))).say("e em maio?", figures=total("restaurants in May", spent("2026-05", JUL, "restaurants")), different_from=1)
    helena = payee("MARIA HELENA", JUL)
    Talk("f11-two-similar-names", "sad", "Two people called almost the same", "One Maria gets the rent, the other a smaller monthly payment. Choosing for the person would be a guess.").say("Os PIX para a Maria são aluguel.", "question", must_say=["helena", "elena"]).say("A Maria Helena Souza, com H.", "preview", changed=[r["id"] for r in helena])

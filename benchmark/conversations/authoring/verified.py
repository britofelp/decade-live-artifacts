"""Cases on verifiability."""

from __future__ import annotations

from benchmark.conversations.authoring.book import spent, total
from benchmark.conversations.authoring.talk import JUL, Talk


def cases() -> None:
    Talk("v01-figure-opens-into-rows", "happy", "A figure opens into the rows behind it", "A person who doubts a figure must be able to see what it is made of.").say("Quanto foi em supermercado e mercadinho em julho?", figures=total("groceries in July", spent("2026-07", JUL, "groceries")))
    Talk("v07-month-that-has-not-come", "sad", "A month the data does not reach", "Zero would be false: the month has not happened yet.").say("Quanto eu gastei em outubro de 2026?", "refusal or answer", must_say=["outubro|10/2026", "n[ãa]o|ainda|sem dados"], must_not_give=[])

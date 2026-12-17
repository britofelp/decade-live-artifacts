"""Which words of a request are taken for a payee's name. Invented payees only."""

from __future__ import annotations

import pytest

from cashflow.decide import names


def payee(*descriptors: str) -> dict:
    return {"sets": [set(d.split()) for d in descriptors], "rows": [], "keys": set()}


HIDDEN = {
    "Business A": payee("mercadinho boa vista"),
    "Business B": payee("farmacia unica"),
    "Business C": payee("lanchonete parque zumbrela"),
    "Business D": payee("jardinal quaxley"),
    "Business E": payee("jardinal flimbo"),
    "Business F": payee("jardinal grobber"),
    "Person A": payee("pix enviado zeferino quimby"),
}
DENY = {"zeferino", "quimby"}


def said(text: str) -> list[set[str]]:
    return [words for _, _, words, _ in names.mentions(text, HIDDEN, set(), DENY)]


@pytest.mark.parametrize(
    "text",
    [
        "quanto gastei no mercadinho este mês?",  # a kind of shop
        "foi a única vez que paguei isso?",  # an adjective
        "quanto gastei no parque em maio?",  # a place
        "a boa notícia é que gastei menos?",
        "quanto gastei no jardinal?",  # a word many payees have
    ],
)
def test_an_ordinary_word_alone_is_no_one(text):
    assert said(text) == []


@pytest.mark.parametrize(
    "text, words",
    [
        ("quanto gastei na zumbrela?", {"zumbrela"}),  # the one word that tells it apart
        ("quanto gastei na lanchonete parque zumbrela?", {"parque", "zumbrela"}),
        ("quanto paguei ao mercadinho boa vista?", {"mercadinho", "boa", "vista"}),
        ("quanto gastei com jardinal quaxley?", {"jardinal", "quaxley"}),
    ],
)
def test_a_name_word_or_a_whole_name_still_is(text, words):
    assert said(text) == [words]


@pytest.mark.parametrize(
    "text, words",
    [
        ("pix para zeferino é aluguel", {"zeferino"}),  # a word of a person row
        ("quanto mandei pro zeferino quimby?", {"zeferino", "quimby"}),
        ("quanto mandei para maria?", {"maria"}),  # a listed first name, on no row
        ("quanto paguei ao Mercadinho Zeferino?", {"mercadinho", "zeferino"}),
    ],
)
def test_a_typed_name_is_still_held_back(text, words):
    assert said(text) == [words]


def test_a_person_word_is_never_ordinary_however_many_have_it():
    hidden = {"Person %s" % c: payee("pix enviado zeferino " + w) for c, w in zip("ABC", "xyz")}
    assert [w for _, _, w, _ in names.mentions("quanto foi pro zeferino?", hidden, set(), DENY)]


@pytest.mark.parametrize(
    "word, ordinary",
    [("mercadinho", True), ("lojinhas", True), ("lojas", True), ("zumbrela", False)],
)
def test_variants_of_ordinary_words(word, ordinary):
    assert names._variant(word) is ordinary

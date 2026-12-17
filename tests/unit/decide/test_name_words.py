"""Which words of a request are taken for a payee's name. Invented payees only."""

from __future__ import annotations

import pytest

from cashflow.decide import names


def payee(*descriptors: str) -> dict:
    return {"sets": [set(d.split()) for d in descriptors], "rows": [], "keys": set()}


HIDDEN = {
    "Business A": payee("mercadinho boa vista lojinhas"),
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
        "quantas lojinhas aparecem?",  # a diminutive of an ordinary word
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
    [
        ("lojinhas", True),
        ("lojas", True),
        ("zumbrela", False),
        ("mota", False),  # a surname, not "moto" in the other gender
        ("paulinho", False),
    ],
)
def test_variants_of_ordinary_words(word, ordinary):
    assert names._variant(word) is ordinary


def masked(hidden: dict, text: str) -> list[set[str]]:
    return [words for _, _, words, _ in names.mentions(text, hidden, set(), set())]


SHARED = {n: payee(d) for n, d in zip("ABC", ("quaxley lanches", "quaxley doces", "bar quaxley"))}


@pytest.mark.parametrize(
    "hidden, text, words",
    [
        # a word many payees have may still be a name
        (SHARED, "quanto paguei pro quaxley?", {"quaxley"}),
        (SHARED, "Quaxley me cobrou quanto?", {"quaxley"}),
        (SHARED, "fiz um pix para quaxley ontem", {"quaxley"}),
        (SHARED, "pix para Quaxley", {"quaxley"}),
        # a surname that is another word in the other gender
        ({"A": payee("mota pecas")}, "quanto paguei pro mota?", {"mota"}),
        ({"A": payee("mota pecas")}, "quanto paguei pro Mota?", {"mota"}),
        ({"A": payee("mota pecas")}, "fiz um pix para o mota", {"mota"}),
        ({"A": payee("mota pecas")}, "quanto gastei no mota?", {"mota"}),
        # surnames that are also place or plain words
        ({"A": payee("jardim reformas")}, "quanto gastei com o jardim?", {"jardim"}),
        ({"A": payee("auto posto grande")}, "quanto gastei no grande?", {"grande"}),
        ({"A": payee("vila doces")}, "quanto gastei na vila?", {"vila"}),
        # a shop word after a transfer word is taken for the payee
        ({"A": payee("mercadinho")}, "fiz um pix para o mercadinho", {"mercadinho"}),
    ],
)
def test_a_name_that_could_be_another_word_is_still_masked(hidden, text, words):
    assert masked(hidden, text) == [words]

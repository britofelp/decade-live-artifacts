"""The three pages hand over by address: typed text never goes in one, and every link has a place."""

from __future__ import annotations

import json
import os
import re

import pytest

from cashflow.web import explore
from cashflow.web import server as ui


def test_the_pages_never_put_typed_text_in_an_address():
    with open(os.path.join(os.path.dirname(ui.__file__), "home.html"), encoding="utf-8") as f:
        home = f.read()
    jumps = re.findall(r"location\.(?:assign|href)[^;]*;", home)
    assert jumps == [
        'location.assign("/app?u=" + n);',
        'location.assign("/explore" + (section ? "#" + section : ""));',
    ]


@pytest.mark.parametrize(
    "text, to, section",
    [
        ("quanto gastei com mercado em julho?", "app", None),
        ("qual a minha taxa de poupança?", "app", None),
        ("quanto custou o aluguel", "app", None),
        ("How much did I spend on groceries", "app", None),
        ("quanto custa cada motor?", "explore", "found"),
        ("o custo", "explore", "found"),
        ("qual é mais estável?", "explore", "measures"),
        ("benchmark", "explore", "benchmark"),
        ("quero ver os motores", "explore", "engines"),
        ("compare as abordagens", "explore", "engines"),
        ("onde o motor de vocês perde?", "explore", "breaks"),
        ("quais os limites", "explore", "limits"),
        ("posso rodar um teste ao vivo", "explore", "live-test"),
        ("explorar", "explore", None),
        ("a IA erra meus gastos?", "which", None),
        ("quanto foi?", "which", None),
        ("oi", "which", None),
    ],
)
def test_where_a_message_goes(text, to, section):
    got = explore.route(text)
    assert (got["to"], got["section"]) == (to, section)


@pytest.mark.parametrize(
    "text, user, asks",
    [
        ("U2", 2, False),
        ("2", 2, False),
        ("usuário 3: quanto recebi?", 3, True),
        ("quero ver a análise do usuário 2", 2, False),
        ("usar a análise", None, False),
        ("quanto recebi?", None, True),
    ],
)
def test_the_user_is_read_from_the_message_and_only_a_question_is_asked(text, user, asks):
    got = explore.route(text)
    assert (got["to"], got["user"], got["ask"]) == ("app", user, asks)


def test_a_greeting_is_not_kept_as_a_question():
    assert not explore.route("Olá!")["ask"]
    assert explore.route("quanto foi?")["ask"]


def test_every_link_into_the_exploration_has_a_place_to_land():
    with open(os.path.join(os.path.dirname(explore.__file__), "explore.html")) as f:
        page = f.read()
    places = set(re.findall(r'(?:id: |section\(|fold\()"([a-z-]+)"', page))
    asked = set(
        json.loads(re.search(r'\$\("nav"\)\.replaceChildren\(\.\.\.(\[.*?\])\.map', page).group(1))
    ) - {"-", "=", "~"}  # "-", "=" and "~" are dividers in the menu, not a link
    assert asked | {name for name, _ in explore.TOPICS} <= places

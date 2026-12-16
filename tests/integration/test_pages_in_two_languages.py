"""Both languages on the running pages: the script's formats against Python's, and what the server says."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest
from tests.helpers.page_world import ask  # noqa: E402, F401 - the server fixture
from tests.helpers.sentences import CASES, EN, PT, read

from cashflow.web import texts

NODE = shutil.which("node") or ""


@pytest.mark.skipif(not NODE, reason="needs node to run page.js")
@pytest.mark.parametrize(
    "saved, lang", [(None, "en"), ("en", "en"), ("pt", "pt"), ("fr", "en"), ("blocked", "en")]
)
def test_the_first_visit_is_in_english_whatever_the_browser_speaks(saved, lang):
    script = (
        "const TEXTS = %s, saved = %s;\nglobalThis.addEventListener = () => {};\n"
        "Object.defineProperty(globalThis, 'navigator', {value: {language: 'pt-BR'}});\n"
        "globalThis.document = {documentElement: {}, querySelectorAll: () => []};\n"
        "const getItem = () => { if (saved === 'blocked') throw 1; return saved; };\n"
        "Object.defineProperty(globalThis, 'localStorage', {value: {getItem}});\n%s\n"
        "language(() => {}); process.stdout.write(LANG);\n"
    ) % (json.dumps(texts.TEXTS), json.dumps(saved), read("page.js").replace('"use strict";', ""))
    run = subprocess.run(  # noqa: S603 - our own page.js
        [NODE, "-"], input=script, capture_output=True, text=True, timeout=60
    )
    assert (run.returncode, run.stdout) == (0, lang), run.stderr


IN_JS = {
    "money": "brl",
    "month_long": "monthL",
    "month_short": "monY",
    "month_name": "mon",
    "seconds": "secs",
}


@pytest.mark.skipif(not NODE, reason="needs node to run page.js")
def test_python_and_the_page_write_everything_the_same_way():
    wanted = [[lang, n, v] for lang in texts.LANGS for n, vs in CASES.items() for v in vs]
    calls = [[lang, IN_JS.get(n, n), v] for lang, n, v in wanted]
    script = (
        "const TEXTS = %s;\nglobalThis.addEventListener = () => {};\n"
        "globalThis.document = {addEventListener() {}, querySelectorAll: () => []};\n%s\n"
        "const out = %s.map(([l, f, v]) => { LANG = l; return eval(f)(v); });\n"
        "process.stdout.write(JSON.stringify(out));\n"
    ) % (json.dumps(texts.TEXTS), read("page.js").replace('"use strict";', ""), json.dumps(calls))
    run = subprocess.run(  # noqa: S603 - our own page.js
        [NODE, "-"], input=script, capture_output=True, text=True, timeout=60
    )
    assert run.returncode == 0, run.stderr
    got = json.loads(run.stdout)
    assert got == [getattr(texts, n)(lang, v) for lang, n, v in wanted]


def test_the_texts_are_served_to_the_pages_behind_the_same_checks(ask):  # noqa: F811
    status, body, headers = ask("GET", "/texts.js")
    assert status == 200 and headers["Content-Type"].startswith("text/javascript")
    assert json.loads(body[len("const TEXTS = ") : -1]) == texts.TEXTS
    assert ask("GET", "/texts.js", Host="evil.example")[0] == 403
    assert ask("GET", "/texts/pt.json")[0] == 404


@pytest.mark.parametrize("lang, said", [(None, EN), ("pt", PT), ("en", EN), ("fr", EN)])
def test_the_server_answers_its_errors_in_the_language_of_the_page(ask, lang, said):  # noqa: F811
    headers = {"X_Lang": lang} if lang else {}

    def error(*a):
        return json.loads(ask(*a, **headers)[1])["error"]

    assert error("GET", "/nothing") == said["error.not_found"]
    assert error("POST", "/api/route", {"text": ["x"]}) == said["error.invalid"]
    assert error("POST", "/api/route", {"text": " "}) == said["route.length"]


def test_the_language_changes_no_data(ask):  # noqa: F811
    assert ask("GET", "/api/explore", X_Lang="pt")[1] == ask("GET", "/api/explore", X_Lang="en")[1]

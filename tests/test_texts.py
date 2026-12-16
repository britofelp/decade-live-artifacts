"""Two languages, one set of figures: the sentence files, the formats, and the pages using them."""

import glob
import html.parser
import json
import os
import re
import shutil
import subprocess

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))

from test_pages import ask  # noqa: E402, F401 - the server fixture

from cashflow.engines import engines
from cashflow.web import explore, texts
from cashflow.web import server as ui
from cashflow.web import ui_data as ud

CODE = os.path.join(os.path.dirname(HERE), "cashflow")
NODE = shutil.which("node") or ""
PT, EN = texts.TEXTS["pt"], texts.TEXTS["en"]


def read(name):
    """A file of the code, by its name alone: only the mock bank repeats one."""
    (path,) = [p for p in glob.glob(os.path.join(CODE, "**", name), recursive=True) if "ofb_mock" not in p]
    with open(path, encoding="utf-8") as f:
        return f.read()


PAGES = {name: read(name) for name in ("home.html", "ui.html", "explore.html")}
SOURCES = {**PAGES, **{n: read(n) for n in ("page.js", "texts.py", "explore.py", "server.py", "ui_data.py", "corrections.py", "unsure.py", "leftout.py", "far.py", "reuse.py", "chat.py", "questions.py", "picture.py", "dates.py", "oneoff.py", "asking.py", "helping.py", "followup.py", "pointing.py")}}


# ---------------------------------------------------------------- the two files


def test_both_files_have_the_same_keys_in_the_same_order():
    assert list(PT) == list(EN)


def test_no_key_is_written_twice():
    for lang in texts.LANGS:
        pairs = json.loads(read("texts/%s.json" % lang), object_pairs_hook=list)
        assert len(pairs) == len(dict(pairs))


@pytest.mark.parametrize("key", sorted(PT))
def test_both_languages_fill_in_the_same_values(key):
    def holes(s):
        return sorted(re.findall(r"\{(\w+)\}", s))

    assert PT[key].strip() and EN[key].strip()
    assert holes(PT[key]) == holes(EN[key])
    assert not re.search(r"[{}]", re.sub(r"\{\w+\}", "", PT[key] + EN[key]))


def test_the_category_names_are_the_ones_the_product_shows():
    assert {k[4:]: v for k, v in PT.items() if k.startswith("cat.")} == ud.LABELS


def test_the_product_is_called_cashflow_everywhere():
    assert PT["product.name"] == EN["product.name"] == "Cashflow"
    assert PT["explore.tab"].endswith("Cashflow") and EN["explore.tab"].endswith("Cashflow")
    for page in PAGES.values():
        assert 'data-t="product.name"' in page and '<html lang="en">' in page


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


# ---------------------------------------------------------------- keys used and keys written


def uses():
    """Every key in the code, as a pattern: `cat.${c}` is any key that starts with cat."""
    found = set()
    for name, source in SOURCES.items():
        found |= set(re.findall(r'data-t(?:-[a-z-]+)?="([^"]+)"', source))
        found |= set(re.findall(r'"([a-z]+(?:\.[\w-]+)+)"', source)) if name != "server.py" else set()
        found |= set(re.findall(r'(?:say|many|\w\[n\] =) ?\("([a-z_.]+)"[,)]', source))
        # "cat." + code, "lead.%s%s" % ... and t("app.by." + code)
        for start in re.findall(r'"([a-z]+\.(?:[a-z_.]*))"\s*\+|"([a-z]+\.[a-z_.]*%s[a-z_.%]*)"\s*%', source):
            found.add(start[1].replace("%s", "*") if start[1] else start[0] + "*")
        found |= {k + "*" for k in re.findall(r'startsWith\("([a-z]+\.)"\)', source)}
        found |= set(re.findall(r"`([a-z]+\.[^`\s]*\$\{[^`]*)`", source))
    return {re.sub(r"\$\{[^}]*(?:\{[^}]*\}[^}]*)*\}", "*", u) for u in found}


def matching(use):
    # many("x", n) uses x.one and x.other; "lang." + l uses every lang. key
    body = ".*".join(re.escape(p) for p in use.split("*"))
    return [k for k in PT if re.fullmatch(body + r"(?:\.one|\.other)?", k)]


def test_every_key_in_the_code_exists():
    files = re.compile(r"\.(js|css|html|json|jsonl|py|md|example)$|^www\.")
    assert not [u for u in uses() if not u.endswith("_") and not files.search(u) and not matching(u)]


def test_every_key_in_the_files_is_used():
    used = {k for u in uses() for k in matching(u)}
    assert sorted(set(PT) - used) == []


def test_every_code_in_the_saved_results_has_a_name():
    def all_have(prefix, codes):
        assert codes and not [c for c in codes if prefix + c not in PT]

    results = engines.load()["engines"]
    runs = [r for users in results.values() for cuts in users.values() for r in cuts.values()]
    requests = [q for r in runs for q in (r.get("corrections") or {}).get("requests") or []]
    all_have("engine.", set(results))
    all_have("outcome.", {q["outcome"] for q in requests})
    all_have("requests.kind.", {q["kind"] for q in requests})


# ---------------------------------------------------------------- what was recorded in English


def test_every_case_has_its_texts_in_both_languages():
    """The cases are locked, so their Portuguese is here. The English must stay the case's own."""
    cases, want, events = explore.benchmark()["cases"], {}, set()
    for c in cases:
        want.update({"cases.%s.%s" % (c["id"], k): c[k] for k in ("title", "why", "unsure") if k in c})
        events |= {w for e in c["expect"] for w in e.get("what", [])}
        if c["part"] != "provided":
            want["case.user." + c["user"]] = c["user"]
        for e in c["expect"]:
            for values in e.get("views", {}).values():
                want.update({"case.key." + k: k for k in values if not k[0].isdigit()})
    want.update({"event." + re.sub("[^a-z0-9]+", "-", w.lower()): w for w in events})
    assert len(cases) == 42
    written = {k for k in EN if k.startswith(("cases.", "event.", "case.user.", "case.key."))}
    assert written == set(want) and {k: EN[k] for k in want} == want
    assert [k for k in want if PT[k] == EN[k]] == ["case.key.total"]


ENGLISH = re.compile(r"\b(the|of|and|not|with|one|to|is|are|from|month|months|for|this)\b", re.I)


def test_every_sentence_recorded_in_english_has_its_portuguese():
    patterns = [
        re.compile(r"[\w.-]+".join(re.escape(x) for x in re.split(r"\{\w+\}", v)))
        for k, v in EN.items()
        if k.startswith("recorded.")
    ]
    page, found = explore.page(), set()

    def walk(value, key=""):
        if isinstance(value, dict):
            for k, v in value.items():
                walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v, key)
        elif key in ("insights", "detail", "reason", "why") and isinstance(value, str):
            found.add(value)

    walk([page["results"]["engines"], page["first"], page["benchmark"]["engines"]])
    english = {v for v in found if ENGLISH.search(v)}
    matched = {v: [p for p in patterns if p.fullmatch(v)] for v in english}
    assert len(english) > 50 and not [v for v, p in matched.items() if len(p) != 1]
    assert {id(p) for ps in matched.values() for p in ps} == {id(p) for p in patterns}


# ---------------------------------------------------------------- nothing said outside the files


class Visible(html.parser.HTMLParser):
    """The words a visitor reads or hears in the markup itself, outside script and style."""

    def __init__(self, source):
        super().__init__()
        self.inside, self.words = [], []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.inside.append(tag)
        self.words += [v for k, v in attrs if k in ("aria-label", "placeholder", "title", "alt")]

    def handle_endtag(self, tag):
        if self.inside and self.inside[-1] == tag:
            self.inside.pop()

    def handle_data(self, data):
        if not self.inside and re.search(r"[^\W\d_]", data):
            self.words.append(data.strip())


@pytest.mark.parametrize("page", PAGES)
def test_the_markup_has_no_words_of_its_own(page):
    assert Visible(PAGES[page]).words == []


def spoken(source):
    """String literals in the script that read like a sentence: words with a space, or a capital."""
    script = re.findall(r"<script nonce[^>]*>(.*?)</script>", source, re.S)[0]
    script = re.sub(r"(?m)(?:^|\s)//.*$|/\*.*?\*/", "", script)
    script = re.sub(r"querySelector(?:All)?\([^)]*\)|css: \{[^}]*\}", "", script)
    for s in re.findall(r'"((?:[^"\\\n]|\\.)*)"', script):
        if re.search(r"[A-ZÀ-Ý]?[a-zà-ÿ]{2,}[ ,.!?:]+[a-zà-ÿ]|^[A-ZÀ-Ý][a-zà-ÿ]+|[À-ÿ]", s):
            yield s


# Codes of the results, names of events and classes: none of them is shown as it is.
NOT_SAID = {
    "home.html": {"Enter", "use strict", "/app?u=", "(prefers-reduced-motion: reduce)"},
    "ui.html": {
        "Enter",
        "use strict",
        "app.by.",
        "app.led.",
        "app.pane.",
        "label:in:transfer_person",
        "label:out:transfer_person",
        "python3 -m cashflow.web.server --model claude",
    },
    "explore.html": {
        "use strict",
        "accepted but wrong",
        "not run",
        "no complete analysis",
        "count:absorbed",
        "count:refused",
    },
}


@pytest.mark.parametrize("page", PAGES)
def test_the_script_has_no_sentence_of_its_own(page):
    classes = set(re.findall(r"class: (?:[^,]*?)\"([^\"]+)\"", PAGES[page]))
    keys = re.compile(r"[a-z]+(?:\.[\w-]+)+")
    left = {
        s
        for s in spoken(PAGES[page])
        if s not in NOT_SAID[page] and s not in classes and not keys.fullmatch(s)
    }
    assert not left


def test_a_sentence_put_in_a_page_would_be_found():
    page = PAGES["home.html"].replace('put("bot", "home.hello")', 'say("Olá, tudo bem?")')
    assert list(spoken(page)) != list(spoken(PAGES["home.html"]))
    assert Visible("<p>Olá</p><script>let x</script>").words == ["Olá"]


# ---------------------------------------------------------------- formats, in Python and the page

CASES = {
    "money": [0, 1, -5, 198605, -198605, 123456789],
    "axis": [0, 99900, 100000, 250000, 2000000, 120000000, -350000],
    "usd": [0, 0.0004, 0.075, 1.5, 1234.5],
    "pct": [0, 0.035, 0.12345, 0.2105, 1, -0.0351],
    "pct0": [0, 0.004, 0.005, 0.355, 1],
    "month_long": ["2026-08", "2025-03"],
    "month_short": ["2026-08", "2026-05"],
    "month_name": ["2026-02", "2026-12"],
    "date": ["2026-01-31", "2026-12-09"],
    "day": ["2026-08-12", "2026-02-01"],
    "seconds": [4, 1234.4],
}
IN_JS = {
    "money": "brl",
    "month_long": "monthL",
    "month_short": "monY",
    "month_name": "mon",
    "seconds": "secs",
}


@pytest.mark.parametrize(
    "lang, name, value, expected",
    [
        ("pt", "money", 198605, "R$ 1.986,05"),
        ("en", "money", 198605, "R$1,986.05"),
        ("pt", "money", -198605, "−R$ 1.986,05"),
        ("en", "money", -198605, "−R$1,986.05"),
        ("pt", "month_long", "2026-08", "agosto de 2026"),
        ("en", "month_long", "2026-08", "August 2026"),
        ("pt", "month_short", "2026-08", "ago/2026"),
        ("en", "month_short", "2026-08", "Aug 2026"),
        ("pt", "date", "2026-01-31", "31/01/2026"),
        ("en", "date", "2026-01-31", "31 Jan 2026"),
        ("pt", "day", "2026-08-12", "12 ago"),
        ("en", "day", "2026-08-12", "12 Aug"),
        ("pt", "pct", 0.035, "3,5%"),
        ("en", "pct", 0.035, "3.5%"),
        ("pt", "usd", 0.0004, "menos de US$ 0,001"),
        ("en", "usd", 0.0004, "under US$0.001"),
        ("pt", "axis", 250000, "R$ 2,5 mil"),
        ("en", "axis", 250000, "R$2.5k"),
        ("pt", "axis", 120000000, "R$ 1,2 mi"),
        ("en", "axis", 200000000, "R$2M"),
    ],
)
def test_formats_by_language(lang, name, value, expected):
    assert getattr(texts, name)(lang, value) == expected


def back(lang, s):
    """The number in a formatted figure."""
    s = re.sub(r"[^\d.,−]", "", s).replace("−", "-")
    return float(s.replace(".", "").replace(",", ".") if lang == "pt" else s.replace(",", ""))


@pytest.mark.parametrize(
    "name, value", [(n, v) for n in ("money", "axis", "usd", "pct", "pct0") for v in CASES[n]]
)
def test_the_figure_is_the_same_in_both_languages(name, value):
    format_ = getattr(texts, name)
    assert back("pt", format_("pt", value)) == back("en", format_("en", value))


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


# ---------------------------------------------------------------- the server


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


def test_every_refusal_of_the_exploration_has_a_sentence():
    keys = re.findall(r'(?:Refused\(|why = |first = \[)"([^"]+)"', SOURCES["explore.py"])
    assert len(keys) >= 7 and not [k for k in keys if k not in PT]
    assert ui.App  # the handler looks them up with _say


# ---------------------------------------------------------------- the opening, in both languages


@pytest.mark.parametrize(
    "pt, en, to, section",
    [
        ("quanto gastei com mercado?", "how much did I spend on groceries?", "app", None),
        ("quanto custou o aluguel?", "how much did the rent cost?", "app", None),
        ("quanto recebi em julho?", "how much did I earn in July?", "app", None),
        ("qual foi a fatura do cartão?", "what was my card bill?", "app", None),
        ("quanto paguei de imposto?", "how much tax did I pay?", "app", None),
        ("usar a análise como usuário", "use the analysis as a user", "app", None),
        ("quanto custa cada motor?", "how much does each engine cost?", "explore", "found"),
        ("qual é mais estável?", "which one is more stable?", "explore", "measures"),
        ("compare as abordagens", "compare the approaches", "explore", "engines"),
        ("onde o motor de vocês perde?", "where does your engine lose?", "explore", "breaks"),
        ("quais os limites?", "what are the limits?", "explore", "limits"),
        ("quero um teste ao vivo", "I want a live test", "explore", "live-test"),
        ("mostre lado a lado", "show them side by side", "explore", "side-by-side"),
        (
            "explorar as escolhas entre regras e IA",
            "explore the trade-offs between rules and AI",
            "explore",
            "engines",
        ),
        ("bom dia", "good morning", "which", None),
        ("a IA erra meus gastos?", "does the AI get my spending wrong?", "which", None),
    ],
)
def test_a_message_goes_to_the_same_place_in_both_languages(pt, en, to, section):
    for said in (pt, en):
        got = explore.route(said)
        assert (got["to"], got["section"]) == (to, section), said


@pytest.mark.parametrize(
    "text, user, asks",
    [
        ("user 2", 2, False),
        ("user 3: how much did I earn?", 3, True),
        ("I want to see the analysis of user 2", 2, False),
        ("how much did I pay for my loan?", None, True),
    ],
)
def test_the_user_is_read_from_an_english_message(text, user, asks):
    got = explore.route(text)
    assert (got["to"], got["user"], got["ask"]) == ("app", user, asks)

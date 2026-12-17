"""The way through the product: open, ask, correct, confirm, change month, reload, in both languages."""

import json
import re

from tests.helpers.person import ref

NOT_TEXT = re.compile(r"undefined|NaN|\[object|\{\w+\}")
QUESTION = {
    "op": "ask",
    "filter": {"direction": "out", "labels": ["shopping"]},
    "facts": ["total", "by_month"],
}


def rent(request):
    return {"op": "reclassify", "ref": ref(request, "Person"), "label": "housing"}


def month(page):
    return page.js("document.getElementById('month').value")


def choose(page, value):
    page.js(
        "(s => { s.value = %r; s.dispatchEvent(new Event('change', {bubbles: true})); })(document.getElementById('month'))"
        % value
    )
    page.wait("S.m === %r && document.getElementById('month').value === %r" % (value, value))


def language(page, code):
    page.wait("!!document.querySelector('[data-lang] button[value=%s]')" % code)
    page.js(
        "[...document.querySelectorAll('[data-lang] button[value=%s]')].find(b => b.offsetParent).click()"
        % code
    )
    page.wait("document.documentElement.lang.startsWith(%r)" % code)


def test_from_the_opening_to_an_answer(page, site, person):
    """A question typed on the first page is still there, and answered, after choosing whose data."""
    person.claude.plan = QUESTION
    page.open(site + "/")
    page.wait_text("What would you like to do?")
    page.type("How much did I spend on shopping?", "#text")
    page.click("U7")
    page.wait("location.pathname === '/app'")
    page.wait_text("R$", "#conversa .log")  # the answer, with its figure
    page.wait_text("How much did I spend on shopping?", "#conversa .log")
    assert "806" in page.text("#conversa .log")  # 200 + 201 + 202 + 203
    assert len(person.claude.requests) == 1


def test_a_correction_is_previewed_confirmed_and_kept(page, site, person):
    page.open(site + "/app?u=7")
    page.wait_text("Transfers", "main")
    assert "Housing" not in page.text("#recorrente")
    person.claude.plan = rent
    page.type("the monthly pix to Zeferino Quimby is rent", "#conversa textarea")
    page.click("Confirm", "#conversa")
    page.wait("S.d.changes === 1")
    page.wait_text("Saved. It applies from April 2026 on.", "#conversa")
    page.wait_text("Housing", "#recorrente")
    assert "Zeferino" in page.text("#conversa .log")  # on the person's own screen, their own words

    page.open(site + "/app?u=7&m=2026-04")  # reload: it is stored, not only on the screen
    page.wait("typeof S !== 'undefined' && S.d && S.d.changes === 1")
    page.wait_text("Housing", "#recorrente")
    page.wait_text("the monthly pix to Zeferino Quimby is rent", "#conversa")

    language(page, "pt")
    page.wait_text("Moradia", "#recorrente")
    page.wait_text("Guardado. Vale de abril de 2026 em diante.", "#conversa")
    language(page, "en")
    page.wait_text("Saved. It applies from April 2026 on.", "#conversa")


def test_nothing_is_stored_when_a_change_is_turned_down(page, site, person):
    page.open(site + "/app?u=7")
    person.claude.plan = rent
    page.type("the monthly pix to Zeferino Quimby is rent", "#conversa textarea")
    page.wait_text("Confirm", "#conversa")
    page.js("[...document.querySelectorAll('#conversa .acts .ghost')].pop().click()")
    page.wait("![...document.querySelectorAll('#conversa .acts .ghost')].length")
    assert page.js("S.d.changes") == 0
    assert "Housing" not in page.text("#recorrente")


def test_changing_the_month(page, site):
    page.open(site + "/app?u=7")
    page.wait("typeof S !== 'undefined' && !!S.d")
    assert month(page) == "2026-04"
    newest = page.text("#stats")
    choose(page, "2026-02")
    page.wait("document.getElementById('stats').innerText !== %r" % newest)
    assert page.js("S.d.months.length") == 2  # February knows nothing of March
    page.js("document.getElementById('next').click()")
    page.wait("S.m === '2026-03'")
    page.js("history.back()")
    page.wait("S.m === '2026-02'")


def test_a_figure_opens_to_the_bank_s_reply(page, site):
    page.open(site + "/app?u=7")
    page.wait("typeof S !== 'undefined' && !!S.d")
    page.click("Shopping", "#recorrente")
    page.wait_text("Zorblat", "#dlg")
    page.js("document.querySelector('#dlg button.row').click()")
    page.wait_text("bank response no.", "#dlg")
    assert "sha256" in page.text("#dlg") and "Model fake-haiku" in page.text("#dlg")


def test_the_pages_read_well_in_both_languages_and_on_a_phone(page, real_site):
    """The three real users, with the model off, and the other two pages."""
    for width in (1280, 390):
        page.width(width)
        for path, where in (
            ("/", "#log"),
            ("/explore", "main"),
            ("/app?u=1", "#fluxo"),
            ("/app?u=2", "#fluxo"),
            ("/app?u=3", "#fluxo"),
        ):
            page.open(real_site + path)
            page.wait("(document.querySelector(%r)?.innerText || '').length > 40" % where)
            said, part = {}, ""
            for code in ("en", "pt"):  # English is the language of a first visit
                if code == "pt":
                    language(page, code)
                    page.wait(
                        "document.querySelector(%r).innerText !== %s" % (where, json.dumps(part))
                    )
                part, said[code] = page.text(where), page.text()
                assert not NOT_TEXT.search(said[code]), (
                    path,
                    code,
                    NOT_TEXT.search(said[code]).group(),
                )
                assert page.js("document.documentElement.scrollWidth <= innerWidth"), (
                    path,
                    code,
                    width,
                )
            page.js("localStorage.clear()")


def test_the_comparison_shows_the_benchmark(page, real_site):
    page.open(real_site + "/explore#benchmark")  # sections start folded; the link opens this one
    page.wait("document.querySelectorAll('main table').length > 0")
    cases = page.js("fetch('/api/explore').then(r => r.json()).then(d => d.benchmark.cases.length)")
    assert cases == 42
    page.wait_text("42", "#benchmark")

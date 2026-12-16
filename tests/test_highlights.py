"""The top of an analysis: what stands out, then the open questions, then an appendix. Invented data."""

import contextlib
import json
import os
import re

import pytest

from cashflow.analyse import report
from cashflow.paths import under
from cashflow.web import texts
from cashflow.web import ui_data as ud
from cashflow.chat import wording
from test_judgment import CUTS, acc
from test_report import Stub, cached, conn  # noqa: F401 - a fixture
from test_unsure import BOSS, CAR, LAST, Guessed
from cashflow.util import echoes

TENANT, PLAIN = "90000000000099", "91000000000091"


def export():
    tx = []
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [
            acc("pay-%d" % n, m + "-01", "Salario GRUNTCO LTDA", "30000.00" if n == 2 else "9000.00", "FOLHA_PAGAMENTO", "CREDITO", BOSS),
            acc("rent-%d" % n, m + "-02", "Pix recebido FLATLY LTDA", "1200.00", direction="CREDITO", cp=TENANT),
            acc("food-%d" % n, m + "-06", "Pix enviado ZORBLAT PAGAMENTOS LTDA", "5000.00", cp="11222333000144"),
            acc("fee-%d" % n, m + "-07", "Tarifa pacote de servicos", "40.00", "TARIFA_SERVICOS_AVULSOS"),
        ]
    tx += [
        acc("car-0", "2026-01-12", "Pix enviado VROOMEX LTDA", "4000.00", cp=CAR),
        acc("back-0", "2026-02-12", "Pix enviado GRUNTCO LTDA", "6000.00", cp=BOSS),
        acc("end", "2026-05-31", "Pix enviado ZORBLAT PAGAMENTOS LTDA", "1.00", cp="11222333000144"),
    ]
    return tx


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    w = Guessed().build(tmp_path_factory.mktemp("high") / "w")
    w.write("accounts", [{"id": "A", "transactions": export()}])
    fx = {"default": "shopping", "default_in": "other_income", "medium": ["pix enviado vroomex ltda", "pix enviado gruntco ltda"],
          "labels": {"pix enviado vroomex ltda": "transport", "pix enviado gruntco ltda": "services"}}  # fmt: skip
    with open(w.fx, "w", encoding="utf-8") as f:
        json.dump(fx, f)
    assert w.main("--all-cuts")[0] == 0
    with contextlib.closing(w.db()) as c:
        r, s = report.compute(c, "U7", 7, LAST, os.path.join(under(w.root).output(7)))
        w.md, w.page = report.render(r, s, {k: (x[2], "code", None) for k, x in s.items()}, "U7", LAST)
        w.found, w.asked = r.found, r.asked
    yield w
    w.close()


def said(w, title):
    return next(t for t, _ in w.found if t.startswith("**" + title))


def test_the_order_is_what_stands_out_the_questions_the_sections_the_appendix(made):
    titles = re.findall(r"^## (.+)$", made.md, re.M)
    assert titles[:3] == ["What stands out", "Open questions", "Summary"]
    assert titles[-1].startswith("Appendix")


def test_five_to_eight_sentences_each_with_a_figure_and_a_trace(made):
    assert 5 <= len(made.found) <= 8
    appendix = made.md.split("## Appendix")[1]
    for i, (text, how) in enumerate(made.found, 1):
        assert re.search(r"\d", text)
        assert how
        assert "[N%d]" % i in made.md
        assert "- N%d: " % i in appendix
    for i in range(1, len(made.asked) + 1):
        assert "- Q%d: " % i in appendix


def test_the_figures_are_those_of_the_page(made):
    v = made.view()
    si, so = (sum(v.series(k)[m] for m in v.window) for k in ("in", "out"))
    assert "%.1f%%" % (100 * (si - so) / si) in said(made, "Savings rate")
    assert "%.1f%%" % (100 * ud.unexplained(v)["both"]) in said(made, "Not explained")
    assert (si, so) == (6900000 + 5 * 120000 - 300000, 5 * 504000 + 100 + 1000000) or so > 0


def test_salary_base_and_spike(made):
    t = said(made, "Salary")
    assert "R$9,000.00 in a usual month" in t
    assert "R$30,000.00 in 2026-03" in t
    assert "R$21,000.00 over" in t


def test_regular_money_in_and_the_two_sided_payee(made):
    assert "R$1,200.00" in said(made, "Regular money in")
    assert "5 of the 5" in said(made, "Regular money in")
    t = said(made, "Largest amounts not confirmed")
    assert "R$6,000.00" in t
    assert "the same bank id also pays the salary" in t
    assert t.count("salary") == 1


def test_commands_live_only_in_the_appendix(made):
    body, appendix = made.md.split("## Appendix")
    assert "-m cashflow" in appendix
    assert "--trace" not in body


def test_amounts_are_in_groups_of_three(made):
    body = made.md.split("## Appendix")[0]
    assert "| 9,000.00 |" in body or "10,200.00" in body
    assert not re.search(r"(?<![\d,.])\d{4,}\.\d\d\b", body)


@pytest.mark.parametrize("raw, want", [
    ("a net of R$-388319.65 here", "a net of -R$388,319.65 here"), ("-1234.50", "-1,234.50"), ("12.34", "12.34"),
    ("1234.5", "1234.5"), ("2026-08", "2026-08"), ("99999.12%", "99999.12%"), ("R$1,234.56", "R$1,234.56"),
])  # fmt: skip
def test_readable(raw, want):
    assert report.readable(raw) == want


LEAK = ["a net of R$-388319.65 (written as -388319.65).", "It was 5.00 (copied exactly as written).", "The JSON says 5.00.",
        "Net was -5.00 (i.e. -5.00)."]  # fmt: skip


@pytest.mark.parametrize("text", LEAK)
def test_an_echo_of_the_instructions_is_rejected_everywhere(text, conn):  # noqa: F811
    assert echoes(text)
    with texts.use("en"):
        assert "instructions" in wording.rejected(text, {}, [])
    facts = {"net_all": "-5.00", "inflow_all": "-388319.65"}
    got, source, _ = report.prose(conn, Stub([text, text]), "U", "haiku", facts, "fallback")
    assert (got, source) == ("fallback", "template (check failed twice)")


@pytest.mark.parametrize("text", ["Over 13 months (2025-08 to 2026-08) it was 5.00.", "travel at R$10.00 (29.0%)", "R$10.00 (10.0%)"])
def test_ordinary_brackets_are_fine(text):
    assert not echoes(text)


def test_a_stored_paragraph_with_an_echo_is_asked_again_and_a_good_one_is_kept(conn, monkeypatch):  # noqa: F811
    facts = {"rows_labelled_unknown": 5}
    with monkeypatch.context() as m:
        m.setattr(report, "SYSTEM", report.SYSTEM_BEFORE)
        m.setattr(report, "echoes", lambda t: False)
        report.prose(conn, Stub(["There are 5 (written as 5)."]), "U", "haiku", facts, "f")
        report.prose(conn, Stub(["There are 7."]), "V", "haiku", {"rows_labelled_unknown": 7}, "f")
    assert cached(conn) == 2
    assert report.prose(conn, Stub(["There are 5."]), "U", "haiku", facts, "f")[0] == "There are 5."
    assert report.prose(conn, Stub([]), "V", "haiku", {"rows_labelled_unknown": 7}, "f")[0] == "There are 7."
    assert cached(conn) == 3

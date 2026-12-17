"""What a preview says is what the stored change does. Invented rows and requests."""

import pytest

from cashflow.analyse import analysis
from cashflow.decide import corrections
from cashflow.web import texts
from cashflow.web import ui_data as ud


def paid(month):
    return {
        "key": "acc|A|" + month, "month": month, "date": month + "-11", "cents": 60000, "dkey": "desc:q|BOLETO|out",
        "name": "Zarpolin", "direction": "out", "label": "services", "tx_type": "BOLETO",
    }  # fmt: skip


@pytest.mark.parametrize(
    "months, start, want",
    [
        (["2026-03"], "2026-01", ["2026-03"]),
        (["2026-03"], "2026-05", ["2026-05"]),
        (["2026-02", "2026-04"], "2026-01", ["2026-02", "2026-04"]),
    ],
)
def test_the_preview_of_a_spread_names_the_month_it_starts(months, start, want):
    p = {"months": 6, "start": start, "party": "desc:q|out"}
    hit = [paid(m) for m in months]
    cor = [{"id": 1, "cut": "2026-06-30", "kind": "spread", "params": p}]
    real = sorted({analysis.placed(e, cor)[0][0][0] for e in hit})
    assert real == want

    class V:
        cut, cm, months = "2026-06-30", "2026-06", ["2026-01"]

    said = corrections._summary("spread", p, hit, None, V.cut, V.months[0])
    for lang in texts.LANGS:
        with texts.use(lang):
            page = ud.what(V, "spread", p, hit)[1]
            assert all(ud.month_pt(m) in page for m in want)
            # the month asked for is named only as what was asked, with the reason it is not used
            assert (ud.month_pt(start) in page) is (
                True if start in want else "pag" in page or "paid" in page
            )
    assert all(m in said for m in want) and (start in want or "pagamento" in said)


def test_the_preview_of_a_view_shows_the_whole_period():
    class V:
        cut, cm, months = "2026-06-30", "2026-06", ["2026-01"]

    p = {"title": "x", "direction": "out", "group_by": "month", "measure": "sum"}
    for lang in texts.LANGS:
        with texts.use(lang):
            ends = ud.what(V, "view", dict(p, to="2026-04"), [])[1]
            assert ud.month_pt("2026-01") in ends and ud.month_pt("2026-04") in ends
            goes_on = ud.what(V, "view", dict(p, **{"from": "2026-02"}), [])[1]
            assert (
                ud.month_pt("2026-02") in goes_on and ends.split(".")[-2] == goes_on.split(".")[-2]
            )
    said = corrections._summary("view", dict(p, to="2026-04"), [], None, V.cut, "2026-01")
    assert "2026-04" in said and "2026-01" in said and "Recalculada a cada mês" not in said
    assert "Recalculada a cada mês" in corrections._summary("view", p, [], None, V.cut, "2026-01")


@pytest.mark.parametrize(
    "text, to, kept",
    [
        ("quanto gasto com flores por mês", "2026-06", False),
        ("show what I spend on flowers", "2026-06", False),
        ("flores a partir de março", "2026-06", False),
        ("flores desde março", "2026-03", False),
        ("flowers since March 2026", "2026-12", False),
        ("flores até hoje", "2026-06", False),
        ("flores de março a maio", "2026-05", True),
        ("flowers from March to May", "2026-05", True),
        ("flores em março", "2026-03", True),
        ("flores até 04/2026", "2026-04", True),
        ("flores até 2026-04", "2026-04", True),
        ("flores em 2025", "2025-12", True),
        ("flores no mês passado", "2026-05", True),
        ("flowers last month", "2026-05", True),
        ("flores no primeiro trimestre", "2026-03", True),
    ],
)
def test_an_end_month_is_kept_only_if_the_person_named_one(text, to, kept):
    prop = {
        "op": "view", "title": "Flores", "group_by": "month", "measure": "sum",
        "filter": {"direction": "out", "words": ["flores"], "from": "2025-01", "to": to},
    }  # fmt: skip
    a = corrections._to_args(prop, {}, [paid("2026-03")], set(), "2026-06-30", text)
    assert ("to" in a.view) is kept
    assert a.view["from"] == "2025-01"

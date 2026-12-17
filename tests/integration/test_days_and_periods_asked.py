"""Questions about days and periods through the whole chat, with a scripted model."""

import pytest

from tests.helpers import conversation as tc
from tests.helpers import two_years
from tests.helpers.world import CUTS, acc

PLAIN = tc.export


@pytest.fixture(scope="module")
def chat():
    with two_years.chat() as c:
        c.claude.words = ["x 1"]
        yield c


def ask(**f):
    return {"op": "ask", "filter": dict({"direction": "out"}, **f), "facts": ["total"]}


@pytest.mark.parametrize("text, lang", [("Do I spend more on Fridays or Saturdays?", "en"),
                                        ("Gasto mais às sextas ou aos sábados?", "pt")])  # fmt: skip
def test_two_days_are_set_against_each_other(chat, text, lang):
    chat.claude.plan, chat.claude.words = ask(), ["x 1"]
    m = chat.say(text)
    got = chat.claude.facts[-1]["facts"]
    assert got["days_counted"]["days"] == ["Friday"] and got["the_other_days"]["days"] == [
        "Saturday"
    ]
    a, b = ("R$963.00", "R$6,720.00") if lang == "en" else ("R$ 963,00", "R$ 6.720,00")
    said = m["text"].replace("\xa0", " ")
    assert a in said and b in said, said


@pytest.mark.parametrize("words, fine", [
    ("On Fridays you spent R$963.00, and on Saturdays R$6,720.00.", True),
    ("On Fridays you spent R$6,720.00, and on Saturdays R$963.00.", False),
    ("On Fridays you spent R$963.00, and R$6,720.00 on the rest of the week.", False),
])  # fmt: skip
def test_the_words_give_each_day_its_own_total(words, fine):
    with two_years.chat() as chat:  # words once accepted would be used again
        chat.claude.plan, chat.claude.words = ask(), [words]
        m = chat.say("Do I spend more on Fridays or on Saturdays?")
    assert (m["by"] == "model") is fine, m["text"]


@pytest.mark.parametrize("text", ["how much did I spend this year excluding March?",
                                  "quanto gastei este ano sem contar março?"])  # fmt: skip
@pytest.mark.parametrize(
    "f", [{"from": "2026-01", "to": "2026-05"}, {"from": "2026-03", "to": "2026-03"}]
)
def test_a_month_that_cannot_be_left_out_is_said(chat, text, f):
    chat.claude.plan, chat.claude.words = ask(**f), ["x 1"]
    m = chat.say(text)
    assert "or a month out of a sum" in m["text"] or "ou um mês de fora de uma soma" in m["text"]
    assert (
        "January 2026 to May 2026" in m["filter"] or "janeiro de 2026 a maio de 2026" in m["filter"]
    )


@pytest.mark.parametrize(
    "text",
    [
        "how much on the last Friday of each month?",
        "quanto gastei nos últimos dois fins de semana?",
    ],
)
@pytest.mark.parametrize(
    "plan", [ask(), {"op": "no_answer", "why": "calculation"}], ids=["read", "gave up"]
)
def test_days_that_are_not_certain_are_asked_for(chat, text, plan):
    chat.claude.plan = plan
    m = chat.say(text)
    assert m["status"] == "refused" and (
        "first and the last day" in m["reason"] or "primeiro e o último dia" in m["reason"]
    )


def test_a_correction_is_not_stopped_by_the_days_it_mentions(chat):
    chat.claude.plan = lambda b: {
        "op": "reclassify", "ref": next(x["ref"] for x in b["refs"] if "zumbrela" in x["name"]), "label": "housing"
    }  # fmt: skip
    assert chat.say("colegio zumbrela é moradia, paguei ontem")["status"] == "proposed"


@pytest.mark.parametrize("text, rows", [
    ("How much went to doc marmitas in total?", 6), ("quanto paguei para a doc marmitas?", 6),
    ("how much did I pay doc marmitas by Pix?", 5), ("quanto paguei para a doc marmitas no boleto?", 1),
    ("how much did I pay doc marmitas by DOC?", 0),
])  # fmt: skip
def test_a_word_of_the_name_is_no_means_of_payment(text, rows):
    def export():
        tx, cards = PLAIN()
        name, cp = "DOC MARMITAS", "77888999000133"
        tx += [
            acc("w%d" % n, c[:7] + "-06", "Pix enviado " + name, "70.00", cp=cp)
            for n, c in enumerate(CUTS)
        ]
        return tx + [
            acc("slip", "2026-04-08", "Boleto pago " + name, "90.00", "BOLETO", cp=cp)
        ], cards

    c = tc.Chat()
    tc.export = export
    try:
        c.setUp()
        c.claude.words = ["x 1"]
        c.claude.plan = lambda b: ask(refs=[next(
            x["ref"] for x in b["refs"] if x["name"].startswith("Business A ") or "marmitas" in x["name"])])  # fmt: skip
        assert c.say(text)["rows"] == rows
        c.tearDown()
    finally:
        tc.export = PLAIN

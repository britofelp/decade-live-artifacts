"""A payee paid by boleto and by Pix is one payee in an answer. Invented rows, a scripted model."""

import pytest

from tests.helpers import conversation as tc
from tests.helpers.world import CUTS, acc

ONE, OTHER = "77888999000133", "55666777000199"
PLAIN = tc.export


def export():
    """One company paid by boleto each month and once by Pix in April, which also paid back once;
    and another company with a similar name."""
    tx, cards = PLAIN()
    for n, c in enumerate(CUTS):
        tx.append(
            acc(
                "slip-%d" % n,
                c[:7] + "-06",
                "Boleto pago ZIMBROTEK MOVEIS",
                "700.00",
                "BOLETO",
                cp=ONE,
            )
        )
    tx += [
        acc("quick", "2026-04-20", "Pix enviado ZIMBROTEK MOVEIS", "50.00", cp=ONE),
        acc(
            "back",
            "2026-04-22",
            "Pix recebido ZIMBROTEK MOVEIS",
            "30.00",
            direction="CREDITO",
            cp=ONE,
        ),
        acc("alike", "2026-04-21", "Pix enviado ZIMBROTEK MOVEIS E CIA", "999.00", cp=OTHER),
    ]
    return tx, cards


@pytest.fixture(scope="module")
def chat():
    c = tc.Chat()
    tc.export = export
    try:
        c.setUp()
        c.claude.words = ["x 1"]
        yield c
        c.tearDown()
    finally:
        tc.export = PLAIN


def ask(typ="BOLETO", way="out", direction=None, **more):
    """The model picks one of the refs of the payee, as it was seen to."""

    def plan(b):
        (ref,) = [
            x["ref"]
            for x in b["refs"]
            if x["name"].startswith("Business A ") and (x["type"], x["direction"]) == (typ, way)
        ]
        return {
            "op": "ask",
            "filter": dict({"direction": direction or way, "refs": [ref]}, **more),
            "facts": ["total"],
        }

    return plan


def shown(chat, m):
    """The payments behind "See transactions"."""
    v = chat.app.views[(7, CUTS[4])]
    return {e["key"].split("|")[-1] for e, _, _ in v.parts_of(m["scope"])}


SLIPS = {"slip-%d" % n for n in range(5)}
GIVEN_UP = {"op": "no_answer", "why": "outside"}
# as the bank writes it, and as the page shows it
NAMES = pytest.mark.parametrize("name", ["zimbrotek moveis", "Business A", "Empresa A"])


@pytest.mark.parametrize(
    "plan", [ask(), ask("PIX"), ask(type="BOLETO"), GIVEN_UP], ids=["boleto", "pix", "type", "code"]
)
@pytest.mark.parametrize("text", ["How much went to %s in total?", "quanto foi para %s no total?"])
@NAMES
def test_every_means_of_payment_is_counted(chat, plan, text, name):
    chat.claude.plan = plan
    m = chat.say(text % name)
    assert m["status"] == "answer", m
    assert "3,550.00" in m["text"] or "3.550,00" in m["text"], m["text"]
    assert m["rows"] == 6 and shown(chat, m) == SLIPS | {"quick"}
    assert "Boleto" not in m["filter"] and "PIX" not in m["filter"], m["filter"]
    assert "Business A" in m["filter"] or "Empresa A" in m["filter"]


@pytest.mark.parametrize(
    "text, rows",
    [
        ("How much went to %s by Pix?", {"quick"}),
        ("quanto foi para %s no pix?", {"quick"}),
        ("How much went to %s by boleto?", SLIPS),
        ("quanto foi para %s no boleto?", SLIPS),
        ("How much went to %s, not by Pix?", SLIPS),
        ("quanto foi para %s sem o pix?", SLIPS),
        ("How much went to %s by Pix and by boleto?", SLIPS | {"quick"}),
        ("quanto foi para %s no pix e no boleto?", SLIPS | {"quick"}),
    ],
)
@pytest.mark.parametrize("typ", ["BOLETO", "PIX"])
@NAMES
def test_one_means_only_if_the_person_says_so(chat, text, rows, typ, name):
    chat.claude.plan = ask(typ)
    m = chat.say(text % name)
    assert shown(chat, m) == rows and m["rows"] == len(rows)
    if len(rows) < 6:
        assert ("PIX" if rows == {"quick"} else "Boleto") in m["filter"]


@pytest.mark.parametrize(
    "first, then",
    [
        ("How much went to %s by Pix?", "and in April?"),
        ("quanto foi para %s no pix?", "e em abril?"),
    ],
)
def test_the_means_asked_holds_for_what_follows(chat, first, then):
    chat.claude.plan = ask("PIX")
    chat.say(first % "zimbrotek moveis")
    for text in (then, then + " "):
        assert shown(chat, chat.say(text)) == {"quick"}
    every = first.rsplit(" ", 2)[0] % "zimbrotek moveis"
    assert len(shown(chat, chat.say(every + "?"))) == 6


def test_a_means_it_was_never_paid_by_gives_no_figure(chat):
    chat.claude.plan = ask()
    m = chat.say("How much went to zimbrotek moveis by TED?")
    assert m["rows"] == 0 and "3,5" not in m["text"], m


@pytest.mark.parametrize("text", ["how much came from %s?", "quanto recebi de %s?"])
@pytest.mark.parametrize("plan", [ask("PIX", "in"), ask(direction="in")], ids=["in", "out"])
@NAMES
def test_the_direction_is_the_one_asked(chat, text, plan, name):
    chat.claude.plan = plan
    assert shown(chat, chat.say(text % name)) == {"back"}


@pytest.mark.parametrize("text", ["all between me and %s?", "tudo entre mim e %s?"])
@NAMES
def test_both_directions(chat, text, name):
    chat.claude.plan = ask(direction="both")
    assert chat.say(text % name)["rows"] == 7


@pytest.mark.parametrize("text", ["Why is %s housing?", "por que %s é moradia?"])
@NAMES
def test_why_counts_what_the_correction_counts(chat, text, name):
    chat.claude.plan = lambda b: {
        "op": "reclassify",
        "ref": ask()(b)["filter"]["refs"][0],
        "label": "housing",
    }
    was = chat.say(name + " é moradia")
    assert was["status"] == "proposed" and "6 transa" in str(was), was
    chat.app.decide(7, was["id"], was["token"], False)
    chat.claude.plan = ask()
    m = chat.say(text % name)
    assert m["rows"] == 6 and shown(chat, m) == SLIPS | {"quick"}, m


@pytest.mark.parametrize("text", ["who did I pay most in April?", "quem eu mais paguei em abril?"])
def test_a_ranking_has_it_once(chat, text):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["payees"]}
    m = chat.say(text)
    top = [x for x in m["numbers"] if "Business A" in x["name"] or "Empresa A" in x["name"]]
    assert len(top) == 1 and "750" in top[0]["value"], m["numbers"]
    assert any("zimbrotek" in x["name"].lower() for x in m["numbers"])  # the similar name, apart

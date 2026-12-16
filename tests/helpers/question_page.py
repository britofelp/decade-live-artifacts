"""The question set of chat_questions.py put to the page: the reply a good model would give, and the facts it was sent."""

from __future__ import annotations

from decimal import Decimal
from unittest import mock

from tests.helpers import chat_questions as cq
from tests.helpers import conversation as tc
import pytest
from tests.helpers.world import CPF, CUTS, PERSON, acc, card

from cashflow.chat import intent, wording
from cashflow.web import texts

BASE = tc.export


def export():
    """More than the spending of conversation.py: income, money from a person, and an open plan."""
    tx, cards = BASE()
    for n, c in enumerate(CUTS):
        tx.append(acc("pay-%d" % n, c[:7] + "-02", "Salario", "9000.00", direction="CREDITO"))
        part = card("tv-%d" % n, c[:7] + "-04", "Loja Zumbrela", "5732", "150.00")
        part.update(chargeIdentificator=str(n + 1), chargeNumber="10")
        cards.append(dict(part, transactionDate="2026-01-04"))
    cards.append(card("drug", "2026-04-08", "Farmacia", "5912", "60.00"))
    name = "Pix recebido " + PERSON
    tx.append(acc("back", "2026-04-20", name, "400.00", direction="CREDITO", cp=CPF))
    tx.append(
        acc("roof", "2026-03-18", "Pix enviado TELHADOX LTDA", "4000.00", cp="66777888000199")
    )
    return tx, cards


@pytest.fixture(scope="module")
def talk():
    """The page's app over the synthetic export, with a fake model for both calls."""
    with mock.patch.object(tc, "export", export):
        c = tc.Chat()
        c.setUp()
    yield c
    c.tearDown()


@pytest.fixture
def chat(talk):
    talk.app.clear(7)
    talk.claude.__init__()
    talk.claude.words = ["Os números estão abaixo."]
    return talk


def the_plan(item, **more):
    """What a good model would return for one question of the set."""
    needs = [n if isinstance(n, str) else n[0] for n in item["needs"]]
    f = {"direction": item.get("direction", "out")}
    if "labels" in item:
        f["labels"] = [item["labels"]]
    out = {"op": "ask", "filter": f, "facts": needs}
    if item.get("month"):
        out["month"] = "2026-%02d" % min(intent.named_months(item["text"]))
        if out["month"] > CUTS[4][:7]:
            out.pop("month")
    if "cannot" in item:
        out["cannot"] = [item["cannot"]]
    return dict(out, **more)


def undated(x):
    """The facts without the months that the names of averages carry."""
    if isinstance(x, list):
        return [undated(y) for y in x]
    if isinstance(x, dict):
        return {wording.OWN.sub("", k): undated(y) for k, y in x.items()}
    return x


def known(chat):
    return undated(chat.claude.facts[-1]["facts"])


PAIRS = [(x, cq.twin(x)) for x in cq.QUESTIONS]
BOTH = [x for pair in PAIRS for x in pair]
MONEY = [x for x in BOTH if not x.get("bare")]


def put(chat, item, page, reply=None):
    """Ask in the page's language `page`; a message before it is of the same language."""
    with texts.use(page):
        if "after" in item:
            before = next(x for x in BOTH if x["text"] == item["after"])
            chat.claude.plan = the_plan(before)
            chat.say(before["text"])
        chat.claude.plan = reply or the_plan(item)
        return chat.say(item["text"])


def cents(x):
    return int(Decimal(x) * 100)

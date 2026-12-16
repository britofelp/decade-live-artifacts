"""The question set in chat_questions.py against the page, with a fake model: every fact can be
reached, its figures are those of the page, and no question about money ends in a bare refusal."""

from __future__ import annotations

import json
import os
import sys
from decimal import Decimal
from unittest import mock

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]

import chat_questions as cq  # noqa: E402
import corrections  # noqa: E402
import intent  # noqa: E402
import picture  # noqa: E402
import test_chat as tc  # noqa: E402
import texts  # noqa: E402
import ui_data as ud  # noqa: E402
import wording  # noqa: E402
from test_judgment import CPF, CUTS, PERSON, acc, card  # noqa: E402

BASE = tc.export
# What a fact is called among the facts the model gets.
KEY = {
    "average": "average_of_complete_months",
    "extremes": "highest_month",
    "stability": "stable",
    "payees": "largest_payees",
    "transactions": "largest_transactions",
    "categories": "largest_categories",
    "instalments": "open_instalments",
}


def export():
    """More than the spending of test_chat: income, money from a person, and an open plan."""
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
        c = tc.Chat("thread")
        c.setUp()
    yield c
    c.tearDown()
    c.doCleanups()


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


def ask(chat, item, reply):
    if "after" in item:
        before = next(x for x in cq.QUESTIONS if x["text"] == item["after"])
        chat.claude.plan = the_plan(before)
        chat.say(before["text"])
    chat.claude.plan = reply
    return chat.say(item["text"])


def undated(x):
    """The facts without the months that the names of averages carry."""
    if isinstance(x, list):
        return [undated(y) for y in x]
    if isinstance(x, dict):
        return {wording.OWN.sub("", k): undated(y) for k, y in x.items()}
    return x


def known(chat):
    return undated(chat.claude.facts[-1]["facts"])


def has(k, fact):
    if fact == "costs":
        return set(k.get("costs", ())) == {picture.SENT_AS.get(x, x) for x in picture.COSTS}
    if fact == "by_month" and "asked_month" in k:
        return True
    return KEY.get(fact, picture.SENT_AS.get(fact, fact)) in k


MONEY = [q for q in cq.QUESTIONS if not q.get("bare")]
PLANNED = [q for q in MONEY if not q.get("advice")]


def name(q):
    return q["text"][:40].encode("ascii", "ignore").decode()


@pytest.mark.parametrize("item", PLANNED, ids=name)
def test_the_facts_a_question_needs_reach_the_answer(chat, item):
    m = ask(chat, item, the_plan(item))
    assert m["status"] == "answer"
    k = known(chat)
    for need in item["needs"]:
        assert any(has(k, f) for f in ([need] if isinstance(need, str) else need)), need
    if "labels" in item:
        assert texts.t(m["lang"], "cat." + item["labels"]) in m["filter"]
    if item.get("direction") == "both" and item["labels"] == "transfer_person":
        assert "entradas e saídas" in m["filter"]
        assert k["money_in"]["total"]["sum_of_period"] == "400.00"
    assert k.get("cannot_answer") == ([item["cannot"]] if "cannot" in item else None)
    assert k["not_in_the_data"] == picture.MISSING
    assert wording.false_lack(m["text"]) is None or "cannot" in item


GIVING_UP = [
    {"op": "no_answer", "why": "outside"},
    {"op": "no_answer", "why": "calculation"},
    {"op": "no_answer", "why": "future"},
    {"op": "refuse", "reason": "pergunta sem resposta"},
    {"op": "ask", "filter": {"direction": "out"}, "facts": ["something_else"]},
]


@pytest.mark.parametrize(
    "reply", GIVING_UP, ids=["outside", "calculation", "future", "refuse", "bad"]
)
@pytest.mark.parametrize("item", MONEY, ids=name)
def test_a_question_about_money_is_never_refused_bare(chat, item, reply):
    if reply["op"] == "refuse" and "?" not in item["text"]:
        pytest.skip("without a question mark a refusal may be about a change")
    m = ask(chat, item, reply)
    assert m["status"] == "answer", m
    assert m["numbers"]


@pytest.mark.parametrize("item", [q for q in cq.QUESTIONS if q.get("bare")], ids=name)
def test_only_what_is_not_about_money_is_refused(chat, item):
    m = ask(chat, item, {"op": "no_answer", "why": "outside"})
    assert (m["status"], chat.claude.facts) == ("no_answer", [])


@pytest.mark.parametrize("item", [q for q in MONEY if q.get("advice")], ids=name)
def test_advice_is_declined_with_facts_beside_it(chat, item):
    m = ask(chat, item, {"op": "no_answer", "why": "advice"})
    assert m["status"] == "answer" and "não dá conselhos" in m["text"]
    assert "entraram R$" in m["text"] and chat.claude.facts == []


def test_a_fact_that_exists_is_not_called_advice(chat):
    chat.claude.plan = {"op": "no_answer", "why": "advice"}
    text = chat.say("custos esporadicos? que nao terei nos prox meses?")["text"]
    assert "conselhos" not in text
    assert text.index("pontua") < text.index("parcelada")  # what was asked first comes first
    assert "conselhos" in chat.say("vale a pena antecipar as parcelas?")["text"]


def test_a_question_that_names_its_topic_gets_it_whatever_the_model_planned(chat):
    weak = {"op": "ask", "filter": {"direction": "out"}, "facts": ["categories"]}
    for text, fact in [
        ("como estao minhas financas?", "overview"),
        ("custos esporadicos? que nao terei nos prox meses?", "one_offs"),
        ("custos esporadicos? que nao terei nos prox meses?", "instalments"),
        ("quanto sobrou?", "cash_flow"),
        ("quais assinaturas tenho", "subscriptions"),
    ]:
        chat.claude.plan = weak
        chat.say(text)
        assert has(known(chat), fact), text


# ------------------------------------------------------------------- the figures are the page's


def cents(x):
    return int(Decimal(x) * 100)


@pytest.fixture
def both(chat):
    """The page's data, and the same things as the conversation gets them."""
    facts = [f for f in corrections.FACTS if f not in ("costs", "share")]
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": facts}
    chat.say("tudo")
    k = known(chat)
    for f in facts:
        assert has(k, f), f
    return chat.app.page(7, CUTS[4]), k, chat.app.views[(7, CUTS[4])]


def test_the_overview_is_the_cards(both):
    page, k, _ = both
    inn, out, net, rate = page["cards"]
    o = k["overview"]
    for part, c in ((o["income"], inn), (o["spending"], out)):
        assert (cents(part["sum_of_month"]), cents(part["average_per_month"])) == (
            c["value"],
            c["avg"],
        )
    left = o["income_minus_spending"]
    assert cents(left["value"]) * (1 if left["is"] == "left over" else -1) == net["value"]
    assert o["savings_rate"]["percent"] == "%.1f" % (100 * rate["value"])
    assert o["unexplained_percent"] == "%.1f" % (100 * page["unexplained"]["both"])
    assert len(o["biggest_changes"]) == 3


def test_cash_flow_is_the_monthly_table(both):
    page, k, _ = both
    got = [(m["month"], cents(m["income"]), cents(m["spending"])) for m in k["cash_flow"]["months"]]
    assert got == [(m["m"], m["in"], m["out"]) for m in page["monthly"]["months"]]
    a = k["cash_flow"]["average_per_month"]
    want = (page["monthly"]["avg_in"], page["monthly"]["avg_out"])
    assert (cents(a["income"]), cents(a["spending"])) == want


def test_one_offs_are_the_pages_and_follow_the_stated_rule(both):
    page, k, v = both
    o = k["one_offs"]
    assert cents(o["sum_of_period"]) == sum(m["one"] for m in page["monthly"]["months"])
    assert cents(o["definition"]["minimum_value"]) == page["monthly"]["threshold"]
    assert o["largest"][0]["value"] == "4000.00"
    for e, _, _ in v.parts_of("one"):
        same = {x["month"] for x in v.rows if x["party"] == e["party"] and x["direction"] == "out"}
        assert (len(same) == 1 or e["dkey"].startswith(("row:", "label:"))) and e[
            "cents"
        ] >= v.threshold
    fixed = o["average_per_month"]
    parts = sum(cents(fixed[x]) for x in ("one_off", "fixed", "variable"))
    assert abs(parts - page["recurring"]["total"]) <= 2  # rounding


def test_the_other_blocks_are_the_pages(both):
    page, k, v = both
    s = page["subscriptions"]
    assert (cents(k["subscriptions"]["total_per_month"]), k["subscriptions"]["items"]) == (
        s["total"],
        len(s["items"]),
    )
    r = page["recurring"]
    assert (cents(k["all_spending"]["average_of_all_spending_one_offs_included_per_month"]), k["all_spending"]["months"]) == (
        r["total"],
        r["n"],
    )
    assert cents(k["all_spending"]["largest"][0]["average_per_month"]) == r["items"][0]["cents"]
    u = page["unexplained"]
    assert cents(k["unexplained"]["sum_of_period"]) == u["cents"]
    assert cents(k["total"]["sum_of_period"]) == page["totals"]["out"]
    assert k["changes"]["answers"] == len(page["questions"]["answered"])
    for c in k["above_average"]["categories"]:
        lab = next(x for x in ud.LABELS if ud.LABELS[x] == c["category"])
        d = ud.detail(v, "label:out:" + lab, v.ref_month)
        assert d["cents"] == cents(c["sum_of_month"])


def test_instalments_end_when_their_last_part_is_due(both):
    _, k, v = both
    i, total, e = v.plans[0]
    assert (i, total) == (5, 10)
    end = k["open_instalments"]["ending_by_month"]
    assert end == [{"month": "2026-10", "purchases": 1, "per_month": "150.00"}]
    assert k["open_instalments"]["still_to_pay"] == "750.00"


# --------------------------------------------------------------------------------- the period


@pytest.mark.parametrize("item", PLANNED, ids=name)
def test_one_month_is_used_only_if_it_was_named(chat, item):
    m = ask(chat, item, the_plan(item, month=CUTS[4][:7]))  # the model picks the newest month
    if item.get("month") and item["text"] != "how much did I save in June?":
        assert "maio" not in m["filter"]
        assert ("março" in m["filter"]) or ("abril" in m["filter"])
    elif "ultimo mes" not in item["text"]:
        assert texts.t(m["lang"], "filter.all_months") in m["filter"]
        assert "só de" not in m["filter"] and " only" not in m["filter"].replace("payments only", "")
        assert "asked_month" not in known(chat)


def test_a_named_month_narrows_the_answer_and_the_filter_says_it(chat):
    chat.claude.plan = {
        "op": "ask",
        "filter": {"direction": "out"},
        "facts": ["categories", "total"],
    }
    m = chat.say("com o que gastei mais em março?")  # the model forgot the month, code did not
    assert "de março de 2026 a março de 2026" in m["filter"]
    assert known(chat)["period"]["from"] == known(chat)["period"]["to"] == "2026-03"
    v = chat.app.views[(7, CUTS[4])]
    assert cents(known(chat)["total"]["sum_of_period"]) == v.series("out")["2026-03"]
    assert m["rows"] == len({e["key"] for e, mo, _ in v.parts_of("out") if mo == "2026-03"})
    chat.claude.plan = dict(chat.claude.plan, month="2026-03")
    assert "março" in chat.say("e para quem foi?")["filter"]  # a follow-up keeps it
    assert "todos os meses" in chat.say("com o que mais gasto dinheiro?")["filter"]


def test_a_month_beside_a_trend_is_told_apart(chat):
    facts = ["by_month", "payees"]
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": facts}
    f = chat.say("evolução dos gastos, e para quem foi em abril?")["filter"]
    assert "todos os meses" in f and "favorecidos só de abril de 2026" in f


# ------------------------------------------------------------------------- what the text says


def test_the_text_carries_the_main_figure_of_every_part(chat):
    chat.claude.plan = the_plan(next(q for q in MONEY if q["text"].startswith("ok, sobre")))
    chat.claude.words = ["As pessoas estão na lista."]
    m = chat.say("ok, sobre corte de custos, da pra cortar alguma coisa?")
    for k in picture.COSTS:
        assert wording.carries(m["text"], known(chat)["costs"][picture.SENT_AS.get(k, k)].get("sum_of_period") or [], [])
    v = chat.app.views[(7, CUTS[4])]
    for k in picture.COSTS:
        block = picture.BLOCKS[k](v, v.label)
        assert block.say[1:].rstrip(".") in m["text"], k  # one sentence for the four places
        block.say = " ".join(block.say.split())  # the model writes plain spaces
        chat.claude.words = [block.say]
        said = chat.say("ok, sobre corte de custos, da pra cortar alguma coisa?")["text"]
        assert said.count(block.say[1:].rstrip(".")) == 1, (
            k
        )  # what the model already said is not said again
    assert "escolha sua" in m["text"] and "None" not in m["text"]


@pytest.mark.parametrize("text", [
    "Os dados não cobrem renda, saldo nem previsão.",
    "Os dados não informam a renda.",
    "A renda não está nos dados.",
    "Não há informações sobre as parcelas.",
    "O extrato não mostra as assinaturas, só os gastos.",
    "Os dados não mostram o saldo do mês.",
    "The data does not cover income.",
    "There is no information about your subscriptions.",
    "Entraram R$ 10,00, mas os dados não incluem receitas.",
])  # fmt: skip
def test_a_false_claim_about_what_is_missing_is_rejected(chat, text):
    assert wording.false_lack(text)
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    chat.claude.words = [text]
    m = chat.say("como estao minhas financas?")
    assert m["by"] == "code" and text not in m["text"]


@pytest.mark.parametrize("text", [
    "Os dados não informam saldo de conta nem valor de investimentos.",
    "O banco não informa o motivo das transferências para pessoas.",
    "Os dados não mostram nada depois de 11 de agosto de 2026.",
    "Os dados de agosto de 2026 não incluem todos os dias.",
    "O saldo da conta não está nos dados.",
    "The data does not include account balances or the purpose of transfers to people.",
    "Não houve cobrança de juros em maio de 2026.",
    "Nenhuma parcela termina em maio de 2026.",
    "A despesa não passou da receita em maio de 2026.",
])  # fmt: skip
def test_true_sentences_pass(text):
    assert wording.false_lack(text) is None


# ------------------------------------------------------------------------------------- names


@pytest.mark.parametrize("text", cq.ORDINARY)
def test_ordinary_words_are_sent_as_typed(chat, text):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    m = chat.say(text)
    assert m["status"] == "answer" and "Não encontrei" not in m["text"]
    assert corrections.names.NOBODY not in chat.claude.bodies[-1]["request"]
    assert chat.thread()[-2]["text"] == text


@pytest.mark.parametrize("text, hidden", cq.STRANGERS)
def test_a_name_nobody_has_is_masked_and_the_rest_is_answered(chat, text, hidden):
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total"]}
    m = chat.say(text)
    assert m["status"] == "answer"
    assert texts.t(m["lang"], "said.lost", names="|").split("|")[0] in m["text"]
    chat.say("e no total?")
    sent = json.dumps([chat.claude.bodies, chat.claude.facts], ensure_ascii=False).lower()
    assert not [w for w in hidden if w in sent]
    assert len(chat.claude.bodies[-1]["earlier"]) == 1  # masked, it can go along as context
    assert chat.thread()[0]["text"] == text


def test_a_change_for_a_name_nobody_has_is_blocked(chat):
    chat.claude.plan = lambda b: {
        "op": "reclassify",
        "ref": b["refs"][0]["ref"],
        "label": "housing",
    }
    m = chat.say("marque os pix para Zumbrelo Quaxley como moradia")
    assert m["status"] == "refused" and "Zumbrelo Quaxley" in m["reason"]
    assert chat.app.page(7, None)["changes"] == 0


@pytest.mark.parametrize("text", [
    "Quanto mandei para %s?", "quanto mandei pra %s", "%s recebeu quanto?", "Oi %s recebeu quanto?",
    "how much did I send to %s?", "QUANTO MANDEI PARA %s", "cpf " + CPF + " recebeu quanto? e %s?",
])  # fmt: skip
@pytest.mark.parametrize("style", [str.title, str.lower, str.upper])
def test_typed_originals_never_reach_a_prompt(chat, text, style):
    typed = text % style(PERSON)
    chat.claude.plan = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total", "payees"]}
    chat.say(typed)
    chat.say("e em abril?")
    chat.say("e no total?")
    assert chat.thread()[0]["text"] == typed
    sent = json.dumps([chat.claude.bodies, chat.claude.facts], ensure_ascii=False).lower()
    assert not [w for w in PERSON.lower().split() + [CPF] if w in sent]


@pytest.mark.parametrize("lang", texts.LANGS)
@pytest.mark.parametrize("item", cq.TALK, ids=lambda x: (x["after"] or x["en"])[:40].encode("ascii", "ignore").decode())
def test_turns_that_end_in_something_else_than_an_answer(chat, item, lang):
    if item["after"]:
        before = next(x for x in cq.QUESTIONS if x["text"] == item["after"])
        chat.claude.plan = the_plan(before)
        assert chat.say(before["text"])["status"] == "answer"
    chat.claude.plan = item["reply"]
    calls = len(chat.claude.bodies)
    m = chat.say(item[lang])
    got = cq.came_to(m)
    none = texts.t(lang, "follow.near.none")  # nothing of the kind in the invented data
    assert got == item["want"] or m.get("intro") == none, m
    assert len(chat.claude.bodies) - calls == (1 if item["reply"] else 0)
    assert m["lang"] == lang
    if m["status"] == "refused":
        assert m["next"] and m["examples"]

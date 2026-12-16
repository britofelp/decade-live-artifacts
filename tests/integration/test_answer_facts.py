"""What a question on the page is told and shown: the period, the measured spread, transfers to
people, and questions that also ask for advice. Synthetic export and fake model only."""

import json
import re

import pytest

from cashflow.chat import picture, questions, wording
from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers import question_page as tq
from tests.helpers.world import CPF, CUTS, PERSON

MOST = "com o que mais gasto dinheiro?"
CUT = "como cortar custos? tem algum jeito? ali em transferencias pessoais?"
WHAT = "o que tem em transferências pessoais? alguma maneira de cortar custos?"
NO = {"op": "no_answer", "why": "advice"}
CHOICE = "é escolha sua"
PLACES = {"subscriptions", "all_spending", "above_average", "fees"}


def facts(new_chat):
    return tq.undated(new_chat.claude.facts[-1]["facts"])


def plan(*want, **more):
    return dict({"op": "ask", "filter": {"direction": "out"}, "facts": list(want)}, **more)


def test_every_question_gets_the_period_and_its_missing_days(new_chat):
    new_chat.claude.plan = plan("categories")
    m = new_chat.say(MOST)
    assert facts(new_chat)["period"] == {
        "from": "2026-01",
        "to": "2026-05",
        "months": 5,
        "complete_months": 5,
        "first_month_complete": True,
        "last_month_complete": True,
    }
    assert m["numbers"][0] == {"name": "Período", "value": "janeiro de 2026 a maio de 2026"}
    v = new_chat.app.views[(7, CUTS[4])]
    v._partial, v.last_day = {"2026-05": ("partial.to", "2026-05-11")}, "2026-05-11"
    v.complete = [x for x in v.complete if x != "2026-05"]
    new_chat.claude.words = ["Os dados vão até 11 de maio de 2026."]
    assert new_chat.say("quanto entra e quanto sai?")["by"] == "model"
    assert facts(new_chat)["period"]["data_ends"] == "2026-05-11"
    assert facts(new_chat)["period"]["last_month_complete"] is False


@pytest.mark.parametrize(
    "bad",
    [
        "Os dados não informam o período analisado.",
        "O período é desconhecido.",
        "O período não foi informado.",
        "The data does not say which period it covers.",
    ],
)
def test_saying_the_period_is_unknown_is_rejected(new_chat, bad):
    new_chat.claude.plan, new_chat.claude.words = plan("categories"), [bad]
    m = new_chat.say(MOST)
    assert (m["by"], len(new_chat.claude.facts)) == ("code", 2)
    assert bad not in m["text"] and "janeiro de 2026 a maio de 2026" in m["text"]


@pytest.mark.parametrize(
    "fine",
    ["Não houve juros no período.", "Sem tarifas no período de janeiro de 2026 a maio de 2026."],
)
def test_true_sentences_about_the_period_pass(new_chat, fine):
    new_chat.claude.plan, new_chat.claude.words = plan("total"), [fine]
    assert new_chat.say("quanto gastei?")["by"] == "model"


def test_the_model_is_given_every_number_the_page_shows(new_chat):
    new_chat.claude.plan = plan(
        *[f for f in questions.corrections.FACTS if f != "share"],
        filter={"direction": "out", "labels": ["education"], "min_amount": "100.00"},
    )
    for cut in (CUTS[4], CUTS[1]):
        m = new_chat.say("como está educação?", cut)
        known = facts(new_chat)
        names = [x["name"] for x in m["numbers"]]
        for x in m["numbers"]:
            text = re.sub(r"(\d+) × | MCC \d+|^\D*, \d\. |^\d\. ", " ", x["value"])
            assert any(
                picture.report.numbers_ok(wording.plain(text.replace("−", sign), names), known)
                for sign in ("", "-")
            ), x
        assert known["limited_to"] == {"min_amount": "100.00"}
        assert known["unexplained_money"]["sum_of_period"].replace(".", ",") in " ".join(
            m["limits"]
        ).replace(".", "")


def test_the_spread_is_the_measured_one(new_chat):
    new_chat.claude.plan = plan("stability", filter={"direction": "out", "labels": ["education"]})
    new_chat.claude.words = [
        "Os meses recentes têm variação de no máximo 10%.",
        "Os meses recentes variaram 1,9% entre si.",
    ]
    m = new_chat.say("está estável?")
    assert facts(new_chat)["stable"]["spread_percent"] == "1.9"  # 5,300 against 5,200
    assert (m["by"], len(new_chat.claude.facts)) == ("model", 2)
    assert m["text"].startswith(new_chat.claude.words[1])
    shown = [x["value"] for x in m["numbers"] if x["name"] == "Meses recentes quase iguais"][0]
    assert "variaram 1,9% entre si" in shown and "contam como iguais até 10%" in shown
    assert m["suggest"]["block"]["trend"]["spread"] == "1,9%"


def test_transfers_ranked_as_top_spending_say_the_purpose_is_unknown(new_chat):
    new_chat.claude.plan = plan("categories", "payees", "transactions")
    m = new_chat.say(MOST)
    k = facts(new_chat)
    person = (
        [x for x in k["largest_categories"] if x["category"] == "Transferências pessoais"]
        if "category" in k["largest_categories"][0]
        else [x for x in k["largest_categories"] if x["name"] == "Transferências pessoais"]
    )
    assert person[0]["purpose"] == "not given by the bank"
    assert "purpose" not in [x for x in k["largest_categories"] if x["name"] == "Educação"][0]
    assert [x for x in k["largest_payees"] if x["name"].startswith("Pessoa")][0][
        "purpose"
    ] == "not given by the bank"
    assert "o banco não informa o motivo" in m["text"].lower()
    assert m["open"] > 0
    new_chat.claude.words = ["Nas Transferências pessoais o banco não informa o motivo."]
    assert new_chat.say(MOST)["text"].lower().count("o banco não informa") == 1


MIXED = plan(
    "payees",
    "total",
    "average",
    "costs",
    cannot=["advice"],
    filter={"direction": "out", "labels": ["transfer_person"]},
)
LOST = [
    MIXED,
    NO,
    plan("total"),
    {"op": "refuse", "reason": "pede conselho"},
    plan("ways_to_save"),
]


@pytest.mark.parametrize("text", [CUT, WHAT])
@pytest.mark.parametrize(
    "reply", LOST, ids=["planned", "no_answer", "place_lost", "refused", "unknown_fact"]
)
def test_a_mixed_question_is_never_refused_whole(new_chat, text, reply):
    new_chat.claude.plan = plan("categories")
    new_chat.say(MOST)
    new_chat.claude.plan = reply
    m = new_chat.say(text)
    assert m["status"] == "answer"
    k = facts(new_chat)
    assert "categoria Transferências pessoais" in m["filter"]
    who = k["largest_payees"][0]
    assert who["name"].startswith("Pessoa") and (who["transactions"], who["months_paid"]) == (10, 5)
    again = k["payments_that_repeat"]["largest"][0]
    assert (again["name"], again["months_paid"], again["purpose"]) == (
        who["name"],
        5,
        "not given by the bank",
    )
    assert set(k["costs"]) == PLACES and k["cannot_answer"] == ["advice"]
    assert "o banco não informa o motivo" in m["text"] and m["text"].count(CHOICE) == 1
    assert m["open"] > 0
    assert new_chat.app.page(7, None)["changes"] == 0
    sent = json.dumps([new_chat.claude.bodies, new_chat.claude.facts], ensure_ascii=False).upper()
    assert not [w for w in PERSON.split() + [CPF] if w in sent]
    assert new_chat.say("e em junho?") and "earlier" in new_chat.claude.bodies[-1]


def test_there_means_the_category_asked_before(new_chat):
    new_chat.claude.plan = plan("total", filter={"direction": "out", "labels": ["education"]})
    new_chat.say("quanto foi educação?")
    new_chat.claude.plan = NO
    assert "categoria Educação" in new_chat.say("como cortar custos ali?")["filter"]


@pytest.mark.parametrize("text", ["Como cortar custos?", "quero economizar"])
@pytest.mark.parametrize(
    "reply",
    [NO, {"op": "refuse", "reason": "pede conselho"}, plan("costs", cannot=["advice"])],
    ids=["no_answer", "refused", "planned"],
)
def test_how_to_spend_less_alone_gets_the_places_to_look(new_chat, text, reply):
    new_chat.claude.plan = reply
    m = new_chat.say(text)
    assert texts.say("said.purpose") in m["limits"]  # transfers are in the average shown
    assert (m["status"], set(facts(new_chat)["costs"])) == ("answer", PLACES)
    assert CHOICE in m["text"] and m["suggest"] is None
    names = " ".join(x["name"] for x in m["numbers"])
    for bit in ("Assinaturas", "Despesa média", "acima da própria média", "IOF", "Juros"):
        assert bit in names


THREE = {
    "pt": "As saídas estão abaixo. Há contas na lista. Há pessoas na lista.",
    "en": "The spending is below. There are bills in the list. There are people in the list.",
}


@pytest.mark.parametrize("words", [0, 1], ids=["model", "code"])
@pytest.mark.parametrize(
    "facts", [("costs",), ("costs", "total", "payees", "instalments", "one_offs")]
)
@pytest.mark.parametrize(
    "lang, text",
    [
        ("pt", "como cortar custos?"),
        ("pt", "como cortar custos? tem algum jeito? ali em transferencias pessoais?"),
        ("pt", "como cortar custos com o zumbrelo em transferencias pessoais?"),
        ("en", "how can I cut costs?"),
        ("en", "how can I cut costs, there in transfers with people?"),
    ],
)
def test_a_cost_answer_has_at_most_five_sentences(new_chat, lang, text, facts, words):
    new_chat.claude.plan = plan(*facts, cannot=["advice"])
    new_chat.claude.words = [(THREE[lang], "63.")[words]]
    with texts.use(lang):
        m = new_chat.say(text)
        assert m["status"] == "answer" and wording.sentences(m["text"]) <= 5, m["text"]
        assert (
            texts.say("said.your_choice") in m["text"]
        )  # what must be said is never what is dropped
        names = " ".join(x["name"] for x in m["numbers"])
        assert texts.say("app.subs") in names or "IOF" in names  # the rest is in the list


@pytest.mark.parametrize("text", ["devo investir em ações?", "vale a pena comprar um carro?"])
def test_plain_advice_is_still_declined(new_chat, text):
    new_chat.claude.plan = NO
    m = new_chat.say(text)
    assert m["status"] == "answer" and "não dá conselhos" in m["text"]
    assert "entraram" in m["text"]  # and the facts that help
    assert new_chat.claude.facts == []


@pytest.mark.parametrize(
    "bad",
    [
        "Você pode cortar as assinaturas.",
        "Cancele a assinatura maior.",
        "Vale a pena reduzir as tarifas.",
        "Evite as tarifas.",
    ],
)
def test_words_that_say_what_to_cut_are_rejected(new_chat, bad):
    new_chat.claude.plan, new_chat.claude.words = MIXED, [bad]
    m = new_chat.say(CUT)
    assert m["by"] == "code" and bad not in m["text"]
    assert "tarifas, juros e IOF" in m["text"]  # the sentence by code covers the places to look too


def test_the_places_to_look_are_right(new_chat):
    new_chat.claude.plan = NO
    new_chat.say("como gastar menos?")
    k = facts(new_chat)["costs"]
    v = new_chat.app.views[(7, CUTS[4])]
    assert k["all_spending"][
        "average_of_all_spending_one_offs_included_per_month"
    ] == questions.brl(v.avg(v.series("out"), v.window))
    up = {x["category"]: x for x in k["above_average"]["categories"]}
    assert (
        up["Restaurantes"]["sum_of_month"],
        up["Restaurantes"]["average_per_month"],
        up["Restaurantes"]["difference_percent"],
    ) == ("500.00", "250.00", "100.0")
    assert not {"Transferências pessoais", "Sem categoria"} & set(up)
    assert ud.subscriptions(v)["total"] == int(
        k["subscriptions"]["total_per_month"].replace(".", "")
    )

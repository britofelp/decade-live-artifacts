"""What a question on the page is told and shown: the period, the measured spread, transfers to
people, and questions that also ask for advice. Synthetic export and fake model only."""

import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [p for p in (os.path.dirname(HERE), HERE) if p not in sys.path]

import names  # noqa: E402
import picture  # noqa: E402
import questions  # noqa: E402
import test_chat as tc  # noqa: E402
import test_chat_questions as tq  # noqa: E402
import texts  # noqa: E402
import ui_data as ud  # noqa: E402
import wording  # noqa: E402
from test_judgment import CPF, CUTS, PERSON  # noqa: E402

MOST = "com o que mais gasto dinheiro?"
CUT = "como cortar custos? tem algum jeito? ali em transferencias pessoais?"
WHAT = "o que tem em transferências pessoais? alguma maneira de cortar custos?"
NO = {"op": "no_answer", "why": "advice"}
CHOICE = "é escolha sua"
PLACES = {"subscriptions", "all_spending", "above_average", "fees"}


@pytest.fixture
def chat():
    """The page's app over the synthetic export, with a fake model for both calls."""
    c = tc.Chat("thread")
    c.setUp()
    c.claude.words = ["Os números estão abaixo."]
    yield c
    c.tearDown()
    c.doCleanups()


def facts(chat):
    return tq.undated(chat.claude.facts[-1]["facts"])


def plan(*want, **more):
    return dict({"op": "ask", "filter": {"direction": "out"}, "facts": list(want)}, **more)


def test_every_question_gets_the_period_and_its_missing_days(chat):
    chat.claude.plan = plan("categories")
    m = chat.say(MOST)
    assert facts(chat)["period"] == {
        "from": "2026-01",
        "to": "2026-05",
        "months": 5,
        "complete_months": 5,
        "first_month_complete": True,
        "last_month_complete": True,
    }
    assert m["numbers"][0] == {"name": "Período", "value": "janeiro de 2026 a maio de 2026"}
    v = chat.app.views[(7, CUTS[4])]
    v._partial, v.last_day = {"2026-05": ("partial.to", "2026-05-11")}, "2026-05-11"
    v.complete = [x for x in v.complete if x != "2026-05"]
    chat.claude.words = ["Os dados vão até 11 de maio de 2026."]
    assert chat.say("quanto entra e quanto sai?")["by"] == "model"
    assert facts(chat)["period"]["data_ends"] == "2026-05-11"
    assert facts(chat)["period"]["last_month_complete"] is False


@pytest.mark.parametrize(
    "bad",
    [
        "Os dados não informam o período analisado.",
        "O período é desconhecido.",
        "O período não foi informado.",
        "The data does not say which period it covers.",
    ],
)
def test_saying_the_period_is_unknown_is_rejected(chat, bad):
    chat.claude.plan, chat.claude.words = plan("categories"), [bad]
    m = chat.say(MOST)
    assert (m["by"], len(chat.claude.facts)) == ("code", 2)
    assert bad not in m["text"] and "janeiro de 2026 a maio de 2026" in m["text"]


@pytest.mark.parametrize(
    "fine",
    ["Não houve juros no período.", "Sem tarifas no período de janeiro de 2026 a maio de 2026."],
)
def test_true_sentences_about_the_period_pass(chat, fine):
    chat.claude.plan, chat.claude.words = plan("total"), [fine]
    assert chat.say("quanto gastei?")["by"] == "model"


def test_the_model_is_given_every_number_the_page_shows(chat):
    chat.claude.plan = plan(
        *[f for f in questions.corrections.FACTS if f != "share"],
        filter={"direction": "out", "labels": ["education"], "min_amount": "100.00"},
    )
    for cut in (CUTS[4], CUTS[1]):
        m = chat.say("como está educação?", cut)
        known = facts(chat)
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


def test_the_spread_is_the_measured_one(chat):
    chat.claude.plan = plan("stability", filter={"direction": "out", "labels": ["education"]})
    chat.claude.words = [
        "Os meses recentes têm variação de no máximo 10%.",
        "Os meses recentes variaram 1,9% entre si.",
    ]
    m = chat.say("está estável?")
    assert facts(chat)["stable"]["spread_percent"] == "1.9"  # 5,300 against 5,200
    assert (m["by"], len(chat.claude.facts)) == ("model", 2)
    assert m["text"].startswith(chat.claude.words[1])
    shown = [x["value"] for x in m["numbers"] if x["name"] == "Meses recentes quase iguais"][0]
    assert "variaram 1,9% entre si" in shown and "contam como iguais até 10%" in shown
    assert m["suggest"]["block"]["trend"]["spread"] == "1,9%"


def test_transfers_ranked_as_top_spending_say_the_purpose_is_unknown(chat):
    chat.claude.plan = plan("categories", "payees", "transactions")
    m = chat.say(MOST)
    k = facts(chat)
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
    chat.claude.words = ["Nas Transferências pessoais o banco não informa o motivo."]
    assert chat.say(MOST)["text"].lower().count("o banco não informa") == 1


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
def test_a_mixed_question_is_never_refused_whole(chat, text, reply):
    chat.claude.plan = plan("categories")
    chat.say(MOST)
    chat.claude.plan = reply
    m = chat.say(text)
    assert m["status"] == "answer"
    k = facts(chat)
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
    assert chat.app.page(7, None)["changes"] == 0
    sent = json.dumps([chat.claude.bodies, chat.claude.facts], ensure_ascii=False).upper()
    assert not [w for w in PERSON.split() + [CPF] if w in sent]
    assert chat.say("e em junho?") and "earlier" in chat.claude.bodies[-1]


def test_there_means_the_category_asked_before(chat):
    chat.claude.plan = plan("total", filter={"direction": "out", "labels": ["education"]})
    chat.say("quanto foi educação?")
    chat.claude.plan = NO
    assert "categoria Educação" in chat.say("como cortar custos ali?")["filter"]


@pytest.mark.parametrize("text", ["Como cortar custos?", "quero economizar"])
@pytest.mark.parametrize(
    "reply",
    [NO, {"op": "refuse", "reason": "pede conselho"}, plan("costs", cannot=["advice"])],
    ids=["no_answer", "refused", "planned"],
)
def test_how_to_spend_less_alone_gets_the_places_to_look(chat, text, reply):
    chat.claude.plan = reply
    m = chat.say(text)
    assert texts.say("said.purpose") in m["limits"]  # transfers are in the average shown
    assert (m["status"], set(facts(chat)["costs"])) == ("answer", PLACES)
    assert CHOICE in m["text"] and m["suggest"] is None
    names = " ".join(x["name"] for x in m["numbers"])
    for bit in ("Assinaturas", "Despesa média", "acima da própria média", "IOF", "Juros"):
        assert bit in names


THREE = {
    "pt": "As saídas estão abaixo. Há contas na lista. Há pessoas na lista.",
    "en": "The spending is below. There are bills in the list. There are people in the list.",
}


@pytest.mark.parametrize("words", [0, 1], ids=["model", "code"])
@pytest.mark.parametrize("facts", [("costs",), ("costs", "total", "payees", "instalments", "one_offs")])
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
def test_a_cost_answer_has_at_most_five_sentences(chat, lang, text, facts, words):
    chat.claude.plan = plan(*facts, cannot=["advice"])
    chat.claude.words = [(THREE[lang], "63.")[words]]
    with texts.use(lang):
        m = chat.say(text)
        assert m["status"] == "answer" and wording.sentences(m["text"]) <= 5, m["text"]
        assert texts.say("said.your_choice") in m["text"]  # what must be said is never what is dropped
        names = " ".join(x["name"] for x in m["numbers"])
        assert texts.say("app.subs") in names or "IOF" in names  # the rest is in the list


@pytest.mark.parametrize("text", ["devo investir em ações?", "vale a pena comprar um carro?"])
def test_plain_advice_is_still_declined(chat, text):
    chat.claude.plan = NO
    m = chat.say(text)
    assert m["status"] == "answer" and "não dá conselhos" in m["text"]
    assert "entraram" in m["text"]  # and the facts that help
    assert chat.claude.facts == []


@pytest.mark.parametrize(
    "bad",
    [
        "Você pode cortar as assinaturas.",
        "Cancele a assinatura maior.",
        "Vale a pena reduzir as tarifas.",
        "Evite as tarifas.",
    ],
)
def test_words_that_say_what_to_cut_are_rejected(chat, bad):
    chat.claude.plan, chat.claude.words = MIXED, [bad]
    m = chat.say(CUT)
    assert m["by"] == "code" and bad not in m["text"]
    assert "tarifas, juros e IOF" in m["text"]  # the sentence by code covers the places to look too


def test_the_places_to_look_are_right(chat):
    chat.claude.plan = NO
    chat.say("como gastar menos?")
    k = facts(chat)["costs"]
    v = chat.app.views[(7, CUTS[4])]
    assert k["all_spending"]["average_of_all_spending_one_offs_included_per_month"] == questions.brl(
        v.avg(v.series("out"), v.window)
    )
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


def test_words_for_spending_less_are_not_taken_for_a_person():
    ask = "transferências pessoais, alguma %s de economizar?"
    for word in ("maneira", "forma", "dica", "alternativa"):
        assert names.mentions(ask % word, {}, set(), {}) == []
    assert (
        names.mentions("transferências para zumbrelo", {}, set(), {}) != []
    )  # an unknown name is still held back


@pytest.mark.parametrize(
    "words, tx_type, tax_sized, want",
    [
        ("IOF compra internacional", "TARIFA", False, "iof"),
        ("Loja", "OUTROS", True, "likely_iof_by_its_size"),
        ("Juros conta", "OUTROS", False, "interest"),
        ("Encargos", "ENCARGOS_JUROS_CHEQUE_ESPECIAL", False, "interest"),
        ("Anuidade", "OUTROS", False, "bank_and_card_fees"),
        ("Cesta", "TARIFA_SERVICOS_AVULSOS", False, "bank_and_card_fees"),
        ("IPTU Prefeitura", "CONVENIO_ARRECADACAO", False, None),
    ],
)
def test_a_tax_is_not_a_bank_cost(words, tx_type, tax_sized, want):
    e = {"tx_type": tx_type, "fx_check": "tax_sized" if tax_sized else None}
    assert picture.charge(e, words) == want

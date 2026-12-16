"""What code reads in a typed message before any model is asked."""

from __future__ import annotations

import pytest
from tests.helpers.conversation import chat  # noqa: F401 - fixtures

from cashflow.chat import followup, intent, picture, pointing, wording
from cashflow.decide import corrections, names
from cashflow.web import server as ui
from cashflow.web import texts
from cashflow.web import ui_data as ud


def test_every_fact_can_be_offered_in_both_languages():
    for t in texts.TEXTS.values():
        assert {k[10:] for k in t if k.startswith("help.fact.")} == set(corrections.FACTS)


def test_the_page_says_nothing_was_sent_only_when_it_was_not():
    with open(
        ui.PAGE if hasattr(ui, "PAGE") else ud.__file__.replace("ui_data.py", "ui.html"),
        encoding="utf-8",
    ) as f:
        assert '!m.picked && !m.sent && h("p"' in f.read()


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


@pytest.mark.parametrize(
    "text",
    [
        "consegue montar uma visao pra isso?",
        "salva isso",
        "transforma isso em uma visão",
        "cria uma visão dessa resposta",
        "faz uma visão",
        "turn it into a view",
        "can you make a view of that?",
        "save that",
    ],
)
def test_it_reads_a_request_for_a_view_of_the_answer(text):
    assert followup.wanted(text)


@pytest.mark.parametrize(
    "text",
    [
        "cria uma visão de mercado por mês",
        "cria uma visão desse mês",
        "isso está certo?",
        "monta uma visão disso em abril",
        "is that a lot?",
        "quero ver restaurantes por mês",
    ],
)
def test_other_requests_go_on_as_before(text):
    assert not followup.wanted(text)


@pytest.mark.parametrize(
    "text",
    [
        "muda colegio zumbrela para lazer",
        "quanto mudou esse mês?",
        "isso está errado?",
        "is that correct?",
        "o que mudou?",
        "divide aquele pagamento em 3 meses",
        "aquele pagamento é muito alto",
        "that payment is too high",
        "isso é um absurdo",
        "organiza meus gastos",
        "quanto foi aquela transferencia?",
        "salva isso",
        "cria uma visao dos gastos fixos",
        "como está tudo?",
        "show me that payment",
        "set aside some money",
    ],
)
def test_other_messages_are_left_to_the_model(text):
    r = pointing.read(text)
    assert r is None or r.rest, r


@pytest.mark.parametrize(
    "lang, text",
    [
        ("pt", "arruma aquela transferencia"),
        ("pt", "corrige esse pagamento"),
        ("pt", "muda a categoria disso"),
        ("pt", "troca a categoria"),
        ("pt", "isso ta errado"),
        ("pt", "divide a anuidade"),
        ("pt", "classificacao"),
        ("en", "fix that transfer"),
        ("en", "that payment is wrong"),
        ("en", "change the category"),
        (None, "pix"),
        (None, "iof?"),
    ],
)
def test_the_language_of_a_short_message(lang, text):
    assert texts.language_of(text) == lang


def test_amounts_written_either_way():
    for s, c in (
        ("1.234,56", 123456),
        ("1,234.56", 123456),
        ("500", 50000),
        ("1.234", 123400),
        ("12,5", 1250),
    ):
        assert pointing.cents(s) == {c}


def test_read_finds_amounts_months_and_what_it_becomes():
    r = pointing.read("muda aquela transferência de R$ 1.200,00 de junho para presente")
    assert (r.amounts, r.months, r.into, r.rest) == ({120000}, {6}, "presente", [])
    r = pointing.read("change that payment to rent")
    assert (r.into, r.rest) == ("rent", [])
    assert intent.fold(r.into) == "rent"


def test_an_amount_is_written_the_way_of_the_language():
    known = {"total": {"sum_of_period": "746.87"}}
    with texts.use("pt"):
        assert "R$" in (wording.rejected("O total foi R$ 746.87 no período.", known, []) or "")
        assert wording.rejected("O total do período foi R$ 746,87.", known, []) is None
    with texts.use("en"):
        assert "R$" in (wording.rejected("The total was R$746,87 in the period.", known, []) or "")
        assert wording.rejected("The total of the period was R$746.87.", known, []) is None

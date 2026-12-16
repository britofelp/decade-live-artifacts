"""Decision keys, the reading of a model's reply, and the gate every prompt passes."""

from __future__ import annotations

import json
import os
from unittest import mock

import pytest

from cashflow import llm, paths
from cashflow.analyse import metrics, unsure
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from tests.helpers.world import CNPJ, CPF


def key_of(
    kind="account", key="acc|A|1", typ="PIX", name="Pix", cp=None, mcc=None, direction="out"
):
    return jd.decision_key(kind, key, direction, typ, name, cp, mcc)


def test_key_ignores_digits_accents_case_and_row_id():
    a = key_of(name="Pagamento Loja Pão 12/03", typ="OUTROS")
    assert a == key_of(name="PAGAMENTO LOJA PAO 15/04 99", typ="OUTROS", key="acc|A|2")


def test_id_wins_over_descriptor_and_hides_the_number():
    a = key_of(name="Pix enviado ALFA", cp="111.222.333-44")
    assert a == key_of(name="Pix enviado BETA", cp=CPF)
    assert CPF not in a
    assert a != key_of(cp=CPF, direction="in")


def test_generic_rows_never_merge():
    assert key_of(key="acc|A|1") != key_of(key="acc|A|2")
    a = key_of("card", "card|K|1", "PAGAMENTO", "Comercio Geral")
    assert a != key_of("card", "card|K|2", "PAGAMENTO", "Comercio Geral")


def test_generic_card_label_is_split_by_mcc():
    assert key_of("card", typ="PAGAMENTO", name="Mercado", mcc="5411") != key_of(
        "card", typ="PAGAMENTO", name="Mercado", mcc="5999"
    )


def test_parse_reply_drops_bad_items():
    items = [{"i": n, "direction": "out"} for n in range(1, 7)]
    good = {"label": "services", "confidence": "high", "reason": "x"}
    reply = {
        "items": [
            dict(good, i=1),
            dict(good, i=2, label="rent"),
            dict(good, i=3, label="salary"),
            dict(good, i=4, confidence="sure"),
            dict(good, i=5),
            dict(good, i=5),
            dict(good, i=99),
        ]
    }
    assert set(jd.parse_reply(json.dumps(reply), items)) == {1}


@pytest.mark.parametrize("bad", ["maria", "quimby", "111.222.333-44", CPF])
def test_gate_refuses_a_name_or_a_cpf(bad):
    with pytest.raises(pv.PrivacyError):
        pv.assert_clean(bad, {"quimby"})


@pytest.mark.parametrize("descriptors", ["pix enviado", ""])
def test_gate_accepts_structure(descriptors):
    pv.assert_clean('{"direction": "out"}', {"out"}, descriptors)  # structure is not a name


def test_a_person_s_name_is_never_in_what_is_sent():
    """Known as a person by the document number or by the bank's word, whatever the name looks like."""
    for doc, kind in ((CPF, None), (None, "PESSOA_NATURAL")):
        sent = pv.classify("account", "Pix enviado Zeferino Quimby", doc, kind, set())
        assert sent == ("person", "pix enviado")


def test_unsure_descriptor_is_withheld():
    assert pv.classify("account", "Pix enviado FOO BAR", None, None, set()) == (
        "person",
        "pix enviado",
    )
    assert pv.classify("account", "Pix enviado FOO BAR", CNPJ, None, set())[0] == "withheld"
    assert pv.classify("card", "PAG*JOAOSILVA", None, None, set()) == ("withheld", "pag")
    assert pv.classify("card", "MP*XYZZY", None, None, set())[0] == "withheld"
    assert pv.classify("card", "XYZZYSILVA", None, None, set())[0] == "withheld"


def test_correction_is_not_a_flip():
    a = {"cut": "1", "rows": [{"row": r, "key": r, "label": "x"} for r in "abc"]}
    b = {
        "cut": "2",
        "rows": [
            {"row": "a", "key": "a", "label": "y", "source": "user", "decision": 1},
            {"row": "b", "key": "b", "label": "y", "source": "rule", "decision": 2},
            {"row": "c", "key": "c", "label": "y", "source": "rule", "decision": 3},
            {"row": "d", "key": "c", "label": "y", "source": "rule", "decision": 3},
        ],
    }
    f = metrics.flips(a, b)
    assert (
        len(f["flips"]),
        len(f["changed_with_new_rows_on_key"]),
        f["changed_by_correction"],
    ) == (1, 1, 1)


def test_claude_client_command_tokens_and_budget(tmp_path, monkeypatch):
    reply = {
        "result": "{}",
        "is_error": False,
        "total_cost_usd": 0.01,
        "modelUsage": {"m-1": {}},
        "usage": {
            "input_tokens": 1,
            "cache_creation_input_tokens": 20,
            "cache_read_input_tokens": 300,
            "output_tokens": 7,
        },
    }
    sp = mock.Mock(return_value=mock.Mock(stdout=json.dumps(reply)))
    monkeypatch.setattr(llm.subprocess, "run", sp)
    c = llm.ClaudeCodeClient(str(tmp_path / "b.json"), max_calls=1)
    r = c.call("haiku", "sys", "the prompt")
    with pytest.raises(llm.BudgetExceeded):
        c.call("haiku", "sys", "again")
    assert (r["tokens_in"], r["tokens_out"], r["cost_usd"], r["model_id"]) == (321, 7, 0.01, "m-1")
    sp.assert_called_once()
    (cmd,), kw = sp.call_args
    assert "the prompt" not in cmd
    assert "shell" not in kw
    assert (kw["input"], kw["env"]["DISABLE_OMC"], os.listdir(kw["cwd"])) == ("the prompt", "1", [])
    assert not kw["cwd"].startswith(paths.ROOT)
    assert c.stats["calls"] == {"haiku": 1}


def test_the_rule_is_the_one_off_line_set_in_advance():
    from cashflow.analyse import oneoff

    assert unsure.LARGE is oneoff.ONE_OFF


def test_the_model_is_never_offered_the_new_labels():
    assert "not_confirmed" not in jd.SYSTEM
    assert not {"not_confirmed", "move_not_confirmed"} & set(jd.CATEGORIES)

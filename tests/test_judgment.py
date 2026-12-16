"""Judgment layer: keys, cascade, replay, privacy, decision log, corrections, trace. Synthetic rows, fake model."""
import json
import os
import re
import sqlite3
import tempfile
from unittest import mock

import pytest
from builders import FIX, quiet_main

from cashflow import cli as run
from cashflow import llm, paths
from cashflow.analyse import metrics
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.paths import under

REPLIES = os.path.join(FIX, "model_replies.json")

CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30", "2026-05-31"]
CPF, CNPJ = "11122233344", "11222333000144"
PERSON = "ZEFERINO QUIMBY"  # invented
MEI = "MARIA WOBBLESON"     # invented sole trader: a company id behind a person's name


def acc(tid, day, name, amount="100.00", typ="PIX", direction="DEBITO", cp=None):
    return {"transactionId": tid, "transactionName": name, "type": typ, "creditDebitType": direction,
            "transactionDateTime": day + "T00:00:00Z", "transactionAmount": {"amount": amount, "currency": "BRL"},
            "partieCnpjCpf": cp, "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA"}


def card(tid, day, name, mcc, amount="50.00"):
    return {"transactionId": tid, "transactionName": name, "transactionType": "PAGAMENTO", "creditDebitType": "DEBITO",
            "transactionDateTime": day + "T00:00:00Z", "billPostDate": day, "payeeMCC": mcc,
            "amount": {"amount": amount, "currency": "BRL"}, "brazilianAmount": {"amount": amount, "currency": "BRL"}}


def export():
    tx = []
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [acc("rent-%d" % n, m + "-05", "Pix enviado %s %s" % (PERSON, CPF), "1500.00", cp=CPF),
               acc("gift-%d" % n, m + "-09", "Pix enviado " + PERSON, "80.00", cp=CPF),
               acc("shop-%d" % n, m + "-10", "Pix enviado ZORBLAT PAGAMENTOS LTDA", cp=CNPJ),
               acc("bare-%d" % n, m + "-11", "Pix", "20.00")]
    tx += [acc("mei-0", "2026-01-12", "Pix enviado %s 99988877766" % MEI, cp="99888777000166"),
           acc("low-0", "2026-01-13", "Pix enviado FLIMFLAM SERVICOS LTDA", cp="22333444000155"),
           acc("low-1", "2026-01-14", "Pix enviado GNARL SOLUCOES LTDA", cp="33444555000166"),
           acc("tax-0", "2026-01-15", "Pagamento IPTU PREFEITURA", "1200.01", "OUTROS", cp="44555666000177"),
           acc("new-2", "2026-03-15", "Pix enviado QUUXMART COMERCIO LTDA", cp="55666777000188"),
           acc("off-a", "2026-02-20", "Pix enviado ZORBLAT PAGAMENTOS LTDA", "333.00", cp=CNPJ),
           acc("off-b", "2026-02-21", "Pix recebido ZORBLAT PAGAMENTOS LTDA", "333.00", direction="CREDITO", cp=CNPJ)]
    cards = [card("vet-%d" % n, c[:7] + "-08", "Saude", "742") for n, c in enumerate(CUTS)]
    cards += [card("pet-1", "2026-02-09", "PETZ", "5995"), card("mk-1", "2026-02-09", "Mercado", "5411")]
    return tx, cards


class World:
    """One synthetic person (user 7) with an export and a runs folder under root, driven through the command line. Every
    prompt the fake model gets is kept in prompts. The env fixture (conftest.py) builds it and cleans it up."""

    def build(self, root):
        self.root, self.prompts, self.opened = str(root), [], []
        self.dir = os.path.join(self.root, "export")
        os.makedirs(self.dir)
        tx, cards = export()
        self.write("accounts", [{"id": "A", "transactions": tx}])
        self.write("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])
        return self

    def write(self, name, data):
        with open(os.path.join(self.dir, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f)

    def recording(self):
        """A patch, to start and stop: the fake model answers as usual and the prompt is kept."""
        real = llm.FakeClient._send
        return mock.patch.object(llm.FakeClient, "_send",
                                 lambda s, m, sy, p: (self.prompts.append((m, p)), real(s, m, sy, p))[1])

    def main(self, *a, model="fake:" + REPLIES):
        return quiet_main(["--user", "7", "--export-dir", self.dir, "--runs-root", self.root, "--model", model] + list(a))

    def cut(self, c, **kw):
        rc, out = self.main("--cut", c, **kw)
        assert rc == 0, out
        return self.analysis(c)

    def analysis(self, c):
        with open(os.path.join(under(self.root).output(7), "cut-" + c, "analysis.json"), encoding="utf-8") as f:
            return json.load(f)

    def label(self, an, tid):
        return [r for r in an["rows"] if r["row"].endswith("|" + tid)][0]["label"]

    def html(self, c):
        with open(os.path.join(under(self.root).output(7), "cut-" + c, "index.html"), encoding="utf-8") as f:
            return f.read()

    def db(self):
        c = sqlite3.connect(under(self.root).work(7))
        self.opened.append(c)
        return c

    def close(self):
        for c in self.opened:
            c.close()


class Env(World):
    """The same world for the test classes of test_ui, test_ui_review, test_chat and test_corrections_text: a new one for
    each test, with what addCleanup was given run after it, last one first."""

    @pytest.fixture(autouse=True)
    def _each_test(self):
        self.setUp()
        yield
        self.tearDown()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.build(self.tmp.name)
        patcher = self.recording()
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.close)

    def addCleanup(self, f, *args):  # a class may call it before this setUp
        self.cleanups = getattr(self, "cleanups", []) + [(f, args)]

    def tearDown(self):
        self.tmp.cleanup()
        while self.cleanups:
            f, args = self.cleanups.pop()
            f(*args)


# ------------------------------------------------------------------------------------------ keys
def key_of(kind="account", key="acc|A|1", typ="PIX", name="Pix", cp=None, mcc=None, direction="out"):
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
        "card", typ="PAGAMENTO", name="Mercado", mcc="5999")


# ------------------------------------------------------------------------------------------ cascade
def test_labels_and_sources(env):
    an = env.cut(CUTS[0])
    want = {"rent-0": "transfer_person", "shop-0": "shopping", "bare-0": "unknown", "low-0": "services",
            "low-1": "unknown", "vet-0": "services"}
    assert {k: env.label(an, k) for k in want} == want
    assert [m for m, _ in env.prompts] == ["haiku", "sonnet"]
    sent = json.loads(env.prompts[1][1].split("\n", 1)[1])
    assert len(sent) == 2  # only the two low-confidence items go up


def test_replay_makes_no_call_and_only_new_keys_are_asked(env):
    env.cut(CUTS[0])
    n = len(env.prompts)
    env.cut(CUTS[0])
    env.cut(CUTS[1])  # off-b is a new key (direction in)
    asked = [json.loads(p.split("\n", 1)[1]) for _, p in env.prompts[n:]]
    assert [[i["direction"] for i in a] for a in asked] == [["in"]]


def test_replies_that_cannot_be_read_go_to_sonnet_and_are_not_stored(env, tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"default": "services", "raw": ["not json", '{"items": "no"}']}), encoding="utf-8")
    an = env.cut(CUTS[0], model="fake:%s" % bad)
    assert env.label(an, "shop-0") == "services"
    assert [m for m, _ in env.prompts] == ["haiku", "haiku", "sonnet"]  # one retry, then the other model
    reasons = {r[0] for r in env.db().execute("SELECT reason FROM decisions WHERE llm_call IS NOT NULL")}
    assert reasons == {"fixture"}


def test_parse_reply_drops_bad_items():
    items = [{"i": n, "direction": "out"} for n in range(1, 7)]
    good = {"label": "services", "confidence": "high", "reason": "x"}
    reply = {"items": [dict(good, i=1), dict(good, i=2, label="rent"), dict(good, i=3, label="salary"),
                       dict(good, i=4, confidence="sure"), dict(good, i=5), dict(good, i=5), dict(good, i=99)]}
    assert set(jd.parse_reply(json.dumps(reply), items)) == {1}


def test_category_totals_reconcile(env):
    assert env.cut(CUTS[1])["reconciles_with_ledger"]


# ------------------------------------------------------------------------------------------ privacy
def test_no_name_or_cpf_in_any_prompt_html_or_call_log(env):
    for c in CUTS:
        env.cut(c)
    assert env.prompts
    html = env.html(CUTS[-1])
    logged = [r[0] for r in env.db().execute("SELECT prompt FROM llm_calls")]
    for text in [p for _, p in env.prompts] + logged + [html]:
        for word in PERSON.split() + MEI.split():
            assert word.lower() not in text.lower()
        assert pv.CPF_LIKE.search(re.sub(r"[0-9a-f]{16,}", "", text)) is None
    assert "Business" in "".join(p for _, p in env.prompts)  # the sole trader went as a pseudonym
    assert "Person A" in html


@pytest.fixture
def no_holder_after():
    yield
    pv.load_holder(None)


def test_holder_name_in_a_boleto_is_masked_in_prompt_and_html(env, no_holder_after):
    holder = "GLORBIN VEXWORTH"  # invented; company-marked, so only the holder list can catch it
    env.write("customer_data", {"identifications": {"data": [{"civilName": holder, "documents": {"cpfNumber": CPF}}]}})
    tx, _ = export()
    tx.append(acc("bol-0", "2026-01-16", "Boleto %s LTDA" % holder, "250.00", "BOLETO", cp="66777888000199"))
    env.write("accounts", [{"id": "A", "transactions": tx}])
    env.cut(CUTS[0])
    sent = "".join(p for _, p in env.prompts)
    for text in (sent, env.html(CUTS[0])):
        for word in holder.split():
            assert word.lower() not in text.lower()
    assert "boleto holder ltda" in sent.lower()


@pytest.mark.parametrize("bad", ["maria", "quimby", "111.222.333-44", CPF])
def test_gate_refuses_a_name_or_a_cpf(bad):
    with pytest.raises(pv.PrivacyError):
        pv.assert_clean(bad, {"quimby"})


@pytest.mark.parametrize("descriptors", ["pix enviado", ""])
def test_gate_accepts_structure(descriptors):
    pv.assert_clean('{"direction": "out"}', {"out"}, descriptors)  # structure is not a name


def test_unsure_descriptor_is_withheld():
    assert pv.classify("account", "Pix enviado FOO BAR", None, None, set()) == ("person", "pix enviado")
    assert pv.classify("account", "Pix enviado FOO BAR", CNPJ, None, set())[0] == "withheld"
    assert pv.classify("card", "PAG*JOAOSILVA", None, None, set()) == ("withheld", "pag")
    assert pv.classify("card", "MP*XYZZY", None, None, set())[0] == "withheld"
    assert pv.classify("card", "XYZZYSILVA", None, None, set())[0] == "withheld"


# ------------------------------------------------------------------------------------------ decision log and trace
def test_append_only_and_superseding_chain(env):
    env.cut(CUTS[0])
    c = env.db()
    for sql in ("UPDATE decisions SET label='x'", "DELETE FROM decisions", "UPDATE llm_calls SET reply=''",
                "DELETE FROM corrections WHERE 1" if c.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] else
                "DELETE FROM pseudonyms"):
        with pytest.raises(sqlite3.DatabaseError):
            c.execute(sql)
    d = dec.all_until(c, CUTS[0])[0]
    with pytest.raises(sqlite3.DatabaseError):  # no silent second opinion
        dec.record(c, d["key"], "travel", "high", "x", [], "rule", CUTS[1])
    new = dec.record(c, d["key"], "travel", "high", "x", [], "user", CUTS[1], d["id"])
    with pytest.raises(sqlite3.DatabaseError):  # a model or rule never outranks the user
        dec.record(c, d["key"], "shopping", "high", "x", [], "rule", CUTS[1], new)


def test_trace_links_total_rows_decision_call_and_raw(env):
    env.cut(CUTS[0])
    rc, out = env.main("--trace", "--label", "shopping", "--month", "2026-01")
    assert rc == 0
    for bit in ("TOTAL out shopping 2026-01: 100.00", "ROW acc|A|shop-0", "raw response ", "decision ", "model call "):
        assert bit in out
    call = int(re.search(r"model call (\d+)", out).group(1))
    raw = int(re.search(r"raw response (\d+)", out).group(1))
    c = env.db()
    assert c.execute("SELECT COUNT(*) FROM llm_calls WHERE id=?", (call,)).fetchone()[0] == 1
    assert b"shop-0" in bytes(c.execute("SELECT body FROM raw_responses WHERE id=?", (raw,)).fetchone()[0])


# ------------------------------------------------------------------------------------------ typed corrections
@pytest.fixture
def two_cuts(env):
    env.cut(CUTS[0])
    env.cut(CUTS[1])
    return env


def fix(env, kind, *a):
    """Give one correction at the second cut; the name in it is never printed back."""
    rc, out = env.main("--correct", kind, "--cut", CUTS[1], *a)
    assert rc == 0, out
    assert PERSON.split()[1] not in out


def test_reclassify_outranks_and_holds_three_cuts(two_cuts):
    env = two_cuts
    fix(env, "reclassify", "--payee", PERSON, "--type", "PIX", "--direction", "out", "--min-amount", "1000",
        "--label", "rent")
    fix(env, "reclassify", "--payee", "ZORBLAT", "--direction", "out", "--label", "leisure_subscriptions")
    assert env.label(env.cut(CUTS[1]), "rent-1") == "rent"
    for n in (2, 3, 4):
        an = env.cut(CUTS[n])
        for k in range(n + 1):
            assert env.label(an, "rent-%d" % k) == "rent"
            assert env.label(an, "gift-%d" % k) == "transfer_person"  # other PIX keep their label
            assert env.label(an, "shop-%d" % k) == "leisure_subscriptions"


def test_spread_cancel_track(two_cuts):
    env = two_cuts
    fix(env, "spread", "--tx", "acc|A|tax-0", "--months", "12", "--start", "2026-01")
    fix(env, "cancel", "--tx", "acc|A|off-a", "--tx", "acc|A|off-b")
    fix(env, "track", "--theme", "dog", "--mcc", "742,5995")
    for n in (1, 2, 3, 4):
        an = env.cut(CUTS[n])
        assert an["reconciles_with_ledger"]
        assert an["cancelled"] == {"in": "333.00", "out": "333.00"}
        assert an["spread_into_later_months"]["out"] == "%.2f" % (100.0 * (12 - n - 1))
        assert [(t["theme"], t["rows"]) for t in an["themes"]] == [("dog", n + 2)]


def test_spread_later_rows_anchor_at_their_own_month(two_cuts):
    fix(two_cuts, "spread", "--payee", PERSON, "--min-amount", "1000", "--months", "2", "--start", "2026-01")
    an = two_cuts.cut(CUTS[2])
    # Jan row -> Jan, Feb; Feb row -> Feb, Mar (never before its month); Mar row (later) -> Mar, Apr
    assert an["spread_into_later_months"]["out"] == "750.00"
    assert an["reconciles_with_ledger"]


@pytest.mark.parametrize("a", [
    ["cancel", "--tx", "acc|A|off-b", "--tx", "acc|A|bare-0"],
    ["reclassify", "--payee", "Pix", "--label", "rent"],
    ["reclassify", "--key", "label:mercado|5411|PAGAMENTO|out", "--label", "pets"],
], ids=["cancel unequal amounts", "payee too generic", "key not a payee"])
def test_unsupported_corrections_are_refused(two_cuts, a):
    rc, out = two_cuts.main("--correct", a[0], "--cut", CUTS[1], *a[1:])
    assert rc == 2
    assert "not stored" in out


def test_correction_is_not_a_flip():
    a = {"cut": "1", "rows": [{"row": r, "key": r, "label": "x"} for r in "abc"]}
    b = {"cut": "2", "rows": [{"row": "a", "key": "a", "label": "y", "source": "user", "decision": 1},
                              {"row": "b", "key": "b", "label": "y", "source": "rule", "decision": 2},
                              {"row": "c", "key": "c", "label": "y", "source": "rule", "decision": 3},
                              {"row": "d", "key": "c", "label": "y", "source": "rule", "decision": 3}]}
    f = metrics.flips(a, b)
    assert (len(f["flips"]), len(f["changed_with_new_rows_on_key"]), f["changed_by_correction"]) == (1, 1, 1)


# ------------------------------------------------------------------------------------------ corrections in text
@pytest.fixture
def one_cut(env):
    env.cut(CUTS[0])
    env.prompts.clear()
    return env


def say(env, text, *replies):
    """One request in plain language; the fake model gives these replies in order."""
    fx = os.path.join(env.root, "text.json")
    with open(fx, "w", encoding="utf-8") as f:
        json.dump({"raw": [json.dumps(r) for r in replies], "default": "unknown"}, f)
    return env.main("--correct-text", text, model="fake:" + fx)


def stored(env):
    return env.db().execute("SELECT COUNT(*) FROM corrections").fetchone()[0]


def test_proposal_needs_confirm_then_stores_a_typed_correction(one_cut):
    env = one_cut
    rc, out = say(env, "the big monthly payment is my rent", {"op": "reclassify", "ref": "K1", "label": "rent"})
    assert rc == 0, out
    pid = re.search(r"--confirm (\d+)", out).group(1)
    assert stored(env) == 0  # printed for confirmation, not applied
    sent = env.prompts[-1][1]
    assert '"ref": "K1"' in sent
    assert "acc|" not in sent  # pseudonymised refs, no keys or row ids
    rc, out = env.main("--confirm", pid)
    assert (rc, stored(env)) == (0, 1), out
    assert env.main("--confirm", pid)[0] == 2  # a proposal is stored once


@pytest.mark.parametrize("reply", [
    {"op": "refuse", "reason": "two payees fit"},
    {"op": "reclassify", "ref": "K999", "label": "rent"},
    {"op": "delete", "ref": "K1"},
    {"op": "reclassify", "ref": "K1", "label": "Not A Label"},
    {"op": "cancel", "refs": ["K1", "K2"], "amount": "1.23"},
    "not json",
], ids=["model refuses", "unknown ref", "unknown operation", "bad label", "amount not found", "not json"])
def test_ambiguous_invalid_or_unsupported_proposals_are_refused(one_cut, reply):
    rc, out = say(one_cut, "do something", reply)
    assert rc == 2, out
    assert "refused" in out
    assert stored(one_cut) == 0
    status = {r[0] for r in one_cut.db().execute("SELECT status FROM correction_proposals")}
    assert status == {"refused"}


def test_text_with_a_name_is_never_sent(one_cut):
    rc, out = say(one_cut, "payments to %s are rent" % PERSON, {"op": "refuse", "reason": "x"})
    assert rc == 2, out
    assert len(one_cut.prompts) == 1
    for word in PERSON.lower().split():
        assert word not in one_cut.prompts[0][1].lower()


def test_model_off_refuses(one_cut):
    rc, out = one_cut.main("--correct-text", "rent", model="none")
    assert rc == 2, out


# ------------------------------------------------------------------------------------------ what is measured
def test_warm_run_2_makes_no_call(one_cut):
    rc, out = one_cut.main("--warm-check", "--cut", CUTS[1])
    assert rc == 0, out
    assert "model calls: 1 (run-1 1, run-2 0)" in out


def test_warm_check_fails_if_run_2_calls_the_model(one_cut, monkeypatch):
    real = jd.resolve

    def leaky(conn, cut, client=None, pending=None):
        if client:
            client.call("haiku", "s", "Items:\n[]")
        return real(conn, cut, client, pending)

    monkeypatch.setattr(run.jd, "resolve", leaky)
    rc, out = one_cut.main("--warm-check", "--cut", CUTS[1])
    assert rc == 1
    assert "WARM CHECK FAIL" in out


def test_cold_check_counts_differing_labels(env):
    rc, out = env.main("--cold-check", "--cut", CUTS[0])
    assert rc == 0
    assert "differing 0" in out


def test_claude_client_command_tokens_and_budget(tmp_path, monkeypatch):
    reply = {"result": "{}", "is_error": False, "total_cost_usd": 0.01, "modelUsage": {"m-1": {}}, "usage": {
        "input_tokens": 1, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 300, "output_tokens": 7}}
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

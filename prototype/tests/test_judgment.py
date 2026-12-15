"""Judgment layer: keys, cascade, replay, privacy, decision log, corrections, trace. Synthetic rows, fake model."""
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")
REPLIES = os.path.join(FIX, "model_replies.json")

import decisions as dec  # noqa: E402
import judgment as jd  # noqa: E402
import llm  # noqa: E402
import metrics  # noqa: E402
import privacy as pv  # noqa: E402
import run  # noqa: E402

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


class Env(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "export")
        os.makedirs(self.dir)
        tx, cards = export()
        for name, data in (("accounts", [{"id": "A", "transactions": tx}]),
                           ("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])):
            with open(os.path.join(self.dir, name + ".json"), "w", encoding="utf-8") as f:
                json.dump(data, f)
        self.prompts = []
        real = llm.FakeClient._send
        patcher = mock.patch.object(llm.FakeClient, "_send", lambda s, m, sy, p: (self.prompts.append((m, p)), real(s, m, sy, p))[1])
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def main(self, *a, model="fake:" + REPLIES):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = run.main(["--user", "7", "--export-dir", self.dir, "--runs-root", self.tmp.name, "--model", model] + list(a))
        return rc, out.getvalue()

    def cut(self, c, **kw):
        rc, _ = self.main("--cut", c, **kw)
        self.assertEqual(rc, 0)
        return self.analysis(c)

    def analysis(self, c):
        with open(os.path.join(self.tmp.name, "u7", "cut-" + c, "analysis.json"), encoding="utf-8") as f:
            return json.load(f)

    def label(self, an, tid):
        return [r for r in an["rows"] if r["row"].endswith("|" + tid)][0]["label"]

    def db(self):
        c = sqlite3.connect(os.path.join(self.tmp.name, "u7", "store.sqlite"))
        self.addCleanup(c.close)
        return c


class Keys(unittest.TestCase):
    def key(self, kind="account", key="acc|A|1", typ="PIX", name="Pix", cp=None, mcc=None, direction="out"):
        return jd.decision_key(kind, key, direction, typ, name, cp, mcc)

    def test_key_ignores_digits_accents_case_and_row_id(self):
        a = self.key(name="Pagamento Loja Pão 12/03", typ="OUTROS")
        self.assertEqual(a, self.key(name="PAGAMENTO LOJA PAO 15/04 99", typ="OUTROS", key="acc|A|2"))

    def test_id_wins_over_descriptor_and_hides_the_number(self):
        a = self.key(name="Pix enviado ALFA", cp="111.222.333-44")
        self.assertEqual(a, self.key(name="Pix enviado BETA", cp=CPF))
        self.assertNotIn(CPF, a)
        self.assertNotEqual(a, self.key(cp=CPF, direction="in"))

    def test_generic_rows_never_merge(self):
        self.assertNotEqual(self.key(key="acc|A|1"), self.key(key="acc|A|2"))
        a = self.key("card", "card|K|1", "PAGAMENTO", "Comercio Geral")
        self.assertNotEqual(a, self.key("card", "card|K|2", "PAGAMENTO", "Comercio Geral"))

    def test_generic_card_label_is_split_by_mcc(self):
        self.assertNotEqual(self.key("card", typ="PAGAMENTO", name="Mercado", mcc="5411"),
                            self.key("card", typ="PAGAMENTO", name="Mercado", mcc="5999"))


class Cascade(Env):
    def test_labels_and_sources(self):
        an = self.cut(CUTS[0])
        want = {"rent-0": "transfer_person", "shop-0": "shopping", "bare-0": "unknown", "low-0": "services",
                "low-1": "unknown", "vet-0": "services"}
        self.assertEqual({k: self.label(an, k) for k in want}, want)
        self.assertEqual([m for m, _ in self.prompts], ["haiku", "sonnet"])
        sent = json.loads(self.prompts[1][1].split("\n", 1)[1])
        self.assertEqual(len(sent), 2)  # only the two low-confidence items go up

    def test_replay_makes_no_call_and_only_new_keys_are_asked(self):
        self.cut(CUTS[0])
        n = len(self.prompts)
        self.cut(CUTS[0])
        self.cut(CUTS[1])  # off-b is a new key (direction in)
        asked = [json.loads(p.split("\n", 1)[1]) for _, p in self.prompts[n:]]
        self.assertEqual([[i["direction"] for i in a] for a in asked], [["in"]])

    def test_invalid_replies_become_unknown(self):
        fx = {"default": "services", "raw": ["not json", '{"items": "no"}']}
        p = os.path.join(self.tmp.name, "bad.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(fx, f)
        an = self.cut(CUTS[0], model="fake:" + p)
        self.assertEqual(self.label(an, "shop-0"), "unknown")
        self.assertEqual(len(self.prompts), 2)  # one retry, then give up
        self.assertEqual({r[0] for r in self.db().execute("SELECT reason FROM decisions WHERE llm_call IS NOT NULL")},
                         {"invalid model reply"})

    def test_parse_reply_drops_bad_items(self):
        items = [{"i": n, "direction": "out"} for n in range(1, 7)]
        good = {"label": "services", "confidence": "high", "reason": "x"}
        reply = {"items": [dict(good, i=1), dict(good, i=2, label="rent"), dict(good, i=3, label="salary"),
                           dict(good, i=4, confidence="sure"), dict(good, i=5), dict(good, i=5), dict(good, i=99)]}
        self.assertEqual(set(jd.parse_reply(json.dumps(reply), items)), {1})

    def test_category_totals_reconcile(self):
        self.assertTrue(self.cut(CUTS[1])["reconciles_with_ledger"])


class Privacy(Env):
    def test_no_name_or_cpf_in_any_prompt_html_or_call_log(self):
        for c in CUTS:
            self.cut(c)
        self.assertTrue(self.prompts)
        html = open(os.path.join(self.tmp.name, "u7", "cut-" + CUTS[-1], "index.html"), encoding="utf-8").read()
        logged = [r[0] for r in self.db().execute("SELECT prompt FROM llm_calls")]
        for text in [p for _, p in self.prompts] + logged + [html]:
            for word in PERSON.split() + MEI.split():
                self.assertNotIn(word.lower(), text.lower())
            self.assertIsNone(pv.CPF_LIKE.search(re.sub(r"[0-9a-f]{16,}", "", text)))
        self.assertIn("Business", "".join(p for _, p in self.prompts))  # the sole trader went as a pseudonym
        self.assertIn("Person A", html)

    def test_holder_name_in_a_boleto_is_masked_in_prompt_and_html(self):
        holder = "GLORBIN VEXWORTH"  # invented; company-marked, so only the holder list can catch it
        with open(os.path.join(self.dir, "customer_data.json"), "w", encoding="utf-8") as f:
            json.dump({"identifications": {"data": [{"civilName": holder, "documents": {"cpfNumber": CPF}}]}}, f)
        tx, cards = export()
        tx.append(acc("bol-0", "2026-01-16", "Boleto %s LTDA" % holder, "250.00", "BOLETO", cp="66777888000199"))
        with open(os.path.join(self.dir, "accounts.json"), "w", encoding="utf-8") as f:
            json.dump([{"id": "A", "transactions": tx}], f)
        self.cut(CUTS[0])
        html = open(os.path.join(self.tmp.name, "u7", "cut-" + CUTS[0], "index.html"), encoding="utf-8").read()
        sent = "".join(p for _, p in self.prompts)
        for text in (sent, html):
            for word in holder.split():
                self.assertNotIn(word.lower(), text.lower())
        self.assertIn("boleto holder ltda", sent.lower())
        pv.load_holder(None)

    def test_gate_refuses_a_name_or_a_cpf(self):
        for bad in ("maria", "quimby", "111.222.333-44", CPF):
            with self.assertRaises(pv.PrivacyError):
                pv.assert_clean(bad, {"quimby"})
        pv.assert_clean('{"direction": "out"}', {"out"}, "pix enviado")
        pv.assert_clean('{"direction": "out"}', {"out"}, "")  # structure is not a name

    def test_unsure_descriptor_is_withheld(self):
        self.assertEqual(pv.classify("account", "Pix enviado FOO BAR", None, None, set()), ("person", "pix enviado"))
        self.assertEqual(pv.classify("account", "Pix enviado FOO BAR", CNPJ, None, set())[0], "withheld")
        self.assertEqual(pv.classify("card", "PAG*JOAOSILVA", None, None, set()), ("withheld", "pag"))
        self.assertEqual(pv.classify("card", "MP*XYZZY", None, None, set())[0], "withheld")
        self.assertEqual(pv.classify("card", "XYZZYSILVA", None, None, set())[0], "withheld")


class Log(Env):
    def test_append_only_and_superseding_chain(self):
        self.cut(CUTS[0])
        c = self.db()
        for sql in ("UPDATE decisions SET label='x'", "DELETE FROM decisions", "UPDATE llm_calls SET reply=''",
                    "DELETE FROM corrections WHERE 1" if c.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] else
                    "DELETE FROM pseudonyms"):
            with self.assertRaises(sqlite3.DatabaseError):
                c.execute(sql)
        d = dec.all_until(c, CUTS[0])[0]
        with self.assertRaises(sqlite3.DatabaseError):  # no silent second opinion
            dec.record(c, d["key"], "travel", "high", "x", [], "rule", CUTS[1])
        new = dec.record(c, d["key"], "travel", "high", "x", [], "user", CUTS[1], d["id"])
        with self.assertRaises(sqlite3.DatabaseError):  # a model or rule never outranks the user
            dec.record(c, d["key"], "shopping", "high", "x", [], "rule", CUTS[1], new)

    def test_trace_links_total_rows_decision_call_and_raw(self):
        self.cut(CUTS[0])
        rc, out = self.main("--trace", "--label", "shopping", "--month", "2026-01")
        self.assertEqual(rc, 0)
        for bit in ("TOTAL out shopping 2026-01: 100.00", "ROW acc|A|shop-0", "raw response ", "decision ", "model call "):
            self.assertIn(bit, out)
        call = int(re.search(r"model call (\d+)", out).group(1))
        raw = int(re.search(r"raw response (\d+)", out).group(1))
        c = self.db()
        self.assertEqual(c.execute("SELECT COUNT(*) FROM llm_calls WHERE id=?", (call,)).fetchone()[0], 1)
        self.assertIn(b"shop-0", bytes(c.execute("SELECT body FROM raw_responses WHERE id=?", (raw,)).fetchone()[0]))


class Corrections(Env):
    def fix(self, kind, *a):
        rc, out = self.main("--correct", kind, "--cut", CUTS[1], *a)
        self.assertEqual(rc, 0, out)
        self.assertNotIn(PERSON.split()[1], out)

    def test_reclassify_outranks_and_holds_three_cuts(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        self.fix("reclassify", "--payee", PERSON, "--type", "PIX", "--direction", "out", "--min-amount", "1000",
                 "--label", "rent")
        self.fix("reclassify", "--payee", "ZORBLAT", "--direction", "out", "--label", "leisure_subscriptions")
        self.assertEqual(self.label(self.cut(CUTS[1]), "rent-1"), "rent")
        for n in (2, 3, 4):
            an = self.cut(CUTS[n])
            for k in range(n + 1):
                self.assertEqual(self.label(an, "rent-%d" % k), "rent")
                self.assertEqual(self.label(an, "gift-%d" % k), "transfer_person")  # other PIX keep their label
                self.assertEqual(self.label(an, "shop-%d" % k), "leisure_subscriptions")

    def test_spread_cancel_track(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        self.fix("spread", "--tx", "acc|A|tax-0", "--months", "12", "--start", "2026-01")
        self.fix("cancel", "--tx", "acc|A|off-a", "--tx", "acc|A|off-b")
        self.fix("track", "--theme", "dog", "--mcc", "742,5995")
        for n in (1, 2, 3, 4):
            an = self.cut(CUTS[n])
            self.assertTrue(an["reconciles_with_ledger"])
            self.assertEqual(an["cancelled"], {"in": "333.00", "out": "333.00"})
            self.assertEqual(an["spread_into_later_months"]["out"], "%.2f" % (100.0 * (12 - n - 1)))
            self.assertEqual([(t["theme"], t["rows"]) for t in an["themes"]], [("dog", n + 2)])

    def test_spread_later_rows_anchor_at_their_own_month(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        self.fix("spread", "--payee", PERSON, "--min-amount", "1000", "--months", "2", "--start", "2026-01")
        an = self.cut(CUTS[2])
        # Jan row -> Jan, Feb; Feb row -> Feb, Mar (never before its month); Mar row (later) -> Mar, Apr
        self.assertEqual(an["spread_into_later_months"]["out"], "750.00")
        self.assertTrue(an["reconciles_with_ledger"])

    def test_unsupported_corrections_are_refused(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        for a in (["cancel", "--tx", "acc|A|off-b", "--tx", "acc|A|bare-0"], ["reclassify", "--payee", "Pix", "--label", "rent"],
                  ["reclassify", "--key", "label:mercado|5411|PAGAMENTO|out", "--label", "pets"]):
            rc, out = self.main("--correct", a[0], "--cut", CUTS[1], *a[1:])
            self.assertEqual(rc, 2)
            self.assertIn("not stored", out)

    def test_correction_is_not_a_flip(self):
        a = {"cut": "1", "rows": [{"row": r, "key": r, "label": "x"} for r in "abc"]}
        b = {"cut": "2", "rows": [{"row": "a", "key": "a", "label": "y", "source": "user", "decision": 1},
                                  {"row": "b", "key": "b", "label": "y", "source": "rule", "decision": 2},
                                  {"row": "c", "key": "c", "label": "y", "source": "rule", "decision": 3},
                                  {"row": "d", "key": "c", "label": "y", "source": "rule", "decision": 3}]}
        f = metrics.flips(a, b)
        self.assertEqual((len(f["flips"]), len(f["changed_with_new_rows_on_key"]), f["changed_by_correction"]), (1, 1, 1))


class TextCorrections(Env):
    def say(self, text, *replies):
        fx = os.path.join(self.tmp.name, "text.json")
        with open(fx, "w", encoding="utf-8") as f:
            json.dump({"raw": [json.dumps(r) for r in replies], "default": "unknown"}, f)
        return self.main("--correct-text", text, model="fake:" + fx)

    def stored(self):
        return self.db().execute("SELECT COUNT(*) FROM corrections").fetchone()[0]

    def test_proposal_needs_confirm_then_stores_a_typed_correction(self):
        self.cut(CUTS[0])
        self.prompts.clear()
        rc, out = self.say("the big monthly payment is my rent", {"op": "reclassify", "ref": "K1", "label": "rent"})
        self.assertEqual(rc, 0, out)
        pid = re.search(r"--confirm (\d+)", out).group(1)
        self.assertEqual(self.stored(), 0)  # printed for confirmation, not applied
        sent = self.prompts[-1][1]
        self.assertIn('"ref": "K1"', sent)
        self.assertNotIn("acc|", sent)  # pseudonymised refs, no keys or row ids
        rc, out = self.main("--confirm", pid)
        self.assertEqual((rc, self.stored()), (0, 1), out)
        self.assertEqual(self.main("--confirm", pid)[0], 2)  # a proposal is stored once

    def test_ambiguous_invalid_or_unsupported_proposals_are_refused(self):
        self.cut(CUTS[0])
        for reply in ({"op": "refuse", "reason": "two payees fit"}, {"op": "reclassify", "ref": "K999", "label": "rent"},
                      {"op": "delete", "ref": "K1"}, {"op": "reclassify", "ref": "K1", "label": "Not A Label"},
                      {"op": "cancel", "refs": ["K1", "K2"], "amount": "1.23"}, "not json"):
            rc, out = self.say("do something", reply)
            self.assertEqual(rc, 2, out)
            self.assertIn("refused", out)
        self.assertEqual(self.stored(), 0)
        status = {r[0] for r in self.db().execute("SELECT status FROM correction_proposals")}
        self.assertEqual(status, {"refused"})

    def test_text_with_a_name_is_never_sent(self):
        self.cut(CUTS[0])
        self.prompts.clear()
        rc, out = self.say("payments to %s are rent" % PERSON, {"op": "refuse", "reason": "x"})
        self.assertEqual(rc, 2, out)
        self.assertEqual(len(self.prompts), 1)
        for word in PERSON.lower().split():
            self.assertNotIn(word, self.prompts[0][1].lower())

    def test_model_off_refuses(self):
        self.cut(CUTS[0])
        rc, out = self.main("--correct-text", "rent", model="none")
        self.assertEqual(rc, 2, out)


class Measured(Env):
    def test_warm_run_2_makes_no_call(self):
        self.cut(CUTS[0])
        rc, out = self.main("--warm-check", "--cut", CUTS[1])
        self.assertEqual(rc, 0, out)
        self.assertIn("model calls: 1 (run-1 1, run-2 0)", out)

    def test_warm_check_fails_if_run_2_calls_the_model(self):
        self.cut(CUTS[0])
        real = jd.resolve

        def leaky(conn, cut, client=None):
            if client:
                client.call("haiku", "s", "Items:\n[]")
            return real(conn, cut, client)

        with mock.patch.object(run.jd, "resolve", leaky):
            rc, out = self.main("--warm-check", "--cut", CUTS[1])
        self.assertEqual(rc, 1)
        self.assertIn("WARM CHECK FAIL", out)

    def test_cold_check_counts_differing_labels(self):
        rc, out = self.main("--cold-check", "--cut", CUTS[0])
        self.assertEqual(rc, 0)
        self.assertIn("differing 0", out)

    def test_claude_client_command_tokens_and_budget(self):
        budget = os.path.join(self.tmp.name, "b.json")
        reply = {"result": "{}", "is_error": False, "total_cost_usd": 0.01, "modelUsage": {"m-1": {}}, "usage": {
            "input_tokens": 1, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 300, "output_tokens": 7}}
        with mock.patch.object(llm.subprocess, "run", return_value=mock.Mock(stdout=json.dumps(reply))) as sp:
            c = llm.ClaudeCodeClient(budget, max_calls=1)
            r = c.call("haiku", "sys", "the prompt")
            with self.assertRaises(llm.BudgetExceeded):
                c.call("haiku", "sys", "again")
        self.assertEqual((r["tokens_in"], r["tokens_out"], r["cost_usd"], r["model_id"]), (321, 7, 0.01, "m-1"))
        (cmd,), kw = sp.call_args
        self.assertNotIn("the prompt", cmd)
        self.assertNotIn("shell", kw)
        self.assertEqual((kw["input"], kw["env"]["DISABLE_OMC"], os.listdir(kw["cwd"])), ("the prompt", "1", []))
        self.assertFalse(kw["cwd"].startswith(run.ROOT))
        self.assertEqual(c.stats["calls"], {"haiku": 1})


if __name__ == "__main__":
    unittest.main()

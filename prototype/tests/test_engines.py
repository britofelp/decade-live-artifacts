"""The five engines, the sandbox and the results file. Synthetic rows, scripted model, no real call."""
import io
import json
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

import engines as en  # noqa: E402
import judgment as jd  # noqa: E402
import llm  # noqa: E402
import privacy as pv  # noqa: E402
import sandbox  # noqa: E402
from test_judgment import CPF, MEI, PERSON, REPLIES, Env, acc, card  # noqa: E402

CUTS = ("2026-01-31", "2026-02-28", "2026-03-31")
REQS = [{"id": "1", "kind": "relabel", "label": "housing", "text": "pedido um"},
        {"id": "2", "kind": "spread", "months": 12, "text": "pedido dois"},
        {"id": "3", "kind": "view", "text": "pedido tres"},
        {"id": "4", "kind": "date_group", "text": "pedido quatro"},
        {"id": "5", "kind": "metric", "text": "pedido cinco"}]

CODE = '''
def analyse(rows):
    labels, months = {}, {}
    for r in rows:
        lab = "groceries" if r["mcc"] == "5411" else "unknown"
        labels[r["id"]] = lab
        by = months.setdefault(r["month"], {"in": {}, "out": {}})[r["direction"]]
        by[lab] = by.get(lab, 0) + r["cents"]
    tot = {m: {d: sum(v[d].values()) for d in ("in", "out")} for m, v in months.items()}
    whole = {d: sum(v[d] for v in tot.values()) for d in ("in", "out")}
    return {"labels": labels, "months": months, "month_totals": tot, "insights": [f"{len(rows)} linhas"], "tables": {},
            "totals": {"inflow": whole["in"], "outflow": whole["out"], "inflow_without_internal_moves": whole["in"],
                       "outflow_without_internal_moves": whole["out"]}}
'''


class Scripted(llm.Client):
    """Answers a regenerate prompt by reading its rows; wrong: adds that much to one category month."""

    def __init__(self, label="unknown", wrong=0.0, code=CODE, raw=()):
        llm.Client.__init__(self)
        self.label, self.wrong, self.code, self.raw, self.prompts = label, wrong, code, list(raw), []

    def _send(self, model, system, prompt):
        self.prompts.append(prompt)
        ok = {"ok": True, "model_id": "fake-" + model, "tokens_in": 10, "tokens_out": 5, "cost_usd": 0.01}
        if self.raw:
            return dict(ok, text=self.raw.pop(0))
        if system == en.AI_CODE:
            return dict(ok, text="```python%s```" % self.code)
        if system != en.REGENERATE:
            return dict(ok, text='{"op": "refuse", "reason": "teste"}')
        labels, months, way = {}, {}, None
        for line in prompt.split("\n"):
            if re.match(r"^K\d+ \|", line):
                ref, _, _, way = [x.strip() for x in line.split("|")][:4]
                labels[ref] = self.label
            elif re.match(r"^\d{4}-\d{2}: ", line):
                by = months.setdefault(line[:7], {"in": {}, "out": {}})[way]
                by[self.label] = round(by.get(self.label, 0) + sum(float(x.split()[1]) for x in line[9:].split(", ")), 2)
        tot = {m: {d: sum(v[d].values()) for d in ("in", "out")} for m, v in months.items()}
        months[min(months)]["out"][self.label] += self.wrong
        whole = {d: round(sum(v[d] for v in tot.values()), 2) for d in ("in", "out")}
        return dict(ok, text="conta\n" + json.dumps({
            "labels": labels, "months": months, "month_totals": tot, "insights": ["uma frase"], "tables": {}, "not_done": [],
            "totals": {"inflow": whole["in"], "outflow": whole["out"], "inflow_without_internal_moves": whole["in"],
                       "outflow_without_internal_moves": whole["out"]}}))


class Engines(Env):
    def setUp(self):
        Env.setUp(self)
        for c in CUTS:
            self.cut(c)
        self.store = os.path.join(self.tmp.name, "u7", "store.sqlite")
        self.out = os.path.join(self.tmp.name, "engines")
        boom = mock.patch.object(llm.ClaudeCodeClient, "_send", side_effect=AssertionError("real call"))
        boom.start()
        self.addCleanup(boom.stop)

    def ctx(self, client=None):
        c = en.Context(7, self.store, self.out, client, first=CUTS[0])
        c.today = "2026-12-15"
        _, rows, _ = c.at(CUTS[0])
        tax = next(e for e in rows if e["cents"] == 120001)
        rent = next(e for e in rows if e["name"].startswith("Person "))
        c._req = [dict(REQS[0], key=rent["dkey"]), dict(REQS[1], tx=tax["key"])] + REQS[2:]
        return c

    def test_regenerate_sends_every_row_masked_and_replays_without_a_call(self):
        fake = Scripted()
        res, calls = self.ctx(fake).run("regenerate", CUTS[1])
        _, rows, _ = self.ctx().at(CUTS[1])
        self.assertEqual(sum(len(x[9:].split(", ")) for x in fake.prompts[0].split("\n") if re.match(r"^\d{4}-\d\d: ", x)), len(rows))
        for secret in (CPF, PERSON.split()[0], MEI.split()[1], MEI.split()[0]):
            self.assertNotIn(secret.lower(), fake.prompts[0].lower())
        again, _ = self.ctx(None).run("regenerate", CUTS[1])  # no client: the stored reply
        self.assertEqual((again, len(calls)), (res, 1))
        with self.assertRaises(en.NotRun):
            self.ctx(None).run("regenerate", CUTS[1], "repeat")

    def test_a_wrong_sum_is_measured_and_never_repaired(self):
        e, res, rows, _ = en.measure(self.ctx(Scripted(wrong=7.5)), "regenerate", CUTS[0])
        g = e["ledger"]["category_months_against_own_labels"]
        self.assertEqual((g["totals_differing"], g["sum_of_differences"], g["largest_difference"]), (1, "7.50", "7.50"))
        self.assertEqual(e["ledger"]["month_totals"]["totals_differing"], 0)

    def test_the_prompt_is_stopped_if_a_name_gets_in(self):
        fake = Scripted()
        c = self.ctx(fake)
        c._req[2] = dict(c._req[2], text="pix para " + PERSON)
        with self.assertRaises(pv.PrivacyError):
            c.run("regenerate", CUTS[0], "corrected")
        self.assertEqual(fake.prompts, [])

    def test_drift_between_two_runs_and_in_settled_months(self):
        a, _ = self.ctx(Scripted("unknown")).run("regenerate", CUTS[0])
        b, _ = self.ctx(Scripted("cash")).run("regenerate", CUTS[0], "repeat")
        _, rows, _ = self.ctx().at(CUTS[0])
        self.assertEqual(en.label_gap(a["labels"], b["labels"], rows)["rows_differing"], len(rows))
        self.assertGreater(en.gap(a["cells"], b["cells"])["totals_differing"], 0)
        later, _ = self.ctx(Scripted("cash")).run("regenerate", CUTS[1])
        c = self.ctx()
        _, r0, _ = c.at(CUTS[0])
        _, r1, _ = c.at(CUTS[1])
        s = en.settled(a, later, r0, r1, CUTS[0])
        self.assertEqual((s["closed_months"], s["closed_months_changed"], s["late_or_changed_ledger_rows"]), (1, 1, 0))
        ours = [c.run("ours", k)[0] for k in CUTS[:2]]
        s = en.settled(ours[0], ours[1], r0, r1, CUTS[0])
        self.assertEqual((s["closed_months_changed"], s["labels"]["rows_differing"]), (0, 0))

    def test_ai_code_is_written_once_and_rerun_later_without_a_call(self):
        fake = Scripted()
        self.ctx(fake).run("ai_code", CUTS[0])
        res, _ = self.ctx(fake).run("ai_code", CUTS[2])
        self.assertEqual(len(fake.prompts), 1)
        _, rows, _ = self.ctx().at(CUTS[2])
        self.assertEqual(en.gap(res["cells"], en.split(CUTS[2][:7], res["labels"], rows))["totals_differing"], 0)
        self.assertNotIn(PERSON.split()[0].lower(), fake.prompts[0].lower())

    def test_refused_code_is_asked_again_once_with_the_reason(self):
        fake = Scripted(raw=["```python\nimport os\ndef analyse(rows):\n    return {}\n```"])
        _, calls = self.ctx(fake).run("ai_code", CUTS[0])
        self.assertEqual(len(calls), 2)
        self.assertIn("import of os is not allowed", fake.prompts[1])
        with self.assertRaises(en.NotRun):
            self.ctx(Scripted(raw=["nothing", "nothing"])).run("ai_code", CUTS[0], "repeat")

    def test_resolve_once_has_our_labels_and_reports_what_does_not_fit(self):
        c = self.ctx()
        self.assertEqual(c.run("resolve_once", CUTS[0])[0]["labels"], c.run("ours", CUTS[0])[0]["labels"])
        ops = ({"1": ("reclassify", {"key": c._req[0]["key"], "label": "housing"}),
                "2": ("spread", {"tx": [c._req[1]["tx"]], "months": 12}),
                "3": ("view", {"title": "t", "direction": "out", "max_cents": 2000, "group_by": "month", "measure": "sum"}),
                "4": "não cabe", "5": "não cabe"}, [])
        with mock.patch.object(en, "typed", return_value=ops), mock.patch.object(en, "FIRST", CUTS[0]):
            for cut in CUTS:
                got = {}
                for engine in ("resolve_once", "ours"):
                    res, _ = c.run(engine, cut, "corrected")
                    _, rows, _ = c.at(cut)
                    got[engine] = [en.outcome(r, res, rows, cut, c._req, None)["outcome"] for r in c._req]
                self.assertEqual(got["resolve_once"], ["absorbed"] + ["refused"] * 4, cut)
                self.assertEqual(got["ours"], ["absorbed"] * 3 + ["refused"] * 2, cut)

    def test_rules_only_uses_no_model_decision_and_leaves_more_unknown(self):
        c = self.ctx()
        _, rows, _ = c.at(CUTS[2])
        r, o = (c.run(e, CUTS[2])[0] for e in ("rules_only", "ours"))
        self.assertGreater(en.share_of(rows, r["labels"], "unknown")["rows"], en.share_of(rows, o["labels"], "unknown")["rows"])
        res, calls = c.run("rules_only", CUTS[2], "corrected")
        self.assertEqual((calls, sorted(res["not_supported"])), ([], ["1", "2", "3", "4", "5"]))
        got = en.corrected(c, "rules_only", CUTS[2], r)["requests"]
        self.assertEqual([q["outcome"] for q in got], ["refused"] * 5)
        self.assertEqual([q["typed_command"]["outcome"] for q in got[:2]], ["absorbed"] * 2)

    def test_requests_ignored_in_silence_are_accepted_but_wrong(self):
        c = self.ctx(Scripted())
        res, _ = c.run("regenerate", CUTS[0], "corrected")
        _, rows, _ = c.at(CUTS[0])
        with mock.patch.object(en, "TRIP", ("2026-01-08", "2026-01-12")):
            got = [en.outcome(r, res, rows, CUTS[0], c._req, res)["outcome"] for r in c._req]
            self.assertEqual(got, ["accepted but wrong"] * 5)
            res["not_done"] = ["4: sem como"]
            self.assertEqual(en.outcome(c._req[3], res, rows, CUTS[0], c._req, res)["outcome"], "refused")

    def test_date_group_and_savings_rate_are_checked_against_the_rows(self):
        c = self.ctx()
        res, _ = c.run("ours", CUTS[0])
        _, rows, _ = c.at(CUTS[0])
        reqs = [r for r in c._req if r["id"] in "45"]
        with mock.patch.object(en, "TRIP", ("2026-01-08", "2026-01-12")):
            inside = [e for e in rows if "2026-01-08" <= e["date"] <= "2026-01-12"]
            labels = dict(res["labels"], **{e["key"]: "viagem" for e in inside})
            good = dict(res, labels=labels, cells=en.split("2026-01", labels, rows))
            self.assertEqual(en.outcome(reqs[0], good, rows, CUTS[0], reqs, res)["outcome"], "absorbed")
            stale = dict(good, cells=res["cells"])  # says it moved them, and did not change the sums
            self.assertEqual(en.outcome(reqs[0], stale, rows, CUTS[0], reqs, res)["outcome"], "partly")
        extra = dict(rows[0], key="pay", direction="in", cents=1000000, dkey="pay")
        more, lab = rows + [extra], dict(res["labels"], pay="salary")
        spent = sum(e["cents"] for e in rows if e["direction"] == "out" and lab[e["key"]] not in jd.INTERNAL + ("taxes_fees",))
        rate = int(round(10000.0 * (1000000 - spent) / 1000000))
        for shift, want in ((0, "absorbed"), (300, "accepted but wrong")):
            r = dict(res, labels=lab, tables={"5": {"total": {"taxa": rate + shift}}})
            self.assertEqual(en.outcome(reqs[1], r, more, CUTS[0], reqs, res)["outcome"], want)

    def test_work_done_counts_even_if_the_model_lists_it_as_not_done(self):
        c = self.ctx()
        res, _ = c.run("ours", CUTS[0])
        _, rows, _ = c.at(CUTS[0])
        labels = {e["key"]: "housing" if e["dkey"] == c._req[0]["key"] else res["labels"][e["key"]] for e in rows}
        done = dict(res, labels=labels, cells=en.split("2026-01", labels, rows), not_done=["1: aplicado"])
        self.assertEqual(en.outcome(c._req[0], done, rows, CUTS[0], c._req, res)["outcome"], "absorbed")
        same = dict(res, not_done=["1: aplicado"])
        self.assertEqual(en.outcome(c._req[0], same, rows, CUTS[0], c._req, res)["outcome"], "refused")

    def test_labels_without_sums_are_reported_with_their_cost(self):
        c = self.ctx()
        _, rows, _ = c.at(CUTS[0])
        _, refs, _ = en.compact(rows, pv.deny_words(c.conn))
        ref = next(k for k, v in refs.items() if v == c._req[0]["key"])
        half = json.dumps({"labels": {ref: "housing"}, "months": {}})
        c = self.ctx(Scripted(raw=[half, half]))
        got = en.corrected(c, "regenerate", CUTS[0], None)
        self.assertEqual((got["status"], got["cost"]["calls"]), ("no complete analysis", 2))
        self.assertEqual([q["outcome"] for q in got["requests"]], ["partly"] + ["refused"] * 4)

    def test_asked_without_a_complete_answer_is_not_the_same_as_never_asked(self):
        bad, _ = en.entry(self.ctx(Scripted(raw=["{}", "{}"])), "regenerate", CUTS[0], None)
        self.assertEqual((bad["status"], bad["cost"]["calls"], len(bad["model_ids"])), ("no complete analysis", 2, 1))
        path = os.path.join(self.out, "u7", "regenerate", "%s-base.call.json" % CUTS[0])
        rec = en._read(path)
        en._write(path, dict(rec, calls=rec["calls"][:1]))  # one paid reply, and the model is off
        one, _ = en.entry(self.ctx(None), "regenerate", CUTS[0], None)
        self.assertEqual((one["status"], one["cost"]["calls"]), ("no complete analysis", 1))

    def test_our_models_come_from_the_stored_calls(self):
        c = self.ctx()
        want = sorted({m for m, in c.conn.execute("SELECT model_id FROM llm_calls WHERE cut<=?", (CUTS[0],))})
        e, _ = en.entry(c, "ours", CUTS[0], None)
        self.assertEqual(e["model_ids"], want)
        self.assertTrue(want)
        self.assertEqual(en.entry(c, "rules_only", CUTS[0], None)[0]["model_ids"], [])

    def test_a_sentence_with_a_possible_name_is_withheld(self):
        self.assertIn("withheld", en.sentence("uma finalidade clara", set()))
        self.assertEqual(en.sentence("os gastos subiram", set()), "os gastos subiram")

    def test_experiment_limit_stops_before_the_call(self):
        fake = Scripted()
        with mock.patch.object(en, "MAX_CALLS", 1):
            self.ctx(fake).run("regenerate", CUTS[0])
            with self.assertRaises(llm.BudgetExceeded):
                self.ctx(fake).run("regenerate", CUTS[1])
        self.assertEqual(len(fake.prompts), 1)

    def test_the_store_is_never_written(self):
        with open(self.store, "rb") as f:
            before = f.read()
        c = self.ctx(Scripted())
        for e in en.ENGINES:
            c.run(e, CUTS[0])
        with open(self.store, "rb") as f:
            self.assertEqual(f.read(), before)

    def test_cli_replays_by_default_and_says_what_is_missing(self):
        out = io.StringIO()
        base = ["--user", "7", "--store", self.store, "--out", self.out, "--export-dir", self.dir, "--first", CUTS[0]]
        with redirect_stdout(out):
            self.assertEqual(en.main(base + ["--engine", "regenerate", "--cut", CUTS[0]]), 1)
            self.assertEqual(en.main(base + ["--engine", "ours", "--cut", CUTS[0]]), 0)
            self.assertEqual(en.main(base + ["--engine", "ours", "--cut", CUTS[0], "--model", "fake:" + REPLIES]), 0)
        self.assertIn("not run: no stored reply", out.getvalue())

    def test_entries_survive_the_file_and_gaps_say_why(self):
        c = self.ctx(Scripted())
        e, now = en.entry(c, "regenerate", CUTS[0], None)
        miss, _ = en.entry(self.ctx(None), "regenerate", CUTS[2], None)
        self.assertEqual(miss["status"], "not run")
        self.assertTrue(miss["reason"])
        path = os.path.join(self.tmp.name, "r.json")
        en.save({"about": {}, "engines": {"regenerate": {"U1": {en.CUTS[0]: e, en.CUTS[1]: miss}}}}, path)
        got = en.load(path)["engines"]
        self.assertEqual(got["regenerate"]["U1"][en.CUTS[0]]["shown"]["categories"], e["shown"]["categories"])
        self.assertEqual(got["ours"]["U3"][en.CUTS[2]]["status"], "not run")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        for secret in (CPF, PERSON, "Person A", "id:", "merchant:"):
            self.assertNotIn(secret, text)


class Sandbox(unittest.TestCase):
    def refused(self, body, head=""):
        with self.assertRaises(sandbox.Refused, msg=body):
            sandbox.run("%s\ndef analyse(rows):\n    %s\n" % (head, body), [])

    def test_imports(self):
        for head in ("import os", "import sys", "import subprocess", "from os import path", "import socket", "import builtins",
                     "from re import sre_compile", "import collections.abc", "from . import x", "from re import *"):
            self.refused("return 1", head)

    def test_attributes_dunders_and_formats(self):
        for body in ("return ().__class__", "return rows.__class__.__mro__", "return re.enum.sys", "return '{0.__class__}'.format(rows)",
                     "return __builtins__", "return __import__('os')", "return (x for x in rows).gi_frame", "return analyse.__globals__",
                     "return f'{rows.__class__}'", "rows.append = 1", "global x"):
            self.refused(body, "import re")
        self.refused("return 1", "class A: pass")
        self.refused("return 1", "@__import__\ndef f(): pass")

    def test_missing_builtins_fail_at_run_time(self):
        for call in ("open('/etc/passwd')", "eval('1')", "exec('1')", "getattr(rows, 'append')", "type(rows)", "vars()",
                     "globals()", "compile('1', '', 'eval')", "input()", "breakpoint()"):
            got, why = sandbox.run("def analyse(rows):\n    return %s\n" % call, [])
            self.assertIsNone(got, call)
            self.assertIn("NameError", why)

    def test_module_copies_hold_only_the_listed_names(self):
        got, why = sandbox.run("import re, datetime\ndef analyse(rows):\n    return [bool(re.search('a', 'ba')), "
                               "datetime.date.fromisoformat('2026-01-03').weekday()]\n", [])
        self.assertEqual((got, why), ([True, 5], None))
        self.refused("return datetime.date.today()", "import datetime")

    def test_limits(self):
        got, why = sandbox.run("def analyse(rows):\n    while True:\n        pass\n", [], seconds=1)
        self.assertIsNone(got)
        self.assertRegex(why, "time limit|killed")
        got, why = sandbox.run("def analyse(rows):\n    x = []\n    while True:\n        x.append('a' * 1000000 + str(len(x)))\n",
                               [], memory_mb=200)
        self.assertIsNone(got)
        self.assertRegex(why, "memory|killed")
        got, why = sandbox.run("def analyse(rows):\n    return 1 / 0\n", [])
        self.assertIn("ZeroDivisionError at line 2", why)


class Results(unittest.TestCase):
    """The committed file, as the page will read it."""

    def test_schema(self):
        d = en.load()
        for engine in en.ENGINES:
            for user in ("U1", "U2", "U3"):
                for cut in en.CUTS:
                    e = d["engines"][engine][user][cut]
                    self.assertIn(e["status"], ("measured", "not run", "no complete analysis"))
                    if e["status"] != "measured":
                        self.assertTrue(e["reason"])
                        continue
                    for k in ("shown", "unknown", "ledger", "cost", "same_input_twice", "corrections"):
                        self.assertIn(k, e)
                    self.assertEqual(set(e["shown"]["monthly"]) >= {cut[:7]}, True)
                    for r in e["corrections"]["requests"]:
                        self.assertIn(r["outcome"], ("absorbed", "partly", "refused", "accepted but wrong", "not run"))

    def test_results_of_another_ledger_are_named_and_not_replaced_by_accident(self):
        self.assertIn("before the overdraft fix", en.load()["about"]["ledger"])
        with self.assertRaisesRegex(SystemExit, "another ledger"):
            en.main(["--collect"])

    GENERIC = {"marco"}  # in the public name list, but here only the month of March ("março")

    def setUp(self):
        with open(en.RESULTS, encoding="utf-8") as f:
            self.text = f.read()

    def test_no_listed_name(self):
        found = set(re.findall(r"[a-z]+", pv.fold(self.text))) & pv.NAMES
        self.assertEqual(found - self.GENERIC, set())
        for line in self.text.splitlines():
            if "marco" in re.findall(r"[a-z]+", pv.fold(line)):
                self.assertIn("março", line)

    def test_no_document_number_and_no_decision_key(self):
        self.assertIsNone(pv.CPF_LIKE.search(self.text))
        self.assertIsNone(re.search(r"\b(id|merchant|desc|row|label|tx):[0-9a-f]{6}", self.text))

    def test_no_unmasked_descriptor(self):
        """Payees appear in one place, the relabel request, as a pseudonym. Everything else is a category, a number or a
        sentence; a bank descriptor would show as a run of capitals, a withheld name or a payee field."""
        self.assertIsNone(re.search(r"\b[A-ZÀ-Ý]{3,}[ *]+[A-ZÀ-Ý]{2,}", self.text))
        self.assertNotIn("name withheld", self.text)
        for path, value in json.loads(self.text):
            self.assertNotRegex(path, r"/(payee|name|descriptor|key|tx|K\d+)(/|$)")
            if re.search(r"\b(Person|Business) [A-Z]", str(value)):
                self.assertRegex(path, r"/corrections/requests/#0/text$")
            if "/categories/#" in path and not isinstance(value, list):
                self.fail(path)
            if "/categories/#" in path:
                self.assertIn(value[1], jd.CATEGORIES)


if __name__ == "__main__":
    unittest.main()

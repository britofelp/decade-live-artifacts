"""Report (D2): prose number check, prose cache (0 calls on re-run), stable masking, no descriptor in a prompt.
Synthetic export and fake model only (the world of test_judgment)."""
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import report  # noqa: E402
from test_judgment import CNPJ, CPF, CUTS, MEI, PERSON, Env  # noqa: E402

OK = "The table below gives the figures for this section."


class Numbers(unittest.TestCase):
    def test_numbers_in_prose_must_be_facts(self):
        facts = {"outflow": "1234.56", "months": 13, "share_pct": "8.0", "last_month": "2026-08"}
        self.assertTrue(report.numbers_ok("Outflow was R$1,234.56 over 13 months to 2026-08 (8.0%).", facts))
        self.assertTrue(report.numbers_ok("No numbers at all.", facts))
        self.assertFalse(report.numbers_ok("Outflow was about R$1,235 over 13 months.", facts))
        self.assertFalse(report.numbers_ok("Outflow was R$1234.56, roughly 95 a day.", facts))

    def test_facts_refuse_free_text(self):
        self.assertTrue(report._facts_ok({"label": "transfer_person", "m": "2026-08", "v": "12.30", "n": 3}))
        self.assertFalse(report._facts_ok({"payee": "Pix enviado ZORBLAT"}))
        self.assertFalse(report._facts_ok({"top": [{"label": "Person A"}]}))


class Stub:
    """A client that answers from a list; ok=False when the text is None."""

    def __init__(self, texts):
        self.texts, self.calls = list(texts), []

    def call(self, model, system, prompt):
        self.calls.append((model, system, prompt))
        t = self.texts.pop(0)
        return {"ok": t is not None, "text": t or "", "model_id": model, "tokens_in": 1, "tokens_out": 1,
                "cost_usd": 0.0}


class Prose(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")

    def cached(self):
        self.conn.execute(report.SCHEMA)
        return self.conn.execute("SELECT COUNT(*) FROM prose_cache").fetchone()[0]

    def test_zero_facts_are_written_by_code_not_sent(self):
        facts = {"rows_labelled_unknown": 5, "rows_with_no_stored_decision": 0, "previous_cut": None}
        c = Stub(["Five transactions are labelled unknown."])
        text, source, _ = report.prose(self.conn, c, "Unknown", "haiku", facts, "fallback")
        sent = c.calls[0][2]
        self.assertNotIn("rows_with_no_stored_decision", sent)
        self.assertNotIn("previous_cut", sent)
        self.assertIn("Each of these is zero: number of transactions never judged by a rule or a model.", text)
        self.assertIn("Not measured: date of the previous cut", text)
        c = Stub([])
        self.assertEqual(report.prose(self.conn, c, "X", "haiku", {"loan_or_financing_payees": 0,
                                                                  "correction_kinds": []}, "all zero"),
                         ("all zero", "code", None))
        self.assertEqual(c.calls, [])
        self.assertTrue(report.zeroish("0.00") and report.zeroish(False) and not report.zeroish("2026-08"))

    def test_every_fact_has_a_definition_in_the_prompt_and_no_key_reaches_the_prose(self):
        with self.assertRaises(ValueError):
            report.prose(self.conn, Stub(["x"]), "X", "haiku", {"undefined_fact": 3}, "f")
        facts = {"categories_whose_totals_for_earlier_months_changed": 7, "rows_compared_with_previous_cut": 30}
        c = Stub(["The categories_whose_totals_for_earlier_months_changed was 7.", "Seven categories changed: 7."])
        text, source, _ = report.prose(self.conn, c, "Changes", "haiku", facts, "f")
        self.assertIn("for any reason (restatements or corrections, not told apart)", c.calls[0][2])
        self.assertIn("- rows_compared_with_previous_cut: number of transactions present at both cuts", c.calls[0][2])
        self.assertEqual(len(c.calls), 2)  # the field name in the first reply made it ask again
        self.assertTrue(source.startswith("model"))
        self.assertNotIn("_", text)
        for k in report.DEFS:
            self.assertNotIn("{", report.DEFS[k])

    def test_numbers_keep_their_sign(self):
        facts = {"net": "-17874.50", "month": "2026-08", "n": 4}
        self.assertTrue(report.numbers_ok("Net was R$-17874.50 in 2026-08 over 4 months.", facts))
        self.assertTrue(report.numbers_ok("Net was -R$17,874.50.", facts))
        self.assertFalse(report.numbers_ok("Net was R$17874.50.", facts))
        self.assertFalse(report.numbers_ok("There were -4 months.", facts))
        self.assertFalse(report.numbers_ok("In 2026-09 net fell.", facts))

    def test_no_cache_without_a_reply_and_key_has_system_and_model_id(self):
        facts = {"rows_labelled_unknown": 5}
        text, source, key = report.prose(self.conn, Stub([None, None]), "U", "haiku", facts, "fallback")
        self.assertEqual((text, source, self.cached()), ("fallback", "template (no model reply)", 0))
        c = Stub([None, "Five are unknown: 5."])
        report.prose(self.conn, c, "U", "haiku", facts, "fallback")
        self.assertEqual(c.calls[0][0], report.MODEL_IDS["haiku"])
        self.assertEqual(self.cached(), 1)
        old = report.SYSTEM
        try:
            report.SYSTEM = old + " Changed."
            _, _, key2 = report.prose(self.conn, None, "U", "haiku", facts, "fallback")
        finally:
            report.SYSTEM = old
        self.assertNotEqual(key, key2)
        with unittest.mock.patch.dict(report.MODEL_IDS, {"haiku": "another-model-id"}):
            _, _, key3 = report.prose(self.conn, None, "U", "haiku", facts, "fallback")
        self.assertNotEqual(key, key3)


class Plans(unittest.TestCase):
    """Card instalment plans: (payee key, total, purchase date), amounts a few cents apart are one plan."""

    @staticmethod
    def rows(spec):
        rows, inst = [], {}
        for i, (dkey, cents, n, total, day, month) in enumerate(spec):
            key = "card|c|%d" % i
            rows.append({"key": key, "dkey": dkey, "cents": cents, "direction": "out", "month": month})
            inst[key] = (n, total, day)
        return rows, inst

    def test_a_whole_plan_on_one_bill_is_closed(self):
        rows, inst = self.rows([("k1", 5000, n, 4, "2026-07-03", "2026-08") for n in (1, 2, 3, 4)])
        self.assertEqual(report.open_plans(rows, inst, ("2026-08", "2026-07")), [])

    def test_a_plan_split_by_cents_is_one_plan(self):
        rows, inst = self.rows([("k1", 10050, 1, 6, "2026-06-10", "2026-07"),
                                ("k1", 10045, 2, 6, "2026-06-10", "2026-08"),
                                ("k2", 2000, 1, 3, "2026-08-01", "2026-08"),
                                ("k2", 9000, 1, 3, "2026-08-01", "2026-08")])
        plans = report.open_plans(rows, inst, ("2026-08", "2026-07"))
        self.assertEqual(sorted((e["dkey"], i, t, e["cents"]) for i, t, e in plans),
                         [("k1", 2, 6, 10045), ("k2", 1, 3, 2000), ("k2", 1, 3, 9000)])
        rows, inst = self.rows([("k1", 10050, 1, 6, "2026-06-10", "2026-07"),
                                ("k1", 10045, 6, 6, "2026-06-10", "2026-07")])
        self.assertEqual(report.open_plans(rows, inst, ("2026-08", "2026-07")), [])

    def tops(self, spec, months=("2026-08", "2026-07")):
        rows, inst = self.rows(spec)
        return sorted((e["dkey"], i, t) for i, t, e in report.open_plans(rows, inst, months))

    def test_instalments_dated_a_month_apart_are_one_plan(self):
        dated = [("k1", 9916, 1, 12, "2026-05-05", "2026-05"), ("k1", 9920, 2, 12, "2026-05-11", "2026-05"),
                 ("k1", 9916, 3, 12, "2026-06-11", "2026-06"), ("k1", 9916, 4, 12, "2026-07-11", "2026-07"),
                 ("k1", 9916, 5, 12, "2026-08-11", "2026-08")]
        self.assertEqual(self.tops(dated), [("k1", 5, 12)])
        self.assertEqual(self.tops(dated[:2], ("2026-05", "2026-04")), [("k1", 2, 12)])
        last = [("k1", 9916, 11, 12, "2026-07-11", "2026-07"), ("k1", 9916, 12, 12, "2026-08-11", "2026-08")]
        self.assertEqual(self.tops(last), [])  # the plan ended, so its earlier instalment is not open either

    def test_separate_plans_stay_separate(self):
        a = ("k1", 9916, 1, 12, "2026-07-11", "2026-07")
        for other in (("k1", 9916, 1, 12, "2026-08-11", "2026-08"),    # a second purchase a month later
                      ("k1", 9916, 3, 12, "2026-08-11", "2026-08"),    # numbers do not follow
                      ("k1", 5000, 2, 12, "2026-08-11", "2026-08"),    # another amount
                      ("k1", 9916, 2, 10, "2026-08-11", "2026-08"),    # another length
                      ("k2", 9916, 2, 12, "2026-08-11", "2026-08"),    # another payee
                      ("k1", 9916, 2, 12, "2026-08-25", "2026-08")):   # too far apart
            self.assertEqual(len(self.tops([a, other])), 2, other)
        # two plans, each with its own purchase date on every instalment
        self.assertEqual(self.tops([("k1", 100, n, 6, d, m) for d, first in (("2026-06-01", 6), ("2026-07-01", 7))
                                    for n, m in ((i + 1, "2026-%02d" % (first + i)) for i in range(9 - first))]),
                         [("k1", 2, 6), ("k1", 3, 6)])
        # two plans of the same amount, every instalment dated on its own, ten days apart
        self.assertEqual(self.tops([("k1", 100, n, 6, "2026-%02d-%s" % (5 + n, day), "2026-%02d" % (5 + n))
                                    for day in ("01", "11") for n in (1, 2, 3)]), [("k1", 3, 6), ("k1", 3, 6)])


def section(md, title):
    return md.split("## " + title, 1)[1].split("\n## ", 1)[0]


class Report(Env):
    def setUp(self):
        Env.setUp(self)
        for c in CUTS:
            self.cut(c)
        self.fx = os.path.join(self.tmp.name, "prose.json")

    def fixture(self, raw):
        with open(self.fx, "w", encoding="utf-8") as f:
            json.dump({"raw": raw, "default": "unknown"}, f)
        return "fake:" + self.fx

    def report(self, model):
        n = len(self.prompts)
        rc, out = self.main("--report", "--cut", CUTS[-1], model=model)
        self.assertEqual(rc, 0, out)
        d = os.path.join(self.tmp.name, "u7", "report")
        with open(os.path.join(d, "analysis.md"), "rb") as f:
            md = f.read()
        with open(os.path.join(d, "analysis.html"), "rb") as f:
            html = f.read()
        return md, html, self.prompts[n:]

    def test_rerun_with_unchanged_numbers_makes_no_call_and_is_byte_identical(self):
        md1, html1, p1 = self.report(self.fixture([OK] * 9))
        self.assertEqual(len(p1), 7)  # zero-only sections and code sections never reach the model
        self.assertEqual(sum(m == report.MODEL_IDS["sonnet"] for m, _ in p1), 1)
        md2, html2, p2 = self.report(self.fixture([]))
        self.assertEqual(p2, [])
        self.assertEqual((md1, html1), (md2, html2))
        md3, _, p3 = self.report("none")  # model off reads the same cache
        self.assertEqual((p3, md3), ([], md1))
        self.assertIn(OK.encode(), md1)

    def test_a_number_not_in_the_facts_is_regenerated_once_then_templated(self):
        md, _, p = self.report(self.fixture(["Net was R$987654.32."] * 2 + [OK] * 8))
        self.assertEqual(len(p), 8)  # the first section asked twice, the other six once
        self.assertNotIn(b"987654.32", md)
        self.assertIn(b"template (check failed twice)", md)
        _, _, again = self.report(self.fixture([]))
        self.assertEqual(again, [])  # the template is cached too

    def test_people_are_masked_stably(self):
        md1, html1, _ = self.report("none")
        for secret in [PERSON, MEI, CPF, CNPJ] + PERSON.split() + MEI.split():
            self.assertNotIn(secret.encode(), md1)
            self.assertNotIn(secret.lower().encode(), md1)
            self.assertNotIn(secret.encode(), html1)
        self.assertIn(b"Person A", md1)
        md2, html2, _ = self.report("none")
        self.assertEqual((md1, html1), (md2, html2))

    def test_no_row_or_descriptor_in_any_prose_prompt(self):
        _, _, prompts = self.report(self.fixture([OK] * 9))
        words = {"pix", "enviado", "zorblat", "quuxmart", "flimflam", "gnarl", "iptu", "prefeitura", "petz", "person a",
                 "business", "holder", "acc|", "card|"} | {w.lower() for w in PERSON.split() + MEI.split()}
        for _, p in prompts:
            low = p.lower()
            self.assertEqual([w for w in words if w in low], [])
            self.assertNotIn(CPF, p)
            facts = json.loads(p[p.index("{"):])
            self.assertTrue(report._facts_ok(facts))


    def test_summary_ends_with_code_uncertainty_and_people_are_not_spending(self):
        md, _, _ = self.report(self.fixture([OK] * 9))
        md = md.decode()
        summ = section(md, "Summary")
        self.assertRegex(summ, r"How sure: leaving out internal moves, [\d.]+% of the money is not explained: [\d.]+% is "
                               r"labelled unknown and [\d.]+% moved to or from people with no stated purpose\. Counting "
                               r"every move, [\d.]+% of value is labelled unknown, [\d.]+% rests on low-confidence "
                               r"decisions, and the cold re-run has not been measured for this cut\.")
        out = section(md, "Outflow by category")
        self.assertNotIn("transfer_person", out)
        self.assertNotIn("Spending by category", md)
        self.assertIn("## Inflow by category", md)
        people = section(md, "Transfers to people (purpose not stated)")
        rows = [r.split(" | ") for r in people.splitlines() if re.match(r"^\| Person [A-Z]+ \|", r)]
        last = [r.split(" | ") for r in people.splitlines() if r.startswith("| All ")][0]
        self.assertTrue(rows)
        for i in (1, 2, 3):
            self.assertEqual(sum(float(r[i]) for r in rows), float(last[i]))  # every person shown: rows add up
        self.assertEqual(float(last[3]), round(float(last[1]) - float(last[2]), 2))
        self.assertEqual(sum(int(r[4]) for r in rows), int(last[4]))

    def test_trace_ids_are_in_order(self):
        md, _, _ = self.report("none")
        ids = [int(x) for x in re.findall(r"\| T(\d+) \|", md.decode())]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(ids, list(range(1, len(ids) + 1)))

    def test_demo_corrections_stay_out_of_the_numbers_and_the_log(self):
        before, _, _ = self.report("none")
        rc, out = self.main("--correct", "reclassify", "--cut", CUTS[-1], "--payee", PERSON, "--type", "PIX",
                            "--direction", "out", "--min-amount", "1000", "--label", "rent", "--text", "demo: test")
        self.assertEqual(rc, 0, out)
        log = lambda: [self.db().execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("corrections",
                                                                                              "decisions")]
        n = log()
        after, _, _ = self.report("none")
        before, after = before.decode(), after.decode()
        self.assertEqual(log(), n)  # nothing deleted, nothing added to the store's log
        for title in ("Headline cashflow", "Outflow by category", "Transfers to people (purpose not stated)"):
            strip = lambda t: re.sub(r" --no-demo", "", section(t, title))
            self.assertEqual(strip(before), strip(after))
        self.assertNotIn("| rent |", section(after, "Outflow by category"))
        demo = section(after, "Example corrections (demonstration, chosen by a script, not by the person)")
        self.assertIn("relabel as rent", demo)
        self.assertIn("out rent | 0.00 | 7500.00", demo)
        self.assertIn("not checked 3 cuts later", demo)
        self.assertIn("--no-demo", section(after, "Outflow by category"))


class ColdGapTest(unittest.TestCase):
    def gap(self, cold_keys, months):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "run-1"))
            c = sqlite3.connect(os.path.join(d, "run-1", "store.sqlite"))
            c.execute("CREATE TABLE ledger_entries (key TEXT, counted INTEGER)")
            c.executemany("INSERT INTO ledger_entries VALUES (?, 1)", [(k,) for k in cold_keys])
            c.commit()
            c.close()
            return report.cold_gap({"rows": len(cold_keys)}, os.path.join(d, "result.json"), months)

    def test_reason_matches_the_rows(self):
        months = {"a": "2025-08", "b": "2025-09", "c": "2025-10"}
        self.assertEqual(self.gap(["a", "b", "c"], months), "")
        only_window = self.gap(["b", "c"], months)
        self.assertIn("misses 1 rows of 2025-08", only_window)
        both = self.gap(["b", "c", "x"], months)
        self.assertIn("misses 1 rows of 2025-08", both)
        self.assertIn("it has 3 rows, this report 3", both)
        self.assertEqual(self.gap(["a", "b", "x"], months), "it has 3 rows, this report 3")  # no cause is claimed

    def test_each_run_is_compared_with_the_report_on_shared_rows(self):
        with tempfile.TemporaryDirectory() as d:
            for n, labels in ((1, {"a": "x", "b": "y", "z": "x"}), (2, {"a": "x", "b": "x"})):
                p = os.path.join(d, "run-%d" % n, "cut-C")
                os.makedirs(p)
                with open(os.path.join(p, "analysis.json"), "w", encoding="utf-8") as f:
                    json.dump({"rows": [{"row": k, "label": v, "cents": 100} for k, v in labels.items()]}, f)
            rows = [{"key": "a", "label": "x"}, {"key": "b", "label": "x"}, {"key": "only-here", "label": "x"}]
            self.assertEqual(report.cold_vs_report(os.path.join(d, "result.json"), "C", rows),
                             [(1, 1, 2, 100, 200), (2, 0, 2, 0, 200)])


class LoanJoin(unittest.TestCase):
    """A loan instalment seen only in the credit operations joins the one account loan it continues."""

    @staticmethod
    def row(month, cents):
        return {"month": month, "cents": cents, "label": "loan_payment"}

    def groups(self, *loans):
        g = {"loan-%d" % i: [self.row(m, c) for m in ("2026-06", "2026-07")] for i, c in enumerate(loans)}
        g["loan_release"] = [self.row("2026-08", 10000)]
        return g

    def test_one_match_joins(self):
        g = self.groups(10100, 50000)
        report.join_loan_releases(g)
        self.assertEqual({k: len(v) for k, v in g.items()}, {"loan-0": 3, "loan-1": 2})

    def test_two_candidates_do_not_join(self):
        g = self.groups(10100, 9950)
        report.join_loan_releases(g)
        self.assertEqual({k: len(v) for k, v in g.items()}, {"loan-0": 2, "loan-1": 2, "loan_release": 1})

    def test_a_month_the_loan_already_has_does_not_join(self):
        g = self.groups(10000)
        g["loan_release"] = [self.row("2026-07", 10000)]
        report.join_loan_releases(g)
        self.assertEqual({k: len(v) for k, v in g.items()}, {"loan-0": 2, "loan_release": 1})


class TopUnknown(unittest.TestCase):
    @staticmethod
    def row(dkey, name, cents, month="2026-08", decision=7, label="unknown"):
        return {"key": "acc|%s|%d" % (dkey, cents), "dkey": dkey, "name": name, "cents": cents, "month": month,
                "label": label, "decision": decision}

    def test_largest_first_and_a_hidden_name_gives_no_key(self):
        rows = [self.row("id:aa|PIX|in", "Business A (name withheld)", 500, "2026-07"),
                self.row("id:aa|PIX|in", "pix", 600), self.row("id:bb|PIX|out", "pix zorblat ltda", 300, decision=8),
                self.row("id:cc|PIX|out", "Person B", 200, decision=9), self.row("id:dd|PIX|out", "pix", 100),
                self.row("id:ee|PIX|out", "pix zorblat ltda", 9999, label="services")]
        got = [(name, len(g), how) for name, g, how in report.top_unknown(rows)]
        self.assertEqual(got, [("Business A (name withheld)", 2, ("2026-07", 7)),
                               ("pix zorblat ltda", 1, "id:bb|PIX|out"), ("Person B", 1, ("2026-08", 9)),
                               ("pix", 1, ("2026-08", 7))])
        self.assertEqual(len(report.top_unknown(rows, 2)), 2)


if __name__ == "__main__":
    unittest.main()

"""Report (D2): prose number check, prose cache (0 calls on re-run), stable masking, no descriptor in a prompt.
Synthetic export and fake model only (the world of test_judgment)."""
import json
import os
import sys
import unittest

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
        self.assertEqual(len(p1), 9)
        self.assertEqual(sum(m == "sonnet" for m, _ in p1), 1)
        md2, html2, p2 = self.report(self.fixture([]))
        self.assertEqual(p2, [])
        self.assertEqual((md1, html1), (md2, html2))
        md3, _, p3 = self.report("none")  # model off reads the same cache
        self.assertEqual((p3, md3), ([], md1))
        self.assertIn(OK.encode(), md1)

    def test_a_number_not_in_the_facts_is_regenerated_once_then_templated(self):
        md, _, p = self.report(self.fixture(["Net was R$987654.32."] * 2 + [OK] * 8))
        self.assertEqual(len(p), 10)  # the first section asked twice, the others once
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


if __name__ == "__main__":
    unittest.main()

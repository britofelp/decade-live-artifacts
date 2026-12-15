"""Web UI: page data equals analyse(), names stay masked, an answer holds in later months and is absent in earlier ones,
the main store is never written, and the server refuses a foreign Host or Origin. Synthetic export and fake model only."""
import hashlib
import http.client
import json
import os
import sqlite3
import sys
import threading
import unittest
from contextlib import closing
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import judgment as jd  # noqa: E402
import privacy as pv  # noqa: E402
import ui  # noqa: E402
import ui_data as ud  # noqa: E402
from test_judgment import CNPJ, CPF, CUTS, MEI, PERSON, Env  # noqa: E402


class Ui(Env):
    def setUp(self):
        super().setUp()
        for c in CUTS:
            self.cut(c)
        self.store = os.path.join(self.tmp.name, "u7", "store.sqlite")
        with closing(sqlite3.connect(self.store)) as c:
            self.assertFalse(c.execute("SELECT COUNT(*) FROM corrections").fetchone()[0])
        self.before = self.sha()
        self.asked = len(self.prompts)
        self.app = ui.App(self.tmp.name, "/nonexistent", self.dir)
        self.addCleanup(lambda: [v.conn.close() for v in self.app.views.values()])
        self.addCleanup(pv.load_holder, None)

    def sha(self):
        with open(self.store, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    def question(self, cut, person=False):
        return [q for q in self.app.page(7, cut)["questions"]["open"] if q["person"] == person][0]


class Data(Ui):
    def test_totals_match_the_analysis_at_every_cut(self):
        for c in CUTS:
            an, p = self.analysis(c), self.app.page(7, c)
            for k, name in (("in", "inflow"), ("out", "outflow")):
                want = int(Decimal(an["totals"][name + "_without_internal_moves"]) * 100)
                self.assertEqual(p["totals"][k], want)
                self.assertEqual(sum(m[k] for m in p["monthly"]["months"]), want)
            for m in p["monthly"]["months"]:
                self.assertEqual(m["fix"] + m["var"] + m["one"], m["out"])
            ext = sum(r["cents"] for r in an["rows"] if r["label"] not in jd.INTERNAL)
            opened = sum(r["cents"] for r in an["rows"] if r["label"] in ud.OPEN)
            self.assertAlmostEqual(p["unexplained"]["both"], opened / ext)

    def test_every_figure_opens_to_rows_that_add_up_and_trace(self):
        c = CUTS[-1]
        p = self.app.page(7, c)
        scopes = ["in", "out", "net", "fix", "var", "one", "open"] + [
            i["scope"] for i in p["recurring"]["items"] + p["subscriptions"]["items"] + p["questions"]["open"]]
        for s in scopes:
            for m in p["months"]:
                d = self.app.detail(7, c, s, m)
                self.assertEqual(sum(r["cents"] for r in d["rows"]), d["cents"], s)
        for r in self.app.detail(7, c, "out", p["months"][0])["rows"]:
            t = self.app.trace(7, c, r["ref"])
            self.assertTrue(t["decisions"] and t["raw"]["id"])
        with self.assertRaises(KeyError):
            self.app.detail(7, c, "label:out:nope", None)

    def test_names_and_documents_never_reach_the_page(self):
        out = []
        for c in (CUTS[0], CUTS[-1]):
            p = self.app.page(7, c)
            out.append(p)
            for m in p["months"]:
                for s in ("in", "out"):
                    d = self.app.detail(7, c, s, m)
                    out += [d] + [self.app.trace(7, c, r["ref"]) for r in d["rows"]]
        text = json.dumps(out, ensure_ascii=False)
        self.assertIn("Pessoa A", text)
        for secret in PERSON.split() + MEI.split() + [CPF, CNPJ]:
            self.assertNotIn(secret.lower(), text.lower())
        for e in self.app.views[(7, CUTS[-1])].rows:
            self.assertNotIn(e["dkey"], text)

    def test_a_month_with_missing_days_is_marked_and_left_out_of_averages(self):
        v = self.app.page(7, CUTS[-1]) and self.app.views[(7, CUTS[-1])]
        self.assertTrue(set(v.partial).isdisjoint(v.complete))
        self.assertEqual(sorted(set(v.partial) | set(v.complete)), v.months)

    def test_missing_run_says_which_command(self):
        with self.assertRaises(ui.Missing) as e:
            ui.App(self.tmp.name, "/nonexistent")._store(1)
        self.assertIn("run.py --user 1 --all-cuts", e.exception.args[1])

    def test_without_the_export_nothing_is_shown(self):
        with self.assertRaises(ui.Missing):
            ui.App(self.tmp.name, "/nonexistent").page(7, None)


class Answers(Ui):
    def test_answer_holds_later_is_absent_earlier_and_never_touches_the_main_store(self):
        q = self.question(CUTS[2], person=True)
        r = self.app.answer(7, CUTS[2], q["ref"], "Aluguel da casa")
        self.assertTrue(r["new"])
        self.assertLess(r["after"], r["before"])
        self.assertEqual(len(r["page"]["questions"]["answered"]), 1)
        self.app.page(7, CUTS[-1])
        key = [e["dkey"] for e in self.app.views[(7, CUTS[-1])].rows if ud.ref(e["dkey"]) == q["ref"]][0]
        for c in CUTS[2:]:
            p = self.app.page(7, c)
            rows = [e for e in self.app.views[(7, c)].rows if e["dkey"] == key]
            self.assertTrue(rows and all(e["label"] == "aluguel_da_casa" and e["source"] == "user" for e in rows))
            a = p["questions"]["answered"][0]
            self.assertEqual((a["label"], a["text"], a["cut"]), ("Aluguel da casa", "Aluguel da casa", CUTS[2]))
        self.assertGreater(len(rows), q["rows"])  # rows that arrived after the answer
        early = self.app.page(7, CUTS[1])["questions"]
        self.assertEqual((early["answered"], early["later"]), ([], 1))
        self.assertEqual(self.sha(), self.before)
        self.assertEqual(len(self.prompts), self.asked)  # no model call

    def test_the_last_answer_wins_even_if_given_at_an_earlier_month(self):
        ref = self.question(CUTS[2], person=True)["ref"]
        self.app.answer(7, CUTS[3], ref, "Aluguel")
        self.app.answer(7, CUTS[2], ref, "Moradia")
        a = self.app.page(7, CUTS[-1])["questions"]["answered"]
        self.assertEqual([x["label"] for x in a], ["Moradia"])
        trace = self.app.trace(7, CUTS[-1], self.app.detail(7, CUTS[-1], a[0]["scope"], None)["rows"][0]["ref"])
        self.assertEqual((trace["decisions"][-1]["by"], trace["decisions"][-1]["text"]), ("você", "Moradia"))

    def test_rows_without_a_payee_are_answered_one_by_one(self):
        q = [x for x in self.app.page(7, CUTS[-1])["questions"]["open"] if x["generic"]][0]
        r = self.app.answer(7, CUTS[-1], q["ref"], "Saúde" if q["dir"] == "out" else "Salário")
        self.assertTrue(r["page"]["questions"]["answered"][0]["only_rows"])

    def test_refusals_say_why_and_store_nothing(self):
        ref = [q for q in self.app.page(7, CUTS[-1])["questions"]["open"] if q["dir"] == "out"][0]["ref"]
        for text, why in (("", "Escreva"), ("Salário", "não combina"), ("unknown", "não diz"), ("x" * 60, "nome curto"),
                          ("pago a " + CPF, "documento")):
            with self.assertRaises(ud.Refused) as e:
                self.app.answer(7, CUTS[-1], ref, text)
            self.assertIn(why, str(e.exception))
        self.assertEqual(self.app.page(7, CUTS[-1])["questions"]["answered"], [])

    def test_reset_drops_the_answers(self):
        self.app.answer(7, CUTS[-1], self.question(CUTS[-1], person=True)["ref"], "Moradia")
        self.app.reset()
        self.assertEqual(self.app.page(7, CUTS[-1])["questions"]["answered"], [])


class Server(Ui):
    def setUp(self):
        super().setUp()
        self.srv = ui.serve(self.app, 0)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def req(self, method, path, body=None, **headers):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        c.putrequest(method, path, skip_host=True)
        h = {"Host": "127.0.0.1:%d" % self.port}
        h.update({k.replace("_", "-"): v for k, v in headers.items()})
        b = json.dumps(body).encode() if body is not None else b""
        for k, v in h.items():
            if v is not None:
                c.putheader(k, v)
        if body is not None:
            c.putheader("Content-Length", str(len(b)))
        c.endheaders(b)
        r = c.getresponse()
        out = r.status, r.read().decode("utf-8"), dict(r.getheaders())
        c.close()
        return out

    def test_bound_to_this_machine_and_page_has_no_outside_reference(self):
        self.assertEqual(self.srv.server_address[0], "127.0.0.1")
        st, html, h = self.req("GET", "/")
        self.assertEqual(st, 200)
        self.assertIn("default-src 'none'", h["Content-Security-Policy"])
        self.assertEqual([u for u in html.split('"') if "://" in u and "www.w3.org/2000/svg" not in u], [])
        self.assertEqual(json.loads(self.req("GET", "/api/page?u=7")[1])["cut"], CUTS[-1])

    def test_foreign_host_is_refused(self):
        for host in ("evil.example", "evil.example:%d" % self.port, "127.0.0.1", None):
            self.assertEqual(self.req("GET", "/api/page?u=7", Host=host)[0], 403)

    def test_post_needs_same_origin_json(self):
        mine = "http://127.0.0.1:%d" % self.port
        body = {"u": 7, "m": CUTS[-1][:7], "ref": self.question(CUTS[-1], person=True)["ref"], "text": "Moradia"}
        js = "application/json"
        self.assertEqual(self.req("POST", "/api/answer", body, Content_Type=js)[0], 403)
        self.assertEqual(self.req("POST", "/api/answer", body, Content_Type=js, Origin="http://evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/answer", body, Content_Type=js, Origin=mine, Host="evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/answer", body, Content_Type="text/plain", Origin=mine)[0], 415)
        self.assertEqual(self.req("POST", "/api/answer", dict(body, text="y" * 9000), Content_Type=js, Origin=mine)[0], 413)
        self.assertEqual(self.req("POST", "/api/answer", [1], Content_Type=js, Origin=mine)[0], 400)
        self.assertEqual(self.app.page(7, None)["questions"]["answered"], [])
        st, out, _ = self.req("POST", "/api/answer", body, Content_Type=js, Origin=mine)
        self.assertEqual((st, json.loads(out)["label"]), (200, "Moradia"))

    def test_errors_do_not_leak(self):
        self.assertEqual(self.req("GET", "/api/trace?u=7&row=nope")[0], 404)
        self.assertEqual(self.req("GET", "/api/page?u=99")[0], 404)
        self.assertEqual(self.req("GET", "/../run.py")[0], 404)


if __name__ == "__main__":
    unittest.main()

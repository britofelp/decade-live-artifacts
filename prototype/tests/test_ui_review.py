"""Findings of the first review of the page: one payee across payment types, names in labels, the filter shown, stale
proposals, new months, direction, and the person chosen. Synthetic export and fake model only."""
import json
import os
import shutil
import sqlite3
import sys
import unittest
from contextlib import closing
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import corrections  # noqa: E402
import decisions as dec  # noqa: E402
import judgment as jd  # noqa: E402
import test_judgment as tj  # noqa: E402
import test_ui as tu  # noqa: E402
import ui  # noqa: E402
import ui_data as ud  # noqa: E402
from test_judgment import CPF, CUTS, PERSON, acc  # noqa: E402

PLAIN = tj.export
OTHER = "URSULINA FROMAGE"  # invented


def export():
    tx, cards = PLAIN()
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx.append(acc("oth-%d" % n, m + "-18", "Pix enviado " + OTHER, "60.00", cp="99911122233"))
        tx.append(acc("sal-%d" % n, m + "-25", "Pix recebido " + OTHER, "90.00", direction="CREDITO", cp="99911122233"))
        if n >= 2:  # the same person, paid another way from the third cut on
            tx.append(acc("ted-%d" % n, m + "-20", "TED enviada " + PERSON, "700.00", "TED", cp=CPF))
    return tx, cards


class Review(tu.Ui):
    def setUp(self):
        p = mock.patch.object(tj, "export", export)
        p.start()
        self.addCleanup(p.stop)
        super().setUp()
        self.claude = self.app.client = tu.Asker()
        self.app.model = "fake"

    def view(self, c):
        self.app.page(7, c)
        return self.app.views[(7, c)]

    def rows(self, c, part, direction="out"):
        return [e for e in self.view(c).rows if any(e["key"].endswith(x) or "|%s-" % x in e["key"] for x in (part,))
                and e["direction"] == direction]

    def paid(self, c):
        """Rows paid to PERSON, by any means."""
        return [e for e in self.view(c).rows if e["cp_id"] == CPF and e["direction"] == "out"]

    def stored(self, sql, path=None):
        with closing(sqlite3.connect(path or self.app._path(7))) as c:
            return c.execute(sql).fetchall()

    def relabel(self, name, part="Person", direction="out", **more):
        """Reply about the person the request names, by pseudonym."""
        def reply(b):
            who = [i for i in b["refs"] if i["direction"] == direction and (i["name"] in b["request"] or len(b["refs"]) == 1)]
            return dict({"op": "reclassify", "ref": who[0]["ref"], "label": name}, **more)
        self.claude.reply = reply

    def yes(self, p):
        return self.app.decide(7, p["id"], p["token"], True)


class OnePayee(Review):
    def test_one_question_per_payee_and_the_answer_holds_when_the_type_changes(self):
        before = [q for q in self.app.page(7, CUTS[3])["questions"]["open"] if q["person"] and q["dir"] == "out"]
        refs = {ud.ref(jd.party_key(e["dkey"])) for e in self.paid(CUTS[3])}
        self.assertEqual(len([q for q in before if q["ref"] in refs]), 1)
        self.assertEqual([q["rows"] for q in before if q["ref"] in refs], [len(self.paid(CUTS[3]))])
        q = [q for q in self.app.page(7, CUTS[1])["questions"]["open"] if q["ref"] in refs][0]  # only PIX so far
        self.app.answer(7, CUTS[1], q["ref"], "Moradia")
        for c in CUTS[1:]:
            self.assertEqual({e["label"] for e in self.paid(c)}, {"housing"}, c)
        self.assertEqual({e["tx_type"] for e in self.paid(CUTS[-1])}, {"PIX", "TED"})
        a = self.app.page(7, CUTS[-1])["questions"]["answered"]
        self.assertEqual([(x["rows"], x["cents"]) for x in a], [(len(self.paid(CUTS[-1])), sum(e["cents"] for e in self.paid(CUTS[-1])))])
        d = self.app.detail(7, CUTS[-1], a[0]["scope"], CUTS[-1][:7])
        self.assertEqual(len(d["rows"]), 3)

    def test_a_named_relabel_covers_every_type_unless_one_is_named(self):
        self.relabel("housing")
        p = self.app.ask(7, CUTS[3], "o que mando para " + PERSON + " é aluguel")
        self.assertEqual((p["status"], p["rows_total"]), ("proposed", len(self.paid(CUTS[3]))), p)
        p = self.app.ask(7, CUTS[3], "os pix para " + PERSON + " são aluguel")
        self.assertEqual(p["rows_total"], len([e for e in self.paid(CUTS[3]) if e["tx_type"] == "PIX"]))
        self.assertIn("PIX", p["text"])
        self.yes(p)
        self.assertEqual({(e["tx_type"], e["label"]) for e in self.paid(CUTS[-1])}, {("PIX", "housing"), ("TED", "transfer_person")})

    def test_a_correction_stored_by_key_still_means_that_key(self):
        key = [e["dkey"] for e in self.paid(CUTS[3]) if e["tx_type"] == "PIX"][0]
        with closing(sqlite3.connect(self.app._path(7))) as c:
            dec.add_correction(c, CUTS[3], "reclassify", {"key": key, "label": "housing"}, "Moradia")
        self.app.views.clear()
        self.assertEqual({(e["tx_type"], e["label"]) for e in self.paid(CUTS[3])}, {("PIX", "housing"), ("TED", "transfer_person")})
        page = self.app.page(7, CUTS[3])["questions"]
        ted = {ud.ref(e["dkey"]) for e in self.paid(CUTS[3]) if e["tx_type"] == "TED"}
        q = [q for q in page["open"] if q["ref"] in ted]
        self.assertEqual([x["rows"] for x in q], [2])
        self.app.answer(7, CUTS[3], q[0]["ref"], "Educação")  # answers what was asked: the earlier answer stays
        self.assertEqual({(e["tx_type"], e["label"]) for e in self.paid(CUTS[3])}, {("PIX", "housing"), ("TED", "education")})


class LabelNames(Review):
    def test_a_category_holding_a_name_is_not_offered_not_accepted_and_not_sent(self):
        ref = self.question(CUTS[2], person=True)["ref"]
        for name in ("Zulmirenka", OTHER.split()[0].title()):
            r = self.app.answer(7, CUTS[2], ref, "Aluguel " + name)
            self.assertEqual((r["status"], r["create"]), ("refused", None), r)
            with self.assertRaises(ud.Refused):
                self.app.answer(7, CUTS[2], ref, "Aluguel " + name, create=True)
            self.assertNotIn(name.lower(), "".join(self.claude.bodies).lower())

    def test_labels_the_person_made_go_to_the_model_as_opaque_refs(self):
        a, b = [q["ref"] for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["dir"] == "out"][:2]
        self.app.answer(7, CUTS[2], a, "Aulas de violão", create=True)
        self.claude.reply = lambda body: {"op": "reclassify", "ref": "K1", "label": [c for c in body["categories"] if c[0] == "C"][0]}
        p = self.app.answer(7, CUTS[2], b, "também são aulas de violão")
        self.assertEqual(p["status"], "proposed", p)
        self.assertNotIn("viol", "".join(self.claude.bodies).lower())
        self.assertIn("Aulas de violão", p["title"])
        self.yes(p)
        x = self.app.page(7, CUTS[2])["questions"]["answered"]
        self.assertEqual({i["label"] for i in x}, {"Aulas de violão"})
        self.assertIn("aulas de violão", x[0]["text"])  # shown as typed, not as the ref
        self.claude.reply = {"op": "view", "title": "Violão", "filter": {"direction": "out", "labels": ["C1"]}, "group_by": "month", "measure": "sum"}
        p = self.app.ask(7, CUTS[2], "quanto gasto por mês com aulas de violão")
        self.assertIn("Aulas de violão", p["block"]["filter"])
        self.assertNotIn("viol", self.claude.bodies[-1].lower())


class FilterShown(Review):
    def test_a_view_says_what_it_filters_even_if_the_title_says_otherwise(self):
        self.claude.reply = {"op": "view", "title": "Gastos acima de R$ 200 em 2026", "filter": {"direction": "out"},
                             "group_by": "month", "measure": "sum"}
        p = self.app.ask(7, CUTS[2], "gastos acima de 200 em 2026")
        self.assertEqual(p["block"]["filter"], "saídas; todas as categorias; qualquer valor; todos os meses")
        self.yes(p)
        self.assertEqual(self.app.page(7, CUTS[3])["requests"]["views"][0]["filter"], p["block"]["filter"])
        self.claude.reply = {"op": "view", "title": "x", "filter": {
            "direction": "out", "labels": ["shopping", "health"], "words": ["zorblat"], "mcc": ["5411"], "type": "PIX",
            "min_amount": "10", "max_amount": "900.50", "from": "2026-01", "to": "2026-03"}, "group_by": "payee", "measure": "count"}
        v = self.view(CUTS[2])
        p = corrections.view_params(json.loads(json.dumps(self.claude.reply)), {}, v.rows, set())
        t = ud.filter_pt(v, "view", p)
        for bit in ("Compras", "Saúde", "“zorblat”", "5411", "PIX", "R$ 10,00", "R$ 900,50", "janeiro de 2026", "março de 2026"):
            self.assertIn(bit, t)

    def test_a_theme_says_its_words_and_codes(self):
        self.claude.reply = {"op": "track", "theme": "bicho", "words": ["petz", "racao"], "mcc": ["742"]}
        p = self.app.ask(7, CUTS[2], "acompanhe meus gastos com bicho")
        self.yes(p)
        for t in (p["block"]["filter"], self.app.page(7, CUTS[2])["requests"]["views"][0]["filter"]):
            for bit in ("saídas", "“petz”", "“racao”", "742", "ou"):
                self.assertIn(bit, t)


class Stale(Review):
    def test_a_change_since_the_proposal_shows_a_new_preview_and_applies_nothing(self):
        ref = [ud.ref(jd.party_key(e["dkey"])) for e in self.paid(CUTS[2])][0]
        self.relabel("housing")
        p = self.app.answer(7, CUTS[2], ref, "é meu aluguel")
        self.app.answer(7, CUTS[3], ref, "Educação")  # newer, and at a later month
        calls = len(self.claude.bodies)
        r = self.yes(p)
        self.assertEqual((r["status"], r["changed"]), ("proposed", True))
        self.assertIn("Educação", r["replaces"])
        self.assertEqual(self.stored("SELECT COUNT(*) FROM corrections")[0][0], 1)
        with self.assertRaises(ud.Refused):
            self.yes(p)  # the old preview can no longer be confirmed
        self.assertEqual(self.yes(r)["status"], "confirmed")
        self.assertEqual(len(self.claude.bodies), calls)
        self.assertEqual({e["label"] for e in self.paid(CUTS[3])}, {"housing"})

    def test_the_totals_confirmed_are_the_totals_shown(self):
        a, b = [q["ref"] for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["dir"] == "out"][:2]
        self.claude.reply = lambda x: {"op": "reclassify", "ref": "K1", "label": "housing"}
        p = self.app.answer(7, CUTS[2], a, "é meu aluguel")
        self.app.answer(7, CUTS[2], b, "Moradia")
        r = self.yes(p)
        self.assertNotEqual([x for x in p["lines"] if x["name"] == "Moradia"], [x for x in r["lines"] if x["name"] == "Moradia"])
        self.yes(r)
        got = sum(e["cents"] for e in self.view(CUTS[2]).rows if e["label"] == "housing")
        self.assertEqual(got, [x for x in r["lines"] if x["name"] == "Moradia"][0]["after"])

    def test_the_command_line_does_not_apply_a_stale_proposal_either(self):
        conn = self.db()
        self.claude.reply = {"op": "view", "title": "Gastos", "filter": {"direction": "out"}, "group_by": "month", "measure": "sum"}
        p = corrections.propose(conn, CUTS[-1], "gastos por mês", self.claude)
        corrections.correct(conn, corrections._ns(CUTS[-1], None, correct="track", theme="pets", words="petz"))
        r = corrections.confirm(conn, p["id"])
        self.assertEqual(r["status"], "changed")
        self.assertEqual(corrections.confirm(conn, p["id"])["status"], "confirmed")


class NewMonths(Review):
    ran = CUTS[:3]

    def main_store(self, sql):
        with closing(sqlite3.connect(self.store)) as c:
            c.execute("PRAGMA writable_schema=0")
            for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
                c.execute("DROP TRIGGER " + t)
            c.execute(sql)
            c.commit()

    def test_a_new_cut_arrives_and_the_answers_stay_with_their_months(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.relabel("housing")
        p = self.app.answer(7, CUTS[1], ref, "é meu aluguel")
        self.yes(p)
        self.claude.reply = {"op": "view", "title": "Gastos", "filter": {"direction": "out"}, "group_by": "month", "measure": "sum"}
        waiting = self.app.ask(7, CUTS[2], "gastos por mês")
        self.assertEqual(self.app.page(7, None)["cut"], CUTS[2])
        self.cut(CUTS[3])  # adds its own decisions and model calls to the main store
        page = self.app.page(7, None)
        self.assertEqual((page["cut"], page["notice"]), (CUTS[3], None))
        self.assertEqual({e["label"] for e in self.paid(CUTS[3])}, {"housing"})
        self.assertEqual([x["cut"] for x in page["questions"]["answered"]], [CUTS[1]])
        self.assertEqual(self.app.page(7, CUTS[0])["questions"]["answered"], [])
        self.assertEqual(page["questions"]["answered"][0]["text"], "é meu aluguel")  # its call came along
        self.assertEqual(self.stored("SELECT status FROM correction_proposals ORDER BY id"), [("confirmed",), ("proposed",)])
        self.assertEqual(self.app.decide(7, waiting["id"], waiting["token"], False)["status"], "discarded")
        with closing(sqlite3.connect(self.app._path(7))) as c, self.assertRaises(sqlite3.DatabaseError):
            c.execute("DELETE FROM corrections")
        again = ui.App(self.tmp.name, "/nonexistent", self.dir)  # and on start
        self.addCleanup(lambda: [v.conn.close() for v in again.views.values()])
        self.assertEqual(again.page(7, None)["cut"], CUTS[3])

    def test_corrections_added_to_the_main_store_do_not_collide(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        with closing(sqlite3.connect(self.store)) as c:
            dec.add_correction(c, CUTS[2], "track", {"theme": "pets", "any": [{"words": ["petz"]}]}, None)
        self.cut(CUTS[3])
        page = self.app.page(7, None)
        self.assertEqual((page["cut"], len(page["questions"]["answered"]), len(page["requests"]["views"])), (CUTS[3], 1, 1))

    def test_a_snapshot_taken_before_the_new_month_is_brought_up_to_date(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        self.app.restore(7)
        self.cut(CUTS[3])
        self.assertEqual(self.app.page(7, None)["cut"], CUTS[3])
        self.app.restore(7, True)
        page = self.app.page(7, None)
        self.assertEqual((page["cut"], page["changes"], page["notice"]), (CUTS[3], 1, None))

    def test_a_rebuilt_main_store_is_said_not_guessed(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        shutil.rmtree(os.path.dirname(self.store))
        for c in CUTS[:4]:
            self.cut(c)
        self.main_store("UPDATE raw_responses SET sha256='0' WHERE id=1")
        page = self.app.page(7, None)
        self.assertEqual((page["cut"], page["changes"]), (CUTS[2], 1))
        self.assertIn("refeitos", page["notice"])
        self.app.restore(7)  # the person decides: the new data, with the old copy kept
        page = self.app.page(7, None)
        self.assertEqual((page["cut"], page["notice"], page["undo"]), (CUTS[3], None, True))


class Direction(Review):
    def test_money_in_cannot_become_an_expense_and_the_proposal_says_which_way(self):
        self.relabel("housing", direction="in")
        r = self.app.ask(7, CUTS[2], "o que recebi de " + OTHER + " é moradia")
        self.assertEqual(r["status"], "refused", r)
        self.assertIn("entr", r["reason"])
        self.relabel("other_income", direction="in")
        r = self.app.ask(7, CUTS[2], "o que recebi de " + OTHER + " é renda")
        self.assertIn("recebid", r["text"])
        self.relabel("housing")
        r = self.app.ask(7, CUTS[2], "o que mando para " + OTHER + " é moradia")
        self.assertIn("enviad", r["text"])

    def test_the_command_line_checks_it_too(self):
        with self.assertRaises(corrections.CorrectionError):
            corrections.correct(self.db(), corrections._ns(CUTS[-1], None, correct="reclassify", payee="ZORBLAT", direction="in", label="housing"))


class Chosen(Review):
    """The person named, or picked in "which one?", binds the reply."""

    def other(self, b):
        return [i["ref"] for i in b["refs"] if i["name"] not in b["request"] and i["direction"] == "out" and i["name"] != "no description"][0]

    def test_a_reply_about_someone_else_is_refused_for_every_operation(self):
        for make in (lambda b: {"op": "reclassify", "ref": self.other(b), "label": "services"},
                     lambda b: {"op": "spread", "ref": self.other(b), "months": 12},
                     lambda b: {"op": "track", "theme": "casa", "ref": self.other(b)},
                     lambda b: {"op": "track", "theme": "casa", "words": ["petz"]},
                     lambda b: {"op": "cancel", "refs": [self.other(b), self.other(b)], "amount": "333.00"},
                     lambda b: {"op": "view", "title": "x", "filter": {"direction": "out", "refs": [self.other(b)]}, "group_by": "month", "measure": "sum"},
                     lambda b: {"op": "view", "title": "x", "filter": {"direction": "out"}, "group_by": "month", "measure": "sum"}):
            self.claude.reply = make
            r = self.app.ask(7, CUTS[3], "o que mando para " + PERSON + " é serviço")
            self.assertEqual((r["status"], r.get("code")), ("refused", "invalid"), make(json.loads(self.claude.bodies[-1])))
            self.assertIn("pessoa", r["reason"])

    def test_any_key_of_the_person_named_is_accepted(self):
        for typ in ("PIX", "TED"):
            self.claude.reply = lambda b: {"op": "view", "title": "x", "filter": {"direction": "out", "refs": [
                i["ref"] for i in b["refs"] if i["name"] in b["request"] and i["type"] == typ]}, "group_by": "month", "measure": "sum"}
            self.assertEqual(self.app.ask(7, CUTS[3], "quanto mando para " + PERSON + " por mês")["status"], "proposed")

    def test_without_a_name_any_listed_ref_is_accepted(self):
        self.claude.reply = lambda b: {"op": "reclassify", "ref": [i["ref"] for i in b["refs"] if "zorblat" in i["name"].lower() and i["direction"] == "out"][0], "label": "services"}
        self.assertEqual(self.app.ask(7, CUTS[3], "zorblat é serviço")["status"], "proposed")


class Minor(Review):
    def test_spread_text_is_true_and_a_theme_opens_to_its_own_figure(self):
        tax = [e for e in self.view(CUTS[0]).rows if e["key"].endswith("tax-0")][0]
        self.claude.reply = lambda b: {"op": "spread", "ref": [i["ref"] for i in b["refs"] if "iptu" in i["name"].lower()][0], "months": 12}
        p = self.app.ask(7, CUTS[0], "distribua o iptu pelo ano")
        self.assertNotIn("total não muda", p["text"])
        self.assertIn("ainda não", p["text"])
        self.yes(p)
        self.claude.reply = {"op": "track", "theme": "impostos", "words": ["iptu"]}
        self.yes(self.app.ask(7, CUTS[0], "acompanhe impostos"))
        b = self.app.page(7, CUTS[2])["requests"]["views"][0]
        d = self.app.detail(7, CUTS[2], b["scope"], tax["month"])
        self.assertEqual(sum(m["cents"] for m in d["months"]), b["total"])
        self.assertEqual([g["value"] for g in b["groups"]], [m["cents"] for m in d["months"] if m["cents"]])


if __name__ == "__main__":
    unittest.main()

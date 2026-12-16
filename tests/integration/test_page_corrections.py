"""Findings of the first review of the page: one payee across payment types, names in labels, the filter shown, stale
proposals, new months, direction, and the person chosen. Synthetic export and fake model only."""

import json
import os
import shutil
import sqlite3
from contextlib import closing
from unittest import mock

import pytest

from cashflow.decide import corrections
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.ingest import ledger
from cashflow.paths import under
from cashflow.web import server as ui
from cashflow.web import ui_data as ud
from tests.helpers.second_person import OTHER, Review, export
from tests.helpers.world import CUTS, PERSON, acc, card


class TestOnePayee(Review):
    def test_one_question_per_payee_and_the_answer_holds_when_the_type_changes(self):
        before = [
            q
            for q in self.app.page(7, CUTS[3])["questions"]["open"]
            if q["person"] and q["dir"] == "out"
        ]
        refs = {ud.ref(jd.party_key(e["dkey"])) for e in self.paid(CUTS[3])}
        assert len([q for q in before if q["ref"] in refs]) == 1
        assert [q["rows"] for q in before if q["ref"] in refs] == [len(self.paid(CUTS[3]))]
        q = [q for q in self.app.page(7, CUTS[1])["questions"]["open"] if q["ref"] in refs][
            0
        ]  # only PIX so far
        self.app.answer(7, CUTS[1], q["ref"], "Moradia")
        for c in CUTS[1:]:
            assert {e["label"] for e in self.paid(c)} == {"housing"}, c
        assert {e["tx_type"] for e in self.paid(CUTS[-1])} == {"PIX", "TED"}
        a = self.app.page(7, CUTS[-1])["questions"]["answered"]
        assert [(x["rows"], x["cents"]) for x in a] == [
            (len(self.paid(CUTS[-1])), sum(e["cents"] for e in self.paid(CUTS[-1])))
        ]
        d = self.app.detail(7, CUTS[-1], a[0]["scope"], CUTS[-1][:7])
        assert len(d["rows"]) == 3

    def test_a_named_relabel_covers_every_type_unless_one_is_named(self):
        self.relabel("housing")
        p = self.app.ask(7, CUTS[3], "o que mando para " + PERSON + " é aluguel")
        assert (p["status"], p["rows_total"]) == ("proposed", len(self.paid(CUTS[3]))), p
        p = self.app.ask(7, CUTS[3], "os pix para " + PERSON + " são aluguel")
        assert p["rows_total"] == len([e for e in self.paid(CUTS[3]) if e["tx_type"] == "PIX"])
        assert "PIX" in p["text"]
        self.yes(p)
        assert {(e["tx_type"], e["label"]) for e in self.paid(CUTS[-1])} == {
            ("PIX", "housing"),
            ("TED", "transfer_person"),
        }

    def test_a_correction_stored_by_key_still_means_that_key(self):
        key = [e["dkey"] for e in self.paid(CUTS[3]) if e["tx_type"] == "PIX"][0]
        with closing(sqlite3.connect(self.app._path(7))) as c:
            dec.add_correction(
                c, CUTS[3], "reclassify", {"key": key, "label": "housing"}, "Moradia"
            )
        self.app.views.clear()
        assert {(e["tx_type"], e["label"]) for e in self.paid(CUTS[3])} == {
            ("PIX", "housing"),
            ("TED", "transfer_person"),
        }
        page = self.app.page(7, CUTS[3])["questions"]
        ted = {ud.ref(e["party"]) for e in self.paid(CUTS[3])}
        q = [q for q in page["open"] if q["ref"] in ted]
        assert [x["rows"] for x in q] == [2]
        self.app.answer(
            7, CUTS[3], q[0]["ref"], "Educação"
        )  # answers what was asked: the earlier answer stays
        assert {(e["tx_type"], e["label"]) for e in self.paid(CUTS[3])} == {
            ("PIX", "housing"),
            ("TED", "education"),
        }


class TestLabelNames(Review):
    def test_a_category_holding_a_name_is_not_offered_not_accepted_and_not_sent(self):
        ref = self.question(CUTS[2], person=True)["ref"]
        for name in ("Zulmirenka", OTHER.split()[0].title()):
            r = self.app.answer(7, CUTS[2], ref, "Aluguel " + name)
            assert (r["status"], r["create"]) == ("refused", None), r
            with pytest.raises(ud.Refused):
                self.app.answer(7, CUTS[2], ref, "Aluguel " + name, create=True)
            assert name.lower() not in "".join(self.claude.bodies).lower()

    def test_labels_the_person_made_go_to_the_model_as_opaque_refs(self):
        a, b = [
            q["ref"] for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["dir"] == "out"
        ][:2]
        self.app.answer(7, CUTS[2], a, "Aulas de violão", create=True)
        self.claude.reply = lambda body: {
            "op": "reclassify",
            "ref": "K1",
            "label": [c for c in body["categories"] if c[0] == "C"][0],
        }
        p = self.app.answer(7, CUTS[2], b, "também são aulas de violão")
        assert p["status"] == "proposed", p
        assert "viol" not in "".join(self.claude.bodies).lower()
        assert "Aulas de violão" in p["title"]
        self.yes(p)
        x = self.app.page(7, CUTS[2])["questions"]["answered"]
        assert {i["label"] for i in x} == {"Aulas de violão"}
        assert "aulas de violão" in x[0]["text"]  # shown as typed, not as the ref
        self.claude.reply = {
            "op": "view",
            "title": "Violão",
            "filter": {"direction": "out", "labels": ["C1"]},
            "group_by": "month",
            "measure": "sum",
        }
        p = self.app.ask(7, CUTS[2], "quanto gasto por mês com aulas de violão")
        assert "Aulas de violão" in p["block"]["filter"]
        assert "viol" not in self.claude.bodies[-1].lower()


class TestFilterShown(Review):
    def test_a_view_says_what_it_filters_even_if_the_title_says_otherwise(self):
        self.claude.reply = {
            "op": "view",
            "title": "Gastos acima de R$ 200 em 2026",
            "filter": {"direction": "out"},
            "group_by": "month",
            "measure": "sum",
        }
        p = self.app.ask(7, CUTS[2], "gastos acima de 200 em 2026")
        assert p["block"]["filter"] == "saídas; todas as categorias; qualquer valor; todos os meses"
        self.yes(p)
        assert self.app.page(7, CUTS[3])["requests"]["views"][0]["filter"] == p["block"]["filter"]
        self.claude.reply = {
            "op": "view",
            "title": "x",
            "filter": {
                "direction": "out",
                "labels": ["shopping", "health"],
                "words": ["zorblat"],
                "mcc": ["5411"],
                "type": "PIX",
                "min_amount": "10",
                "max_amount": "900.50",
                "from": "2026-01",
                "to": "2026-03",
            },
            "group_by": "payee",
            "measure": "count",
        }
        v = self.view(CUTS[2])
        p = corrections.view_params(json.loads(json.dumps(self.claude.reply)), {}, v.rows, set())
        t = ud.filter_pt(v, "view", p)
        for bit in (
            "Compras",
            "Saúde",
            "“zorblat”",
            "5411",
            "PIX",
            "R$ 10,00",
            "R$ 900,50",
            "janeiro de 2026",
            "março de 2026",
        ):
            assert bit in t

    def test_a_theme_says_its_words_and_codes(self):
        self.claude.reply = {
            "op": "track",
            "theme": "bicho",
            "words": ["petz", "racao"],
            "mcc": ["742"],
        }
        p = self.app.ask(7, CUTS[2], "acompanhe meus gastos com bicho")
        self.yes(p)
        for t in (
            p["block"]["filter"],
            self.app.page(7, CUTS[2])["requests"]["views"][0]["filter"],
        ):
            for bit in ("saídas", "“petz”", "“racao”", "742", "ou"):
                assert bit in t


class TestStale(Review):
    def test_a_change_since_the_proposal_shows_a_new_preview_and_applies_nothing(self):
        ref = [ud.ref(jd.party_key(e["dkey"])) for e in self.paid(CUTS[2])][0]
        self.relabel("housing")
        p = self.app.answer(7, CUTS[2], ref, "é meu aluguel")
        self.app.answer(7, CUTS[3], ref, "Educação")  # newer, and at a later month
        calls = len(self.claude.bodies)
        r = self.yes(p)
        assert (r["status"], r["changed"]) == ("proposed", True)
        assert "Educação" in r["replaces"]
        assert self.stored("SELECT COUNT(*) FROM corrections")[0][0] == 1
        with pytest.raises(ud.Refused):
            self.yes(p)  # the old preview can no longer be confirmed
        assert self.yes(r)["status"] == "confirmed"
        assert len(self.claude.bodies) == calls
        assert {e["month"]: e["label"] for e in self.paid(CUTS[3])} == dict(
            {c[:7]: "housing" for c in CUTS[:3]}, **{CUTS[3][:7]: "education"}
        )  # only what the preview listed moves

    def test_the_totals_confirmed_are_the_totals_shown(self):
        a, b = [
            q["ref"] for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["dir"] == "out"
        ][:2]
        self.claude.reply = lambda x: {"op": "reclassify", "ref": "K1", "label": "housing"}
        p = self.app.answer(7, CUTS[2], a, "é meu aluguel")
        self.app.answer(7, CUTS[2], b, "Moradia")
        r = self.yes(p)
        assert [x for x in p["lines"] if x["name"] == "Moradia"] != [
            x for x in r["lines"] if x["name"] == "Moradia"
        ]
        self.yes(r)
        got = sum(e["cents"] for e in self.view(CUTS[2]).rows if e["label"] == "housing")
        assert got == [x for x in r["lines"] if x["name"] == "Moradia"][0]["after"]

    def test_the_command_line_does_not_apply_a_stale_proposal_either(self):
        conn = self.db()
        self.claude.reply = {
            "op": "view",
            "title": "Gastos",
            "filter": {"direction": "out"},
            "group_by": "month",
            "measure": "sum",
        }
        p = corrections.propose(conn, CUTS[-1], "gastos por mês", self.claude)
        corrections.correct(
            conn, corrections._ns(CUTS[-1], None, correct="track", theme="pets", words="petz")
        )
        r = corrections.confirm(conn, p["id"])
        assert r["status"] == "changed"
        assert corrections.confirm(conn, p["id"])["status"] == "confirmed"


class TestNewMonths(Review):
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
        self.claude.reply = {
            "op": "view",
            "title": "Gastos",
            "filter": {"direction": "out"},
            "group_by": "month",
            "measure": "sum",
        }
        waiting = self.app.ask(7, CUTS[2], "gastos por mês")
        assert self.app.page(7, None)["cut"] == CUTS[2]
        self.cut(CUTS[3])  # adds its own decisions and model calls to the main store
        page = self.app.page(7, None)
        assert (page["cut"], page["notice"]) == (CUTS[3], None)
        assert {e["label"] for e in self.paid(CUTS[3])} == {"housing"}
        assert [x["cut"] for x in page["questions"]["answered"]] == [CUTS[1]]
        assert self.app.page(7, CUTS[0])["questions"]["answered"] == []
        assert page["questions"]["answered"][0]["text"] == "é meu aluguel"  # its call came along
        assert self.stored("SELECT status FROM correction_proposals ORDER BY id") == [
            ("confirmed",),
            ("proposed",),
        ]
        assert self.app.decide(7, waiting["id"], waiting["token"], False)["status"] == "discarded"
        with closing(sqlite3.connect(self.app._path(7))) as c, pytest.raises(sqlite3.DatabaseError):
            c.execute("DELETE FROM corrections")
        again = ui.App(under(self.tmp.name), "/nonexistent", self.dir)  # and on start
        self.addCleanup(lambda: [v.conn.close() for v in again.views.values()])
        assert again.page(7, None)["cut"] == CUTS[3]

    def test_corrections_added_to_the_main_store_do_not_collide(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        with closing(sqlite3.connect(self.store)) as c:
            dec.add_correction(
                c, CUTS[2], "track", {"theme": "pets", "any": [{"words": ["petz"]}]}, None
            )
        self.cut(CUTS[3])
        page = self.app.page(7, None)
        assert (
            page["cut"],
            len(page["questions"]["answered"]),
            len(page["requests"]["views"]),
        ) == (CUTS[3], 1, 1)

    def test_a_snapshot_taken_before_the_new_month_is_brought_up_to_date(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        self.app.restore(7)
        self.cut(CUTS[3])
        assert self.app.page(7, None)["cut"] == CUTS[3]
        self.app.restore(7, True)
        page = self.app.page(7, None)
        assert (page["cut"], page["changes"], page["notice"]) == (CUTS[3], 1, None)

    def test_a_rebuilt_main_store_is_said_not_guessed(self):
        ref = self.question(CUTS[1], person=True)["ref"]
        self.app.answer(7, CUTS[1], ref, "Moradia")
        shutil.rmtree(os.path.dirname(self.store))
        for c in CUTS[:4]:
            self.cut(c)
        self.main_store("UPDATE raw_responses SET sha256='0' WHERE id=1")
        page = self.app.page(7, None)
        assert (page["cut"], page["changes"]) == (CUTS[2], 1)
        assert "refeitos" in page["notice"]
        self.app.restore(7)  # the person decides: the new data, with the old copy kept
        page = self.app.page(7, None)
        assert (page["cut"], page["notice"], page["undo"]) == (CUTS[3], None, True)


class TestDirection(Review):
    def test_money_in_cannot_become_an_expense_and_the_proposal_says_which_way(self):
        self.relabel("housing", direction="in")
        r = self.app.ask(7, CUTS[2], "o que recebi de " + OTHER + " é moradia")
        assert r["status"] == "refused", r
        assert "entr" in r["reason"]
        self.relabel("other_income", direction="in")
        r = self.app.ask(7, CUTS[2], "o que recebi de " + OTHER + " é renda")
        assert "recebid" in r["text"]
        self.relabel("housing")
        r = self.app.ask(7, CUTS[2], "o que mando para " + OTHER + " é moradia")
        assert "enviad" in r["text"]

    def test_the_command_line_checks_it_too(self):
        with pytest.raises(corrections.CorrectionError):
            corrections.correct(
                self.db(),
                corrections._ns(
                    CUTS[-1],
                    None,
                    correct="reclassify",
                    payee="ZORBLAT",
                    direction="in",
                    label="housing",
                ),
            )


class TestChosen(Review):
    """The person named, or picked in "which one?", binds the reply."""

    def other(self, b):
        return [
            i["ref"]
            for i in b["refs"]
            if i["name"] not in b["request"]
            and i["direction"] == "out"
            and i["name"] != "no description"
        ][0]

    def test_a_reply_about_someone_else_is_refused_for_every_operation(self):
        for make in (
            lambda b: {"op": "reclassify", "ref": self.other(b), "label": "services"},
            lambda b: {"op": "spread", "ref": self.other(b), "months": 12},
            lambda b: {"op": "track", "theme": "casa", "ref": self.other(b)},
            lambda b: {"op": "track", "theme": "casa", "words": ["petz"]},
            lambda b: {"op": "cancel", "refs": [self.other(b), self.other(b)], "amount": "333.00"},
            lambda b: {
                "op": "view",
                "title": "x",
                "filter": {"direction": "out", "refs": [self.other(b)]},
                "group_by": "month",
                "measure": "sum",
            },
            lambda b: {
                "op": "view",
                "title": "x",
                "filter": {"direction": "out"},
                "group_by": "month",
                "measure": "sum",
            },
        ):
            self.claude.reply = make
            r = self.app.ask(7, CUTS[3], "o que mando para " + PERSON + " é serviço")
            assert (r["status"], r.get("code")) == ("refused", "invalid"), make(
                json.loads(self.claude.bodies[-1])
            )
            assert "pessoa" in r["reason"]

    def test_any_key_of_the_person_named_is_accepted(self):
        for typ in ("PIX", "TED"):
            self.claude.reply = lambda b, typ=typ: {
                "op": "view",
                "title": "x",
                "filter": {
                    "direction": "out",
                    "refs": [
                        i["ref"]
                        for i in b["refs"]
                        if i["name"] in b["request"] and i["type"] == typ
                    ],
                },
                "group_by": "month",
                "measure": "sum",
            }
            assert (
                self.app.ask(7, CUTS[3], "quanto mando para " + PERSON + " por mês")["status"]
                == "proposed"
            )

    def test_without_a_name_any_listed_ref_is_accepted(self):
        self.claude.reply = lambda b: {
            "op": "reclassify",
            "ref": [
                i["ref"]
                for i in b["refs"]
                if "zorblat" in i["name"].lower() and i["direction"] == "out"
            ][0],
            "label": "services",
        }
        assert self.app.ask(7, CUTS[3], "zorblat é serviço")["status"] == "proposed"


SHOP = "Pix enviado GNARL SOLUCOES LTDA"  # the fake model is unsure about this text, so only the shop's code settles it


def mixed():
    """Payees with rows a rule settles next to open ones: payroll and a PIX from one payer, one shop under two codes."""
    tx, cards = export()
    for n, c in enumerate(CUTS):
        tx.append(
            acc(
                "pay-%d" % n,
                c[:7] + "-28",
                "Folha " + OTHER,
                "5000.00",
                "FOLHA_PAGAMENTO",
                "CREDITO",
                "99911122233",
            )
        )
        cards += [
            card("gm-%d" % n, c[:7] + "-12", SHOP, "5411", "40.00"),
            card("gx-%d" % n, c[:7] + "-13", SHOP, "9999", "70.00"),
        ]
    return tx, cards


class TestScope(Review):
    """An answer covers what its question lists and later open rows; among the person's corrections the latest one wins."""

    def setUp(self):
        self.rows_of = mixed
        super().setUp()

    def labels(self, c):
        return {e["key"]: e["label"] for e in self.view(c).rows}

    def party(self, c, tid):
        return [e for e in self.view(c).rows if e["key"].endswith("|" + tid)][0]["party"]

    def of(self, c, party):
        return {
            e["key"].split("|")[-1]: e["label"] for e in self.view(c).rows if e["party"] == party
        }

    def test_every_question_moves_exactly_its_rows(self):
        for c in (CUTS[2], CUTS[4]):
            v = self.view(c)
            for k, g in sum(ud.asks(v), []):
                before, last = self.labels(c), self.labels(CUTS[-1])
                self.app.answer(
                    7, c, ud.ref(k), "Outras receitas" if g[0]["direction"] == "in" else "Moradia"
                )
                after = self.labels(c)
                assert {x for x in after if after[x] != before[x]} == {e["key"] for e in g}
                end = self.labels(CUTS[-1])
                assert all(last[x] in ud.OPEN for x in end if end[x] != last[x])
            self.app.restore(7)

    def test_settled_rows_of_the_payee_stay_now_and_later_and_the_page_says_so(self):
        for tid, name, want in (
            ("sal-2", "Outras receitas", {"sal": "other_income", "pay": "salary"}),
            ("gx-2", "Compras", {"gx": "shopping", "gm": "groceries"}),
        ):
            k = self.party(CUTS[2], tid)
            q = [
                q for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["ref"] == ud.ref(k)
            ][0]
            assert (q["rows"], "Outras 3 transações" in q["settled"]) == (3, True)
            assert self.app.answer(7, CUTS[2], q["ref"], name)["status"] == "applied"
            a = self.app.page(7, CUTS[2])["questions"]["answered"][0]
            assert (a["rows"], a["cents"]) == (q["rows"], q["cents"])
            d = self.app.detail(7, CUTS[2], a["scope"], CUTS[2][:7])
            assert sum(m["cents"] for m in d["months"]) == q["cents"]
            for c in CUTS[2:]:
                assert {x: lab for x, lab in self.of(c, k).items()} == {
                    "%s-%d" % (t, n): lab
                    for t, lab in want.items()
                    for n in range(CUTS.index(c) + 1)
                }
            self.app.answer(
                7, CUTS[3], a["ref"], "Outras receitas" if tid[:3] == "sal" else "Saúde"
            )  # changing it is no wider
            assert {lab for x, lab in self.of(CUTS[4], k).items() if x[:2] in ("pa", "gm")} == {
                want.get("pay") or want["gm"]
            }

    def test_a_settled_row_moves_only_through_a_proposal_that_says_so(self):
        self.relabel("other_income", direction="in")
        p = self.app.ask(7, CUTS[2], "o que recebi de " + OTHER + " é renda extra")
        assert p["rows_total"] == 6
        assert "3 transações já tinham categoria" in p["moves"]
        assert "Salário" in p["moves"]
        assert "R$\u00a015.000,00" in p["moves"]
        self.yes(p)
        assert set(self.of(CUTS[4], self.party(CUTS[4], "pay-0")).values()) == {"other_income"}

    def limited(self, c, name="education"):
        self.relabel(name, min_amount="1000")
        p = self.app.ask(7, c, "o que mando para " + PERSON + " a partir de 1000 é educação")
        self.yes(p)
        return p

    def test_amount_limited_then_the_payee_then_later_rows(self):
        k = self.party(CUTS[2], "rent-0")
        self.limited(CUTS[2])
        q = [q for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["ref"] == ud.ref(k)][0]
        assert q["rows"] == 4  # three gifts and the transfer by another means
        self.app.answer(7, CUTS[2], q["ref"], "Moradia")  # only the rows listed
        for c in CUTS[2:]:
            for x, lab in self.of(c, k).items():
                assert lab == ("education" if x.startswith("rent") else "housing"), x
        self.relabel("services")
        p = self.app.ask(7, CUTS[2], "o que mando para " + PERSON + " é serviço")
        assert p["rows_total"] == 7
        assert "Educação" in p["replaces"]
        assert "Moradia" in p["replaces"]
        self.yes(p)
        for c in CUTS[2:]:
            assert set(self.of(c, k).values()) == {
                "services"
            }  # the whole payee, as the proposal said
        assert [a["rows"] for a in self.app.page(7, CUTS[2])["questions"]["answered"]] == [7]

    def test_the_payee_then_amount_limited_then_later_rows(self):
        k = self.party(CUTS[2], "rent-0")
        self.app.answer(7, CUTS[2], ud.ref(k), "Moradia")
        p = self.limited(CUTS[3])
        assert p["rows_total"] == 4
        assert "Moradia" in p["replaces"]
        for x, lab in self.of(CUTS[4], k).items():
            assert lab == ("education" if x.startswith("rent") else "housing"), x
        assert set(self.of(CUTS[2], k).values()) == {"housing"}
        a = [
            a for a in self.app.page(7, CUTS[4])["questions"]["answered"] if a["label"] == "Moradia"
        ][0]
        self.app.answer(7, CUTS[4], a["ref"], "Saúde")  # changing one answer leaves the other alone
        for x, lab in self.of(CUTS[4], k).items():
            assert lab == ("education" if x.startswith("rent") else "health"), x

    def settle(self, dkeys, label="restaurants"):
        """A later model run on the main store: decisions about these payees, dated at the first month, as a replay writes them."""
        with closing(sqlite3.connect(self.store)) as c:
            for k in sorted(dkeys):
                cur = dec.active(c, k, CUTS[4])
                dec.record(
                    c,
                    k,
                    label,
                    "high",
                    "late model run",
                    [],
                    "claude-haiku-5-5",
                    CUTS[0],
                    cur and cur["id"],
                )
            c.commit()

    def test_an_answer_outlives_a_later_model_run(self):
        k = self.party(CUTS[2], "gx-2")
        self.app.answer(7, CUTS[2], ud.ref(k), "Saúde")
        self.settle({e["dkey"] for e in self.view(CUTS[2]).rows if e["key"].endswith("|gx-2")})
        for c in CUTS[2:]:
            assert {x: lab for x, lab in self.of(c, k).items() if x[:2] == "gx"} == dict(
                [("gx-%d" % n, "health") for n in range(3)]
                + [("gx-%d" % n, "restaurants") for n in range(3, CUTS.index(c) + 1)]
            )
        assert [a["rows"] for a in self.app.page(7, CUTS[4])["questions"]["answered"]] == [3]

    def test_an_answer_stored_before_it_kept_its_rows_outlives_it_too(self):
        k = self.party(CUTS[2], "gx-2")
        self.app.answer(7, CUTS[2], ud.ref(k), "Saúde")
        path = self.app._path(7)
        with closing(sqlite3.connect(path)) as c:  # as the previous version stored it
            p = json.loads(c.execute("SELECT params FROM corrections").fetchone()[0])
            p.pop("rows", None)
            for (name,) in c.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='corrections'"
            ).fetchall():
                c.execute("DROP TRIGGER " + name)
            c.execute("DELETE FROM corrections")
            dec.add_correction(c, CUTS[2], "reclassify", p, "Saúde")
        self.app._drop(7)
        assert {lab for x, lab in self.of(CUTS[4], k).items() if x[:2] == "gx"} == {"health"}
        self.settle({e["dkey"] for e in self.view(CUTS[2]).rows if e["key"].endswith("|gx-2")})
        assert [lab for x, lab in sorted(self.of(CUTS[4], k).items()) if x[:2] == "gx"] == [
            "health"
        ] * 3 + ["restaurants"] * 2

    def test_an_answer_given_at_an_earlier_month_moves_only_the_rows_it_listed(self):
        k = self.party(CUTS[3], "gx-3")
        self.app.answer(7, CUTS[3], ud.ref(k), "Compras")
        q = [q for q in self.app.page(7, CUTS[1])["questions"]["open"] if q["ref"] == ud.ref(k)][0]
        assert q["rows"] == 2
        self.app.answer(7, CUTS[1], q["ref"], "Saúde")
        for c in CUTS[3:]:
            assert [lab for x, lab in sorted(self.of(c, k).items()) if x[:2] == "gx"] == [
                "health"
            ] * 2 + ["shopping"] * (CUTS.index(c) - 1)

    def test_an_answer_follows_a_row_whose_number_changes(self):
        k = self.party(CUTS[2], "gx-2")
        self.app.answer(7, CUTS[2], ud.ref(k), "Saúde")
        with closing(sqlite3.connect(self.app._path(7))) as store:
            for late in ("", "restaurants"):
                ws = ud.as_of(store, CUTS[2])
                ledger.build(ws, CUTS[2])
                old, dkey = next(
                    (e["key"], e["dkey"]) for e in jd.counted_rows(ws) if e["key"].endswith("|gx-2")
                )
                ws.execute("UPDATE ledger_entries SET key='card|K|posted' WHERE key=?", (old,))
                ws.execute(
                    "INSERT INTO ledger_links VALUES ('duplicate_cross_id', ?, 'card|K|posted', 0, 0)",
                    (old,),
                )
                if late:
                    dec.record(
                        ws,
                        dkey,
                        late,
                        "high",
                        "late model run",
                        [],
                        "claude-haiku-5-5",
                        CUTS[0],
                        dec.active(ws, dkey, CUTS[2])["id"],
                    )
                assert {e["key"]: e["label"] for e in jd.resolve(ws, CUTS[2], None)}[
                    "card|K|posted"
                ] == "health"
                ws.close()

    def test_a_question_spread_takes_the_listed_rows_only(self):
        k = self.party(CUTS[2], "gx-2")
        self.claude.reply = {"op": "spread", "ref": "K1", "months": 2}
        p = self.app.answer(7, CUTS[2], ud.ref(k), "divida em dois meses")
        assert p["rows_total"] == 3

    def test_corrections_that_move_number_keep_pointing_at_each_other(self):
        k = self.party(CUTS[2], "rent-0")
        self.app.answer(7, CUTS[2], ud.ref(k), "Moradia")
        a = self.app.page(7, CUTS[2])["questions"]["answered"][0]
        self.app.answer(7, CUTS[2], a["ref"], "Saúde")
        with closing(sqlite3.connect(self.store)) as c:
            dec.add_correction(
                c, CUTS[4], "track", {"theme": "pets", "any": [{"words": ["petz"]}]}, None
            )
        assert self.app.page(7, CUTS[4])["changes"] == 2
        assert self.stored("SELECT id FROM corrections") == [(1,), (2,), (3,)]
        assert set(self.of(CUTS[4], k).values()) == {"health"}


class TestRound2(Review):
    def test_the_count_and_the_undo_ignore_what_came_with_the_main_store(self):
        with closing(sqlite3.connect(self.store)) as c:
            dec.add_correction(
                c, CUTS[4], "track", {"theme": "pets", "any": [{"words": ["petz"]}]}, None
            )
        assert self.app.page(7, None)["changes"] == 0
        self.app.answer(7, None, self.question(CUTS[4], person=True)["ref"], "Moradia")
        assert self.app.page(7, None)["changes"] == 1
        self.app.restore(7)
        page = self.app.page(7, None)
        assert (page["changes"], page["undo"]) == (0, True)
        self.app.restore(7, True)
        assert self.app.page(7, None)["changes"] == 1

    def test_undo_keeps_the_record_of_calls_made_since_the_reset(self):
        self.app.answer(7, CUTS[4], self.question(CUTS[4], person=True)["ref"], "Moradia")
        self.app.restore(7)
        self.app.page(7, None)
        calls = self.stored("SELECT COUNT(*) FROM llm_calls")[0][0]
        self.claude.reply = {
            "op": "view",
            "title": "Gastos",
            "filter": {"direction": "out"},
            "group_by": "month",
            "measure": "sum",
        }
        self.app.ask(7, CUTS[4], "gastos por mês")
        self.app.restore(7, True)
        assert self.stored("SELECT COUNT(*) FROM llm_calls")[0][0] == calls + 1
        assert self.stored("SELECT status FROM correction_proposals") == [("discarded",)]
        assert self.app.page(7, CUTS[4])["requests"]["calls"] == 1

    def test_a_theme_about_someone_named_holds_only_their_rows(self):
        self.claude.reply = lambda b: {
            "op": "track",
            "theme": "casa",
            "words": ["zorblat"],
            "mcc": ["5411"],
            "ref": [
                i["ref"] for i in b["refs"] if i["name"] in b["request"] and i["direction"] == "out"
            ][0],
        }
        p = self.app.ask(7, CUTS[3], "acompanhe o que mando para " + PERSON)
        assert "zorblat" not in p["block"]["filter"]
        assert p["rows"]
        assert {r["name"] for r in p["rows"]} == {p["rows"][0]["name"]}

    def test_an_odd_word_of_a_category_is_masked_in_requests_at_any_month(self):
        ref = [q for q in self.app.page(7, CUTS[3])["questions"]["open"] if q["dir"] == "out"][0][
            "ref"
        ]
        with mock.patch.object(ud, "has_name", lambda v, t: False):
            self.app.answer(7, CUTS[3], ref, "aluguel da vroomka", create=True)
        self.claude.reply = {
            "op": "view",
            "title": "Gastos",
            "filter": {"direction": "out"},
            "group_by": "month",
            "measure": "sum",
        }
        for c in (CUTS[1], CUTS[4]):
            self.app.ask(7, c, "gastos com vroomka por mês")
            assert "vroomka" not in self.claude.bodies[-1].lower()


class TestMinor(Review):
    def test_spread_text_is_true_and_a_theme_opens_to_its_own_figure(self):
        tax = [e for e in self.view(CUTS[0]).rows if e["key"].endswith("tax-0")][0]
        self.claude.reply = lambda b: {
            "op": "spread",
            "ref": [i["ref"] for i in b["refs"] if "iptu" in i["name"].lower()][0],
            "months": 12,
        }
        p = self.app.ask(7, CUTS[0], "distribua o iptu pelo ano")
        assert "total não muda" not in p["text"]
        assert "ainda não" in p["text"]
        self.yes(p)
        self.claude.reply = {"op": "track", "theme": "impostos", "words": ["iptu"]}
        self.yes(self.app.ask(7, CUTS[0], "acompanhe impostos"))
        b = self.app.page(7, CUTS[2])["requests"]["views"][0]
        d = self.app.detail(7, CUTS[2], b["scope"], tax["month"])
        assert sum(m["cents"] for m in d["months"]) == b["total"]
        assert [g["value"] for g in b["groups"]] == [m["cents"] for m in d["months"] if m["cents"]]

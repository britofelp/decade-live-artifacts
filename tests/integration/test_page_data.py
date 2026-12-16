"""Web UI: page data equals analyse(), names stay masked, an answer holds in later months and is absent in earlier ones,
the main store is never written, and the server refuses a foreign Host or Origin. Synthetic export and fake model only."""

import http.client
import json
import sqlite3
import threading
import unittest
from contextlib import closing
from decimal import Decimal
from unittest import mock

import pytest

from cashflow.decide import judgment as jd
from cashflow.paths import under
from cashflow.web import server as ui
from cashflow.web import ui_data as ud
from tests.helpers.page_world import Asker, Ui
from tests.helpers.world import CNPJ, CPF, CUTS, MEI, PERSON


class TestData(Ui):
    def test_totals_match_the_analysis_at_every_cut(self):
        for c in CUTS:
            an, p = self.analysis(c), self.app.page(7, c)
            for k, name in (("in", "inflow"), ("out", "outflow")):
                want = int(Decimal(an["totals"][name + "_without_internal_moves"]) * 100)
                assert p["totals"][k] == want
                assert sum(m[k] for m in p["monthly"]["months"]) == want
            for m in p["monthly"]["months"]:
                assert m["fix"] + m["var"] + m["one"] == m["out"]
            ext = sum(r["cents"] for r in an["rows"] if r["label"] not in jd.INTERNAL)
            opened = sum(r["cents"] for r in an["rows"] if r["label"] in ud.OPEN)
            assert p["unexplained"]["both"] == pytest.approx(opened / ext)

    def test_every_figure_opens_to_rows_that_add_up_and_trace(self):
        c = CUTS[-1]
        p = self.app.page(7, c)
        scopes = ["in", "out", "net", "fix", "var", "one", "open"] + [
            i["scope"]
            for i in p["recurring"]["items"] + p["subscriptions"]["items"] + p["questions"]["open"]
        ]
        for s in scopes:
            for m in p["months"]:
                d = self.app.detail(7, c, s, m)
                assert sum(r["cents"] for r in d["rows"]) == d["cents"], s
        for r in self.app.detail(7, c, "out", p["months"][0])["rows"]:
            t = self.app.trace(7, c, r["ref"])
            assert t["decisions"] and t["raw"]["id"]
        with pytest.raises(KeyError):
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
        assert "Pessoa A" in text
        for secret in PERSON.split() + MEI.split() + [CPF, CNPJ]:
            assert secret.lower() not in text.lower()
        for e in self.app.views[(7, CUTS[-1])].rows:
            assert e["dkey"] not in text

    def test_a_month_with_missing_days_is_marked_and_left_out_of_averages(self):
        v = self.app.page(7, CUTS[-1]) and self.app.views[(7, CUTS[-1])]
        assert set(v.partial).isdisjoint(v.complete)
        assert sorted(set(v.partial) | set(v.complete)) == v.months

    def test_missing_run_says_which_command(self):
        with pytest.raises(ui.Missing) as e:
            ui.App(under(self.tmp.name), "/nonexistent")._store(1)
        assert "cashflow --user 1 --all-cuts" in e.value.args[1]

    def test_without_the_export_nothing_is_shown(self):
        with pytest.raises(ui.Missing):
            ui.App(under(self.tmp.name), "/nonexistent").page(7, None)


class TestAnswers(Ui):
    def test_answer_holds_later_is_absent_earlier_and_never_touches_the_main_store(self):
        q = self.question(CUTS[2], person=True)
        r = self.app.answer(7, CUTS[2], q["ref"], "Aluguel da casa", create=True)
        assert r["new"]
        assert r["after"] < r["before"]
        assert len(r["page"]["questions"]["answered"]) == 1
        self.app.page(7, CUTS[-1])
        key = [
            e["dkey"]
            for e in self.app.views[(7, CUTS[-1])].rows
            if ud.ref(jd.party_key(e["dkey"])) == q["ref"]
        ][0]
        for c in CUTS[2:]:
            p = self.app.page(7, c)
            rows = [e for e in self.app.views[(7, c)].rows if e["dkey"] == key]
            assert rows and all(
                e["label"] == "aluguel_da_casa" and e["source"] == "user" for e in rows
            )
            a = p["questions"]["answered"][0]
            assert (a["label"], a["text"], a["cut"]) == (
                "Aluguel da casa",
                "Aluguel da casa",
                CUTS[2],
            )
        assert len(rows) > q["rows"]  # rows that arrived after the answer
        early = self.app.page(7, CUTS[1])["questions"]
        assert (early["answered"], early["later"]) == ([], 1)
        assert self.sha() == self.before
        assert len(self.prompts) == self.asked  # no model call

    def test_the_last_answer_wins_on_its_rows_even_if_given_at_an_earlier_month(self):
        ref = self.question(CUTS[2], person=True)["ref"]
        self.app.answer(7, CUTS[3], ref, "Aluguel", create=True)
        self.app.answer(7, CUTS[2], ref, "Moradia")
        a = self.app.page(7, CUTS[-1])["questions"]["answered"]
        assert {x["label"]: x["rows"] for x in a} == {
            "Moradia": 6,
            "Aluguel": 4,
        }  # the later rows were never listed
        rent = [x for x in a if x["label"] == "Moradia"][0]
        trace = self.app.trace(
            7, CUTS[-1], self.app.detail(7, CUTS[-1], rent["scope"], CUTS[2][:7])["rows"][0]["ref"]
        )
        assert (trace["decisions"][-1]["by"], trace["decisions"][-1]["text"]) == ("you", "Moradia")

    def test_rows_without_a_payee_are_answered_one_by_one(self):
        q = [x for x in self.app.page(7, CUTS[-1])["questions"]["open"] if x["generic"]][0]
        r = self.app.answer(7, CUTS[-1], q["ref"], "Saúde" if q["dir"] == "out" else "Salário")
        assert r["page"]["questions"]["answered"][0]["only_rows"]

    def test_refusals_say_why_and_store_nothing(self):
        ref = [q for q in self.app.page(7, CUTS[-1])["questions"]["open"] if q["dir"] == "out"][0][
            "ref"
        ]
        for text, why in (
            ("", "Escreva"),
            ("Salário", "não combina"),
            ("unknown", "não diz"),
            ("x" * 1001, "longa"),
            ("pago a " + CPF, "documento"),
        ):
            with pytest.raises(ud.Refused) as e:
                self.app.answer(7, CUTS[-1], ref, text)
            assert why in str(e.value)
        assert self.app.page(7, CUTS[-1])["questions"]["answered"] == []

    def test_reset_drops_the_answers(self):
        self.app.answer(7, CUTS[-1], self.question(CUTS[-1], person=True)["ref"], "Moradia")
        self.app.reset()
        assert self.app.page(7, CUTS[-1])["questions"]["answered"] == []

    def test_back_to_the_original_keeps_a_snapshot_that_can_be_undone(self):
        c = CUTS[-1]
        first = self.app.page(7, c)
        assert (first["changes"], first["undo"]) == (0, False)
        for undo in (False, True):
            with pytest.raises(ud.Refused):
                self.app.restore(7, undo)
        self.app.answer(7, c, self.question(c, person=True)["ref"], "Moradia")
        changed = self.app.page(7, c)
        assert changed["changes"] == 1
        self.app.restore(7)
        back = self.app.page(7, c)
        assert back.pop("undo")
        assert back == {k: v for k, v in first.items() if k != "undo"}
        self.app.restore(7, True)
        assert self.app.page(7, c) == changed
        assert self.sha() == self.before

    def test_a_second_reset_never_overwrites_the_first_snapshot(self):
        c = CUTS[-1]
        for name in ("Moradia", "Serviços"):
            self.app.answer(7, c, self.question(c, person=True)["ref"], name)
            if name == "Serviços":
                with pytest.raises(ud.Refused):
                    self.app.restore(7, True)  # there are new changes: undo would drop them
            self.app.restore(7)
        kept = []
        for p in self.app._snapshots(7):
            with closing(sqlite3.connect(p)) as s:
                kept.append(s.execute("SELECT text FROM corrections").fetchall())
        assert kept == [[("Moradia",)], [("Serviços",)]]


class TestRequests(Ui):
    """Free text on the page: the correction box and the answers to open questions."""

    def setUp(self):
        super().setUp()
        self.claude = self.app.client = Asker()
        self.app.model = "fake"

    def stored(self, sql):
        with closing(sqlite3.connect(self.app._path(7))) as c:
            return c.execute(sql).fetchall()

    def rows(self, cut, ref):
        self.app.page(7, cut)
        return [e for e in self.app.views[(7, cut)].rows if ud.ref(jd.party_key(e["dkey"])) == ref]

    def yes(self, p):
        return self.app.decide(7, p["id"], p["token"], True)

    def label(self, name, **more):
        self.claude.reply = lambda b: dict(
            {"op": "reclassify", "ref": b["refs"][0]["ref"], "label": name}, **more
        )

    def named(self, name="housing"):
        """A reply about the person the request names, found in the list by pseudonym."""

        def reply(b):
            who = [
                i for i in b["refs"] if i["name"].startswith("Person") and i["name"] in b["request"]
            ]
            return {"op": "reclassify", "ref": who[0]["ref"], "label": name}

        self.claude.reply = reply

    VIEW = {
        "op": "view",
        "title": "Gastos por mês",
        "filter": {"direction": "out"},
        "group_by": "month",
        "measure": "sum",
    }

    def test_a_sentence_is_a_proposal_about_that_payee_only(self):
        q = self.question(CUTS[2], person=True)
        self.label("housing")
        p = self.app.answer(7, CUTS[2], q["ref"], "é meu aluguel")
        assert (p["status"], p["cut"], p["new"]) == ("proposed", CUTS[2], False)
        assert len(json.loads(self.claude.bodies[0])["refs"]) == 1  # the model can name nobody else
        assert self.app.page(7, CUTS[2])["questions"]["answered"] == []  # nothing before confirming
        self.yes(p)
        for c in CUTS[2:]:
            mine = self.rows(c, q["ref"])
            assert mine and all(e["label"] == "housing" for e in mine)
            assert {
                ud.ref(jd.party_key(e["dkey"]))
                for e in self.app.views[(7, c)].rows
                if e["source"] == "user"
            } == {q["ref"]}
            assert self.app.page(7, c)["questions"]["answered"][0]["text"] == "é meu aluguel"
        assert all(e["source"] != "user" for e in self.rows(CUTS[1], q["ref"]))
        assert len(self.claude.bodies) == 1
        assert self.sha() == self.before

    def test_an_answer_that_names_someone_else_still_lands_on_the_question(self):
        q = [
            q
            for q in self.app.page(7, CUTS[2])["questions"]["open"]
            if not q["person"] and not q["generic"]
        ][0]
        ref, of = (
            q["ref"],
            lambda e: "review:" + e["dkey"] if q.get("review") else jd.party_key(e["dkey"]),
        )
        self.label("obra_da_casa")
        p = self.app.answer(7, CUTS[2], ref, "paguei para " + PERSON + ", é aluguel")
        if p["status"] == "which_one":
            p = self.app.answer(
                7,
                CUTS[2],
                ref,
                "paguei para " + PERSON + ", é aluguel",
                choices=[p["candidates"][0]["choice"]],
            )
        assert p["status"] == "proposed", p
        for w in PERSON.split():
            assert w.lower() not in self.claude.bodies[0].lower()
        self.yes(p)
        self.app.page(7, CUTS[2])
        assert {
            ud.ref(of(e)) for e in self.app.views[(7, CUTS[2])].rows if e["source"] == "user"
        } == {ref}

    def test_replies_that_do_not_answer_the_question_are_refused_and_kept_on_record(self):
        ref = self.question(CUTS[2], person=True)["ref"]
        for reply in (
            self.VIEW,
            {"op": "reclassify", "ref": "K9", "label": "housing"},
            {"op": "refuse", "reason": "não entendi"},
            {"op": "reclassify", "ref": "K1", "label": "transfer_person"},
        ):
            self.claude.reply = reply
            r = self.app.answer(7, CUTS[2], ref, "sei lá o que é")
            assert r["status"] == "refused", reply
        assert (
            self.stored("SELECT status, cut FROM correction_proposals")
            == [("refused", CUTS[2])] * 4
        )
        assert (
            self.stored(
                "SELECT COUNT(*), SUM(cost_usd) FROM llm_calls WHERE model_id='fake' AND fields_sent LIKE '%request%'"
            )[0][0]
            == 4
        )
        assert self.stored("SELECT COUNT(*) FROM corrections")[0][0] == 0

    def test_category_names_apply_at_once_without_a_call(self):
        a, b = [
            q["ref"] for q in self.app.page(7, CUTS[2])["questions"]["open"] if q["dir"] == "out"
        ][:2]
        assert (
            self.app.answer(7, CUTS[2], a, "Aulas de violão", create=True)["label"]
            == "Aulas de violão"
        )
        r = self.app.answer(7, CUTS[2], b, "aulas de violao")  # a name the person created before
        assert (r["status"], r["label"], r["new"]) == ("applied", "Aulas de violão", False)
        assert self.app.answer(7, CUTS[2], b, "moradia")["status"] == "applied"
        assert self.claude.bodies == []

    def test_without_a_model_a_sentence_creates_nothing_but_the_name_is_offered(self):
        self.app.client, self.app.model = None, "none"
        ref = self.question(CUTS[2], person=True)["ref"]
        r = self.app.answer(7, CUTS[2], ref, "é meu aluguel")
        assert (r["status"], r["code"], r["create"]) == ("refused", "no_model", "é meu aluguel")
        assert "--model claude" in r["reason"]
        assert self.app.answer(7, CUTS[2], ref, "pago todo dia 5 desde 2024")["create"] is None
        assert self.stored("SELECT COUNT(*) FROM corrections")[0][0] == 0
        assert (
            self.app.answer(7, CUTS[2], ref, r["create"], create=True)["label"] == "É meu aluguel"
        )
        with pytest.raises(ud.Refused):
            self.app.answer(
                7, CUTS[2], ref, PERSON.split()[0], create=True
            )  # a person's name is not a category
        assert self.app.ask(7, CUTS[2], "gasto por mês")["code"] == "no_model"

    def test_a_named_correction_never_stores_or_shows_the_name_it_was_sent_without(self):
        self.named()
        text = "os pix para " + PERSON + " são meu aluguel"
        p = self.app.ask(7, CUTS[2], text)
        assert p["status"] == "proposed", p
        self.yes(p)
        page = self.app.page(7, CUTS[-1])
        prompts = self.stored("SELECT prompt FROM llm_calls WHERE fields_sent LIKE '%request%'")
        seen = json.dumps([p, page, prompts, self.claude.bodies], ensure_ascii=False).lower()
        assert len(prompts) == 1
        for w in PERSON.split() + [CPF]:
            assert w.lower() not in seen
        assert "Pessoa" in page["questions"]["answered"][0]["text"]

    def test_a_change_for_a_name_that_matches_nobody_is_refused_and_the_name_is_not_sent(self):
        r = self.app.ask(7, CUTS[2], "os pix para Zulmirenka Xpto são aluguel")
        assert (r["status"], r["code"]) == ("refused", "no_match")
        assert "zulmirenka" not in json.dumps(self.claude.bodies).lower()
        assert self.app.page(7, None)["changes"] == 0

    def test_every_which_one_question_is_asked_then_proposed(self):
        def one(n):
            return {
                "choice": "Person " + n,
                "name": "Person " + n,
                "rows": 2,
                "total_in": "0.00",
                "total_out": "5.00",
                "last_date": "2026-03-02",
                "direction": "out",
                "total": "5.00",
            }

        real, seen = ud.corrections.propose, []

        def propose(
            conn,
            cut,
            text,
            client,
            choices=(),
            about=None,
            labels=(),
            questions=False,
            turns=(),
            **kw,
        ):
            seen.append(list(choices))
            if len(choices) < 2:
                return {
                    "status": "which_one",
                    "question": "",
                    "mention": "ana",
                    "nth": len(choices) + 1,
                    "candidates": [one("A"), one("B")],
                    "calls": 0,
                }
            return real(conn, cut, "gastos por mês", client)

        self.claude.reply = self.VIEW
        with mock.patch.object(ud.corrections, "propose", propose):
            picked, r = [], self.app.ask(7, CUTS[2], "ana e ana")
            while r["status"] == "which_one":
                assert [c["name"] for c in r["candidates"]] == ["Pessoa A", "Pessoa B"]
                picked.append(r["candidates"][len(picked)]["choice"])
                r = self.app.ask(7, CUTS[2], "ana e ana", picked)
        assert (r["status"], seen) == ("proposed", [[], ["Person A"], ["Person A", "Person B"]])

    def test_a_view_is_rerun_in_later_months_survives_a_restart_and_is_absent_earlier(self):
        self.claude.reply = self.VIEW
        before = self.app.page(7, CUTS[2])["totals"]
        p = self.app.ask(7, CUTS[2], "quanto gastei por mês")
        assert all(x["before"] == x["after"] for x in p["lines"])
        self.yes(p)
        again = ui.App(under(self.tmp.name), "/nonexistent", self.dir)  # restarted, model off
        self.addCleanup(lambda: [v.conn.close() for v in again.views.values()])
        assert again.page(7, CUTS[2])["totals"] == before
        for c in CUTS[2:]:
            page = again.page(7, c)
            v = page["requests"]["views"][0]
            assert (v["title"], v["text"], v["total"]) == (
                "Gastos por mês",
                "quanto gastei por mês",
                page["totals"]["out"],
            )
            assert len(v["groups"]) == len(page["months"])
            for m in page["months"]:
                d = again.detail(7, c, v["scope"], m)
                assert sum(x["cents"] for x in d["rows"]) == d["cents"]
            assert sum(x["cents"] for x in d["months"]) == v["total"]
        early = again.page(7, CUTS[1])["requests"]
        assert early.pop("examples")
        assert early == {"others": [], "views": [], "calls": 0, "usd": 0, "reused": 0}
        assert len(self.claude.bodies) == 1

    def test_confirm_after_switching_month_lands_where_it_was_asked(self):
        ref = self.question(CUTS[2], person=True)["ref"]
        self.label("housing")
        p = self.app.answer(7, CUTS[2], ref, "é meu aluguel")
        self.app.page(7, CUTS[-1])
        self.app.page(7, CUTS[0])
        assert self.yes(p)["cut"] == CUTS[2]
        assert self.stored("SELECT cut FROM corrections") == [(CUTS[2],)]
        assert all(e["source"] != "user" for e in self.rows(CUTS[1], ref))

    def test_a_proposal_is_confirmed_once_and_only_by_its_own_person(self):
        self.claude.reply = self.VIEW
        p = self.app.ask(7, CUTS[2], "quanto gastei por mês")
        with pytest.raises(ud.Refused):
            self.app.decide(7, p["id"], "x" * 12, True)
        self.yes(p)
        with pytest.raises(ud.Refused):
            self.yes(p)
        q = self.app.ask(7, CUTS[2], "quanto gastei por mês")
        self.app.decide(7, q["id"], q["token"], False)
        with pytest.raises(ud.Refused):
            self.yes(q)
        assert self.stored("SELECT status FROM correction_proposals") == [
            ("confirmed",),
            ("discarded",),
        ]
        assert self.stored("SELECT COUNT(*) FROM corrections")[0][0] == 1

    def test_a_second_submit_waits_for_the_first_and_the_page_still_answers(self):
        self.claude.reply, self.claude.hold, got = self.VIEW, threading.Event(), []
        t = threading.Thread(
            target=lambda: got.append(self.app.ask(7, CUTS[2], "quanto gastei por mês"))
        )
        t.start()
        assert self.claude.asked.wait(20)
        assert self.app.ask(7, CUTS[2], "quanto gastei por mês")["code"] == "busy"
        assert self.app.page(7, CUTS[0])["cut"] == CUTS[0]
        self.claude.hold.set()
        t.join(20)
        assert (got[0]["status"], len(self.claude.bodies)) == ("proposed", 1)


class TestServer(Ui):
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
        h = {"Host": "127.0.0.1:%d" % self.port, "X-Lang": "pt"}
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
        assert self.srv.server_address[0] == "127.0.0.1"
        st, html, h = self.req("GET", "/app")
        assert st == 200
        assert "default-src 'none'" in h["Content-Security-Policy"]
        assert [u for u in html.split('"') if "://" in u and "www.w3.org/2000/svg" not in u] == []
        assert json.loads(self.req("GET", "/api/page?u=7")[1])["cut"] == CUTS[-1]

    def test_foreign_host_is_refused(self):
        for host in ("evil.example", "evil.example:%d" % self.port, "127.0.0.1", None):
            assert self.req("GET", "/api/page?u=7", Host=host)[0] == 403

    def test_post_needs_same_origin_json(self):
        mine = "http://127.0.0.1:%d" % self.port
        body = {
            "u": 7,
            "m": CUTS[-1][:7],
            "ref": self.question(CUTS[-1], person=True)["ref"],
            "text": "Moradia",
        }
        js = "application/json"
        assert self.req("POST", "/api/answer", body, Content_Type=js)[0] == 403
        assert (
            self.req("POST", "/api/answer", body, Content_Type=js, Origin="http://evil.example")[0]
            == 403
        )
        assert (
            self.req(
                "POST", "/api/answer", body, Content_Type=js, Origin=mine, Host="evil.example"
            )[0]
            == 403
        )
        assert (
            self.req("POST", "/api/answer", body, Content_Type="text/plain", Origin=mine)[0] == 415
        )
        assert (
            self.req(
                "POST", "/api/answer", dict(body, text="y" * 9000), Content_Type=js, Origin=mine
            )[0]
            == 413
        )
        assert self.req("POST", "/api/answer", [1], Content_Type=js, Origin=mine)[0] == 400
        assert self.app.page(7, None)["questions"]["answered"] == []
        st, out, _ = self.req("POST", "/api/answer", body, Content_Type=js, Origin=mine)
        assert (st, json.loads(out)["label"]) == (200, "Moradia")

    def test_requests_need_the_same_checks_and_opening_the_page_calls_nothing(self):
        mine, js = "http://127.0.0.1:%d" % self.port, "application/json"
        claude = self.app.client = Asker(TestRequests.VIEW)
        for path in ("/", "/app", "/explore", "/api/home", "/api/explore", "/api/page?u=7"):
            self.req("GET", path)
        assert claude.bodies == []
        body = {"u": 7, "m": CUTS[2][:7], "text": "quanto gastei por mês"}
        for path, b in (
            ("/api/chat", body),
            ("/api/pick", {"u": 7, "m": "", "after": 1, "choice": "x"}),
            ("/api/clear-chat", {"u": 7}),
            ("/api/confirm", {"u": 7, "id": 1, "token": "a"}),
            ("/api/discard", {"u": 7, "id": 1, "token": "a"}),
        ):
            assert self.req("POST", path, b, Content_Type=js)[0] == 403
            assert (
                self.req("POST", path, b, Content_Type=js, Origin="http://evil.example")[0] == 403
            )
            assert (
                self.req("POST", path, b, Content_Type=js, Origin=mine, Host="evil.example")[0]
                == 403
            )
            assert self.req("POST", path, b, Content_Type="text/plain", Origin=mine)[0] == 415
        assert (
            self.req("POST", "/api/chat", dict(body, text=["x"]), Content_Type=js, Origin=mine)[0]
            == 400
        )
        assert self.req("GET", "/api/chat")[0] == 404
        assert claude.bodies == []
        p = json.loads(self.req("POST", "/api/chat", body, Content_Type=js, Origin=mine)[1])[
            "chat"
        ][-1]
        st, out, _ = self.req(
            "POST",
            "/api/confirm",
            {"u": 7, "id": p["id"], "token": p["token"]},
            Content_Type=js,
            Origin=mine,
        )
        assert (st, json.loads(out)["cut"]) == (200, CUTS[2])
        assert (
            self.req(
                "POST",
                "/api/confirm",
                {"u": 7, "id": p["id"], "token": p["token"]},
                Content_Type=js,
                Origin=mine,
            )[0]
            == 422
        )
        assert self.sha() == self.before

    def test_reset_needs_the_same_checks(self):
        mine, js = "http://127.0.0.1:%d" % self.port, "application/json"
        self.app.answer(7, CUTS[-1], self.question(CUTS[-1], person=True)["ref"], "Moradia")
        for path in ("/api/reset", "/api/undo-reset"):
            assert self.req("POST", path, {"u": 7}, Content_Type=js)[0] == 403
            assert (
                self.req("POST", path, {"u": 7}, Content_Type=js, Origin="http://evil.example")[0]
                == 403
            )
            assert self.req("GET", path + "?u=7")[0] == 404
        assert self.app.page(7, None)["changes"] == 1
        assert self.req("POST", "/api/reset", {"u": 7}, Content_Type=js, Origin=mine)[0] == 200
        assert self.app.page(7, None)["changes"] == 0

    def test_errors_do_not_leak(self):
        assert self.req("GET", "/api/trace?u=7&row=nope")[0] == 404
        assert self.req("GET", "/api/page?u=99")[0] == 404
        assert self.req("GET", "/../server.py")[0] == 404


if __name__ == "__main__":
    unittest.main()

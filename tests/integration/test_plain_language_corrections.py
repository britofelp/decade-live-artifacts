"""Requests in plain language: names resolved locally, views, preview, confirm and discard. Invented people, fake model."""

import json
import os
from unittest import mock

from cashflow import llm
from cashflow.decide import corrections, names
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.paths import under
from tests.helpers import world as tj
from tests.helpers.world import CUTS, acc, card

REAL = ("zeferino", "quimby", "wibble", "wobbleson", "ursulina", "zanzibar", "fromage")
OTHER, THIRD = "55566677788", "99911122233"


class Text(tj.Env):
    def setUp(self):
        super().setUp()
        p = os.path.join(self.dir, "accounts.json")
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        data[0]["transactions"] += [
            acc(
                "wib-0",
                "2026-01-20",
                "Pix recebido Zeferino Wibble",
                "45.00",
                direction="CREDITO",
                cp=OTHER,
            ),
            acc("urs-0", "2026-01-21", "Pix enviado Ursulína Fromage", "0.50", cp=THIRD),
            acc(
                "urs-1",
                "2026-01-22",
                "Pix recebido Ursulína Fromage",
                "0.50",
                direction="CREDITO",
                cp=THIRD,
            ),
            acc(
                "sal-0",
                "2026-01-25",
                "Salario ACME LTDA",
                "5000.00",
                "FOLHA_PAGAMENTO",
                "CREDITO",
                "66777888000199",
            ),
            acc("inv-0", "2026-01-26", "Aplicacao CDB", "900.00", "OUTROS"),
        ]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f)
        p = os.path.join(self.dir, "credit_cards.json")
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        data[0]["transactions"] += [
            card("res-%d-%d" % (n, k), c[:7] + "-1%d" % k, "Restaurante", "5812", a)
            for n, c in enumerate(CUTS)
            for k, a in enumerate(("250.00", "40.00"))
        ]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f)

    def ask(self, text, reply=None, choices=()):
        """reply: the model's JSON, or a function of the prompt body."""
        conn = self.db()
        cut = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
        client = llm.FakeClient({"default": "unknown"})
        self.bodies = []

        def send(_, model, system, body):
            self.bodies.append(body)
            r = reply(json.loads(body)) if callable(reply) else reply
            return {
                "ok": True,
                "text": r if isinstance(r, str) else json.dumps(r),
                "model_id": "fake",
            }

        with mock.patch.object(llm.FakeClient, "_send", send):
            return corrections.propose(conn, cut, text, client, choices)

    def about(self, text, about, reply):
        sent = []

        class Client:
            def call(self, tier, system, body):
                sent.append((system, json.loads(body)))
                return {
                    "ok": True,
                    "text": json.dumps(reply),
                    "model_id": "fake",
                    "error": "",
                    "tokens_in": 1,
                    "tokens_out": 1,
                    "cost_usd": 0,
                }

        conn = self.db()
        cut = conn.execute("SELECT MAX(cut) FROM raw_responses").fetchone()[0]
        return corrections.propose(conn, cut, text, Client(), about=about), sent

    def ref(self, body, name, direction="out"):
        return [
            i["ref"]
            for i in body["refs"]
            if i["name"].startswith(name) and i["direction"] == direction
        ][0]

    def rent(self, who):
        return lambda b: {
            "op": "reclassify",
            "ref": self.ref(b, who),
            "label": "rent",
            "min_amount": "1000",
        }

    def no_names(self, *things):
        for x in things:
            low = pv.fold(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))
            for w in REAL:
                assert w not in low


class TestAbout(Text):
    """The payee is known (an answer to a question): the proposal can land on no other."""

    def test_only_that_payee_is_listed_and_matched(self):
        self.cut(CUTS[0])
        rows = jd.resolve(self.db(), CUTS[0], None)
        key = next(
            e["dkey"] for e in rows if e["name"].startswith("Person") and e["direction"] == "out"
        )
        r, sent = self.about(
            "é meu aluguel", {"key": key}, {"op": "reclassify", "ref": "K1", "label": "housing"}
        )
        assert (r["status"], r["params"]) == ("proposed", {"key": key, "label": "housing"})
        assert len(sent[0][1]["refs"]) == 1
        assert sent[0][0] == corrections.TEXT_SYSTEM + corrections.ABOUT
        assert {x["key"] for x in r["rows"]} == {e["key"] for e in rows if e["dkey"] == key}

    def test_without_a_payee_the_prompt_is_as_before(self):
        self.cut(CUTS[0])
        _, sent = self.about("gastos por categoria", None, {"op": "refuse", "reason": "x"})
        assert sent[0][0] == corrections.TEXT_SYSTEM
        assert len(sent[0][1]["refs"]) > 1

    def test_listed_transactions_keep_the_amount_limit_and_other_kinds_are_refused(self):
        self.cut(CUTS[0])
        rows = jd.counted_rows(self.db())
        groups = {}
        for e in rows:
            if e["direction"] == "out":
                groups.setdefault(e["dkey"], []).append(e)
        g = max(groups.values(), key=lambda g: (len({e["cents"] for e in g}), g[0]["dkey"]))
        assert len({e["cents"] for e in g}) > 1
        top, about = max(e["cents"] for e in g), {"tx": [e["key"] for e in g]}
        r, _ = self.about(
            "o maior é moradia",
            about,
            {
                "op": "reclassify",
                "ref": "K1",
                "label": "housing",
                "min_amount": "%d.%02d" % divmod(top, 100),
            },
        )
        assert r["params"]["tx"] == sorted(e["key"] for e in g if e["cents"] == top)
        for reply in (
            {"op": "track", "theme": "casa", "ref": "K1"},
            {"op": "reclassify", "ref": "K1", "label": "salary"},
        ):
            assert self.about("isso", about, reply)[0]["code"] == "invalid"
        assert self.about("isso", {"key": "nobody"}, {})[0]["code"] == "about"


class TestNames(Text):
    def test_the_verb_after_a_name_is_not_part_of_the_name(self):
        self.cut(CUTS[0])
        for also in (set(), {"sao"}):  # also when a person of this store is called so
            with mock.patch.object(
                pv,
                "deny_words",
                lambda conn, real=pv.deny_words, also=also: real(conn) | also,
            ):
                r = self.ask(
                    "os pix para ursulina fromage são presente", {"op": "refuse", "reason": "x"}
                )
            assert r["code"] == "model_refused", r
            assert "Person" in json.loads(self.bodies[0])["request"]
            self.no_names(self.bodies[0])

    def test_named_payee_is_matched_locally_and_the_rule_holds_three_cuts(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        r = self.ask("Aquele pix mensal pro QUIMBY é meu aluguel", self.rent("Person A"))
        assert (r["status"], r["calls"], r["rows_total"]) == ("proposed", 1, 2), r
        assert "Person A" in json.loads(self.bodies[0])["request"]
        stored = (
            self.db().execute("SELECT prompt FROM llm_calls ORDER BY id DESC LIMIT 1").fetchone()[0]
        )
        self.no_names(stored, r)
        assert r["preview"]["categories"] == [
            {
                "direction": "out",
                "label": "rent",
                "month": None,
                "before": "0.00",
                "after": "3000.00",
            },
            {
                "direction": "out",
                "label": "transfer_person",
                "month": None,
                "before": "3160.50",
                "after": "160.50",
            },
        ]
        assert r["preview"]["totals_before"] == r["preview"]["totals_after"]
        assert corrections.confirm(self.db(), r["id"])["status"] == "confirmed"
        for n in (2, 3, 4):
            an = self.cut(CUTS[n])
            for k in range(n + 1):
                assert self.label(an, "rent-%d" % k) == "rent"
                assert self.label(an, "gift-%d" % k) == "transfer_person"
        assert (
            self.db()
            .execute(
                "SELECT COUNT(*) FROM llm_calls WHERE cut>? AND fields_sent LIKE '%request%'",
                (CUTS[1],),
            )
            .fetchone()[0]
            == 0
        )

    def test_first_name_accents_case_fillers_and_payee_outside_the_top(self):
        self.cut(CUTS[0])
        with mock.patch.object(corrections, "TEXT_LIMIT", 1):
            for text in (
                "o pix que mandei pra ursulina era presente",
                "as transferências da URSULINA, por favor",
                "that PIX to Ursulína was a gift",
                "Ursulina Fromage é minha diarista",
            ):
                r = self.ask(text, {"op": "refuse", "reason": "x"})
                assert (r["code"], r["calls"]) == ("model_refused", 1), text
                b = json.loads(self.bodies[0])
                who = [
                    w for w in ("Person A", "Person B", "Person C", "Person D") if w in b["request"]
                ][0]
                assert {i["direction"] for i in b["refs"] if i["name"] == who} == {"in", "out"}
                self.no_names(self.bodies[0], r)

    def test_several_matches_ask_which_one_and_the_answer_continues(self):
        self.cut(CUTS[0])
        r = self.ask("Zeferino é meu locador", self.rent("Person A"))
        assert (r["status"], r["calls"], self.bodies) == ("which_one", 0, [])
        assert [(c["name"], c["rows"], c["total"], c["direction"]) for c in r["candidates"]] == [
            ("Person A", 2, "1580.00", "out"),
            ("Person B", 1, "45.00", "in"),
        ]
        self.no_names([c for c in r["candidates"]])
        assert (
            self.db()
            .execute("SELECT COUNT(*) FROM llm_calls WHERE fields_sent LIKE '%request%'")
            .fetchone()[0]
            == 0
        )
        r = self.ask("Zeferino é meu locador", self.rent("Person A"), ["Person A"])
        assert r["status"] == "proposed"
        assert self.ask("Zeferino é meu locador", {}, ["Person Z"])["status"] == "which_one"

    def test_two_questions_are_answered_in_order_and_one_row_must_fit_both_hints(self):
        self.cut(CUTS[0])
        ref, text = (
            {"op": "refuse", "reason": "x"},
            "Zeferino me ajuda. Zeferino Wibble e o Zeferino Quimby brigaram",
        )
        r = self.ask(text, ref)
        assert (r["status"], r["nth"]) == ("which_one", 1)
        self.ask(text, ref, ["Person B"])
        assert (
            json.loads(self.bodies[0])["request"]
            == "Person B me ajuda. Person B e o Person A brigaram"
        )
        text = "Zeferino saiu, e a Ursulina ou o Zeferino voltou"
        self.ask(text, ref, ["Person A"])  # the same name again reuses the answer
        assert json.loads(self.bodies[0])["request"].count("Person A") == 2
        self.ask("recebi R$ 45,00 do Zeferino e mandei R$ 80,00 para o Zeferino", ref)
        assert (
            json.loads(self.bodies[0])["request"]
            == "recebi R$ 45,00 do Person B e mandei R$ 80,00 para o Person A"
        )

    def test_direction_and_exact_amount_narrow_but_never_to_nobody(self):
        self.cut(CUTS[0])
        ref = {"op": "refuse", "reason": "x"}
        self.ask("pix para o Zeferino é aluguel", ref)
        assert "pix para o Person A" in self.bodies[0]
        self.ask("os R$ 45,00 do Zeferino foram presente", ref)
        assert "Person B" in json.loads(self.bodies[0])["request"]
        assert self.ask("os R$ 77 do Zeferino foram presente", ref)["status"] == "which_one"
        assert self.ask("Zeferino acima de R$ 45", ref)["status"] == "which_one"

    def test_unknown_name_stops_without_a_call(self):
        self.cut(CUTS[0])
        for text in (
            "o pix pra Joaquina é meu aluguel",
            "pix para zanzibar todo mês",
            "Os gastos com Zanzibar",
            "pix para Zeferino Joaquina",
        ):
            r = self.ask(text, {})
            assert (r["status"], r["code"], r["calls"], self.bodies) == (
                "refused",
                "no_match",
                0,
                [],
            ), text
            self.no_names(
                r["reason"].replace("Zanzibar", "").replace("zanzibar", "").replace("Zeferino", "")
            )

    def test_a_withheld_business_is_masked_though_the_gate_alone_would_pass_it(self):
        self.cut(CUTS[0])
        self.ask("pagamento wobbleson foi curso", {"op": "refuse", "reason": "x"})
        assert "Business A" in json.loads(self.bodies[0])["request"]
        self.no_names(self.bodies[0])

    def test_gate_still_refuses_a_cpf_and_a_leftover_name(self):
        self.cut(CUTS[0])
        assert self.ask("o pix para 111.222.333-44 é aluguel", {})["code"] == "privacy"
        with mock.patch.object(names, "mentions", lambda *a: []):
            assert self.ask("o pix para Quimby é aluguel", {})["code"] == "privacy"
        assert self.bodies == []

    def test_merchants_and_ordinary_words_go_through(self):
        self.cut(CUTS[0])
        for text in (
            "Zorblat é uma assinatura",
            "quanto gastei com Netflix em março",
            "minha conta de luz todos os dias",
            "Restaurantes em março",
        ):
            r = self.ask(text, {"op": "refuse", "reason": "x"})
            assert r["code"] == "model_refused", text
        assert "Zorblat" in (self.ask("Zorblat é uma assinatura", {}) and self.bodies[0])

    def test_account_holder_is_masked_or_asked_when_someone_shares_the_name(self):
        self.cut(CUTS[0])
        with mock.patch.dict(pv.HOLDER, {"tokens": {"balthazar", "fromage"}, "ids": set()}):
            self.ask("transferências do Balthazar são minhas", {"op": "refuse", "reason": "x"})
            assert "Holder" in json.loads(self.bodies[0])["request"]
            r = self.ask("transferências do Fromage", {})
            assert (r["status"], r["candidates"][-1]["choice"]) == ("which_one", "Holder")

    def test_raw_words_stay_local_and_discard_applies_nothing(self):
        self.cut(CUTS[0])
        before = self.analysis(CUTS[0])
        text = "o pix para Quimby é meu aluguel"
        r = self.ask(text, self.rent("Person A"))
        conn = self.db()
        assert conn.execute("SELECT text, status FROM correction_proposals").fetchone() == (
            text,
            "proposed",
        )
        assert corrections.discard(conn, r["id"])["status"] == "discarded"
        assert corrections.confirm(conn, r["id"])["code"] == "not_pending"
        assert corrections.discard(conn, r["id"])["code"] == "not_pending"
        assert conn.execute("SELECT COUNT(*) FROM corrections").fetchone()[0] == 0
        assert self.cut(CUTS[0]) == before

    def test_no_model_is_a_refusal_but_which_one_still_works(self):
        self.cut(CUTS[0])
        assert (
            corrections.propose(self.db(), CUTS[0], "Quimby é aluguel", None)["code"] == "no_model"
        )
        assert corrections.propose(self.db(), CUTS[0], "Zeferino", None)["status"] == "which_one"


EATING = {
    "op": "view",
    "title": "Restaurantes acima de R$ 200",
    "filter": {"direction": "out", "labels": ["restaurants"], "min_amount": "200.01"},
    "group_by": "month",
    "measure": "sum",
}


def spec(**kw):
    out = json.loads(json.dumps(EATING))
    f = kw.pop("filter", None)
    out.update(kw)
    if f:
        out["filter"].update(f)
    return {k: v for k, v in out.items() if v is not None}


class TestViews(Text):
    def view(self, s):
        r = self.ask("uma visão", s)
        assert r["status"] == "proposed", r
        return r["preview"]["view"], r

    def test_view_holds_three_cuts_without_a_call_and_moves_no_total(self):
        self.cut(CUTS[0])
        plain = self.cut(CUTS[1])
        assert "views" not in plain
        v, r = self.view(EATING)
        assert (v["groups"], r["preview"]["categories"]) == (
            [
                {"group": "2026-01", "value": "250.00", "rows": 1},
                {"group": "2026-02", "value": "250.00", "rows": 1},
            ],
            [],
        )
        corrections.confirm(self.db(), r["id"])
        an = self.cut(CUTS[1])
        assert {k: an[k] for k in plain if k != "corrections"} == {
            k: plain[k] for k in plain if k != "corrections"
        }
        for n in (2, 3, 4):
            an = self.cut(CUTS[n], model="none")
            assert [(g["group"], g["value"]) for g in an["views"][0]["groups"]] == [
                (c[:7], "250.00") for c in CUTS[: n + 1]
            ]
        rc, out = self.main("--trace", "--view", "1")
        assert (rc, out.count("\nROW ")) == (0, 5), out
        assert "raw response" in out
        assert self.main("--report", "--cut", CUTS[4], model="none")[0] == 0
        with open(
            os.path.join(under(self.tmp.name).output(7), "report", "analysis.md"), encoding="utf-8"
        ) as f:
            md = f.read()
        assert "## Views the person asked for" in md
        assert "| total | 1,250.00 | 5 |" in md

    def test_group_measure_and_share(self):
        self.cut(CUTS[0])
        v, _ = self.view(spec(filter={"min_amount": "1"}, measure="average", group_by="category"))
        assert (v["groups"], v["total"]) == (
            [{"group": "restaurants", "value": "145.00", "rows": 2}],
            "145.00",
        )
        v, _ = self.view(spec(measure="count", group_by="type"))
        assert v["total"] == 1
        v, _ = self.view(spec(share_of="in"))
        income = [c for c in self.analysis(CUTS[0])["categories"] if c["direction"] == "in"]
        base = sum(float(c["total"]) for c in income if not c["internal_move"])
        assert v["total_share"] == round(25000 / base, 1)
        v, r = self.view(
            lambda b: spec(
                filter={
                    "labels": ["transfer_person"],
                    "min_amount": "0.01",
                    "refs": [self.ref(b, "Person A")],
                },
                group_by="payee",
            )
        )
        assert v["groups"] == [{"group": "Person A", "value": "1580.00", "rows": 2}]
        assert "refs" not in r["params"]
        assert r["params"]["keys"][0].startswith("id:")

    def test_same_treatment_as_the_category_tables(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        wide = {
            "op": "view",
            "title": "Saídas grandes",
            "filter": {"direction": "out", "min_amount": "300"},
            "group_by": "month",
            "measure": "sum",
        }
        v, _ = self.view(wide)
        assert [g["value"] for g in v["groups"]] == ["2700.01", "1833.00"]
        assert v["internal_moves_left_out"] == {"rows": 1, "value": "900.00"}
        conn = self.db()
        dec.add_correction(conn, CUTS[1], "cancel", {"tx": ["acc|A|off-a", "acc|A|off-b"]}, None)
        dec.add_correction(conn, CUTS[1], "spread", {"tx": ["acc|A|tax-0"], "months": 12}, None)
        v, _ = self.view(wide)
        assert [(g["value"], g["rows"]) for g in v["groups"]] == [("1600.01", 2), ("1600.00", 2)]
        assert len(v["rows"]) == 3
        v, _ = self.view(dict(wide, filter={"direction": "out", "labels": ["investment_move"]}))
        assert v["total"] == "900.00"

    def test_invalid_specs_are_refused_with_the_reason(self):
        self.cut(CUTS[0])
        bad = [
            spec(code="x"),
            spec(filter={"payee": "x"}),
            spec(filter={"labels": ["nope"]}),
            spec(filter={"labels": []}),
            spec(filter={"refs": ["K999"]}),
            spec(filter={"refs": [3]}),
            spec(filter={"words": ["123"]}),
            spec(filter={"mcc": ["58a"]}),
            spec(filter={"type": "NOPE"}),
            spec(filter={"min_amount": "-1"}),
            spec(filter={"min_amount": "9", "max_amount": "1"}),
            spec(filter={"from": "2026-13"}),
            spec(filter={"from": "2026-03", "to": "2026-01"}),
            spec(filter={"direction": "both"}),
            spec(group_by="weekday"),
            spec(measure="median"),
            spec(share_of="all"),
            spec(share_of="in", measure="count"),
            spec(title=" "),
            spec(title=None),
            spec(title="Gastos de Quimby"),
            spec(filter={"min_amount": "99999"}),
            dict(EATING, filter={}),
            dict(EATING, filter=[1]),
            {"op": "view"},
            {"op": ["view"]},
            [],
            "nope",
            {"op": "cancel", "refs": ["K1", "K2"], "amount": None},
            {"op": "track", "theme": "dog"},
            {"op": "track", "theme": "dog", "words": ["pix"]},
            {"op": "spread", "ref": "K1", "months": True},
        ]
        for s in bad:
            r = self.ask("uma visão", s)
            assert (r["status"], r["code"], bool(r["reason"])) == ("refused", "invalid", True), s
        assert self.db().execute("SELECT COUNT(*) FROM corrections").fetchone()[0] == 0

    def test_theme_accepts_card_codes_and_one_spread_row_without_payee(self):
        self.cut(CUTS[0])
        self.cut(CUTS[1])
        r = self.ask(
            "acompanhe meu cachorro",
            {"op": "track", "theme": "cachorro", "words": ["petz"], "mcc": ["0742"]},
        )
        assert (r["status"], r["preview"]["theme"]["rows"]) == ("proposed", 3), r

        def bare(b):
            return {
                "op": "spread",
                "ref": [
                    i["ref"] for i in b["refs"] if i["label"] == "unknown" and i["name"] == "pix"
                ][0],
                "months": 2,
            }

        r = self.ask("divida em dois meses", bare)
        assert (r["status"], r["params"]) == ("proposed", {"tx": ["acc|A|bare-0"], "months": 2}), r

    def test_command_line(self):
        self.cut(CUTS[0])
        rc, out = self.main("--correct-text", "Zeferino é aluguel", model="none")
        assert '--choose "Person A"' in out
        assert rc == 0
        _, r = self.view(EATING)
        assert "discarded" in self.main("--discard", str(r["id"]))[1]
        assert self.main("--confirm", str(r["id"]))[0] == 2

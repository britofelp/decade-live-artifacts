"""Report (D2): prose number check, prose cache (0 calls on re-run), stable masking, no descriptor in a prompt.
Synthetic export and fake model only (the world of test_judgment)."""
import json
import os
import re
import sqlite3

import pytest
from test_judgment import CNPJ, CPF, CUTS, MEI, PERSON

from cashflow.analyse import report
from cashflow.paths import under

OK = "The table below gives the figures for this section."

FACTS = {"outflow": "1234.56", "months": 13, "share_pct": "8.0", "last_month": "2026-08"}
SIGNED = {"net": "-17874.50", "month": "2026-08", "n": 4}


@pytest.mark.parametrize("facts, text, ok", [
    (FACTS, "Outflow was R$1,234.56 over 13 months to 2026-08 (8.0%).", True),
    (FACTS, "No numbers at all.", True),
    (FACTS, "Outflow was about R$1,235 over 13 months.", False),
    (FACTS, "Outflow was R$1234.56, roughly 95 a day.", False),
    # numbers keep their sign
    (SIGNED, "Net was R$-17874.50 in 2026-08 over 4 months.", True),
    (SIGNED, "Net was -R$17,874.50.", True),
    (SIGNED, "Net was R$17874.50.", False),
    (SIGNED, "There were -4 months.", False),
    (SIGNED, "In 2026-09 net fell.", False),
])
def test_numbers_in_prose_must_be_facts(facts, text, ok):
    assert bool(report.numbers_ok(text, facts)) is ok


@pytest.mark.parametrize("facts, ok", [
    ({"label": "transfer_person", "m": "2026-08", "v": "12.30", "n": 3}, True),
    ({"payee": "Pix enviado ZORBLAT"}, False),
    ({"top": [{"label": "Person A"}]}, False),
])
def test_facts_refuse_free_text(facts, ok):
    assert bool(report._facts_ok(facts)) is ok


class Stub:
    """A client that answers from a list; ok=False when the text is None."""

    def __init__(self, texts):
        self.texts, self.calls = list(texts), []

    def call(self, model, system, prompt):
        self.calls.append((model, system, prompt))
        t = self.texts.pop(0)
        return {"ok": t is not None, "text": t or "", "model_id": model, "tokens_in": 1, "tokens_out": 1,
                "cost_usd": 0.0}


@pytest.fixture
def conn():
    conn = sqlite3.connect(":memory:")
    yield conn
    conn.close()


def cached(conn):
    conn.executescript(report.SCHEMA)
    return conn.execute("SELECT COUNT(*) FROM prose_cache").fetchone()[0]


def test_zero_facts_are_written_by_code_not_sent(conn):
    facts = {"rows_labelled_unknown": 5, "rows_with_no_stored_decision": 0, "previous_cut": None}
    c = Stub(["Five transactions are labelled unknown."])
    text, source, _ = report.prose(conn, c, "Unknown", "haiku", facts, "fallback")
    sent = c.calls[0][2]
    assert "rows_with_no_stored_decision" not in sent
    assert "previous_cut" not in sent
    assert "Each of these is zero: number of transactions never judged by a rule or a model." in text
    assert "Not measured: date of the previous cut" in text
    c = Stub([])
    facts = {"loan_or_financing_payees": 0, "correction_kinds": []}
    assert report.prose(conn, c, "X", "haiku", facts, "all zero") == ("all zero", "code", None)
    assert c.calls == []
    assert report.zeroish("0.00") and report.zeroish(False) and not report.zeroish("2026-08")


def test_every_fact_has_a_definition_in_the_prompt_and_no_key_reaches_the_prose(conn):
    with pytest.raises(ValueError, match="facts without a definition: undefined_fact"):
        report.prose(conn, Stub(["x"]), "X", "haiku", {"undefined_fact": 3}, "f")
    facts = {"categories_whose_totals_for_earlier_months_changed": 7, "rows_compared_with_previous_cut": 30}
    c = Stub(["The categories_whose_totals_for_earlier_months_changed was 7.", "Seven categories changed: 7."])
    text, source, _ = report.prose(conn, c, "Changes", "haiku", facts, "f")
    assert "for any reason (restatements or corrections, not told apart)" in c.calls[0][2]
    assert "- rows_compared_with_previous_cut: number of transactions present at both cuts" in c.calls[0][2]
    assert len(c.calls) == 2  # the field name in the first reply made it ask again
    assert source.startswith("model")
    assert "_" not in text
    for k in report.DEFS:
        assert "{" not in report.DEFS[k]


def test_no_cache_without_a_reply_and_key_has_system_and_model_id(conn, monkeypatch):
    facts = {"rows_labelled_unknown": 5}
    text, source, key = report.prose(conn, Stub([None, None]), "U", "haiku", facts, "fallback")
    assert (text, source, cached(conn)) == ("fallback", "template (no model reply)", 0)
    c = Stub([None, "Five are unknown: 5."])
    report.prose(conn, c, "U", "haiku", facts, "fallback")
    assert c.calls[0][0] == report.MODEL_IDS["haiku"]
    assert cached(conn) == 1
    with monkeypatch.context() as m:
        m.setattr(report, "SYSTEM", report.SYSTEM + " Changed.")
        _, _, key2 = report.prose(conn, None, "U", "haiku", facts, "fallback")
    assert key != key2
    with monkeypatch.context() as m:
        m.setitem(report.MODEL_IDS, "haiku", "another-model-id")
        _, _, key3 = report.prose(conn, None, "U", "haiku", facts, "fallback")
    assert key != key3


# Card instalment plans: (payee key, total, purchase date), amounts a few cents apart are one plan.

def plan_rows(spec):
    rows, inst = [], {}
    for i, (dkey, cents, n, total, day, month) in enumerate(spec):
        key = "card|c|%d" % i
        rows.append({"key": key, "dkey": dkey, "cents": cents, "direction": "out", "month": month})
        inst[key] = (n, total, day)
    return rows, inst


def tops(spec, months=("2026-08", "2026-07")):
    return sorted((e["dkey"], i, t) for i, t, e in report.open_plans(*plan_rows(spec), months))


def test_a_whole_plan_on_one_bill_is_closed():
    spent, inst = plan_rows([("k1", 5000, n, 4, "2026-07-03", "2026-08") for n in (1, 2, 3, 4)])
    assert report.open_plans(spent, inst, ("2026-08", "2026-07")) == []


def test_a_plan_split_by_cents_is_one_plan():
    spent, inst = plan_rows([("k1", 10050, 1, 6, "2026-06-10", "2026-07"),
                             ("k1", 10045, 2, 6, "2026-06-10", "2026-08"),
                             ("k2", 2000, 1, 3, "2026-08-01", "2026-08"),
                             ("k2", 9000, 1, 3, "2026-08-01", "2026-08")])
    plans = report.open_plans(spent, inst, ("2026-08", "2026-07"))
    assert sorted((e["dkey"], i, t, e["cents"]) for i, t, e in plans) == [
        ("k1", 2, 6, 10045), ("k2", 1, 3, 2000), ("k2", 1, 3, 9000)]
    spent, inst = plan_rows([("k1", 10050, 1, 6, "2026-06-10", "2026-07"),
                             ("k1", 10045, 6, 6, "2026-06-10", "2026-07")])
    assert report.open_plans(spent, inst, ("2026-08", "2026-07")) == []


def test_instalments_dated_a_month_apart_are_one_plan():
    dated = [("k1", 9916, 1, 12, "2026-05-05", "2026-05"), ("k1", 9920, 2, 12, "2026-05-11", "2026-05"),
             ("k1", 9916, 3, 12, "2026-06-11", "2026-06"), ("k1", 9916, 4, 12, "2026-07-11", "2026-07"),
             ("k1", 9916, 5, 12, "2026-08-11", "2026-08")]
    assert tops(dated) == [("k1", 5, 12)]
    assert tops(dated[:2], ("2026-05", "2026-04")) == [("k1", 2, 12)]
    last = [("k1", 9916, 11, 12, "2026-07-11", "2026-07"), ("k1", 9916, 12, 12, "2026-08-11", "2026-08")]
    assert tops(last) == []  # the plan ended, so its earlier instalment is not open either


@pytest.mark.parametrize("other", [
    pytest.param(("k1", 9916, 1, 12, "2026-08-11", "2026-08"), id="a second purchase a month later"),
    pytest.param(("k1", 9916, 3, 12, "2026-08-11", "2026-08"), id="numbers do not follow"),
    pytest.param(("k1", 5000, 2, 12, "2026-08-11", "2026-08"), id="another amount"),
    pytest.param(("k1", 9916, 2, 10, "2026-08-11", "2026-08"), id="another length"),
    pytest.param(("k2", 9916, 2, 12, "2026-08-11", "2026-08"), id="another payee"),
    pytest.param(("k1", 9916, 2, 12, "2026-08-25", "2026-08"), id="too far apart"),
])
def test_separate_plans_stay_separate(other):
    assert len(tops([("k1", 9916, 1, 12, "2026-07-11", "2026-07"), other])) == 2


def test_overlapping_plans_of_one_amount_stay_separate():
    # two plans, each with its own purchase date on every instalment
    own_date = [("k1", 100, n, 6, d, m) for d, first in (("2026-06-01", 6), ("2026-07-01", 7))
                for n, m in ((i + 1, "2026-%02d" % (first + i)) for i in range(9 - first))]
    assert tops(own_date) == [("k1", 2, 6), ("k1", 3, 6)]
    # two plans of the same amount, every instalment dated on its own, ten days apart
    ten_days_apart = [("k1", 100, n, 6, "2026-%02d-%s" % (5 + n, day), "2026-%02d" % (5 + n))
                      for day in ("01", "11") for n in (1, 2, 3)]
    assert tops(ten_days_apart) == [("k1", 3, 6), ("k1", 3, 6)]


def section(md, title):
    return md.split("## " + title, 1)[1].split("\n## ", 1)[0]


class World:
    """The synthetic world of test_judgment after every cut, with the report command."""

    def __init__(self, env):
        self.env, self.runs = env, env.root

    def replies(self, raw):
        """A fake model that gives these replies in order."""
        path = os.path.join(self.runs, "prose.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"raw": raw, "default": "unknown"}, f)
        return "fake:" + path

    def report(self, model):
        """(markdown bytes, html bytes, prompts this run sent)"""
        n = len(self.env.prompts)
        rc, out = self.env.main("--report", "--cut", CUTS[-1], model=model)
        assert rc == 0, out
        d = os.path.join(under(self.runs).output(7), "report")
        with open(os.path.join(d, "analysis.md"), "rb") as f:
            md = f.read()
        with open(os.path.join(d, "analysis.html"), "rb") as f:
            html = f.read()
        return md, html, self.env.prompts[n:]


@pytest.fixture
def world(env):
    for c in CUTS:
        env.cut(c)
    return World(env)


def test_rerun_with_unchanged_numbers_makes_no_call_and_is_byte_identical(world):
    md1, html1, p1 = world.report(world.replies([OK] * 9))
    assert len(p1) == 7  # zero-only sections and code sections never reach the model
    assert sum(m == report.MODEL_IDS["sonnet"] for m, _ in p1) == 1
    md2, html2, p2 = world.report(world.replies([]))
    assert p2 == []
    assert (md1, html1) == (md2, html2)
    md3, _, p3 = world.report("none")  # model off reads the same cache
    assert (p3, md3) == ([], md1)
    assert OK.encode() in md1


def test_a_number_not_in_the_facts_is_regenerated_once_then_templated(world):
    md, _, p = world.report(world.replies(["Net was R$987654.32."] * 2 + [OK] * 8))
    assert len(p) == 8  # the first section asked twice, the other six once
    assert b"987654.32" not in md
    assert b"template (check failed twice)" in md
    _, _, again = world.report(world.replies([]))
    assert again == []  # the template is cached too


def test_people_are_masked_stably(world):
    md1, html1, _ = world.report("none")
    for secret in [PERSON, MEI, CPF, CNPJ] + PERSON.split() + MEI.split():
        assert secret.encode() not in md1
        assert secret.lower().encode() not in md1
        assert secret.encode() not in html1
    assert b"Person A" in md1
    md2, html2, _ = world.report("none")
    assert (md1, html1) == (md2, html2)


def test_no_row_or_descriptor_in_any_prose_prompt(world):
    _, _, prompts = world.report(world.replies([OK] * 9))
    words = {"pix", "enviado", "zorblat", "quuxmart", "flimflam", "gnarl", "iptu", "prefeitura", "petz", "person a",
             "business", "holder", "acc|", "card|"} | {w.lower() for w in PERSON.split() + MEI.split()}
    assert prompts
    for _, p in prompts:
        low = p.lower()
        assert [w for w in words if w in low] == []
        assert CPF not in p
        facts = json.loads(p[p.index("{"):])
        assert report._facts_ok(facts)


def test_summary_ends_with_code_uncertainty_and_people_are_not_spending(world):
    md, _, _ = world.report(world.replies([OK] * 9))
    md = md.decode()
    summ = section(md, "Summary")
    assert re.search(r"How sure: leaving out internal moves, [\d.]+% of the money is not explained: [\d.]+% is "
                     r"labelled unknown, [\d.]+% moved to or from people with no stated purpose and [\d.]+% has a "
                     r"likely category that nobody confirmed\. Counting "
                     r"every move, [\d.]+% of value is labelled unknown, [\d.]+% rests on low-confidence "
                     r"decisions, and the cold re-run has not been measured for this cut\.", summ)
    out = section(md, "Outflow by category")
    assert "transfer_person" not in out
    assert "Spending by category" not in md
    assert "## Inflow by category" in md
    people = section(md, "Transfers to people (purpose not stated)")
    rows = [r.split(" | ") for r in people.splitlines() if re.match(r"^\| Person [A-Z]+ \|", r)]
    last = [r.split(" | ") for r in people.splitlines() if r.startswith("| All ")][0]
    rows, last = [[x.replace(",", "") for x in r] for r in rows], [x.replace(",", "") for x in last]
    assert rows
    for i in (1, 2, 3):
        assert sum(float(r[i]) for r in rows) == float(last[i])  # every person shown: rows add up
    assert float(last[3]) == round(float(last[1]) - float(last[2]), 2)
    assert sum(int(r[4]) for r in rows) == int(last[4])


def test_trace_ids_are_in_order(world):
    md, _, _ = world.report("none")
    ids = [int(x) for x in re.findall(r"\| T(\d+) \|", md.decode())]
    assert ids
    assert ids == sorted(ids)
    assert ids == list(range(1, len(ids) + 1))


def test_demo_corrections_stay_out_of_the_numbers_and_the_log(world):
    before, _, _ = world.report("none")
    rc, out = world.env.main("--correct", "reclassify", "--cut", CUTS[-1], "--payee", PERSON, "--type", "PIX",
                             "--direction", "out", "--min-amount", "1000", "--label", "rent", "--text", "demo: test")
    assert rc == 0, out

    def log():
        return [world.env.db().execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
                for t in ("corrections", "decisions")]

    n = log()
    after, _, _ = world.report("none")
    before, after = before.decode(), after.decode()
    assert log() == n  # nothing deleted, nothing added to the store's log
    for title in ("Headline cashflow", "Outflow by category", "Transfers to people (purpose not stated)"):
        assert section(before, title).replace(" --no-demo", "") == section(after, title).replace(" --no-demo", "")
    assert "| rent |" not in section(after, "Outflow by category")
    demo = section(after, "Example corrections (demonstration, chosen by a script, not by the person)")
    assert "relabel as rent" in demo
    assert "out rent | 0.00 | 7,500.00" in demo
    assert "not checked 3 cuts later" in demo
    assert "--no-demo" in after.split("### Outflow by category")[1].split("\n### ")[0]


@pytest.fixture
def gap(tmp_path):
    """report.cold_gap against a cold store that holds these rows."""
    def gap(cold_keys, months):
        db = tmp_path / "run-1" / "store.sqlite"
        db.parent.mkdir(exist_ok=True)
        if db.exists():
            db.unlink()
        c = sqlite3.connect(str(db))
        c.execute("CREATE TABLE ledger_entries (key TEXT, counted INTEGER)")
        c.executemany("INSERT INTO ledger_entries VALUES (?, 1)", [(k,) for k in cold_keys])
        c.commit()
        c.close()
        return report.cold_gap({"rows": len(cold_keys)}, str(tmp_path / "result.json"), months)
    return gap


def test_reason_matches_the_rows(gap):
    months = {"a": "2025-08", "b": "2025-09", "c": "2025-10"}
    assert gap(["a", "b", "c"], months) == ""
    only_window = gap(["b", "c"], months)
    assert "misses 1 rows of 2025-08" in only_window
    both = gap(["b", "c", "x"], months)
    assert "misses 1 rows of 2025-08" in both
    assert "it has 3 rows, this report 3" in both
    assert gap(["a", "b", "x"], months) == "it has 3 rows, this report 3"  # no cause is claimed


def test_each_run_is_compared_with_the_report_on_shared_rows(tmp_path):
    for n, labels in ((1, {"a": "x", "b": "y", "z": "x"}), (2, {"a": "x", "b": "x"})):
        p = tmp_path / ("run-%d" % n) / "cut-C"
        p.mkdir(parents=True)
        (p / "analysis.json").write_text(json.dumps(
            {"rows": [{"row": k, "label": v, "cents": 100} for k, v in labels.items()]}), encoding="utf-8")
    rows = [{"key": "a", "label": "x"}, {"key": "b", "label": "x"}, {"key": "only-here", "label": "x"}]
    assert report.cold_vs_report(str(tmp_path / "result.json"), "C", rows) == [(1, 1, 2, 100, 200), (2, 0, 2, 0, 200)]


# A loan instalment seen only in the credit operations joins the one account loan it continues.

def loan_row(month, cents):
    return {"month": month, "cents": cents, "label": "loan_payment"}


def loans(*cents):
    g = {"loan-%d" % i: [loan_row(m, c) for m in ("2026-06", "2026-07")] for i, c in enumerate(cents)}
    g["loan_release"] = [loan_row("2026-08", 10000)]
    return g


def test_one_match_joins():
    g = loans(10100, 50000)
    report.join_loan_releases(g)
    assert {k: len(v) for k, v in g.items()} == {"loan-0": 3, "loan-1": 2}


def test_two_candidates_do_not_join():
    g = loans(10100, 9950)
    report.join_loan_releases(g)
    assert {k: len(v) for k, v in g.items()} == {"loan-0": 2, "loan-1": 2, "loan_release": 1}


def test_a_month_the_loan_already_has_does_not_join():
    g = loans(10000)
    g["loan_release"] = [loan_row("2026-07", 10000)]
    report.join_loan_releases(g)
    assert {k: len(v) for k, v in g.items()} == {"loan-0": 2, "loan_release": 1}


def payee_row(dkey, name, cents, month="2026-08", decision=7, label="unknown"):
    return {"key": "acc|%s|%d" % (dkey, cents), "dkey": dkey, "name": name, "cents": cents, "month": month,
            "label": label, "decision": decision}


def test_largest_first_and_a_hidden_name_gives_no_key():
    rows = [payee_row("id:aa|PIX|in", "Business A (name withheld)", 500, "2026-07"),
            payee_row("id:aa|PIX|in", "pix", 600), payee_row("id:bb|PIX|out", "pix zorblat ltda", 300, decision=8),
            payee_row("id:cc|PIX|out", "Person B", 200, decision=9), payee_row("id:dd|PIX|out", "pix", 100),
            payee_row("id:ee|PIX|out", "pix zorblat ltda", 9999, label="services")]
    got = [(name, len(g), how) for name, g, how in report.top_unknown(rows)]
    assert got == [("Business A (name withheld)", 2, ("2026-07", 7)),
                   ("pix zorblat ltda", 1, "id:bb|PIX|out"), ("Person B", 1, ("2026-08", 9)),
                   ("pix", 1, ("2026-08", 7))]
    assert len(report.top_unknown(rows, 2)) == 2


def test_the_database_refuses_changes_to_stored_paragraphs(conn):
    report.prose(conn, Stub(["Five are unknown: 5."]), "U", "haiku", {"rows_labelled_unknown": 5}, "fallback")
    assert cached(conn) == 1
    for sql in ("UPDATE prose_cache SET text='x'", "DELETE FROM prose_cache"):
        with pytest.raises(sqlite3.DatabaseError, match="prose_cache is append-only"):
            conn.execute(sql)
    assert cached(conn) == 1

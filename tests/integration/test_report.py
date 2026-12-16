"""Report: prose number check, prose cache (0 calls on re-run), stable masking, no descriptor in a prompt.
Synthetic export and fake model only (the person of world.py)."""

import json
import os
import re
import sqlite3

import pytest

from cashflow.analyse import report
from cashflow.paths import under
from tests.helpers.prose import (
    Stub,
    cached,
)
from tests.helpers.world import CNPJ, CPF, CUTS, MEI, PERSON

OK = "The table below gives the figures for this section."


def test_zero_facts_are_written_by_code_not_sent(conn):
    facts = {"rows_labelled_unknown": 5, "rows_with_no_stored_decision": 0, "previous_cut": None}
    c = Stub(["Five transactions are labelled unknown."])
    text, source, _ = report.prose(conn, c, "Unknown", "haiku", facts, "fallback")
    sent = c.calls[0][2]
    assert "rows_with_no_stored_decision" not in sent
    assert "previous_cut" not in sent
    assert (
        "Each of these is zero: number of transactions never judged by a rule or a model." in text
    )
    assert "Not measured: date of the previous cut" in text
    c = Stub([])
    facts = {"loan_or_financing_payees": 0, "correction_kinds": []}
    assert report.prose(conn, c, "X", "haiku", facts, "all zero") == ("all zero", "code", None)
    assert c.calls == []
    assert report.zeroish("0.00") and report.zeroish(False) and not report.zeroish("2026-08")


def test_every_fact_has_a_definition_in_the_prompt_and_no_key_reaches_the_prose(conn):
    with pytest.raises(ValueError, match="facts without a definition: undefined_fact"):
        report.prose(conn, Stub(["x"]), "X", "haiku", {"undefined_fact": 3}, "f")
    facts = {
        "categories_whose_totals_for_earlier_months_changed": 7,
        "rows_compared_with_previous_cut": 30,
    }
    c = Stub(
        [
            "The categories_whose_totals_for_earlier_months_changed was 7.",
            "Seven categories changed: 7.",
        ]
    )
    text, source, _ = report.prose(conn, c, "Changes", "haiku", facts, "f")
    assert "for any reason (restatements or corrections, not told apart)" in c.calls[0][2]
    assert (
        "- rows_compared_with_previous_cut: number of transactions present at both cuts"
        in c.calls[0][2]
    )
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


def section(md, title):
    return md.split("## " + title, 1)[1].split("\n## ", 1)[0]


class World:
    """The invented person of world.py after every cut, with the report command."""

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
    words = {
        "pix",
        "enviado",
        "zorblat",
        "quuxmart",
        "flimflam",
        "gnarl",
        "iptu",
        "prefeitura",
        "petz",
        "person a",
        "business",
        "holder",
        "acc|",
        "card|",
    } | {w.lower() for w in PERSON.split() + MEI.split()}
    assert prompts
    for _, p in prompts:
        low = p.lower()
        assert [w for w in words if w in low] == []
        assert CPF not in p
        facts = json.loads(p[p.index("{") :])
        assert report._facts_ok(facts)


def test_summary_ends_with_code_uncertainty_and_people_are_not_spending(world):
    md, _, _ = world.report(world.replies([OK] * 9))
    md = md.decode()
    summ = section(md, "Summary")
    assert re.search(
        r"How sure: leaving out internal moves, [\d.]+% of the money is not explained: [\d.]+% is "
        r"labelled unknown, [\d.]+% moved to or from people with no stated purpose and [\d.]+% has a "
        r"likely category that nobody confirmed\. Counting "
        r"every move, [\d.]+% of value is labelled unknown, [\d.]+% rests on low-confidence "
        r"decisions, and the cold re-run has not been measured for this cut\.",
        summ,
    )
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
    rc, out = world.env.main(
        "--correct",
        "reclassify",
        "--cut",
        CUTS[-1],
        "--payee",
        PERSON,
        "--type",
        "PIX",
        "--direction",
        "out",
        "--min-amount",
        "1000",
        "--label",
        "rent",
        "--text",
        "demo: test",
    )
    assert rc == 0, out

    def log():
        return [
            world.env.db().execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]  # noqa: S608 - fixed names
            for t in ("corrections", "decisions")
        ]

    n = log()
    after, _, _ = world.report("none")
    before, after = before.decode(), after.decode()
    assert log() == n  # nothing deleted, nothing added to the store's log
    for title in (
        "Headline cashflow",
        "Outflow by category",
        "Transfers to people (purpose not stated)",
    ):
        assert section(before, title).replace(" --no-demo", "") == section(after, title).replace(
            " --no-demo", ""
        )
    assert "| rent |" not in section(after, "Outflow by category")
    demo = section(
        after, "Example corrections (demonstration, chosen by a script, not by the person)"
    )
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


# A loan instalment seen only in the credit operations joins the one account loan it continues.


def test_the_database_refuses_changes_to_stored_paragraphs(conn):
    report.prose(
        conn, Stub(["Five are unknown: 5."]), "U", "haiku", {"rows_labelled_unknown": 5}, "fallback"
    )
    assert cached(conn) == 1
    for sql in ("UPDATE prose_cache SET text='x'", "DELETE FROM prose_cache"):
        with pytest.raises(sqlite3.DatabaseError, match="prose_cache is append-only"):
            conn.execute(sql)
    assert cached(conn) == 1

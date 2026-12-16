"""The five engines, the sandbox and the results file. Synthetic rows, scripted model, no real call."""
import io
import json
import os
import re
from contextlib import redirect_stdout

import pytest

from cashflow.paths import under
from test_judgment import CPF, MEI, PERSON, REPLIES

from cashflow import llm
from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.engines import engines as en
from cashflow.engines import sandbox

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


class Lab:
    """Three cuts of the synthetic world, and contexts that read its store."""

    def __init__(self, env, out):
        self.dir, self.store, self.out = env.dir, under(env.root).work(7), str(out)

    def ctx(self, client=None):
        c = en.Context(7, self.store, self.out, client, first=CUTS[0])
        c.today = "2026-12-15"
        _, rows, _ = c.at(CUTS[0])
        tax = next(e for e in rows if e["cents"] == 120001)
        rent = next(e for e in rows if e["name"].startswith("Person "))
        c._req = [dict(REQS[0], key=rent["dkey"]), dict(REQS[1], tx=tax["key"])] + REQS[2:]
        return c


@pytest.fixture
def lab(env, tmp_path, monkeypatch):
    for c in CUTS:
        env.cut(c)

    def real_call(*a):
        raise AssertionError("real call")

    monkeypatch.setattr(llm.ClaudeCodeClient, "_send", real_call)
    return Lab(env, tmp_path / "engines")


def test_regenerate_sends_every_row_masked_and_replays_without_a_call(lab):
    fake = Scripted()
    res, calls = lab.ctx(fake).run("regenerate", CUTS[1])
    _, rows, _ = lab.ctx().at(CUTS[1])
    sent = [x for x in fake.prompts[0].split("\n") if re.match(r"^\d{4}-\d\d: ", x)]
    assert sum(len(x[9:].split(", ")) for x in sent) == len(rows)
    for secret in (CPF, PERSON.split()[0], MEI.split()[1], MEI.split()[0]):
        assert secret.lower() not in fake.prompts[0].lower()
    again, _ = lab.ctx(None).run("regenerate", CUTS[1])  # no client: the stored reply
    assert (again, len(calls)) == (res, 1)
    with pytest.raises(en.NotRun):
        lab.ctx(None).run("regenerate", CUTS[1], "repeat")


def test_a_wrong_sum_is_measured_and_never_repaired(lab):
    e, _, _, _ = en.measure(lab.ctx(Scripted(wrong=7.5)), "regenerate", CUTS[0])
    g = e["ledger"]["category_months_against_own_labels"]
    assert (g["totals_differing"], g["sum_of_differences"], g["largest_difference"]) == (1, "7.50", "7.50")
    assert e["ledger"]["month_totals"]["totals_differing"] == 0


def test_the_prompt_is_stopped_if_a_name_gets_in(lab):
    fake = Scripted()
    c = lab.ctx(fake)
    c._req[2] = dict(c._req[2], text="pix para " + PERSON)
    with pytest.raises(pv.PrivacyError):
        c.run("regenerate", CUTS[0], "corrected")
    assert fake.prompts == []


def test_drift_between_two_runs_and_in_settled_months(lab):
    a, _ = lab.ctx(Scripted("unknown")).run("regenerate", CUTS[0])
    b, _ = lab.ctx(Scripted("cash")).run("regenerate", CUTS[0], "repeat")
    _, rows, _ = lab.ctx().at(CUTS[0])
    assert en.label_gap(a["labels"], b["labels"], rows)["rows_differing"] == len(rows)
    assert en.gap(a["cells"], b["cells"])["totals_differing"] > 0
    later, _ = lab.ctx(Scripted("cash")).run("regenerate", CUTS[1])
    c = lab.ctx()
    _, r0, _ = c.at(CUTS[0])
    _, r1, _ = c.at(CUTS[1])
    s = en.settled(a, later, r0, r1, CUTS[0])
    assert (s["closed_months"], s["closed_months_changed"], s["late_or_changed_ledger_rows"]) == (1, 1, 0)
    ours = [c.run("ours", k)[0] for k in CUTS[:2]]
    s = en.settled(ours[0], ours[1], r0, r1, CUTS[0])
    assert (s["closed_months_changed"], s["labels"]["rows_differing"]) == (0, 0)


def test_ai_code_is_written_once_and_rerun_later_without_a_call(lab):
    fake = Scripted()
    lab.ctx(fake).run("ai_code", CUTS[0])
    res, _ = lab.ctx(fake).run("ai_code", CUTS[2])
    assert len(fake.prompts) == 1
    _, rows, _ = lab.ctx().at(CUTS[2])
    assert en.gap(res["cells"], en.split(CUTS[2][:7], res["labels"], rows))["totals_differing"] == 0
    assert PERSON.split()[0].lower() not in fake.prompts[0].lower()


def test_refused_code_is_asked_again_once_with_the_reason(lab):
    fake = Scripted(raw=["```python\nimport os\ndef analyse(rows):\n    return {}\n```"])
    _, calls = lab.ctx(fake).run("ai_code", CUTS[0])
    assert len(calls) == 2
    assert "import of os is not allowed" in fake.prompts[1]
    with pytest.raises(en.NotRun):
        lab.ctx(Scripted(raw=["nothing", "nothing"])).run("ai_code", CUTS[0], "repeat")


def test_resolve_once_has_our_labels_and_reports_what_does_not_fit(lab, monkeypatch):
    c = lab.ctx()
    assert c.run("resolve_once", CUTS[0])[0]["labels"] == c.run("ours", CUTS[0])[0]["labels"]
    ops = ({"1": ("reclassify", {"key": c._req[0]["key"], "label": "housing"}),
            "2": ("spread", {"tx": [c._req[1]["tx"]], "months": 12}),
            "3": ("view", {"title": "t", "direction": "out", "max_cents": 2000, "group_by": "month", "measure": "sum"}),
            "4": "não cabe", "5": "não cabe"}, [])
    monkeypatch.setattr(en, "typed", lambda *a, **kw: ops)
    monkeypatch.setattr(en, "FIRST", CUTS[0])
    for cut in CUTS:
        got = {}
        for engine in ("resolve_once", "ours"):
            res, _ = c.run(engine, cut, "corrected")
            _, rows, _ = c.at(cut)
            got[engine] = [en.outcome(r, res, rows, cut, c._req, None)["outcome"] for r in c._req]
        assert got["resolve_once"] == ["absorbed"] + ["refused"] * 4, cut
        assert got["ours"] == ["absorbed"] * 3 + ["refused"] * 2, cut


def test_rules_only_uses_no_model_decision_and_leaves_more_unknown(lab):
    c = lab.ctx()
    _, rows, _ = c.at(CUTS[2])
    r, o = (c.run(e, CUTS[2])[0] for e in ("rules_only", "ours"))
    assert en.share_of(rows, r["labels"], "unknown")["rows"] > en.share_of(rows, o["labels"], "unknown")["rows"]
    res, calls = c.run("rules_only", CUTS[2], "corrected")
    assert (calls, sorted(res["not_supported"])) == ([], ["1", "2", "3", "4", "5"])
    got = en.corrected(c, "rules_only", CUTS[2], r)["requests"]
    assert [q["outcome"] for q in got] == ["refused"] * 5
    assert [q["typed_command"]["outcome"] for q in got[:2]] == ["absorbed"] * 2


@pytest.fixture
def trip(monkeypatch):
    """The journey of request 4, on days the synthetic world has."""
    monkeypatch.setattr(en, "TRIP", ("2026-01-08", "2026-01-12"))


def test_requests_ignored_in_silence_are_accepted_but_wrong(lab, trip):
    c = lab.ctx(Scripted())
    res, _ = c.run("regenerate", CUTS[0], "corrected")
    _, rows, _ = c.at(CUTS[0])
    got = [en.outcome(r, res, rows, CUTS[0], c._req, res)["outcome"] for r in c._req]
    assert got == ["accepted but wrong"] * 5
    res["not_done"] = ["4: sem como"]
    assert en.outcome(c._req[3], res, rows, CUTS[0], c._req, res)["outcome"] == "refused"


def test_a_date_group_is_checked_against_the_rows(lab, trip):
    c = lab.ctx()
    res, _ = c.run("ours", CUTS[0])
    _, rows, _ = c.at(CUTS[0])
    req = c._req[3]
    inside = [e for e in rows if "2026-01-08" <= e["date"] <= "2026-01-12"]
    labels = dict(res["labels"], **{e["key"]: "viagem" for e in inside})
    good = dict(res, labels=labels, cells=en.split("2026-01", labels, rows))
    assert en.outcome(req, good, rows, CUTS[0], c._req[3:], res)["outcome"] == "absorbed"
    stale = dict(good, cells=res["cells"])  # says it moved them, and did not change the sums
    assert en.outcome(req, stale, rows, CUTS[0], c._req[3:], res)["outcome"] == "partly"


@pytest.mark.parametrize("shift, want", [(0, "absorbed"), (300, "accepted but wrong")])
def test_a_savings_rate_is_checked_against_the_rows(lab, shift, want):
    c = lab.ctx()
    res, _ = c.run("ours", CUTS[0])
    _, rows, _ = c.at(CUTS[0])
    extra = dict(rows[0], key="pay", direction="in", cents=1000000, dkey="pay")
    more, lab_of = rows + [extra], dict(res["labels"], pay="salary")
    spent = sum(e["cents"] for e in rows if e["direction"] == "out" and lab_of[e["key"]] not in jd.INTERNAL + ("taxes_fees",))
    rate = int(round(10000.0 * (1000000 - spent) / 1000000))
    r = dict(res, labels=lab_of, tables={"5": {"total": {"taxa": rate + shift}}})
    assert en.outcome(c._req[4], r, more, CUTS[0], c._req[3:], res)["outcome"] == want


def test_work_done_counts_even_if_the_model_lists_it_as_not_done(lab):
    c = lab.ctx()
    res, _ = c.run("ours", CUTS[0])
    _, rows, _ = c.at(CUTS[0])
    labels = {e["key"]: "housing" if e["dkey"] == c._req[0]["key"] else res["labels"][e["key"]] for e in rows}
    done = dict(res, labels=labels, cells=en.split("2026-01", labels, rows), not_done=["1: aplicado"])
    assert en.outcome(c._req[0], done, rows, CUTS[0], c._req, res)["outcome"] == "absorbed"
    same = dict(res, not_done=["1: aplicado"])
    assert en.outcome(c._req[0], same, rows, CUTS[0], c._req, res)["outcome"] == "refused"


def test_labels_without_sums_are_reported_with_their_cost(lab):
    c = lab.ctx()
    _, rows, _ = c.at(CUTS[0])
    _, refs, _ = en.compact(rows, pv.deny_words(c.conn))
    ref = next(k for k, v in refs.items() if v == c._req[0]["key"])
    half = json.dumps({"labels": {ref: "housing"}, "months": {}})
    c = lab.ctx(Scripted(raw=[half, half]))
    got = en.corrected(c, "regenerate", CUTS[0], None)
    assert (got["status"], got["cost"]["calls"]) == ("no complete analysis", 2)
    assert [q["outcome"] for q in got["requests"]] == ["partly"] + ["refused"] * 4


def test_asked_without_a_complete_answer_is_not_the_same_as_never_asked(lab):
    bad, _ = en.entry(lab.ctx(Scripted(raw=["{}", "{}"])), "regenerate", CUTS[0], None)
    got = (bad["status"], bad["cost"]["calls"], len(bad["model_ids"]))
    assert got == ("no complete analysis", 2, 1)
    path = os.path.join(lab.out, "u7", "regenerate", "%s-base.call.json" % CUTS[0])
    rec = en._read(path)
    en._write(path, dict(rec, calls=rec["calls"][:1]))  # one paid reply, and the model is off
    one, _ = en.entry(lab.ctx(None), "regenerate", CUTS[0], None)
    assert (one["status"], one["cost"]["calls"]) == ("no complete analysis", 1)


def test_our_models_come_from_the_stored_calls(lab):
    c = lab.ctx()
    found = c.conn.execute("SELECT model_id FROM llm_calls WHERE cut<=?", (CUTS[0],))
    want = sorted({m for (m,) in found})
    e, _ = en.entry(c, "ours", CUTS[0], None)
    assert e["model_ids"] == want
    assert want
    assert en.entry(c, "rules_only", CUTS[0], None)[0]["model_ids"] == []


def test_a_sentence_with_a_possible_name_is_withheld():
    assert "withheld" in en.sentence("uma finalidade clara", set())
    assert en.sentence("os gastos subiram", set()) == "os gastos subiram"


def test_experiment_limit_stops_before_the_call(lab, monkeypatch):
    fake = Scripted()
    monkeypatch.setattr(en, "MAX_CALLS", 1)
    lab.ctx(fake).run("regenerate", CUTS[0])
    with pytest.raises(llm.BudgetExceeded):
        lab.ctx(fake).run("regenerate", CUTS[1])
    assert len(fake.prompts) == 1


def test_the_store_is_never_written(lab):
    with open(lab.store, "rb") as f:
        before = f.read()
    c = lab.ctx(Scripted())
    for e in en.ENGINES:
        c.run(e, CUTS[0])
    with open(lab.store, "rb") as f:
        assert f.read() == before


def test_cli_replays_by_default_and_says_what_is_missing(lab):
    out = io.StringIO()
    base = ["--user", "7", "--store", lab.store, "--out", lab.out, "--export-dir", lab.dir, "--first", CUTS[0]]
    with redirect_stdout(out):
        assert en.main(base + ["--engine", "regenerate", "--cut", CUTS[0]]) == 1
        assert en.main(base + ["--engine", "ours", "--cut", CUTS[0]]) == 0
        assert en.main(base + ["--engine", "ours", "--cut", CUTS[0], "--model", "fake:" + REPLIES]) == 0
    assert "not run: no stored reply" in out.getvalue()


def test_entries_survive_the_file_and_gaps_say_why(lab, tmp_path):
    e, _ = en.entry(lab.ctx(Scripted()), "regenerate", CUTS[0], None)
    miss, _ = en.entry(lab.ctx(None), "regenerate", CUTS[2], None)
    assert miss["status"] == "not run"
    assert miss["reason"]
    path = tmp_path / "r.json"
    en.save({"about": {}, "engines": {"regenerate": {"U1": {en.CUTS[0]: e, en.CUTS[1]: miss}}}}, str(path))
    got = en.load(str(path))["engines"]
    assert got["regenerate"]["U1"][en.CUTS[0]]["shown"]["categories"] == e["shown"]["categories"]
    assert got["ours"]["U3"][en.CUTS[2]]["status"] == "not run"
    text = path.read_text(encoding="utf-8")
    for secret in (CPF, PERSON, "Person A", "id:", "merchant:"):
        assert secret not in text


# ------------------------------------------------------------------------------------------ the sandbox
def refused(body, head=""):
    with pytest.raises(sandbox.Refused):
        sandbox.run("%s\ndef analyse(rows):\n    %s\n" % (head, body), [])


@pytest.mark.parametrize("head", [
    "import os", "import sys", "import subprocess", "from os import path", "import socket", "import builtins",
    "from re import sre_compile", "import collections.abc", "from . import x", "from re import *"])
def test_imports(head):
    refused("return 1", head)


@pytest.mark.parametrize("body", [
    "return ().__class__", "return rows.__class__.__mro__", "return re.enum.sys", "return '{0.__class__}'.format(rows)",
    "return __builtins__", "return __import__('os')", "return (x for x in rows).gi_frame", "return analyse.__globals__",
    "return f'{rows.__class__}'", "rows.append = 1", "global x"])
def test_attributes_dunders_and_formats(body):
    refused(body, "import re")


@pytest.mark.parametrize("head", ["class A: pass", "@__import__\ndef f(): pass"])
def test_classes_and_decorators(head):
    refused("return 1", head)


@pytest.mark.parametrize("call", [
    "open('/etc/passwd')", "eval('1')", "exec('1')", "getattr(rows, 'append')", "type(rows)", "vars()", "globals()",
    "compile('1', '', 'eval')", "input()", "breakpoint()"])
def test_missing_builtins_fail_at_run_time(call):
    got, why = sandbox.run("def analyse(rows):\n    return %s\n" % call, [])
    assert got is None
    assert "NameError" in why


def test_module_copies_hold_only_the_listed_names():
    got, why = sandbox.run("import re, datetime\ndef analyse(rows):\n    return [bool(re.search('a', 'ba')), "
                           "datetime.date.fromisoformat('2026-01-03').weekday()]\n", [])
    assert (got, why) == ([True, 5], None)
    refused("return datetime.date.today()", "import datetime")


@pytest.mark.parametrize("body, limit, want", [
    ("while True:\n        pass", {"seconds": 1}, "time limit|killed"),
    ("x = []\n    while True:\n        x.append('a' * 1000000 + str(len(x)))", {"memory_mb": 200}, "memory|killed"),
], ids=["time", "memory"])
def test_limits(body, limit, want):
    got, why = sandbox.run("def analyse(rows):\n    %s\n" % body, [], **limit)
    assert got is None
    assert re.search(want, why)


def test_an_error_in_the_code_names_its_line():
    _, why = sandbox.run("def analyse(rows):\n    return 1 / 0\n", [])
    assert "ZeroDivisionError at line 2" in why


# ------------------------------------------------------------------------------------------ the committed results file
@pytest.mark.parametrize("cut", en.CUTS)
@pytest.mark.parametrize("user", ["U1", "U2", "U3"])
@pytest.mark.parametrize("engine", en.ENGINES)
def test_schema(engine, user, cut):
    """As the page will read it."""
    e = en.load()["engines"][engine][user][cut]
    assert e["status"] in ("measured", "not run", "no complete analysis")
    if e["status"] != "measured":
        assert e["reason"]
        return
    for k in ("shown", "unknown", "ledger", "cost", "same_input_twice", "corrections"):
        assert k in e
    assert cut[:7] in set(e["shown"]["monthly"])
    for r in e["corrections"]["requests"]:
        assert r["outcome"] in ("absorbed", "partly", "refused", "accepted but wrong", "not run")


def test_results_of_another_ledger_are_named_and_not_replaced_by_accident():
    assert "before the overdraft fix" in en.load()["about"]["ledger"]
    with pytest.raises(SystemExit, match="another ledger"):
        en.main(["--collect"])


GENERIC = {"marco"}  # in the public name list, but here only the month of March ("março")


@pytest.fixture(scope="module")
def text():
    with open(en.RESULTS, encoding="utf-8") as f:
        return f.read()


def test_no_listed_name(text):
    found = set(re.findall(r"[a-z]+", pv.fold(text))) & pv.NAMES
    assert found - GENERIC == set()
    for line in text.splitlines():
        if "marco" in re.findall(r"[a-z]+", pv.fold(line)):
            assert "março" in line


def test_no_document_number_and_no_decision_key(text):
    assert pv.CPF_LIKE.search(text) is None
    assert re.search(r"\b(id|merchant|desc|row|label|tx):[0-9a-f]{6}", text) is None


def test_no_unmasked_descriptor(text):
    """Payees appear in one place, the relabel request, as a pseudonym. Everything else is a category, a number or a
    sentence; a bank descriptor would show as a run of capitals, a withheld name or a payee field."""
    assert re.search(r"\b[A-ZÀ-Ý]{3,}[ *]+[A-ZÀ-Ý]{2,}", text) is None
    assert "name withheld" not in text
    for path, value in json.loads(text):
        assert not re.search(r"/(payee|name|descriptor|key|tx|K\d+)(/|$)", path)
        if re.search(r"\b(Person|Business) [A-Z]", str(value)):
            assert re.search(r"/corrections/requests/#0/text$", path)
        if "/categories/#" in path:
            assert isinstance(value, list), path
            assert value[1] in jd.CATEGORIES

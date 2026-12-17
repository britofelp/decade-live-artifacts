"""The exploration's data and the live test, with an invented case source and a fake model."""

import json
import os
import re
import threading

import pytest

from benchmark.conversations import cases as conversations
from cashflow import llm
from cashflow.engines import compare
from cashflow.web import explore


def test_missing_results_stay_missing(tmp_path):
    page = explore.page(str(tmp_path / "none.json"), str(tmp_path / "none2.json"))
    assert page["first"] is None
    for users in page["results"]["engines"].values():
        for cuts in users.values():
            assert all(
                e == {"status": "not run", "reason": "never measured"} for e in cuts.values()
            )
    for cuts in page["against"].values():
        for lines in cuts.values():
            assert not any(line[k] for line in lines for k in ("better", "worse", "same"))


def test_an_engine_that_did_not_run_is_neither_beaten_nor_ahead():
    page = explore.page()
    data = page["results"]["engines"]
    assert data["ai_code"]["U3"]["2026-04-30"]["status"] == "not run"
    for line in page["against"]["U3"]["2026-04-30"]:
        assert "ai_code" not in line["better"] + line["worse"] + line["same"]


def test_where_ours_loses_is_listed():
    lines = {x["measure"]: x for x in explore.page()["against"]["U1"]["2026-04-30"]}
    assert "ai_code" in lines["absorbed"]["worse"]
    assert {"ai_code", "regenerate", "rules_only"} <= set(lines["calls"]["worse"])
    assert "regenerate" in lines["sums"]["better"]
    u2 = {x["measure"]: x for x in explore.page()["against"]["U2"]["2026-04-30"]}
    assert u2["unknown"]["worse"] == ["regenerate"]


def test_both_prompts_are_there_and_differ():
    page = explore.page()
    assert page["prompt"] == compare.REGENERATE != page["first"]["prompt"]
    tried = page["first"]["cuts"]["2026-05-31"]
    assert tried["status"] == "no complete analysis"  # asked and paid for: not the same as not run


def case(name, bucket="happy"):
    return {
        "id": name, "title": name, "part": "invented", "bucket": bucket, "user": "easy", "why": "x",
        "steps": [{"id": "m1", "do": "first_run", "cut": "2026-01-31"}],
        "expect": [
            {"check": "totals", "at": "m1", "cells": {"2026-01|in": 100}},
            {"check": "labels", "at": "m1", "labels": [{"id": "acc|1|2", "accept": ["housing"]}]},
        ],
    }  # fmt: skip


def result(name, run, right, status="ok", usage=None, bucket="happy"):
    use = {"calls": 1, "cost_usd": 0.5} if usage is None else usage
    return {
        "case": name, "run": run, "status": status, "why": None, "bucket": bucket,
        "steps": {"same-opening": {"do": "first_run", "usage": use}}, "answers": {},
        "measures": {"totals": {"right": right, "cells": 2}} if status == "ok" else {},
    }  # fmt: skip


@pytest.fixture
def bench(tmp_path):
    """bench(engine, model, *results) writes them as benchmark/run.py does."""
    (tmp_path / "benchmark" / "cases").mkdir(parents=True)
    for one in (case("a"), case("b", "edge")):
        path = tmp_path / "benchmark" / "cases" / (one["id"] + ".json")
        path.write_text(json.dumps(one), encoding="utf-8")

    def write(engine, model, *results, where="main"):
        path = tmp_path / "results" / where / (engine + ".jsonl")
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [{"engine": engine, "model": model}, *results]
        path.write_text("\n".join(map(json.dumps, lines)), encoding="utf-8")

    write.read = lambda: explore.benchmark(str(tmp_path / "benchmark"), str(tmp_path / "results"))
    return write


def test_no_benchmark_folder_means_no_cases_and_no_results(tmp_path):
    got = explore.benchmark(str(tmp_path / "no"), str(tmp_path / "nor"))
    assert got == {"cases": [], "engines": {}, "other": [], "beside": {}}


def test_cases_show_without_row_ids_before_anything_has_run(bench):
    got = bench.read()
    assert [c["id"] for c in got["cases"]] == ["a", "b"] and got["engines"] == {}
    assert got["cases"][0]["expect"][1] == {
        "check": "labels", "at": "m1", "labels": 1, "accept": ["housing"],
    }  # fmt: skip
    assert "acc|1|2" not in json.dumps(got)


def test_benchmark_counts_are_pooled_and_shared_steps_cost_once(bench):
    bench("ours", "claude", result("a", 1, 2), result("b", 1, 1, bucket="edge"), result("a", 2, 0))
    mine = bench.read()["engines"]["ours"]
    assert mine["runs"] == ["1", "2"]
    assert mine["pooled"]["all"]["measures"]["totals"] == {"right": 3, "cells": 6}
    assert mine["by_run"]["2"]["all"]["measures"]["totals"] == {"right": 0, "cells": 2}
    assert mine["pooled"]["edge"]["measures"]["totals"] == {"right": 1, "cells": 2}
    assert mine["pooled"]["all"]["usage"] == {"calls": 2, "cost_usd": 1.0}  # one opening, two runs


def test_a_case_that_did_not_run_and_an_unreported_cost_are_not_zero(bench):
    none = {"calls": None, "cost_usd": None}
    skipped = dict(result("a", 1, 0, "not_run"), steps={})
    bench("ours", "claude", skipped, result("b", 1, 1, usage=none))
    line = bench.read()["engines"]["ours"]["pooled"]["all"]
    assert line["status"] == {"not_run": 1, "ok": 1}
    assert line["measures"]["totals"]["cells"] == 2
    assert line["usage"] == {"calls_not_reported": 1, "cost_usd_not_reported": 1}


def test_the_benchmarks_own_fakes_are_never_shown_as_engines(bench):
    bench("perfect", "none", result("a", 1, 2))
    bench("ours", "fake-x", result("a", 1, 2))
    got = bench.read()
    assert got["engines"] == {} and got["other"] == ["ours", "perfect"]


class Invented:
    """Two small cases; run() spends one call."""

    def __init__(self):
        self.ran, self.hold = [], None

    def listing(self):
        return [{"id": "c1", "title": "One"}, {"id": "c2", "title": "Two"}]

    def estimate(self, case, engine):
        return {"calls": 2, "cost_usd": 0.25}

    def run(self, case, engine, client):
        if self.hold:
            self.hold[0].set()
            self.hold[1].wait(10)
        self.ran.append((case, engine))
        return {"right": 1, "of": 1}


def limited(tmp_path, calls=0, cost=0.0):
    """The real client with a budget of its own. These tests never make it call."""
    path = tmp_path / "budget.json"
    spent = {"calls": calls, "cost_usd": cost, "tokens_in": 0, "tokens_out": 0}
    path.write_text(json.dumps(spent))
    return llm.ClaudeCodeClient(str(path), max_calls=10, max_cost=1.0)


@pytest.fixture
def live(tmp_path):
    made = explore.LiveTest(object(), "fake", threading.Lock(), str(tmp_path / "live"), Invented())
    made.folder = tmp_path / "live"
    return made


def test_without_a_model_it_is_refused(tmp_path):
    cases = Invented()
    off = explore.LiveTest(None, "none", threading.Lock(), str(tmp_path / "live"), cases)
    assert off.status()["why"] == "live.off.model"
    for step in (lambda: off.estimate("c1", "ours"), lambda: off.run("x")):
        with pytest.raises(explore.Refused):
            step()
    assert cases.ran == []


def test_the_cost_comes_first_and_one_estimate_allows_one_run(live):
    with pytest.raises(explore.Refused, match="live.error.estimate"):
        live.run("guess")
    old = live.estimate("c1", "ours")["token"]
    made = live.estimate("c2", "ai_code")
    assert made["estimate"] == {"calls": 2, "cost_usd": 0.25}
    with pytest.raises(explore.Refused):
        live.run(old)  # a newer estimate took its place
    live.run(made["token"])
    with pytest.raises(explore.Refused):
        live.run(made["token"])
    assert live.cases.ran == [("c2", "ai_code")]


@pytest.mark.parametrize("case, engine", [("c9", "ours"), ("c1", "mine"), ("import os", "ours")])
def test_only_listed_cases_and_engines(live, case, engine):
    with pytest.raises(explore.Refused, match="live.error.lists"):
        live.estimate(case, engine)


def test_the_result_is_saved_apart_from_the_official_ones(live):
    before = os.stat(compare.RESULTS).st_mtime_ns
    live.run(live.estimate("c1", "ours")["token"])
    (saved,) = live.folder.iterdir()
    record = json.loads(saved.read_text(encoding="utf-8"))
    assert (record["case"], record["official"]) == ("c1", False)
    assert os.stat(compare.RESULTS).st_mtime_ns == before


def test_a_second_run_is_refused_while_one_is_out(live):
    started, go = threading.Event(), threading.Event()
    live.cases.hold = (started, go)
    first = threading.Thread(target=live.run, args=(live.estimate("c1", "ours")["token"],))
    first.start()
    assert started.wait(10)
    token = live.estimate("c2", "ours")["token"]
    with pytest.raises(explore.Refused, match="live.error.busy"):
        live.run(token)
    go.set()
    first.join(10)
    live.cases.hold = None
    live.run(token)  # the refusal did not use up the estimate
    assert live.cases.ran == [("c1", "ours"), ("c2", "ours")]


@pytest.mark.parametrize("spent", [{"calls": 9}, {"cost": 0.9}])
def test_a_run_that_would_pass_the_shared_limit_is_refused(live, tmp_path, spent):
    live.client = limited(tmp_path, **spent)
    with pytest.raises(explore.Refused, match="live.error.limit"):
        live.estimate("c1", "ours")


def test_what_is_left_of_the_shared_limit_is_shown(live, tmp_path):
    live.client = limited(tmp_path, calls=4, cost=0.5)
    assert live.estimate("c1", "ours")["left"] == {"calls": 6, "cost_usd": 0.5}


def test_results_kept_beside_the_main_ones_are_read_apart(bench):
    lines = result("a", 1, 2), result("b", 1, 1, bucket="edge"), result("a", 2, 0)
    bench("ours", "claude", *lines)
    alone = bench.read()["engines"]
    bench("ours", "claude-sonnet", *lines, where="sonnet")
    bench("ours", "claude", *lines, where="second")
    got = bench.read()
    assert got["engines"] == alone and got["other"] == []
    beside = got["beside"]["ours"]
    assert set(beside) == {"sonnet", "after_names_fix"}
    assert beside["after_names_fix"]["cases"] == alone["ours"]["cases"]


def test_the_cost_of_a_new_month_counts_a_shared_step_once_and_is_never_a_guess(bench):
    def month(name, run, cost):
        one = result(name, run, 1)
        step = {"do": "new_month", "usage": {"calls": 1, "cost_usd": cost}}
        return dict(one, steps=dict(one["steps"], **{"month-two": step}))

    bench("ours", "claude", month("a", 1, 0.2), month("b", 1, 0.2), month("a", 2, 0.4))
    got = bench.read()["engines"]["ours"]["new_month"]
    assert got["steps"] == 2 and got["cost_usd"] == pytest.approx(0.3)
    bench("ours", "claude", month("a", 1, 0.2), month("a", 2, None))
    assert bench.read()["engines"]["ours"]["new_month"] == {"steps": 2}
    bench("ours", "claude", result("a", 1, 2))
    assert bench.read()["engines"]["ours"]["new_month"] == {"steps": 0}


# ------------------------------------------------------------ the committed results
def test_a_checkout_without_runs_shows_every_result():
    """Read from benchmark/results/, never from runs/."""
    b = explore.page()["benchmark"]
    assert set(b["engines"]) == set(compare.ENGINES)
    assert {(e, k) for e, x in b["beside"].items() for k in x} == {
        ("regenerate", "sonnet"),
        ("ai_code", "sonnet"),
        ("regenerate", "before_wording_fix"),
        ("ai_code", "before_wording_fix"),
        ("ours", "after_names_fix"),
        ("resolve_once", "after_names_fix"),
    }
    done = {
        e: x["pooled"]["all"]["measures"]["requests"].get("done") for e, x in b["engines"].items()
    }
    # rules_only did none: the counter is absent beside its total of 17, and the page shows 0 of 17
    want = {"ours": 7, "ai_code": 12, "regenerate": 10, "resolve_once": 3, "rules_only": None}
    assert done == want


def test_a_result_that_is_not_there_is_absent_and_never_zero(tmp_path):
    b = explore.benchmark(results=str(tmp_path))
    assert b["engines"] == {} and b["beside"] == {} and len(b["cases"]) == 42


def test_the_committed_results_are_few_sorted_and_hold_no_reply_prompt_or_row():
    paths = [
        os.path.join(folder, name)
        for folder, _, names in os.walk(explore.BENCH_RESULTS)
        for name in names
        if os.path.basename(folder) != "pages" and not folder.endswith("conversations")
    ]
    assert len(paths) == 11
    for path in paths:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        _, *lines = map(json.loads, text.splitlines())
        order = [(x["run"], x["case"]) for x in lines]
        assert order == sorted(order) and len(order) == len(set(order))
        assert not [k for k in ('"text":', '"rows": [', '"message":', '"prompt') if k in text], path


def test_a_conversation_about_a_provided_person_is_kept_as_amounts_only():
    """Replies about the two invented people are kept in full. Those about U1 to U3 may name
    somebody, so only the amounts in them are, and a word the case itself requires."""
    turns = {c.id: c.turns for c in conversations.load_all()}
    provided = 0
    for engine in ("ours", "regenerate", "ai_code", "ours_before"):
        path = os.path.join(explore.BENCH_RESULTS, "conversations", engine + ".jsonl")
        with open(path, encoding="utf-8") as f:
            lines = [json.loads(line) for line in f]
        order = [(x["run"], x["case"]) for x in lines]
        assert order == sorted(order) and len(order) == len(set(order))
        for x in lines:
            for turn, reply in zip(turns[x["case"]], x["replies"]):
                if turn.user in ("casa", "lia"):
                    continue
                provided += 1
                amounts, words = re.fullmatch(
                    r"((?:R\$ -?[\d,]+\.\d\d ?)*)(.*)", reply["text"]
                ).groups()
                for word in words.split():
                    assert any(re.fullmatch(p, word) for p in turn.must_say), word
                assert not {"page", "code", "error"} & set(reply)
                assert not any(figure["rows"] for figure in reply["figures"])
    # 88 turns about U1 to U3 in the 36 added cases and 6 in the first 82, in each of three runs of
    # three engines; and the 6 in the single run of ours before the fixes
    assert provided == (88 + 6) * 3 * 3 + 6


def test_the_old_request_results_carry_their_warning():
    assert "valid from the day" in explore.page()["results"]["about"]["request_wording"]


# ------------------------------------------------------------ the conversation benchmark
def test_the_conversation_totals_are_those_inc11_check_prints():
    """docs/worklog/research/scripts/inc11_talk_results.py check, summed over the properties."""
    c = explore.page()["conversations"]

    def total(where):
        return {e: (x["right"], x["of"]) for e, x in where.items()}

    every = {
        e: tuple(
            sum(c["properties"][p][e][k] for p in explore.TALK_PROPERTIES) for k in ("right", "of")
        )
        for e in explore.TALKERS
    }
    assert every == {"ours": (649, 813), "regenerate": (717, 813), "ai_code": (732, 813)}
    assert total(c["groups"]["original"]) == {
        "ours_before": (162, 197),
        "ours": (175, 197),
        "regenerate": (169, 197),
        "ai_code": (177, 197),
    }
    assert total(c["groups"]["added"]) == {
        "ours": (129, 222),
        "regenerate": (208, 222),
        "ai_code": (215, 222),
    }
    assert total(c["groups"]["u1"]) == {
        "ours": (42, 72),
        "regenerate": (67, 72),
        "ai_code": (72, 72),
    }
    assert total(c["groups"]["u2"]) == {
        "ours": (42, 75),
        "regenerate": (68, 75),
        "ai_code": (73, 75),
    }
    assert total(c["groups"]["u3"]) == {
        "ours": (45, 75),
        "regenerate": (73, 75),
        "ai_code": (70, 75),
    }
    assert total(c["same"]) == {"ours": (101, 113), "regenerate": (92, 113), "ai_code": (88, 108)}
    assert [round(x, 2) for x in c["cost"]["ours"]] == [0.39, 0.16, 0.15]
    assert (c["cases"], c["original"], c["added"], c["runs"]) == (118, 82, 36, 3)


def test_ours_before_the_fixes_is_absent_where_it_did_not_run_never_zero():
    groups = explore.page()["conversations"]["groups"]
    assert all("ours_before" not in groups[g] for g in ("added", "u1", "u2", "u3"))


def test_no_saved_conversations_means_none(tmp_path):
    assert explore.conversations(str(tmp_path)) is None


def test_a_bad_conversation_file_shows_not_run(tmp_path, monkeypatch):
    (tmp_path / "ours.jsonl").write_text(
        json.dumps({"case": "no-such-case", "run": 1, "replies": []}) + "\n", encoding="utf-8"
    )
    real = explore.conversations
    monkeypatch.setattr(explore, "conversations", lambda: real(str(tmp_path)))
    page = explore.page(str(tmp_path / "none.json"), str(tmp_path / "none2.json"))
    assert page["conversations"] is None


def test_every_conversation_text_is_in_both_languages():
    texts = {}
    for lang in ("en", "pt"):
        with open(
            os.path.join(os.path.dirname(explore.__file__), "texts", lang + ".json"),
            encoding="utf-8",
        ) as f:
            texts[lang] = {
                k for k in json.load(f) if k.startswith("talk.") or k == "nav.conversations"
            }
    assert texts["en"] == texts["pt"]


# ---------------------------------------------------------------- the overview's fixed sentences


def _texts():
    folder = os.path.join(os.path.dirname(explore.__file__), "texts")
    return {
        lang: json.load(open(os.path.join(folder, lang + ".json"), encoding="utf-8"))
        for lang in ("en", "pt")
    }


def _played(engine):
    with open(os.path.join(explore.CONVERSATIONS, engine + ".jsonl"), encoding="utf-8") as f:
        return {(r["case"], r["run"]): r["replies"] for r in map(json.loads, f) if r}


def test_the_overview_says_the_same_numbers_in_both_languages():
    texts = _texts()
    for k, v in texts["en"].items():
        if k.startswith("ov."):
            assert sorted(re.findall(r"\d+", v)) == sorted(re.findall(r"\d+", texts["pt"][k])), k


def test_what_the_fixes_did_is_what_the_conversation_results_hold():
    groups, said = explore.page()["conversations"]["groups"], _texts()
    got = {
        (g, e): (groups[g][e]["right"], groups[g][e]["of"])
        for g, e in [("original", "ours_before"), ("original", "ours"), ("added", "ours")]
        + [("added", "regenerate"), ("added", "ai_code")]
    }
    assert got == {
        ("original", "ours_before"): (162, 197),
        ("original", "ours"): (175, 197),
        ("added", "ours"): (129, 222),
        ("added", "regenerate"): (208, 222),
        ("added", "ai_code"): (215, 222),
    }
    by_id, later = {c.id: c for c in conversations.load_all()}, explore.pages.added()
    before, after = _played("ours_before"), _played("ours")
    fixed = 0
    for (case, run), replies in after.items():
        if (
            case in later or (case, run) not in before
        ):  # ours before the fixes ran determinism three times, the rest once
            continue
        pairs = zip(
            explore.scoring.detail(by_id[case], before[(case, run)]),
            explore.scoring.detail(by_id[case], replies),
        )
        fixed += sum(
            a is not None and b is not None and a["correct"] is not True and b["correct"] is True
            for a, b in pairs
        )
    assert fixed == 31
    for lang in ("en", "pt"):
        for n in ("162", "175", "197", "31", "129", "208", "215", "222"):
            assert re.search(r"\b%s\b" % n, said[lang]["ov.mean.fixes.p"]), (lang, n)


def test_the_causes_of_our_misses_are_the_ones_counted():
    # docs: 7 causes of the 27 messages ours missed on the new cases, run 1 (21 real faults, 5 arguably too strict, 1 borderline)
    en = _texts()["en"]
    counts = {
        k: int(en["ov.cause.%s.n" % k])
        for k in ("label", "pick", "outside", "period", "track", "mortgage", "other")
    }
    assert list(counts.values()) == [7, 5, 6, 4, 2, 2, 1] and sum(counts.values()) == 27
    assert "27" in en["ov.cause.title"] and all(n in en["ov.cause.note"] for n in ("21", "5", "1"))


def test_the_analyses_table_is_taken_from_the_generated_analyses():
    en = _texts()["en"]
    rows = [k for k in en if k.startswith("ov.an.") and k.endswith(".v")]
    assert len(rows) == 15
    for u, (ok, no) in enumerate(
        zip(en["ov.an.explained.v"].split(" | "), en["ov.an.unexpl.v"].split(" | "))
    ):
        assert round(100 - float(no.rstrip("%")), 1) == float(ok.rstrip("%")), (
            u
        )  # explained = 100% - not explained
    for k in [r for r in rows if r != "ov.an.explained.v"]:
        for u, cell in enumerate(en[k].split(" | "), 1):
            with open(
                os.path.join(explore.paths.ROOT, "analyses", "u%d.md" % u), encoding="utf-8"
            ) as f:
                md = f.read()
            assert all(n in md for n in re.findall(r"\d[\d,]*\.\d+", cell)), (k, u, cell)
    with open(os.path.join(explore.paths.ROOT, "README.md"), encoding="utf-8") as f:
        readme = f.read()
    assert all(c in readme for c in en["ov.meas.first.v"].split(" | ")) and "3,351" in readme

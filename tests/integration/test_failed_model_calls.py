"""A call that fails, or a reply that cannot be read, is never stored as a decision. Invented data."""

import json

import pytest
from tests.helpers.world import CUTS

from cashflow import cli as run
from cashflow import llm
from cashflow.decide import decisions as dec
from cashflow.decide import judgment as jd


def asked(env):
    return [(m, json.loads(p.split("\n", 1)[1])) for m, p in env.prompts]


def by_model(env):
    return (
        env.db()
        .execute(
            "SELECT key, label, reason, source, supersedes FROM decisions WHERE llm_call IS NOT NULL"
        )
        .fetchall()
    )


class Broken(llm.Client):
    """What ClaudeCodeClient returns without `claude` in PATH, or after a timeout."""

    def __init__(self, error="FileNotFoundError"):
        super().__init__()
        self.error, self.calls = error, 0

    def _send(self, model, system, prompt):
        self.calls += 1
        return {"error": self.error}


def with_client(env, client, *a):
    from tests.helpers import builders

    with pytest.MonkeyPatch.context() as m:
        m.setattr(run, "FakeClient", lambda _: client)
        return builders.quiet_main(
            [
                "--user",
                "7",
                "--export-dir",
                env.dir,
                "--runs-root",
                env.root,
                "--model",
                "fake:x",
                *a,
            ]
        )


@pytest.mark.parametrize("error", ["FileNotFoundError", "timeout", "is_error"])
def test_a_failed_call_stores_nothing_says_so_and_is_tried_again(env, error):
    rc, out = with_client(env, Broken(error), "--cut", CUTS[0])
    assert rc == 4, out
    assert by_model(env) == []
    assert "NOT JUDGED" in out
    assert "5 payees" in out
    assert error in out
    assert env.label(env.analysis(CUTS[0]), "shop-0") == "unknown"
    rc, out = env.main("--cut", CUTS[0])
    assert rc == 0
    assert "NOT JUDGED" not in out
    assert env.label(env.analysis(CUTS[0]), "shop-0") == "shopping"


def test_no_later_month_waits_for_a_model_that_does_not_answer(env):
    client = Broken("timeout")
    rc, out = with_client(env, client, "--all-cuts")
    assert rc == 4
    assert client.calls == 2  # one retry in the first month, then the rest goes on without it
    assert by_model(env) == []
    rc, out = env.main("--all-cuts")
    assert rc == 0, out
    assert env.label(env.analysis(CUTS[4]), "shop-4") == "shopping"


def test_the_limit_reached_stores_nothing_and_the_month_is_still_written(env):
    class Spent(Broken):
        def _before(self):
            raise llm.BudgetExceeded("model budget reached: 3 calls, US$1.00")

    rc, out = with_client(env, Spent(), "--cut", CUTS[0])
    assert rc == 3
    assert "model budget reached" in out
    assert "NOT JUDGED" in out
    assert by_model(env) == []
    assert env.label(env.analysis(CUTS[0]), "shop-0") == "unknown"


def test_a_month_judged_only_later_is_not_asked_again_in_the_past(env):
    with_client(env, Broken(), "--cut", CUTS[0])
    env.cut(CUTS[1])
    n = len(env.prompts)
    env.cut(CUTS[0])
    assert len(env.prompts) == n


def reply(env_items, **change):
    good = {"label": "services", "confidence": "high", "reason": "x"}
    return json.dumps({"items": [dict(good, i=i, **change.get("i%d" % i, {})) for i in env_items]})


def fake(tmp_path, *raw):
    p = tmp_path / "replies.json"
    p.write_text(json.dumps({"default": "services", "raw": list(raw)}), encoding="utf-8")
    return "fake:%s" % p


def test_one_invalid_item_gets_one_retry_alone(env, tmp_path):
    an = env.cut(CUTS[0], model=fake(tmp_path, reply([1, 2, 3, 4, 5], i2={"label": "nonsense"})))
    got = asked(env)
    assert [(m, len(x)) for m, x in got] == [("haiku", 5), ("haiku", 1)]
    assert {r[1] for r in by_model(env)} == {"services"}
    assert len(by_model(env)) == 5
    assert env.label(an, "shop-0") == "services"


def test_an_item_invalid_twice_goes_to_sonnet(env, tmp_path):
    bad = {"i2": {"label": "nonsense"}, "i1": {"label": "nonsense"}}
    env.cut(
        CUTS[0],
        model=fake(tmp_path, reply([1, 2, 3, 4, 5], i2=bad["i2"]), reply([1], i1=bad["i1"])),
    )
    assert [(m, len(x)) for m, x in asked(env)] == [("haiku", 5), ("haiku", 1), ("sonnet", 1)]
    assert sorted(r[3] for r in by_model(env)) == ["fake-haiku"] * 4 + ["fake-sonnet"]


def test_an_item_no_model_answers_stays_undecided(env, tmp_path):
    one = reply([1], i1={"label": "nonsense"})
    rc, out = env.main("--cut", CUTS[0], model=fake(
        tmp_path, reply([1, 2, 3, 4, 5], i2={"label": "nonsense"}), one, one, one))  # fmt: skip
    assert rc == 4
    assert "NOT JUDGED" in out
    assert "1 payee" in out
    assert len(by_model(env)) == 4
    assert "invalid model reply" not in {r[2] for r in by_model(env)}


def test_an_old_invalid_reply_decision_is_listed_and_superseded(env):
    env.cut(CUTS[0], model="none")
    c = env.db()
    dec.init(c)
    rows = jd.counted_rows(c)
    key = next(e["dkey"] for e in rows if e["key"].endswith("|shop-0"))
    c.execute(
        "INSERT INTO llm_calls (cut, tier, model_id, fields_sent, items, prompt, reply, ok, error, tokens_in,"
        " tokens_out, cost_usd) VALUES (?,'haiku','m','[]',1,'p','',0,'timeout',0,0,0)",
        (CUTS[0],),
    )
    old = dec.record(c, key, "unknown", "low", "invalid model reply", ["r"], "m", CUTS[0], None, 1)
    c.commit()
    rc, out = env.main("--cut", CUTS[0], model="none")
    assert "1 stored decision" in out
    assert "#%d" % old in out
    an = env.cut(CUTS[0])
    assert env.label(an, "shop-0") == "shopping"
    chain = [(d["id"], d["label"], d["supersedes"]) for d in dec.chain(c, key)]
    assert chain[0] == (old, "unknown", None)  # still there, unchanged
    assert chain[1][1:] == ("shopping", old)


def test_a_cold_check_without_an_answer_writes_no_result(env):
    rc, out = with_client(env, Broken(), "--cold-check", "--cut", CUTS[0])
    assert rc == 4, out
    assert "NOT DONE" in out


def test_a_caller_that_cannot_say_what_is_missing_gets_the_limit_as_an_error(env):
    class Spent(Broken):
        def _before(self):
            raise llm.BudgetExceeded("limit")

    env.cut(CUTS[0], model="none")
    with pytest.raises(llm.BudgetExceeded):
        jd.resolve(env.db(), CUTS[0], Spent())

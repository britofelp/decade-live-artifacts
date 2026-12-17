"""The log under a reply: which steps were taken, what Claude wrote, and why it was not used."""

import json
import threading

import pytest

from cashflow.chat import reuse, steps
from cashflow.web.ui_data import Refused
from tests.helpers.conversation import CUTS, GOOD

QUESTION = "quanto gastei com educação?"


@pytest.fixture
def chat(chat):
    """With nothing read or worded before, so the first question is really asked."""
    store = chat.app._store(7)
    for t in reuse.TABLES:
        store.execute("DROP TABLE IF EXISTS " + t)
    store.commit()
    store.close()
    chat.claude.words = [GOOD]
    return chat


def names(log):
    return [s["step"] for s in log]


def test_each_step_is_kept_with_its_time_and_cost(chat):
    log = chat.say(QUESTION)["log"]
    assert names(log) == ["prepare", "reading", "plan", "figures", "wording", "save"]
    assert all(s["ms"] >= 0 for s in log)
    assert [s["usd"] for s in log if "usd" in s] == [0.01, 0.01]
    assert json.loads(log[1]["reply"])["op"] == "ask" and log[4]["reply"] == GOOD
    assert log[3]["rows"] > 0


def test_a_text_the_checks_turn_down_is_shown_with_the_reason(chat):
    chat.claude.words = ["Foram R$ 999.999,00."]
    r = chat.say(QUESTION)
    assert r["by"] == "code" and "999.999" not in r["text"]
    assert names(r["log"])[-4:] == ["wording", "wording", "fallback", "save"]
    tries = [s for s in r["log"] if s["step"] == "wording"]
    assert all("999.999" in s["reply"] and s["turned_down"] for s in tries)


def test_a_repeated_question_shows_that_nothing_was_called(chat):
    chat.say(QUESTION)
    log = chat.say(QUESTION)["log"]
    assert names(log) == ["prepare", "reading_again", "plan", "figures", "wording_again", "save"]
    assert not [s for s in log if "usd" in s]


def test_the_log_is_still_there_when_the_page_opens_again(chat):
    log = chat.say(QUESTION)["log"]
    assert chat.thread()[-1]["log"] == log


def test_the_step_can_be_followed_while_claude_works(chat):
    seen, real = [], chat.claude.call

    def call(*a):
        # from another request, as the page asks
        t = threading.Thread(target=lambda: seen.append(chat.app.progress(7)))
        t.start()
        t.join(5)
        return real(*a)

    chat.claude.call = call
    assert chat.app.progress(7) == {}
    chat.say(QUESTION)
    assert seen == [{"step": "reading", "try": 1}, {"step": "wording", "try": 1}]
    assert chat.app.progress(7) == {}


def test_a_message_sent_while_the_one_before_is_saved_shows_its_own_step(chat):
    """The reply to the first is out, and its log is closed a little later."""
    before = steps.Log()
    before.on("save")
    chat.app.working.setdefault(7, []).append(before)
    seen, real = [], chat.claude.call

    def call(*a):
        seen.append(chat.app.progress(7)["step"])
        return real(*a)

    chat.claude.call = call
    chat.say(QUESTION)
    assert seen == ["reading", "wording"]
    assert chat.app.progress(7)["step"] == "save"
    chat.app.working[7].remove(before)


def test_nothing_stays_under_way_after_a_message_that_is_refused(chat):
    with pytest.raises(Refused):
        chat.app.chat(7, CUTS[4], " ")
    assert chat.app.progress(7) == {}


def test_without_a_log_the_steps_do_nothing():
    steps.on("reading")
    steps.reply({"ok": True, "text": "x"})
    with pytest.raises(ValueError, match="no such step"):
        steps.Log().on("invented")

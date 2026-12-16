"""Cheap re-runs.

The brief: "First run may be slow and AI-heavy. Later runs reuse judgment already made; marginal cost tracks what changed,
not history size." (docs/00-case-brief.md, P1)

Cost here is what is sent to Claude: how many calls, and how many payees it is asked to sort.
"""

import pytest

from tests.helpers.person import ref

MONTHS = ["2026-%02d" % m for m in range(1, 13)]
LAST = {"02": "28", "04": "30", "06": "30", "09": "30", "11": "30"}
CUTS = [m + "-" + LAST.get(m[5:], "31") for m in MONTHS]
SHOPS = ("ALFAZEMA", "BORBOLETA", "CARAMBOLA", "DAMASCO", "ESMERALDA")


def doc(n):
    return "%014d" % (11000000000100 + n)


def usual(person, months):
    """Five shops paid every month."""
    for m in months:
        for n, shop in enumerate(SHOPS):
            person.pix(m + "-1%d" % n, "Pix enviado %s LTDA" % shop, "%d.00" % (50 + n), doc=doc(n))


def asked(person, run):
    """What one run sent to Claude: (calls, payees)."""
    calls, payees = person.claude.calls, len(person.claude.sorted)
    line = run()
    sent = person.claude.calls - calls, len(person.claude.sorted) - payees
    assert (
        sum(line["model_calls"].values()),
        line["new_keys_to_model"],
    ) == sent  # the ledger says what really happened
    return sent


def test_the_first_run_asks_about_each_payee_once_not_about_each_payment(person):
    usual(person, MONTHS[:6])  # 30 payments, 5 payees
    assert asked(person, lambda: person.run(CUTS[5])) == (1, 5)


def test_running_the_same_month_again_costs_nothing(person):
    usual(person, MONTHS[:3])
    person.run(CUTS[2])
    assert asked(person, lambda: person.run(CUTS[2])) == (0, 0)


def test_a_new_month_with_only_known_payees_costs_nothing(person):
    usual(person, MONTHS[:4])
    person.run(CUTS[2])
    assert asked(person, lambda: person.run(CUTS[3])) == (0, 0)


def test_a_new_month_asks_only_about_the_new_payees(person):
    usual(person, MONTHS[:4])
    person.pix("2026-04-20", "Pix enviado FRAMBOESA LTDA", "70.00", doc=doc(90))
    person.pix("2026-04-21", "Pix enviado GOIABEIRA LTDA", "80.00", doc=doc(91))
    person.run(CUTS[2])
    assert asked(person, lambda: person.run(CUTS[3])) == (1, 2)
    assert all("framboesa" in d or "goiabeira" in d for d in person.claude.sorted[-2:])


@pytest.mark.parametrize("history", [1, 5, 11])
def test_the_cost_of_one_new_payee_is_the_same_after_one_month_or_eleven(person, history):
    usual(person, MONTHS[: history + 1])
    person.pix(MONTHS[history] + "-20", "Pix enviado FRAMBOESA LTDA", "70.00", doc=doc(90))
    for cut in CUTS[:history]:
        person.run(cut)
    assert asked(person, lambda: person.run(CUTS[history])) == (1, 1)


def test_a_correction_and_the_months_after_it_cost_no_sorting(person):
    usual(person, MONTHS[:5])
    person.run(CUTS[2])
    person.correct(
        CUTS[2],
        "Alfazema is groceries",
        lambda r: {"op": "reclassify", "ref": ref(r, "pix enviado alfazema"), "label": "groceries"},
    )
    assert person.figure(CUTS[2], "label:out:groceries", MONTHS[2]) == 5000
    for cut in CUTS[3:5]:
        assert asked(person, lambda cut=cut: person.run(cut)) == (0, 0)


def test_asking_the_same_question_again_never_sorts_a_payee_again(person):
    """A question costs its own calls each time it is asked. What was already decided about the payees is reused."""
    usual(person, MONTHS[:3])
    person.run(CUTS[2])
    sent = len(person.claude.sorted)
    plan = {"op": "ask", "filter": {"direction": "out", "labels": ["services"]}, "facts": ["total"]}
    for text in (
        "How much went to services?",
        "How much went to services?",
        "And what did services cost in all?",
    ):
        assert person.say(CUTS[2], text, plan)["status"] == "answer"
    assert len(person.claude.sorted) == sent


def test_opening_the_page_and_its_figures_costs_nothing(person):
    usual(person, MONTHS[:3])
    person.run(CUTS[2])
    calls = person.claude.calls
    person.app.page(7, CUTS[2])
    person.figure(CUTS[2], "out", MONTHS[2])
    assert person.claude.calls == calls

# Tests

The folder says what a test is for. `conftest.py` marks each test with the name of its folder.

| Folder | What it checks | Tests | Time |
|---|---|---|---|
| `unit/` | One rule, in memory. Opening a database, a server or a process there is an error (`unit/conftest.py`). Folders follow the packages of `cashflow/`. | 2,790 | 14 s |
| `integration/` | Parts working together, over a temporary store or a local server. `test_second_opinion.py` compares the product with figures worked out from the raw exports by other code (`bank.py`). | 1,946 | 54 s |
| `properties/` | What the brief asks of the system: cheap re-runs, determinism, flexibility, verifiability. | 41 | 7 s |
| `e2e/` | The product as a person uses it: the commands, and the pages in a real Chrome. | 9 | 13 s |

Times are of 2026-12-16, each level on its own, with `-n auto` on an 8-core laptop.

```sh
uv run pytest -n auto              # everything, and the benchmark's own tests
uv run pytest -n auto -m unit      # one level: unit, integration, properties or e2e
uv run pytest tests/unit/chat      # one folder
```

- **No test calls a real model.** A fake one answers, and `benchmark/` is never run with a real one from here.
- **Skipped:** `e2e/` without Chrome (in CI its absence is a failure), and 17 combinations of `test_question_set.py` that do not apply: a message without a question mark may be about a change.
- **CI** runs the unit tests first, then the rest, on Python 3.9 and 3.13.
- **Shared parts** are in `helpers/`. `world.py` is the invented person most tests use; `page_world.py`, `conversation.py` and `question_page.py` put that person behind the page; `person.py` builds one month by month; `fixtures/` holds a small invented export. Fixtures that several files use are in `integration/conftest.py`.
- The files had other names until 2026-12-16: [old and new](../docs/worklog/test-names.md).

## Would a mistake be noticed?

On 2026-12-16 the code was broken on purpose in 21 places, one at a time, to see which test fails. Three breaks went
unnoticed and three were seen only by the slow tests on the real exports or through another part. Those six now
have a test of their own (*new*).

| What was broken | A test that fails |
|---|---|
| A card bill payment stays as spending | `integration/test_sync_to_ledger.py` |
| An exchange is counted in the account too | `integration/test_sync_to_ledger.py` |
| One bill payment explains two debits | `unit/ingest/test_one_to_one.py` *new* |
| A pending row stays beside its posted version | `integration/test_sync_to_ledger.py` |
| Half a cent is rounded down | `unit/test_cents.py` *new* |
| The cents left over by a spread are lost | `properties/test_flexibility.py` |
| A spread starts a month late | `unit/decide/test_preview_sentences.py` |
| Money of later months shows now | `integration/test_decisions.py` |
| Of two spreads, the first wins | `unit/test_cents.py` *new* |
| Corrections are read newest first | `integration/test_page_corrections.py` |
| A correction reaches months before it was given | `integration/test_decisions.py` *new* |
| Each way of paying is another payee, for one-offs | `integration/test_one_off_by_payee.py` |
| A payment exactly at the one-off line is not one | `integration/test_one_off_by_payee.py` *new* |
| A person's name is in what is sent | `unit/decide/test_decision_rules.py` *new* |
| The last check before sending lets a CPF through | `unit/decide/test_decision_rules.py` |
| The last check before sending lets a name through | `unit/decide/test_decision_rules.py` |
| The budget file has no lock between processes | `integration/test_shared_budget.py` |
| One call over the budget | `integration/test_shared_budget.py` |
| A question about one month is reused in another | `integration/test_reused_answers.py` |
| An answer is reused although its figures changed | `integration/test_reused_answers.py` |
| A payment exactly twice the usual is asked about | `integration/test_payments_outside_a_taught_rule.py` |

These are 21 places chosen by hand, not a measure of everything. Future work: generated inputs (Hypothesis), and a
minimum coverage in CI.

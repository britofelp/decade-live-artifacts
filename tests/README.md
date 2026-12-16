# Tests

The folder says what a test is for. `conftest.py` marks each test with the name of its folder.

| Folder | What it checks | Tests | Time |
|---|---|---|---|
| `unit/` | One rule, in memory. Opening a database, a server or a process there is an error (`unit/conftest.py`). Folders follow the packages of `cashflow/`. | 2,126 | 14 s |
| `integration/` | Parts working together, over a temporary store or a local server. `test_second_opinion.py` compares the product with figures worked out from the raw exports by other code (`bank.py`). | 1,527 | 54 s |
| `properties/` | What the brief asks of the system: cheap re-runs, determinism, flexibility, verifiability. | 41 | 7 s |
| `e2e/` | The product as a person uses it: the commands, and the pages in a real Chrome. | 8 | 13 s |

Times are of 2026-12-16, each level on its own, with `-n auto` on an 8-core laptop.

```sh
uv run pytest -n auto              # everything, and the benchmark's own tests
uv run pytest -n auto -m unit      # one level: unit, integration, properties or e2e
uv run pytest tests/unit/chat      # one folder
```

- **No test calls a real model.** A fake one answers, and `benchmark/` is never run with a real one from here.
- **Skipped:** `e2e/` without Chrome (in CI its absence is a failure), and 17 combinations of `test_question_set.py` that do not apply: a message without a question mark may be about a change.
- **CI** runs the unit tests first, then the rest, on Python 3.9 and 3.13.
- **Shared parts** are the modules beside this file. `world.py` is the invented person most tests use; `page_world.py`, `conversation.py` and `question_page.py` put that person behind the page; `person.py` builds one month by month; `fixtures/` holds a small invented export.

## Old names

The files were in one folder until 2026-12-16. The last column is where part of a file went when it mixed levels.

| Old | Now | Also in |
|---|---|---|
| `test_asking.py` | `integration/test_asking_back.py` | `unit/chat/test_request_reading.py` |
| `test_chat.py` | `integration/test_conversation.py` |  |
| `test_chat_answers.py` | `integration/test_answer_facts.py` | `unit/chat/test_request_reading.py` |
| `test_chat_languages.py` | `integration/test_conversation_languages.py` | `unit/chat/test_english_answer_checks.py` |
| `test_chat_periods.py` | `integration/test_answer_periods.py` | `unit/chat/test_period_claims.py` |
| `test_chat_questions.py` | `integration/test_question_set.py` | `unit/chat/test_period_claims.py` |
| `test_chat_wording.py` | `unit/chat/test_answer_checks.py` |  |
| `test_contract.py` | `integration/test_run_record.py` | `unit/ingest/test_mock_bank.py` |
| `test_corrections_text.py` | `integration/test_plain_language_corrections.py` |  |
| `test_dates.py` | `unit/chat/test_day_ranges.py` |  |
| `test_days.py` | `integration/test_day_ranges_in_answers.py` | `unit/chat/test_request_reading.py` |
| `test_engines.py` | `integration/test_engines_compared.py` | `unit/engines/test_engine_rules.py` |
| `test_explore.py` | `unit/web/test_exploration_data.py` |  |
| `test_failed_calls.py` | `integration/test_failed_model_calls.py` |  |
| `test_followup.py` | `integration/test_views_from_answers.py` | `unit/chat/test_request_reading.py` |
| `test_helping.py` | `integration/test_chat_help.py` | `unit/chat/test_help_topics.py` |
| `test_highlights.py` | `integration/test_analysis_opening.py` | `unit/analyse/test_report_rules.py` |
| `test_judgment.py` | `integration/test_decisions.py` | `unit/decide/test_decision_rules.py` |
| `test_ledger_increment2.py` | `integration/test_counting_rules.py` |  |
| `test_leftout.py` | `integration/test_pending_rows.py` |  |
| `test_live.py` | `integration/test_live_comparison.py` | `unit/engines/test_live_limits.py` |
| `test_migration.py` | `integration/test_old_stores.py` |  |
| `test_missing_dates.py` | `integration/test_undated_rows.py` |  |
| `test_mock.py` | `unit/ingest/test_mock_bank.py` |  |
| `test_oneoff.py` | `integration/test_one_off_by_payee.py` |  |
| `test_outgrown.py` | `integration/test_outgrown_labels.py` |  |
| `test_overdraft.py` | `integration/test_overdraft_counted_once.py` |  |
| `test_packages.py` | `integration/test_modules_load_once.py` |  |
| `test_pages.py` | `integration/test_page_server.py` | `unit/web/test_page_links.py` |
| `test_pointing.py` | `integration/test_unclear_changes.py` | `unit/chat/test_request_reading.py` |
| `test_previews.py` | `unit/decide/test_preview_sentences.py` |  |
| `test_rebuild.py` | `integration/test_rebuild.py` |  |
| `test_report.py` | `integration/test_report.py` | `unit/analyse/test_report_rules.py` |
| `test_reuse.py` | `integration/test_reused_answers.py` |  |
| `test_reworded.py` | `unit/decide/test_reworded_payments.py` | `integration/test_reworded_on_the_page.py` |
| `test_shared_budget.py` | `integration/test_shared_budget.py` |  |
| `test_storage.py` | `integration/test_store_files.py` |  |
| `test_subscriptions.py` | `integration/test_subscriptions.py` |  |
| `test_sync_ledger.py` | `integration/test_sync_to_ledger.py` |  |
| `test_telemetry.py` | `unit/test_call_records.py` | `integration/test_times_stay_out_of_outputs.py` |
| `test_texts.py` | `unit/web/test_two_languages.py` | `integration/test_pages_in_two_languages.py` |
| `test_ui.py` | `integration/test_page_data.py` |  |
| `test_ui_review.py` | `integration/test_page_corrections.py` |  |
| `test_unsure.py` | `integration/test_large_guesses.py` | `unit/decide/test_decision_rules.py` |
| `test_warm_main.py` | `integration/test_warm_check.py` |  |

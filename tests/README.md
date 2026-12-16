# Tests

The folder says what a test is for. `conftest.py` marks each test with the name of its folder.

| Folder | What it checks | Tests | Time |
|---|---|---|---|
| `unit/` | One rule, in memory. Opening a database, a server or a process there is an error (`unit/conftest.py`). Folders follow the packages of `cashflow/`. | 2,151 | 14 s |
| `integration/` | Parts working together, over a temporary store or a local server. `test_second_opinion.py` compares the product with figures worked out from the raw exports by other code (`bank.py`). | 1,587 | 54 s |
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
- **Shared parts** are in `helpers/`. `world.py` is the invented person most tests use; `page_world.py`, `conversation.py` and `question_page.py` put that person behind the page; `person.py` builds one month by month; `fixtures/` holds a small invented export. Fixtures that several files use are in `integration/conftest.py`.
- The files had other names until 2026-12-16: [old and new](../docs/worklog/test-names.md).

# Running it in full, and working on the code

The short version is in the [README](../README.md). Run everything from the repo root.

## The data and the stores

The three exports are mocked data, committed as they were delivered:

```
data/openfinance/openfinance-1/connection_raw_snapshot/br:openfinance:connection/<uuid>/<uuid>/
    accounts.json  credit_cards.json  credit_operations.json  customer_data.json  exchanges.json
data/openfinance/openfinance-2/...    (U2)
data/openfinance/openfinance-3/...    (U3)
```

The folder names contain `:`, which Windows does not allow: use WSL there.

Each person also has a finished store in `storage/main/`: 13 months of bank replies, decisions and report paragraphs. A normal run never changes it. The first one copies it to `storage/work/`, and works there. To start again from the committed store, delete the copy.

## Re-run, or run from an empty store

```sh
python3 -m cashflow --user 1 --all-cuts                  # everything is already decided: 0 calls
python3 -m cashflow --user 1 --all-cuts --model claude --runs-root outputs/first-run   # from an empty store: about US$0.10
```

`--model claude` calls Claude through a logged-in [Claude Code](https://claude.com/claude-code) command line, not an API key. It stops at 1,200 calls or US$12. `--model none` is the default and is free: rules and stored decisions still apply, and everything else stays `unknown`. From an empty store that leaves 18.8% of U1's money unknown, against 2.1% with the model.

An empty store should start with `--all-cuts`. A first sync reaches back only 12 months, so starting at the last cut misses the first month's rows.

## Write the report

The month must already have been run.

```sh
python3 -m cashflow --user 1 --report --cut 2026-08-31   # paragraphs already written are reused; new ones need --model claude
```

Output goes to `outputs/u1/report/analysis.md` and `.html`. `outputs/` is git-ignored and created on the first run. Each month also gets a page with its ledger and decisions, such as `outputs/u1/cut-2026-08-31/index.html`.

The two checks behind the report's stability figures are in the author's `outputs/`, so a report made on a fresh clone leaves them out. The committed analyses have them.

## Rebuild the main stores

After a change to the ledger code, rebuild the three main stores at once. It counts the model calls first, on a throwaway copy, and stops if they are more than `--limit`:

```bash
python3 -m cashflow.rebuild --limit 8                  # count only: no call, nothing changed
python3 -m cashflow.rebuild --limit 8 --model claude   # back up to storage/backup-<time>/, count, rebuild
```

Stored decisions and cached paragraphs are reused. If it stops halfway, run it again: it keeps what was already answered. To undo it, copy the two folders in the backup over `storage/` and `outputs/`. The committed analyses are copies: after a rebuild, copy each `outputs/u<N>/report/analysis.md` to `analyses/u<N>.md`.

## Correct it, then move time forward

This uses its own folder, so it does not touch the stores above.

```sh
python3 -m cashflow --user 1 --runs-root outputs/correction-demo --cut 2026-04-30
python3 -m cashflow --user 1 --runs-root outputs/correction-demo --cut 2026-04-30 \
  --correct reclassify --mcc 5812 --label eating_out
for cut in 2026-04-30 2026-05-31 2026-06-30 2026-07-31; do
  python3 -m cashflow --user 1 --runs-root outputs/correction-demo --cut $cut
done
python3 -m cashflow --user 1 --runs-root outputs/correction-demo --trace --label eating_out --month 2026-07
```

The last command traces a July total to its rows, the bank response each row came from, and the correction given in April.

Other corrections:

```sh
--correct reclassify --payee "<name>" --type PIX --label rent     # a monthly PIX to a person is rent
--correct spread --tx <ledger key> --months 12                    # spread an annual tax bill
--correct cancel --tx <ledger key> --tx <ledger key>              # two transactions cancel out
--correct track --theme dog --mcc 0742,5995                       # start tracking the dog
```

Each also needs `--user` and `--cut` (the latest month run). Ledger keys come from `--trace`. Run the month again to apply the correction.

A fifth kind, `view`, is a table you ask for, such as "spending on groceries by month". It has a filter, a grouping and a measure, is recomputed every month, and never changes a total. It is proposed only from plain language, on the page or with the command below.

In plain language, with a model: `--correct-text "<your words>" --model claude` prints a proposed correction, and `--confirm <id>` stores it.

## Check determinism

```sh
python3 -m cashflow --user 1 --warm-check --cut 2026-08-31    # runs the month twice and compares every byte
```

## Working on the code

The checks use [uv](https://docs.astral.sh/uv/), which installs the pinned tools into `.venv` on first use. The project itself needs none of them.

```sh
uv sync                         # once: ruff, mypy, pytest, at the versions in uv.lock
uv run ruff check               # lint
uv run ruff format              # format; add --check to only look
uv run mypy                     # types
uv run pytest -n auto           # every test: one to two minutes on the laptop this was built on
uv run pytest -n auto -m unit   # one level, in seconds; tests/README.md lists the levels
uv run pytest -n auto --cov     # tests with coverage
```

GitHub runs the same checks on every pull request, on Python 3.9 and 3.13. They need no bank data and no Claude. Files not yet formatted, linted or typed are listed by name in `pyproject.toml`; take a file off the list when you clean it up.

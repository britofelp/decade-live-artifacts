# Build increment 7: an opening chat, the product at its own address, and a page that compares the engines
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can a visitor choose between using the analysis as one of the three users and exploring the tension between fixed code and AI judgment, with every figure read from a saved result?
- Depends on: D-004, D-006; `build/2026-12-15-increment-4-ui.md`, `build/2026-12-15-increment-5-engines.md`; the benchmark on branch `build/increment-6-benchmark`
- Agents: executor (builder: code, tests, this doc); review rounds: none yet

## Answer
Yes. `python3 prototype/ui.py` now serves three pages, and opening any of them calls no model. The comparison shows where this project's engine loses beside where it wins.

The **benchmark** section shows the real results of 2026-12-15. The **live test** is still switched off: the code that joins this page to the benchmark's engines is not written.

## Body

### The three pages
| Address | What it is |
|---|---|
| `/` | The opening, in Portuguese: a short conversation. Use the analysis as a user (which of the three?), or explore the choices. Old links such as `/?u=1&m=2026-04` forward to `/app`. |
| `/app` | The product, in Portuguese, always on this project's engine. A side panel holds the user, the month, the savings rate, the share of money explained, the sections and the person's changes. On a narrow screen it is a menu. |
| `/explore` | Nine sections, in English: question, engines, scorecard, side by side, benchmark, requests over time, where each one breaks, live test, limits. |

- **The opening is not AI, and says so.** `explore.route()` looks for words. A question about money goes to the product, one about engines, cost, stability or the benchmark goes to its section, and anything else gets "which of the two?".
- **Typed text never enters an address.** It goes to the server by POST to be routed, then to `/app` through the tab's own storage. `/app` deletes it before using it, and uses it once, for the chosen user, within a minute. With the model off, the product says the question was not sent.
- **The exploration opens no database.** It works on a fresh clone with no store and no export.

### Where a figure on `/explore` comes from
Each figure carries the address it was read from. `docs/research/scripts/inc7_explore_check.mjs` opens the page in a real browser, in every combination of user, month and pair of engines, reads the JSON files with its own reader and compares. It also fails on any digit that has no address, on a bar out of proportion, and on "Not run" in the wrong place. The live test is left out of the digit check.

Result on 2026-12-15: 225 states, 2,625 different figures and texts, 12,858 bars, 3,375 cells checked for "Not run", 0 problems [doc: ../research/scripts/inc7_explore_check.mjs]. Changing one formatter on purpose made it fail, for the engine results and for the benchmark.

Three kinds of gap are kept apart: "Not run", "Not measured", and a real zero. A cost above zero that would round to zero is written "under US$0.001".

### Both wordings of "AI redoes everything"
The first wording's results existed only in increment 5's text. `docs/research/scripts/inc7_first_prompt.py` replays its stored replies, with no model call, and saves the counts in `prototype/engine_first_prompt.json`. A reply is accepted only if its hash matches the old wording and the same rows. The figures agree with increment 5. June's requests were never run with that wording, and May gave no complete analysis.

### The benchmark section
It follows `benchmark/README.md`, `contract.py` and `scoring.py`, and reads the cases from `benchmark/cases/` and results from `benchmark/results/`.

- Measures stay apart, by group (ordinary, sad, edge), with counts and the lowest and highest run.
- Each case opens to what the engine gets, what is expected, and what each engine did.
- Only the five engines are shown. The benchmark's fake engines are named as left out, never shown as results.
- `claude` results are used when they exist, otherwise `none`. Results from a fake model are ignored.

- **Where this project's engine loses comes first,** before where it holds up, in the same size [doc: ../evaluation.md#where-ours-loses].
- **Results kept apart are never added up.** The main table has the corrected results of the AI engines, and the first run of `ours` and `resolve_once`. A second table puts both results of each engine side by side, with the reason for each repeat. A third puts Sonnet beside Haiku, for the categories of the invented months only.
- **The request results of increment 5 carry a label:** the AI engines had been told something nobody asked for, so their figures may be too low.
- **The results are in the repository,** in `benchmark/results/`: 11 files, 0.56 MB. One JSONL file per engine and set of runs (`main`, `sonnet`, `replaced`, `second`), one line per run and case, in that order. Each line is the saved result, with what the engine answered where the case has totals or a request. Left out: the model's replies, prompts, rows and the engines' messages. `docs/research/scripts/inc9_commit_results.py <runs folder>` packs them and compares every line with the source: 16,973 figures, 0 problems; `--check` only compares. A result that is missing shows as "Not run", never as zero [doc: ../../prototype/tests/test_explore.py]. The comparison of increment 5 stays where it was, in `prototype/engine_results.json`.

Checked with the real results on 2026-12-15: 229 states in each language, 13,176 different figures and texts, 0 problems. One request added on purpose to a copy of the second run was found.

Before the real runs, it was tried on a scratch copy in which the fakes had real engines' ids: 42 cases, 0 problems from the checker. Those files were never in this repository.

### The live test
The server side and the screen exist behind a small interface, `explore.Cases` (list, estimate, run). The rules are tested with an invented case source: refused without a model, estimate first, one confirmation per estimate, one run at a time (shared with the product's chat), refused above the shared limit, saved in `runs/live/` and marked unofficial, and nothing accepted except a case id, an engine id and a token.

Missing before it can be switched on: the class that lists, estimates and runs a case for this page, passed to `LiveTest`. The adapters, their sandbox and the measured costs now exist in `benchmark/`.

### How to repeat the checks
```sh
python3 -m pytest prototype/tests
python3 prototype/ui.py --port 8790 &
node docs/research/scripts/inc7_explore_check.mjs http://127.0.0.1:8790    # needs Chrome and Node 22 or later
```

## Inconsistencies
- `engines.py` saves "asked, and gave no complete analysis" as "not run". The page can tell them apart only for the first wording, which keeps its own status.
- The results file does not say which model this project's engine used: `model_ids` is empty for it.
- The benchmark's result files do not say which step each output belongs to. The page asks `benchmark/run.py` for the folder name instead.

## Unresolved
- No real benchmark result has been shown, so that section's wording may need another look when there is one.
- The word rules of the opening were tried on about 30 phrases written by the builder. A person will find others.
- No one has used the pages with a screen reader. Focus, labels and the Escape key were checked by script.

## Review log
None yet.

# Build increment 7: an opening chat, the product at its own address, and a page that compares the engines
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can a visitor choose between using the analysis as one of the three users and exploring the tension between fixed code and AI judgment, with every figure read from a saved result?
- Depends on: D-004, D-006; `build/2026-12-15-increment-4-ui.md`, `build/2026-12-15-increment-5-engines.md`; the benchmark on branch `build/increment-6-benchmark`
- Agents: executor (builder: code, tests, this doc); review rounds: none yet

## Answer
Yes. `python3 prototype/ui.py` now serves three pages, and opening any of them calls no model. The comparison shows where this project's engine loses beside where it wins.

The **benchmark** section shows the real results of 2026-12-15. The **live test** runs one small invented case when the page was started with `--model claude`.

## Body

### The three pages
| Address | What it is |
|---|---|
| `/` | The opening, in Portuguese: a short conversation. Use the analysis as a user (which of the three?), or explore the choices. Old links such as `/?u=1&m=2026-04` forward to `/app`. |
| `/app` | The product, in Portuguese, always on this project's engine. A side panel holds the user, the month, the savings rate, the share of money explained, the sections and the person's changes. On a narrow screen it is a menu. |
| `/explore` | Opens with the question and what was found: five engines, six measures, and what each choice costs and gives. Then the engines, the benchmark, the earlier and smaller comparison of increment 5, side by side, requests over time, where each one breaks, the live test and the limits. |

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

**Order of the page, changed on 2026-12-15.** The benchmark's main result used to come fifth, after the older comparison.
- **Both runs are in the first table.** This project's figures there are from its first run, with the second beside them. No engine is marked as the best.
- **Folded at first, each with one line that says what is inside:** every measure, requests in both runs, the larger model, the two prompts, the 42 cases in three groups, the scorecards of the earlier comparison, the request cards, the months measured, the details of the engines, and in side by side the categories where both engines agree, with their count. A link or a suggested question opens what it points to.
- **The benchmark measured the version before its own lessons.** The page says that the faults were corrected later and that nothing was run again.

### The live test
Connected on 2026-12-15, as the owner approved: saved results, and one live test [doc: ../../prototype/live.py].

- **Which cases:** invented ones with at most three steps, or with one request on the user with the fewest rows. Never one of the provided users.
- **Before it runs,** the page shows what the case took in the saved runs, the most it may use now (twice the calls; three times the cost plus US$0.02, rounded up) and what is left of the shared limit. The run is stopped at that ceiling, or after 20 minutes.
- **What is refused:** no model; a case or engine not on the list; any other field, so no text and no code; another Host or Origin; a run without its estimate; a second run while the model is in use, by the chat too; a run that could pass the shared limit, checked again when it starts.
- **Where it runs:** a process of its own, so an invented person's names never reach a page that is showing somebody else. It uses the benchmark's own runner, scoring and sandbox, for one case.
- **What it shows:** expected, answered, and the code's score, labelled as one live run that is not part of the benchmark. The record goes to `runs/live/`, marked unofficial, and no figure of the page reads it.
- **If the tab closes,** the run finishes, is saved and frees the model.

Two real tests on 2026-12-15, on a copy of the budget, both moving one shop to another category. Each was right, and still right two months later:

| Engine | Calls | Cost | Model time |
|---|---|---|---|
| ours | 2 | US$0.0007 | 6.5 s |
| ai_code | 2 | US$0.0158 | 109 s |

The first attempt failed before any call: the page read the shared limit in a way only the tests' invented client had. The tests now use the real client with a budget of their own.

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
- The word rules of the opening were tried on about 30 phrases written by the builder. A person will find others.
- No one has used the pages with a screen reader. Focus, labels and the Escape key were checked by script.

## Review log
None yet.

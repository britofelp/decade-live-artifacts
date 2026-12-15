# Build increment 3: one generated analysis per user (D2)
- Phase: build
- Date: 2026-12-14
- Status: reviewed-with-unresolved
- Question / scope: Can the prototype emit, for each user, an analysis a reviewer at Decade can read, where every number comes from plain code and links to its trace, the model only writes prose from those numbers, a re-run with unchanged numbers costs 0 calls, and the committed copy is masked (D-008)?
- Depends on: D-001 (accepted 2026-12-14), D-006, D-008, D-013; `build/2026-12-14-increment-2-judgment.md`.
- Agents: executor (builder: code, tests, analyses, this doc, then the round-1 and round-2 fixes), main loop (report regeneration 2026-12-15); review rounds: 2 (critic, verifier)

## Answer
`python3 prototype/run.py --user N --report --cut 2026-08-31 [--model claude]` writes `runs/uN/report/analysis.md` and `analysis.html` [doc: ../prototype/report.py]. Masked copies are committed as `analyses/u1.md`, `u2.md` and `u3.md`. After the round-1 fixes, a full first run cost 7 calls per user (6 Haiku, 1 Sonnet; US$0.0110 each). After the round-2 fixes, only the paragraphs whose facts changed were rewritten: 3, 3 and 4 calls, about US$0.009 per user. A re-run then made 0 calls and wrote the same analysis.md for all three users [data: runs/u<N>/report/runs.jsonl]. The numbers leave out the demonstration corrections; an appendix shows each one's effect. Zero values, the uncertainty sentence and three sections are written by code, not the model. The scan finds 0 CPF shapes, 0 ids and 0 customer_data name tokens in the three files [data: docs/research/scripts/inc3_scan_analyses.py].

## Body

### What was built
| Part | File | What it does |
|---|---|---|
| Report | `prototype/report.py` | Eleven sections: summary, headline cashflow (by month, with and without internal moves), outflow by category, inflow by category, recurring commitments, transfers to people (purpose not stated), unknown share, what changed since the last cut, corrections from the person, how sure we are, and the appendix of example corrections. Every number is computed from the ledger, the decision log and `analyse()`. Each table row has a trace id (T1, T2.., in order), and its footnote gives the `--trace` command (for a month that has a value), the decision ids or the JSON path behind it. |
| Outflow, inflow, people | `report.py` | Transfers to people are not spending or income. The outflow and inflow tables leave out internal moves and the person-to-person label. The people section shows received, sent and net (received minus sent) per person, plus an all-people row, all computed from the same rows. |
| Recurring | `report.py` | Loans: rows labelled `loan_payment`. Fixed debits or subscriptions: a decision key (not `row:` or `label:`) paid in at least 3 of the last 6 months and in one of the last two, with month totals within 20% of each other. Card instalments come from the raw `chargeIdentificator`/`chargeNumber` fields (instalment n of total), not from descriptor text. Plans with a zero amount are left out. A plan is (payee key, number of instalments, purchase date), with amounts a few cents apart treated as one plan; it is open only while its highest billed instalment is below the total (round 2). A loan instalment seen only in the credit-operations data is joined to the account loan it continues when there is exactly one fit within 2% of the amount. |
| Prose | `report.py` | One paragraph per section: Haiku for six sections, Sonnet for the summary. Inflow, corrections (when all zero), how sure and the appendix are code only. Each fact sent has an unambiguous name and a one-line definition in the prompt (`DEFS`). A fact that is zero, empty or not measured is never sent: code writes it ("Each of these is zero: .."). `_facts_ok` refuses any string that is not a label, a month or a number, so a descriptor cannot reach a prompt. |
| Checks on prose | `report.py` | A reply is accepted only if every number in it, with its sign, is one of the facts, every month is one of theirs, and no field name appears. The check validates digits, not meaning: a correct number given the wrong meaning, or a number spelled out in words, passes it. Names and definitions are the defence for meaning. A reply that fails is asked once more, then a template sentence is used. |
| Uncertainty | `report.py` | Code appends to the summary: share of value unknown, share on low-confidence decisions, and the cold-run disagreement (rows and share of value), with the current figures and a note when the cold check is stale. |
| Cache | `report.py` | Each paragraph is cached in `prose_cache` under sha256(prompt version, system prompt, full model id, prompt). The model id is pinned (`claude-haiku-5-5`, `claude-sonnet-5-5`), so a model change regenerates the prose. A template is cached only if the model replied; with no reply nothing is cached. With `--model none` the cache is read, and a template is used if nothing is cached. |
| Masking | `judgment.display` (unchanged) | People are named with the store's stable pseudonyms (Person A.., numbered in order of first appearance, so they match `--trace` and the HTML view). Merchants keep their names. The holder is "Holder". A possible person behind a company id is "Business A (name withheld)". Cache keys are shown in groups of 4, so no run of hex digits looks like a CPF. |
| CLI | `prototype/run.py` | `--report` needs `--cut`. It does not sync; the cut must already be in the store. `--trace --no-demo` traces the same copy the report uses. |

### Demonstration corrections
`docs/research/scripts/inc3_apply_corrections.py` copied the increment-2 demonstration corrections into the main stores, given at cut 2026-08-31 and marked `demo:`. A script chose them from the data; the owner did not give them. U1 has 4 (rent, dog, spread, cancel), U2 has 3, U3 has 1 [data: runs/u<N>/store.sqlite#corrections].

**How they are kept out (round 1):** the report is computed from an in-memory copy of the store (`report.without`). The copy drops the `demo:` corrections and the decisions they made. The store is not touched: its log stays append-only, and the main ledger and `cut-*/analysis.json` keep the corrections. The scratch-copy option was chosen over filtering inside `judgment`/`analysis`: the fix lives in one function, and the ledger code is not changed. The prose cache is written to the main store, so re-runs still make 0 calls.

**Appendix:** "Example corrections (demonstration, chosen by a script, not by the person)" applies each correction alone to the copy and lists the category totals it moves, without and with it. For example, U1 #1 moves 9 rows from the person-to-person label to `rent` (R$3,144.87) [data: analyses/u1.md#Example corrections]. Each line also says whether the same correction still holds 3 cuts later in the corrections-check store (given at 2026-04-30, read at 2026-07-31). All 8 do [data: runs/corrections-check/u<N>/cut-2026-07-31/analysis.json].

### Measurements
| User | First run: calls (Haiku+Sonnet) | Cost US$ | Re-runs: calls | md + html identical | Template fallbacks |
|---|---|---|---|---|---|
| U1 | 7 (6+1) | 0.0110 | 0, 0, 0 | yes | 0 |
| U2 | 7 (6+1) | 0.0110 | 0, 0, 0 | yes | 0 |
| U3 | 7 (6+1) | 0.0110 | 0, 0, 0 | yes | 0 |

[data: runs/u<N>/report/runs.jsonl] [data: runs/u<N>/store.sqlite#prose_cache]. Commands: `--report --cut 2026-08-31 --model claude` (first run), then `--model claude` again and `--model none`. All runs after the first gave the first run's sha256. Two code-only text changes came after the first run (cache key shown in groups of 4; "1 correction was"). They changed the output's sha256 but made 0 calls, and two more runs after each gave identical bytes. The budget file went from 172 calls / US$1.0970 to 193 / US$1.1299, so round 1 spent 21 calls and US$0.0330 at Claude Code list price (D-013) [data: runs/model_budget.json]. Before round 1, the first runs cost 9 calls per user and 29 calls in all.

**Round 2 (2026-12-15):** regeneration took 10 calls (U1 3, U2 3, U3 4) and US$0.0274. The budget file now reads 203 calls and US$1.1574; the owner raised the hard stop from 200 to 300 calls on 2026-12-15 [data: runs/model_budget.json] [data: runs/u<N>/report/runs.jsonl]. U3's "unknown" paragraph failed the check twice, so it is the code's template sentence; its 4th call was that retry [data: analyses/u3.md].

| Recurring figures after round 2 | U1 | U2 | U3 |
|---|---|---|---|
| Open instalment plans (before) | 52 (53) | 1 (11) | 6 (6) |
| Instalments due each month, R$ | 8,138.90 | 1,395.73 (was 3,305.74) | 3,406.32 |
| Instalments still to pay, R$ | 46,535.75 | 2,791.46 (was 6,354.30) | 7,204.30 |
| All recurring commitments a month, R$ | 10,523.46 | 9,551.98 (was 11,461.99) | 12,968.26 |

[data: analyses/u<N>.md#Recurring commitments]

### Privacy
- **Scan (counts only):** `docs/research/scripts/inc3_scan_analyses.py` checks the three files and the run outputs against all three users' customer_data. Round 1 added a check for name tokens from the rows the privacy filter treats as a person or a withheld name. Results per file (U1, U2, U3): customer_data values 1, 0, 2; customer_data name tokens 0, 0, 0; person-row tokens 3, 3, 3; ids 0; CPF shapes 0; CNPJ shapes 0. The value hits are enum codes (a products or services type and the generic "other"), not personal values. The 3 person-row tokens are the same three common English words in each file (card and category vocabulary), not names [data: docs/research/scripts/inc3_scan_analyses.py, 2026-12-14] [inference].
- **Gate on the analyses:** expected to fail, as before round 1: check 3 matches category vocabulary and merchant names, which D-008 allows. The builder did not re-run it on the analyses in round 1.
- **Prompts:** the prose prompts hold definitions and facts only. A test checks that no descriptor, name, pseudonym or CPF is in them [doc: ../prototype/tests/test_report.py].

### Tests
95 tests, all passing (85 before round 1, 7 added in round 1, 2 in round 2, 1 for the cold-check reason) [data: unittest run, 2026-12-15]. Round 2 added a whole plan billed at once (0 open plans) and a plan split by cents (one plan). The round-1 tests cover:
- zero and not-measured facts never sent, written by code, and no call when every fact is zero (fix 1);
- every fact needs a definition, the definitions are in the prompt, and a field name in a reply makes it ask again (fix 2);
- the summary ends with the code uncertainty sentence; no person-to-person label in the outflow table; the inflow table exists; the people rows add up to the all-people row (fixes 3 and 4);
- a demo correction changes no headline, outflow or people number, deletes nothing from the store, and appears in the appendix with its before and after (fix 5);
- the number check respects the sign;
- nothing is cached without a reply, and the cache key changes with the system prompt or the model id;
- trace ids run in order.

The zero-amount instalment filter has no test of its own.

## Inconsistencies
- The cold check covers fewer or other rows than the report for **all three users**, and the first explanation ("an earlier build") was wrong for two of them (corrected 2026-12-15). A cold run starts at the last cut and the first sync reaches back 365 days, so it misses the earliest rows: 27 for U1 and 108 for U2, all dated 2025-08. That is the whole gap for U1 (3,329 vs 3,356) and U2 (1,673 vs 1,781). U3 (3,806 vs 3,218) misses 39 rows the same way and also ran before increment 2's duplicate fix. Each analysis now states its own reason, worked out by code [data: runs/u<N>/cold-check/cut-2026-08-31/run-1/store.sqlite#ledger_entries].
- Before round 1, the restatement table (ledger totals) and the headline (after corrections) differed by the U1 spread correction (R$162.35 a month). With the demonstrations left out, they agree. The report now says the restatement table is before corrections and the headline after.

## Unresolved
- **The round-2 fixes had no third review round** (the protocol allows two; another needs the owner's OK). The U2 instalment figures equal the critic's independent estimates. The U3 loan join was checked only by its builder.
- **One awkward phrase** in the U3 summary: the model wrote the negative net twice ("R$-388319.65 (written as -388319.65)"). The number is right; fixing the wording needs a prompt change that rewrites every paragraph.
- **The number check sees digits, not meaning.** Spelled-out numbers ("Four months") are not checked. In the U1 paragraphs, the spelled numbers matched the facts [inference: builder read of the U1 paragraphs].
- **The gate cannot pass** files that keep merchant names (D-008); the judgment above is manual.
- **The recurring thresholds** (3 of 6 months, within 20%) are the builder's choice, not validated against labelled data [inference].
- **Main store vs report:** `run.py --trace` without `--no-demo` and the `cut-*` outputs still include the demonstrations. The owner decides whether demonstrations stay in the main stores.
- Inherited from increment 2: the high unknown share for U2 (28.2% of value) and the share of value moved to or from people with no stated purpose.

## Review log (round, finding, severity, fix or reason rejected)
| Round | Finding | Severity | Fix or reason |
|---|---|---|---|
| 0 | Two fact keys produced misleading prose ("never asked you", "categories restated") | minor | Keys renamed; 2 U1 sections regenerated (2 calls) |
| 1 (critic) | Facts read backwards when zero ("No model was available" for a 0 count) | major | Zero, empty, boolean and not-measured facts are never sent; code writes them; test added |
| 1 (critic) | Facts given the wrong meaning ("Corrections changed .. 7 categories" from a count that was mostly restatements) | major | Every fact renamed and given a one-line definition in the prompt; a field name in the reply is refused; the doc says the check validates digits, not meaning; test added |
| 1 (critic) | Summaries drop uncertainty | major | Code appends unknown share, low-confidence share and cold-run disagreement to the summary; test added |
| 1 (critic) | Transfers to people counted as spending | major | The person-to-person label is out of the outflow table, renamed "Outflow by category"; new inflow table; people section with net per person and an all-people row; definitions say "not spending"; test added |
| 1 (critic) | Demonstration corrections shaped the main analysis | major | Numbers come from an in-memory copy without them (store untouched, log append-only); appendix with each one's effect and the 3-cuts-later check; test added |
| 1 (critic) | Prose cached when no reply was ok | minor | Nothing cached without a reply; test added |
| 1 (critic) | Cache key lacked SYSTEM and the model id | minor | Key holds SYSTEM and the pinned full model id; test added |
| 1 (critic) | Number check ignored the sign | minor | Signed check; months taken out first; test added |
| 1 (critic) | Stale cold check described for U3 only | minor | Inconsistencies now name all three users |
| 1 (critic) | Restatement vs headline gap unexplained | minor | Gone with the demonstrations left out; the report says which table is before corrections |
| 1 (critic) | Open-plan count included zero-amount plans | minor | Plans with a zero amount are left out (no test) |
| 1 (critic) | Trace ids out of order; trace months without values | minor | Ids assigned after sorting; recurring traces point at the last month paid; headline traces at the month's largest cell; test added |
| 1 (critic) | "All three runs gave the same sha256" was not what happened | minor | Measurements now state which runs match and why the sha256 changed |
| 1 (critic) | People rows vs people facts | minor | Facts and table both come from the same rows; all-people row; test added |
| 1 (builder) | A cache-key prefix was CPF-shaped in two files | minor | Key shown in groups of 4; scan 0 CPF shapes |
| 2 (verifier) | All checks pass: 92 tests, 0-call identical re-runs, totals and appendix recomputed, privacy scans | — | EXIT yes |
| 2 (critic) | The five round-1 majors | — | fix confirmed |
| 2 (critic) | Fully billed card plans counted as open, and plans split by cents: U2 instalment figures about twice too high | major | Plan identity and open rule changed; 2 tests; analyses regenerated. EXIT no at the time; not re-reviewed |
| 2 (critic) | Fixed-debit total read as a per-payee amount; unknown value could be read as money in only | minor | Fact renamed, definitions changed, paragraphs regenerated |
| 2 (critic) | Headline trace text, grammar, a dead definition | minor | Fixed |
| 2 (critic) | U3 loan shows 0.00 in 2026-08 | open question | Detection split: that instalment is only in the credit-operations data; now joined (6 of 6 months) |
| after 2 (README writer, main loop) | The analyses blamed "an earlier build" for the cold check's row count; for U1 and U2 the cause is the 12-month reach of a first sync | major | Reason now computed from the two row sets; test added; analyses regenerated with 0 calls |

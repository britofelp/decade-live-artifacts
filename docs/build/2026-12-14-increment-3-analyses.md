# Build increment 3: one generated analysis per user (D2)
- Phase: build
- Date: 2026-12-14
- Status: draft
- Question / scope: Can the prototype emit, for each user, an analysis a reviewer at Decade can read, where every number comes from plain code and links to its trace, the model only writes prose from those numbers, a re-run with unchanged numbers costs 0 calls, and the committed copy is masked (D-008)?
- Depends on: D-001 (accepted 2026-12-14), D-006, D-008, D-013; `build/2026-12-14-increment-2-judgment.md`.
- Agents: executor (builder: code, tests, analyses, this doc); review rounds: 0

## Answer
`python3 prototype/run.py --user N --report --cut 2026-08-31 [--model claude]` writes `runs/uN/report/analysis.md` and `analysis.html` [doc: ../prototype/report.py]. Masked copies are committed as `analyses/u1.md`, `u2.md` and `u3.md`. The first run cost 9 calls per user (US$0.0087–0.0090). A re-run makes 0 calls and gives byte-identical output for all three users [data: runs/u<N>/report/runs.jsonl]. The privacy gate FAILS on all three files. Every matched word is category vocabulary or a merchant name, which D-008 allows; no person name or customer_data value is among them. A separate scan finds 0 CPF shapes, 0 ids and 0 name tokens [data: docs/research/scripts/inc3_scan_analyses.py].

## Body

### What was built
| Part | File | What it does |
|---|---|---|
| Report | `prototype/report.py` | Nine sections: summary, headline cashflow (by month, with and without internal moves), spending by category, recurring commitments, transfers with people, unknown share, what changed since the last cut (restatements, flips, label changes by correction), corrections applied, and how sure we are (unknown, low-confidence and model-decided shares, cold check). Every number is computed from the ledger, the decision log and `analyse()`. Each table row has a trace id (T1, T2..), and its footnote gives the `--trace` command, the decision ids or the JSON path behind it. |
| Recurring | `report.py` | Loans: rows labelled `loan_payment`. Fixed debits or subscriptions: a decision key (not `row:` or `label:`) paid in at least 3 of the last 6 months and in one of the last two, with month totals within 20% of each other. Card instalments come from the raw `chargeIdentificator`/`chargeNumber` fields (instalment n of total), not from descriptor text. |
| Prose | `report.py` | One paragraph per section: Haiku for the sections, Sonnet for the summary. The prompt carries only that section's facts. `_facts_ok` refuses any string that is not a label, a month or a number, so a descriptor cannot reach a prompt. Each paragraph is cached in `prose_cache` under sha256(prompt version, model tier, facts). The number check accepts a paragraph only if every number in it is one of the section's facts. A paragraph that fails is asked once more, then replaced by a template sentence, which is also cached. With `--model none` the cache is read, and a template is used if nothing is cached. |
| Masking | `judgment.display` (unchanged) | People are named with the store's stable pseudonyms (Person A.., numbered in order of first appearance, so they match `--trace` and the HTML view). Merchants keep their names. The holder is "Holder". A possible person behind a company id is "Business A (name withheld)". |
| CLI | `prototype/run.py` | `--report` needs `--cut`. It does not sync; the cut must already be in the store. |

### Corrections applied before generating
`docs/research/scripts/inc3_apply_corrections.py` copies the increment-2 demonstration corrections from `runs/corrections-check/uN` into the main stores, given at cut 2026-08-31 and marked `demo:`. The analyses show them as "demonstration (script)". The owner did not give them. U1 gets all 4 (rent, dog, spread, cancel); U2 gets 3 (no spread candidate); U3 gets 1 (cancel only, because the data supports no other) [data: runs/u<N>/store.sqlite#corrections]. In each analysis's change section, U1 shows 9 labels changed by correction and U2 shows 3 [data: analyses/u<N>.md#What changed since the last cut].

### Measurements
| User | First run: calls (Haiku+Sonnet) | Cost US$ | Re-run calls | md + html identical | Template fallbacks |
|---|---|---|---|---|---|
| U1 | 9 (8+1), plus 2 after two fact keys were renamed | 0.0089 + 0.0007 | 0 | yes | 0 |
| U2 | 9 (8+1) | 0.0090 | 0 | yes | 0 |
| U3 | 9 (8+1) | 0.0087 | 0 | yes | 0 |

[data: runs/u<N>/report/runs.jsonl] [data: runs/u<N>/store.sqlite#prose_cache]. Commands: `--report --cut 2026-08-31 --model claude` twice, then `--model none`. All three runs gave the same sha256. The budget file went from 143 calls / US$1.0696 to 172 / US$1.0970, so this increment spent 29 calls and US$0.0274 at Claude Code list price (D-013) [data: runs/model_budget.json].

### Privacy
- **Gate:** `python3 -I docs/process/scripts/privacy_gate.py analyses/uN.md` exits 1 (FAIL) on all three, with 58, 49 and 57 problems, all of them check 3 (the export-word denylist). The matched words are English category vocabulary from the label names, Portuguese category words from card descriptors, and one company name (an insurance administrator). The warnings are only "Person X" and "Business X" pseudonyms. No hit from the CPF, CNPJ, raw-JSON, customer_data, mail-address or phone checks [data: privacy_gate.py output, 2026-12-14]. The builder's judgment: no matched word is a person's name or a customer_data value, and merchant names are allowed by D-008. The owner should confirm [inference].
- **Scan (counts only):** `docs/research/scripts/inc3_scan_analyses.py` checks the three files and the run outputs against all three users' customer_data: 0 name-like tokens, 0 ids, 0 CPF shapes and 0 CNPJ shapes. Customer_data value substrings: U1 1, U2 0, U3 2. All three are enum codes (a products/services type and the generic "other"/"others"), not personal values [data: docs/research/scripts/inc3_scan_analyses.py, 2026-12-14] [inference].
- **Prompts:** the prose prompts hold facts only; a test checks that no descriptor, name, pseudonym or CPF is in them [doc: ../prototype/tests/test_report.py].

### Tests
85 tests, all passing (79 before, plus 6 new) [data: unittest run, 2026-12-14]. The new tests cover: the number check; the refusal of free-text facts; a re-run making 0 calls with byte-identical md and html (and `--model none` reading the same cache); a wrong number asked once more, then templated and cached; stable masking (no synthetic name or CPF in md or html); and no descriptor in any prose prompt.

## Inconsistencies
- The U3 cold check predates increment 2's round-1 dedupe (3,806 rows then vs fewer now). The analysis says so in "How sure are we" [data: runs/u3/cold-check/cut-2026-08-31/result.json].

## Unresolved
- **The number check sees digits only.** A number spelled out ("Seven categories") is not checked; in the runs above, the spelled numbers matched the facts [inference: builder read of the 27 paragraphs].
- **Corrections were given at 2026-08-31**, not at 2026-04-30 as in the corrections check, so the main stores' earlier cuts do not show them. The owner decides whether demonstrations belong in the main stores.
- **The cache key uses the tier name** (`haiku`), not the resolved model id, so a model upgrade behind the alias would not regenerate the prose [doc: ../prototype/report.py#prose].
- **The gate cannot pass** files that keep merchant names (D-008); the judgment above is manual.
- **The recurring thresholds** (3 of 6 months, within 20%) are the builder's choice, not validated against labelled data [inference].
- Inherited from increment 2: the high unknown share for U2 (28.2% of value) and the share of value moved to or from people with no stated purpose.

## Review log (round, finding, severity, fix or reason rejected)
| Round | Finding | Severity | Fix or reason |
|---|---|---|---|
| 0 | Two fact keys produced misleading prose ("never asked you", "categories restated") | minor | Keys renamed; 2 U1 sections regenerated (2 calls) |

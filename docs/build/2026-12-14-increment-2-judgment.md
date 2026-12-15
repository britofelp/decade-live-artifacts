# Build increment 2: all three users, cross-id card dedupe, and the judgment layer
- Phase: build
- Date: 2026-12-14
- Status: draft
- Question / scope: Can the skeleton run U2 and U3, count each card purchase once even when it appears under two ids, label every row through a cached judgment layer (rules, then Haiku, then Sonnet), and keep those labels stable, cheap and correctable from one monthly cut to the next?
- Depends on: D-001 (accepted 2026-12-14), D-002, D-003, D-004, D-006, D-008, D-009, D-010, D-011, D-012, D-013; `build/2026-12-11-increment-1-skeleton.md`; `research/2026-12-11-q008-count-once.md`.
- Agents: executor (builder, three passes: part A, part B, cross-id dedupe and this doc); review rounds: none yet

## Answer
All three users run through 13 monthly cuts each (2025-08-31 → 2026-08-31) [data: runs/u1/ledger.jsonl] [data: runs/u2/ledger.jsonl] [data: runs/u3/ledger.jsonl]. A second dedupe pass now folds a card purchase that appears in both the card's transaction list (CC) and a bill's transaction list (BT) under two different ids. It removes 188 U1 rows (R$30,983.79), 0 for U2 and 11 for U3 (R$775.72), with 0 ambiguous rows [data: runs/u<N>/cut-2026-08-31/ledger.json#counts.card_cross_id_duplicates]. U1's headline mirrors are unchanged at R$297,327.55 (bill payments) and R$41,311.60 (FX) [data: runs/u1/cut-2026-08-31/ledger.json#totals.excluded]. Labels are replayed from an append-only decision log, so re-running a cut costs nothing and changes nothing. Warm determinism passes for all three users, flips are 0, and cost tracks new decision keys, not history size. The open cost is unknown labels: U2 has 28% of its value unlabelled, mainly because the prototype withholds names from the model [data: runs/u2/metrics.json#unknown_share].

## Body

### What was built (`prototype/`, stdlib only)
| Part | File | What it does |
|---|---|---|
| Ledger fixes (part A) | `ledger.py` | A foreign-currency row without `brazilianAmount` is excluded and flagged, never counted as BRL. BT-only foreign rows are checked against the median CC rate per currency. A same-id replacement is not counted while the other copy is still pending. A loan mirror needs an `OPERACAO_CREDITO` debit. Each cut lists the closed months it restates, with causes. |
| Cross-id dedupe (this pass) | `ledger.py` | After the union by id, a CC-only row and a BT-only row with different ids are the same event when they share card, direction, amount in cents and currency, purchase date, and `chargeIdentificator` and `chargeNumber` (each both null or equal). When both rows carry bill data, they must also be on the same bill (`billId` if both have one, else the `billPostDate` month). Matching is one-to-one and greedy in a fixed order: bill-confirmed pairs first, then by keys. Two identical same-day purchases therefore never fold onto one row. The CC copy wins, the BT row gets status `duplicate` (excluded), and a `duplicate_cross_id` link holding both ids goes to `ledger_links`. Rows with more than one candidate are counted as ambiguous. |
| Privacy | `privacy.py` | Allowlist: a word leaves the machine only if it is known to be safe (banking and category vocabulary, company markers, single-word brands). A token with digits is never sent. Person and possible-person descriptors are withheld; type, MCC and pattern features are sent instead. In outputs, people get pseudonyms. |
| Model client | `llm.py` | One interface with two implementations: `FakeClient` (fixtures, for tests) and `ClaudeCodeClient`, which runs headless Claude Code with no tools, no settings and no session persistence (D-013). Every call is counted in the client, and a hard budget stops runs at 200 calls or US$5 [doc: ../prototype/llm.py]. |
| Decisions | `decisions.py` | Append-only `decisions`, `llm_calls`, `corrections` and `pseudonyms` tables; SQLite triggers abort UPDATE and DELETE. A decision changes only through a superseding record, and only the user can supersede the user. |
| Judgment | `judgment.py` | A deterministic decision key per non-mirror row: a structured counterparty id when there is one, else normalised descriptor + type + direction (+ MCC for cards). Rules come first, then Haiku, then Sonnet for the items Haiku marks low-confidence, else `unknown`. There are 25 categories. Stored decisions are replayed and never re-asked. |
| Corrections (R4) | `corrections.py` | Typed operations: `reclassify`, `spread`, `cancel`, `track`. Each is appended once and honoured by every later cut. |
| Analysis, metrics | `analysis.py`, `metrics.py` | Category × month, unknown share, purpose-not-stated share and the decision behind every row (`--trace`), plus flips, cost vs change, and warm and cold determinism in `runs/u<N>/metrics.json`. |

### Commands
- Tests: `cd prototype && python3 -m unittest discover -s tests`
- All cuts, model off (replays stored decisions, never spends): `python3 prototype/run.py --user N --all-cuts --model none`
- Warm check: `python3 prototype/run.py --user N --warm-check --cut 2026-06-30 --model none`
- Cold check: `python3 prototype/run.py --user N --cold-check --cut 2026-08-31 --model claude`
- Corrections: `python3 prototype/run.py --user N --correct reclassify|spread|cancel|track --cut C ...`
- Trace: `python3 prototype/run.py --user N --trace --label L --month M` or `--trace --tx KEY`
- Dedupe counts and restatements: `python3 docs/research/scripts/inc2_dedupe_restatements.py dedupe|restatements`

### Tests
The suite has 68 tests and all pass [data: unittest run, 2026-12-14]. They cover the mock transmitter, sync and ledger, the part A rules, the judgment layer and privacy, and the contract. Five new synthetic tests cover the dedupe [doc: ../prototype/tests/test_ledger_increment2.py]:
- a cross-id duplicate is collapsed, the CC copy wins and the link is recorded;
- two identical same-day purchases with no counterpart in the other list are both kept;
- with 2 CC and 3 identical BT rows, two pairs form and the third BT row is kept;
- instalments 1/3 and 2/3 are not merged;
- rows on different bills are not merged.

The test that asserted the old "disclosed, not removed" behaviour was replaced.

### Cross-id dedupe: measured before the re-run
`inc2_dedupe_restatements.py dedupe` recomputes every cut from the raw store before the rebuild. The rule finds:

| User | Pairs (final cut) | Posted value removed | Ambiguous rows | Pairs over cuts |
|---|---|---|---|---|
| U1 | 188 | R$30,983.79 | 0 | 0 at every cut until 2026-08-31 |
| U2 | 0 | R$0.00 | 0 | 0 at every cut |
| U3 | 11 | R$775.72 | 0 | grows by 1 per cut, from 1 at 2025-10-31 |

[data: runs/u<N>/cut-2026-08-31/ledger.json#counts.card_cross_id_duplicates]

U1's 188 pairs equal the "suspected duplicates" that part A disclosed. Every pair has equal instalment fields and the same bill month, and the CC side has no `billId` [inference: aggregate check, 2026-12-14].

U3 does not match its earlier disclosure. Part A flagged 645 rows (R$417,474.22), but the specified rule matches only 11, for two reasons [inference: aggregate check, 2026-12-14]:
1. Part A's test ignored `chargeNumber`. In 597 U3 groups, CC holds one `PAGAMENTO` row with `chargeNumber` 1. BT holds two rows on the same bill, with the same date, descriptor and amount: one `PAGAMENTO` and one `OUTROS`, both with `chargeNumber` 0. The rule requires `chargeNumber` to be equal, so none of these merge. See Unresolved.
2. U3's 11 matched pairs have entirely different descriptors on the two sides (same counterparty id, type and MCC). Part A's test required equal descriptors; this rule does not.

### Per-user results at the final cut (2026-08-31)
| | U1 | U2 | U3 |
|---|---|---|---|
| Outflow before the dedupe (R$) | 1,930,274.73 | 5,088,864.34 | 11,286,798.53 |
| Outflow after (R$) | 1,899,292.27 | 5,088,864.34 | 11,286,022.81 |
| Inflow after (R$) | 1,914,027.17 (−1.33: one refund pair) | 6,082,988.49 | 10,759,568.58 |
| Bill-payment mirrors excluded (R$) | 297,327.55 | 233,429.36 | 890,477.46 |
| FX mirrors excluded (R$) | 41,311.60 | 0.00 | 33,959.13 |
| Unknown label, rows / value | 3.6% / 2.1% | 8.2% / 28.2% | 13.6% / 8.4% |
| Person transfers, purpose not stated (value) | 10.6% | 36.3% | 33.4% |

[data: runs/u<N>/ledger.jsonl, last record before the dedupe and last record after] [data: runs/u<N>/metrics.json#unknown_share]

### Measurements
- **Warm determinism, re-run 2026-12-14** with `--model none` at 2026-06-30 for U1, U2 and U3: PASS. Run-1 and run-2 give byte-identical `ledger.json`, `analysis.json` and `index.html`, with 0 calls in both runs as counted by the client. Each run-1 `ledger.json` is identical to the main all-cuts output, but `index.html` differs from it. That is expected with the model off: keys first seen at that cut stay `unknown` in the scratch store, while the main store holds their decisions [data: runs/u<N>/metrics.json#warm_determinism]. The earlier `--model claude` warm runs also passed (run-1 2 calls, run-2 0) [doc: this doc#Review log].
- **Cold determinism, re-run 2026-12-14** with `--model claude`: cut 2026-08-31 is run twice from an empty store, and the two label sets are compared [data: runs/u<N>/metrics.json#cold_determinism].

  | | Rows differing / rows | Value share differing | Keys differing / keys (model-decided) | Before the dedupe |
  |---|---|---|---|---|
  | U1 | 24 / 3,329 | 6.9% | 7 / 394 (105) | 65 / 3,517, 8.7%, 14 keys |
  | U2 | 40 / 1,673 | 0.5% | 19 / 241 (76) | 20 / 1,673, 5.5%, 10 keys |
  | U3 | 11 / 3,806 | 0.3% | 3 / 529 (89) | 13 / 3,817, 3.9%, 1 key |

  U1 and U3 have fewer rows because of the dedupe. The other changes are run-to-run model variance: U2's rows did not change, yet its differing keys went from 10 to 19. One cold sample per user is not a stable estimate [inference].
- **Flips:** 0 for every consecutive cut pair on all three users. This holds by construction, because stored decisions are replayed. U3 has one label change, on a key that also got a new row at 2026-04-30 [data: runs/u<N>/metrics.json#flips].
- **Cost vs change:** each first run of a cut made 0–2 calls and cost US$0–0.024, while history grew from 29 to about 4,000 rows. Totals over 13 cuts: U1 24 calls, US$0.097; U2 26 calls, US$0.101; U3 21 calls, US$0.082. Cost follows new keys, not history size [data: runs/u<N>/metrics.json#cost_vs_change].
- **Re-runs after the dedupe:** 39 cuts with `--model none` found 0 new decision keys, so no `--model claude` cut run was needed [data: runs/u<N>/ledger.jsonl#new_keys].
- **Calls and cost**, all at Claude Code list price as reported by the CLI (`total_cost_usd`, which includes Claude Code overhead), not an API invoice (D-013):
  - the main runs, from the first cut through the 2026-12-14 cold checks: 142 calls, US$1.068 [data: runs/model_budget.json];
  - the corrections check: 15 calls, US$0.044 [data: runs/corrections-check/model_budget.json];
  - of these, today's three cold checks took 28 calls and US$0.350.

  Sonnet accounts for about 90% of the cost, because Haiku marks about half its items low-confidence [inference: from `llm_calls`, part B].

### Restatements (correcting increment 1)
Increment 1 said closed months are restated "by at most R$425.25". That figure was wrong; this doc corrects it and leaves the increment-1 doc unedited. After the dedupe, the largest change to a closed month's outflow at one cut is R$18,628.96 for U1 (cut 2025-10-31), R$90,506.28 for U2 (cut 2025-10-31) and R$165,692.64 for U3 (cut 2026-01-31) [data: runs/u<N>/cut-*/ledger.json#restated_closed_months].

| Cut | U1 max / total outflow change (R$) | U2 max / total (R$) | U3 max / total (R$) |
|---|---|---|---|
| 2025-09-30 | 352.16 / 352.16 | 0 / 0 | 41,941.11 / 41,941.11 |
| 2025-10-31 | 18,628.96 / 18,811.83 | 90,506.28 / 90,506.28 | 1,110.48 / 1,110.48 |
| 2025-11-30 | 9,536.93 / 9,536.93 | 0 / 0 (inflow 9,506.80) | 100,806.60 / 100,806.60 |
| 2025-12-31 | 3,578.63 / 3,721.84 | 13,974.70 / 13,974.70 | 102,062.93 / 102,062.93 |
| 2026-01-31 | 2,133.63 / 2,369.39 | 16,817.96 / 16,817.96 | 165,692.64 / 165,692.64 |
| 2026-02-28 | 1,070.44 / 1,259.93 | 0 / 0 (inflow 18,343.81) | 21,196.45 / 21,196.45 |
| 2026-03-31 | 1,015.23 / 1,158.44 | 21,826.43 / 21,826.43 | 38,883.78 / 38,883.78 |
| 2026-04-30 | 673.34 / 909.10 | 20,277.04 / 20,277.04 | 24,607.00 / 24,607.00 |
| 2026-05-31 | 583.69 / 629.97 | 19,509.19 / 19,509.19 | 28,825.83 / 28,825.83 |
| 2026-06-30 | 436.47 / 436.47 | 20,868.09 / 20,868.09 | 45,000.60 / 45,000.60 |
| 2026-07-31 | 553.26 / 599.54 | 15,325.36 / 15,325.36 | 45,644.30 / 45,644.30 |
| 2026-08-31 | 92.55 / 107.58 | 13,651.04 / 13,651.04 | 14,377.64 / 15,904.74 |

Causes, summed over all cuts, in rows:
- U1: 310 rows seen later, 13 that became bill-payment mirrors, 11 that became card-payment mirrors.
- U2: 0 rows seen later, 9 bill-payment mirrors, 11 card-payment mirrors. U2's equal inflow and outflow changes come from a mirror pair being excluded on both sides.
- U3: 1,443 rows seen later, 37 bill-payment mirrors, 8 card-payment mirrors.

[data: runs/u<N>/cut-*/ledger.json#restated_closed_months.causes]

### Corrections (R4)
The four corrections are demonstrations: a script chose them from the real data, and the owner did not make them. Each was applied at 2026-04-30 and held over the next 3 cuts, totals reconciled, and no settled label changed [data: runs/corrections-check/u<N>/ledger.jsonl] [data: runs/corrections-check/u<N>/metrics.json].
- **Rent:** a stable monthly PIX to a person is relabelled rent (U1 7 rows, U2 3 rows), while other PIX to the same person keep their labels. U3 had no candidate.
- **Spread:** one tax payment shown over 12 months (U1).
- **Cancel:** a pair of equal, opposite transactions leaves the totals (all three users).
- **Track "dog":** vet and pet-shop MCCs (U1 2 rows, U2 28–30 rows).

Free text is stored with a correction but not interpreted. Undoing a spread, cancel or track is not supported, and cancelling unequal amounts is refused [doc: ../prototype/corrections.py]. These runs predate the dedupe and were not repeated after it.

### Privacy
- **Approach:** an allowlist (D-006). Names are withheld rather than filtered out. A word is sent only if it is generic vocabulary, a company-marked descriptor with no name-like word, or a single-word card brand. Any token with digits is dropped, which removes CPF-like numbers. Words seen on a person row of the local store are denied at run time and never written to code [doc: ../prototype/privacy.py].
- **Prompt audit:** every prompt sent was audited. It contained 0 name-like words and 0 CPF-like numbers [inference: audit run by the builder, part B; aggregates only].
- **False positives:** the gate stopped U2 twice, both times before anything was sent. In the first, the JSON value "out" also occurred as a word on a person row. In the second, a fallback built an empty batch. The gate now checks data values, not JSON structure. Both cases are fixed and tested [doc: commit 5d12581].
- **Chained test-run incident:** the builder's shell chained one real U1 cut onto a test run in which a privacy test was failing: a name glued into a single word on a card descriptor. All 18 distinct unknown-word descriptors sent in that cut were audited, and all were companies or products. Outcome: **no name was sent**. The gap is closed by a test [inference: builder audit, part B].

### Label quality
Rules decided about 300 (U1), 187 (U2) and 456 (U3) keys. On the items the builder reviewed, the model's labels were sensible for merchants, MCCs and investment products. Where a name is withheld, the model mostly answers `unknown` rather than guessing [inference: builder spot check, part B; no labelled ground truth].

## Inconsistencies
- Part A's "suspected duplicates" counted U3 at 645 rows / R$417,474.22. The specified rule matches 11 U3 rows, and the 597 three-row groups described above account for most of the difference [inference: aggregate check, 2026-12-14].
- Increment 1's restatement maximum (R$425.25) is superseded by the table above [doc: build/2026-12-11-increment-1-skeleton.md#Unresolved].

## Unresolved
- **U3's three-row groups (biggest open count-once risk).** In 597 groups, CC holds `PAGAMENTO` with `chargeNumber` 1 and BT holds `PAGAMENTO` and `OUTROS` with `chargeNumber` 0. Under the specified rule all three rows are counted. The BT `PAGAMENTO` rows in these groups total about R$391k [inference: aggregate check, 2026-12-14]. A rule that treats `chargeNumber` 0 and 1 as "no instalment", or that handles the `OUTROS` shadow row, needs the owner's decision. Q-008 established only that equal ids mean the same event.
- **U3's 11 matched pairs have different descriptors** (same counterparty id, type and MCC). If these are two separate monthly charges, the rule removes R$775.72 that should be counted [inference].
- **High unknown share, caused by withholding names:** U2 has 28.2% of its value unknown, U3 8.4% and U1 2.1% [data: runs/u<N>/metrics.json#unknown_share].
- **Person transfers with no stated purpose:** 10.6% (U1), 36.3% (U2) and 33.4% (U3) of value. The data cannot say what these are for. Only the owner can, through a correction [data: runs/u<N>/metrics.json#unknown_share.purpose_not_stated].
- **Sonnet is about 90% of the cost**, because Haiku sends about half its items onward. Tuning the confidence threshold or the batch prompt is the lever [inference].
- **Invalid model replies are stored permanently:** one invalid U3 reply became `unknown` and is replayed as such; nothing asks again automatically [inference: part B].
- **Undo is not supported** for spread, cancel or track [doc: ../prototype/corrections.py].
- **Cold determinism is one sample per user** and moves between runs (U2: 10 → 19 differing keys with no change to its rows) [data: runs/u2/metrics.json#cold_determinism].
- **The corrections check ran before the dedupe** and was not repeated after it.
- **Restatements are disclosed but not yet held provisional:** closed months move by up to R$165k (U3).

## Review log (round, finding, severity, fix or reason rejected)
| Round | Finding | Severity | Fix or reason |
|---|---|---|---|
| — | Not yet reviewed. Part A and part B were measured with `--model claude` warm runs (PASS, run-1 2 calls, run-2 0) before the dedupe; this doc reports the post-dedupe re-runs. | — | Review pending (`/decade-verify`) |

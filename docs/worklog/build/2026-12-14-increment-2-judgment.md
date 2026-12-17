# Build increment 2: all three users, cross-id card dedupe, and the judgment layer
- Phase: build
- Date: 2026-12-14
- Status: reviewed
- Question / scope: Can the skeleton run U2 and U3, count each card purchase once even when it appears under two ids, label every row through a cached judgment layer (rules, then Haiku, then Sonnet), and keep those labels stable, cheap and correctable from one monthly cut to the next?
- Depends on: D-001 (accepted 2026-12-14), D-002, D-003, D-004, D-006, D-008, D-009, D-010, D-011, D-012, D-013; `build/2026-12-11-increment-1-skeleton.md`; `research/2026-12-11-q008-count-once.md`.
- Agents: executor (builder: part A, part B, cross-id dedupe and this doc, then the round-1 fixes); review rounds: 1 (verifier, critic)

## Answer
All three users run through 13 monthly cuts each (2025-08-31 → 2026-08-31) [data: runs/u1/ledger.jsonl] [data: runs/u2/ledger.jsonl] [data: runs/u3/ledger.jsonl]. A second dedupe pass folds a card purchase that appears in both the card's transaction list (CC) and a bill's transaction list (BT) under two different ids. After the round-1 fix it removes 188 U1 rows (R$30,983.79), 0 for U2 and 645 for U3 (R$417,474.22) [data: runs/u<N>/cut-2026-08-31/ledger.json#counts.card_cross_id_duplicates]. U1's headline mirrors are unchanged at R$297,327.55 (bill payments) and R$41,311.60 (FX) [data: runs/u1/cut-2026-08-31/ledger.json#totals.excluded]. Labels are replayed from an append-only decision log, so re-running a cut makes no model call. Warm determinism passes for all three users with a call-counting fake client, and once with Claude on U1 (run-2 made 0 calls in every check); flips are 0; cost tracks new decision keys, not history size. The open cost is unknown labels: U2 has 28.2% of its value unlabelled. Rows with a withheld name hold 76.6% of that value, which is an association and not a proven cause [data: docs/research/scripts/final_review_checks.py].

## Body

### What was built (`prototype/`, stdlib only)
| Part | File | What it does |
|---|---|---|
| Ledger fixes (part A) | `ledger.py` | A foreign-currency row without `brazilianAmount` is excluded and flagged, never counted as BRL. BT-only foreign rows are checked against the median CC rate per currency. A same-id replacement is not counted while the other copy is still pending. A loan mirror needs an `OPERACAO_CREDITO` debit. Each cut lists the closed months it restates, with causes. |
| Cross-id dedupe (this pass) | `ledger.py` | After the union by id, a CC-only row and a BT-only row with different ids are the same event when they share card, direction, amount in cents and currency, purchase date, `transactionType` (so a tax line never folds onto its purchase), `chargeIdentificator` (both null or equal) and `chargeNumber` (0, 1 and null all mean "no instalments"). Rows whose descriptors differ pair only if both carry the same counterparty id and MCC. When the CC copy is still pending and the BT copy is posted, the posted copy is kept, so the purchase stays in the cut. When both rows carry bill data, they must also be on the same bill (`billId` if both have one, else the `billPostDate` month). Matching is one-to-one and greedy in a fixed order: bill-confirmed pairs first, then by keys. Two identical same-day purchases therefore never fold onto one row. The CC copy wins, the BT row gets status `duplicate` (excluded), and a `duplicate_cross_id` link holding both ids goes to `ledger_links`. Rows with more than one candidate are counted as ambiguous. |
| Privacy | `privacy.py` | Holder denylist: `customer_data.json` is read in memory only; the holder's name tokens, CPF/CNPJ, employer and other name fields are masked as "Holder" in every descriptor before a key, prompt, HTML or analysis is built. Allowlist: a word leaves the machine only if it is known to be safe (banking and category vocabulary, company markers, single-word brands). A token with digits is never sent. Person and possible-person descriptors are withheld; type, MCC and pattern features are sent instead. In outputs, people get pseudonyms. |
| Model client | `llm.py` | One interface with two implementations: `FakeClient` (fixtures, for tests) and `ClaudeCodeClient`, which runs headless Claude Code with no tools, no settings and no session persistence (D-013). Every call is counted in the client, and a hard budget stops runs at 300 calls (since 2026-12-15; 200 before, raised by the owner) or US$5 [doc: ../prototype/llm.py]. |
| Decisions | `decisions.py` | Append-only `decisions`, `llm_calls`, `corrections` and `pseudonyms` tables; SQLite triggers abort UPDATE and DELETE. A decision changes only through a superseding record, and only the user can supersede the user. |
| Judgment | `judgment.py` | A deterministic decision key per non-mirror row: a structured counterparty id when there is one, else normalised descriptor + type + direction (+ MCC for cards). Rules come first, then Haiku, then Sonnet for the items Haiku marks low-confidence, else `unknown`. There are 25 categories. Stored decisions are replayed and never re-asked. |
| Corrections (R4) | `corrections.py` | Typed operations: `reclassify`, `spread`, `cancel`, `track`. Each is appended once and honoured by every later cut. `--correct-text` turns plain language into one proposed typed operation (model, same privacy filter); `--confirm` stores it. |
| Analysis, metrics | `analysis.py`, `metrics.py` | Category × month, unknown share, purpose-not-stated share and the decision behind every row (`--trace`), plus flips, cost vs change, and warm and cold determinism in `runs/u<N>/metrics.json`. |

### Commands
- Tests: `cd prototype && python3 -m unittest discover -s tests`
- All cuts, model off (replays stored decisions, never spends): `python3 prototype/run.py --user N --all-cuts --model none`
- Warm check: `python3 prototype/run.py --user N --warm-check --cut 2026-06-30 --model fake:prototype/tests/fixtures/model_replies.json` (one `result-<model>.json` per model)
- Cold check: `python3 prototype/run.py --user N --cold-check --cut 2026-08-31 --model claude`
- Corrections: `python3 prototype/run.py --user N --correct reclassify|spread|cancel|track --cut C ...`
- Corrections as text: `python3 prototype/run.py --user N --model claude --correct-text "<plain language>"`, then `--confirm <proposal-id>`
- Holder-value scan (counts only): `python3 docs/research/scripts/holder_scan.py`
- Trace: `python3 prototype/run.py --user N --trace --label L --month M` or `--trace --tx KEY`
- Dedupe counts and restatements: `python3 docs/research/scripts/inc2_dedupe_restatements.py dedupe|restatements`

### Tests
The suite has 79 tests and all pass [data: unittest run, 2026-12-14]. They cover the mock transmitter, sync and ledger, the part A rules, the judgment layer and privacy, and the contract. Nine synthetic tests cover the dedupe [doc: ../prototype/tests/test_ledger_increment2.py]:
- a cross-id duplicate is collapsed, the CC copy wins and the link is recorded;
- two identical same-day purchases with no counterpart in the other list are both kept;
- with 2 CC and 3 identical BT rows, two pairs form and the third BT row is kept;
- instalments 1/3 and 2/3 are not merged;
- rows on different bills are not merged;
- a tax line next to its purchase stays separate;
- `chargeNumber` 0 and 1 merge;
- a pending CC copy gives way to a posted BT copy;
- rows with different names and no id/MCC match are not merged.

Round 1 also added: the holder's name inside a boleto descriptor is masked in the prompt and the HTML; customer_data is never served, stored or sent (no output holds any of its values; the local store keeps raw descriptors, and the pre-fix prompts that held the holder's name were blanked on 2026-12-15, see Unresolved); four `--correct-text` tests (confirm needed, refusals, a named text is never sent, model off refuses); spread anchoring for later rows [doc: ../prototype/tests/test_judgment.py] [doc: ../prototype/tests/test_contract.py].

The test that asserted the old "disclosed, not removed" behaviour was replaced.

### Cross-id dedupe after round 1
`inc2_dedupe_restatements.py dedupe` recomputes every cut from the raw store with the ledger's rule:

| User | Pairs (final cut) | Posted value removed | Rows with more than one candidate | Pairs over cuts |
|---|---|---|---|---|
| U1 | 188 | R$30,983.79 | 0 | 0 at every cut until 2026-08-31 |
| U2 | 0 | R$0.00 | 0 | 0 at every cut |
| U3 | 645 | R$417,474.22 | 121 | from 8 at 2025-09-30 to 645 |

[data: runs/u<N>/cut-2026-08-31/ledger.json#counts.card_cross_id_duplicates]

Matching is one-to-one: a row with several candidates is folded greedily in a fixed order (bill confirmed first, then by keys), never onto two rows. A posted BT copy replaced a pending CC copy 0 times on any user [data: runs/u<N>/cut-2026-08-31/ledger.json#counts.card_cross_id_duplicates.kept_posted_bt_over_pending_cc].

- **U3's three-row groups.** A round-1 probe found 626 groups of a CC `PAGAMENTO` row (`chargeNumber` 1), a BT `PAGAMENTO` row (`chargeNumber` 0) and a BT `OUTROS` row, with equal amount, date and descriptor. The rows are in foreign currency, and the `OUTROS` row's BRL value is 3.5% of the purchase in 625/626: a tax line. The CC and BT `PAGAMENTO` rows now merge; the `OUTROS` line stays counted because `transactionType` is in the signature [inference: review probe, round 1].
- **U3's 11 pairs from before round 1** (R$70.52 each, one a month, a fee under two different descriptors): neither side carries a counterparty id or an MCC, so there is no positive match. They are no longer merged, and R$775.72 is counted twice if they are one fee [inference: aggregate check, 2026-12-14].
- U1's 188 pairs are unchanged; every one has equal descriptors [inference: aggregate check, 2026-12-14]. U3's 645 pairs equal part A's "suspected duplicates" (645 rows, R$417,474.22).

### Per-user results at the final cut (2026-08-31)
| | U1 | U2 | U3 |
|---|---|---|---|
| Outflow before the dedupe (R$) | 1,930,274.73 | 5,088,864.34 | 11,286,798.53 |
| Outflow after round 1 (R$) | 1,899,292.27 | 5,088,864.34 | 10,869,324.31 |
| Inflow after (R$) | 1,914,027.17 (−1.33: one refund pair) | 6,082,988.49 | 10,759,568.58 |
| Bill-payment mirrors excluded (R$) | 297,327.55 | 233,429.36 | 890,477.46 |
| FX mirrors excluded (R$) | 41,311.60 | 0.00 | 33,959.13 |
| Unknown label, rows / value | 3.55% / 2.1% | 8.2% / 28.2% | 14.5% / 8.4% |
| Person transfers, purpose not stated (value) | 10.6% | 36.3% | 34.0% |

[data: runs/u<N>/ledger.jsonl, last record before the dedupe and last record after] [data: runs/u<N>/metrics.json#unknown_share]

U1's 10.6% leaves out the demonstration corrections, as the report does. `metrics.json` now reads 10.5%, because increment 3 later put those corrections in the main store and one of them relabels 9 person transfers (R$3,144.87) as rent [data: analyses/u1.md#Example corrections].

### Measurements
- **Warm determinism, after round 1:** run-1 and run-2 of a cut, each from the state of the previous cut, with the calls counted by the client [data: runs/u<N>/metrics.json#warm_determinism] [data: runs/u<N>/warm-check/cut-*/result-<model>.json]. The check fails if run-2 makes any call.

  | Check | U1 | U2 | U3 |
  |---|---|---|---|
  | Fake client, 2026-06-30 | PASS, run-1 1 call, run-2 0 | PASS, 1 / 0 | PASS, 1 / 0 |
  | Claude, 2026-08-31 (0 new keys) | PASS, 0 / 0, US$0 | — | — |
  | Model off, 2026-06-30 (earlier, no client) | PASS, 0 / 0 | PASS, 0 / 0 | PASS, 0 / 0 |

  Run-1 and run-2 give byte-identical `ledger.json`, `analysis.json` and `index.html` in every check. Each run-1 `ledger.json` equals the main all-cuts output; `index.html` does not, because the scratch store's decision log differs from the main store's (for the Claude check, 412 vs 413 decisions). With the model off there is no client, so "0 calls" there is by construction, not counted.
- **Cold determinism, re-run 2026-12-14** with `--model claude`: cut 2026-08-31 is run twice from an empty store, and the two label sets are compared [data: runs/u<N>/metrics.json#cold_determinism].

  | | Rows differing / rows | Value share differing | Keys differing / keys (model-decided) |
  |---|---|---|---|
  | U1 | 24 / 3,329 | 6.9% | 7 / 394 (105) |
  | U2 | 40 / 1,673 | 0.5% | 19 / 241 (76) |
  | U3 | 11 / 3,806 | 0.3% | 3 / 529 (89) |

  These ran before round 1. U1 and U2 rows are unchanged by it; U3's cold check predates the round-1 dedupe (3,806 rows then) and was not repeated. One cold sample per user is not a stable estimate [inference].
- **Flips:** 0 for every consecutive cut pair on all three users. This holds by construction, because stored decisions are replayed. U3 has one label change, on a key that also got a new row at 2026-04-30 [data: runs/u<N>/metrics.json#flips].
- **Cost vs change:** each first run of a cut made 0–2 calls and cost US$0–0.024, while history grew from 29 to about 4,000 rows. Totals over 13 cuts: U1 24 calls, US$0.097; U2 26 calls, US$0.101; U3 21 calls, US$0.082. Cost follows new keys, not history size [data: runs/u<N>/metrics.json#cost_vs_change].
- **Re-runs after round 1:** 39 cuts with `--model none` found 0 new decision keys to ask, including after the holder masking, so no `--model claude` cut run was needed [data: runs/u<N>/ledger.jsonl#new_keys_to_model].
- **Calls and cost**, all at Claude Code list price as reported by the CLI (`total_cost_usd`, which includes Claude Code overhead), not an API invoice (D-013):
  - the main runs, from the first cut through the 2026-12-14 cold checks: 143 calls, US$1.0696 including the round-1 fix call [data: runs/model_budget.json];
  - the corrections check: 15 calls, US$0.044 [data: runs/corrections-check/model_budget.json];
  - of these, today's three cold checks took 28 calls and US$0.350;
  - round 1 added 1 call, US$0.0018 (the `--correct-text` demo; the Claude warm check made 0 calls) [data: runs/model_budget.json].

  Sonnet accounts for about 90% of the cost, because Haiku marks about half its items low-confidence [inference: from `llm_calls`, part B].

### Restatements (correcting increment 1)
Increment 1 said closed months are restated "by at most R$425.25". That figure was wrong; this doc corrects it and leaves the increment-1 doc unedited. After the dedupe, the largest change to a closed month's outflow at one cut is R$18,628.96 for U1 (cut 2025-10-31), R$90,506.28 for U2 (cut 2025-10-31) and R$202,111.76 for U3 (cut 2026-01-31; after round 1) [data: runs/u<N>/cut-*/ledger.json#restated_closed_months].

| Cut | U1 max / total outflow change (R$) | U2 max / total (R$) | U3 max / total (R$) |
|---|---|---|---|
| 2025-09-30 | 352.16 / 352.16 | 0 / 0 | 39,974.17 / 39,974.17 |
| 2025-10-31 | 18,628.96 / 18,811.83 | 90,506.28 / 90,506.28 | 24,357.53 / 24,357.53 |
| 2025-11-30 | 9,536.93 / 9,536.93 | 0 / 0 (inflow 9,506.80) | 70,087.28 / 70,087.28 |
| 2025-12-31 | 3,578.63 / 3,721.84 | 13,974.70 / 13,974.70 | 134,383.97 / 134,383.97 |
| 2026-01-31 | 2,133.63 / 2,369.39 | 16,817.96 / 16,817.96 | 202,111.76 / 202,111.76 |
| 2026-02-28 | 1,070.44 / 1,259.93 | 0 / 0 (inflow 18,343.81) | 60,118.74 / 60,118.74 |
| 2026-03-31 | 1,015.23 / 1,158.44 | 21,826.43 / 21,826.43 | 49,482.38 / 49,482.38 |
| 2026-04-30 | 673.34 / 909.10 | 20,277.04 / 20,277.04 | 1,549.63 / 1,549.63 |
| 2026-05-31 | 583.69 / 629.97 | 19,509.19 / 19,509.19 | 54,810.28 / 54,810.28 |
| 2026-06-30 | 436.47 / 436.47 | 20,868.09 / 20,868.09 | 978.17 / 978.17 |
| 2026-07-31 | 553.26 / 599.54 | 15,325.36 / 15,325.36 | 64,929.51 / 64,929.51 |
| 2026-08-31 | 92.55 / 107.58 | 13,651.04 / 13,651.04 | 62,159.73 / 62,211.37 |

Causes, summed over all cuts, in rows:
- U1: 310 rows seen later, 13 that became bill-payment mirrors, 11 that became card-payment mirrors.
- U2: 0 rows seen later, 9 bill-payment mirrors, 11 card-payment mirrors. U2's equal inflow and outflow changes come from a mirror pair being excluded on both sides.
- U3 (after round 1): 830 rows seen later, 37 bill-payment mirrors, 8 card-payment mirrors.

[data: runs/u<N>/cut-*/ledger.json#restated_closed_months.causes]

### Corrections (R4)
The four corrections are demonstrations: a script chose them from the real data, and the owner did not make them. Each was applied at 2026-04-30. Re-run after round 1 with `--model none` (`--runs-root runs/corrections-check --all-cuts`), all four still hold at 2026-05-31, 2026-06-30 and 2026-07-31 (and 2026-08-31): totals reconcile, flips are 0, and no settled label changed [data: runs/corrections-check/u<N>/cut-*/analysis.json] [data: runs/corrections-check/u<N>/metrics.json#flips].
- **Rent:** a stable monthly PIX to a person is relabelled rent (U1 7 rows at 2026-04-30, 9 by 2026-06-30 as new months arrive; U2 3 rows), while other PIX to the same person keep their labels. U3 had no candidate.
- **Spread:** one tax payment shown over 12 months (U1; R$974.11 still to come at 2026-04-30, R$487.05 at 2026-07-31). Round 1 fixed `spread` so a later matching row is anchored at its own month and no part lands before its row; a synthetic test fails without the fix [doc: ../prototype/analysis.py].
- **Cancel:** a pair of equal, opposite transactions leaves the totals (all three users; unchanged by the dedupe).
- **Track "dog":** animal-care MCCs (U1 2 rows, U2 28–30 rows).

With `--correct`, free text is stored with a correction but not interpreted. With `--correct-text`, the model proposes one typed operation from the person's words plus the decision keys under pseudonymous refs and the category list; the proposal is printed and stored as `proposed`; the correction itself is stored only on `--confirm`, and an invalid, ambiguous or unsupported proposal is refused. A real demo on U1 with an invented instruction cost 1 Haiku call, US$0.0018, and proposed a `track` matching 95 rows; it was not confirmed [data: runs/u1/store.sqlite#correction_proposals]. Undoing a spread, cancel or track is not supported, and cancelling unequal amounts is refused [doc: ../prototype/corrections.py].

### Privacy
- **Approach:** an allowlist (D-006). Names are withheld rather than filtered out. A word is sent only if it is generic vocabulary, a company-marked descriptor with no name-like word, or a single-word card brand. Any token with digits is dropped, which removes CPF-like numbers [doc: ../prototype/privacy.py].
- **What is withheld:** a name is withheld when it is on the public name list, when it was seen on a person row of the local store (denied at run time, never written to code), or when it belongs to the holder. The holder list is built at run time from `customer_data.json`, in memory only: name tokens, CPF/CNPJ, employer and other name fields. Matches are masked as "Holder" before a decision key, a prompt, HTML or an analysis is built. The mock server still never serves `customer_data`.
- **Residual risk:** a sole trader whose name sits behind a company marker (a company suffix) and who is not the holder, not on the list and never seen on a person row can still be sent [inference].
- **Round-1 incident:** before the holder list, U1's account-holder name passed the allowlist because its descriptor was company-marked. It reached three distinct prompts, sent five times in all (corrected 2026-12-15: the first count said two and missed the corrections-check store, which `holder_scan.py` does not cover) and two cold-check and two warm-check HTML pages. Those prompts went only to Anthropic, under D-006. After the fix, a rescan of every stored prompt and every HTML/JSON output finds holder values in 0 new prompts and 0 outputs for all three users. The old prompts were blanked on 2026-12-15 (see Unresolved); the two stale cold-check pages were masked in place [data: docs/research/scripts/holder_scan.py, 2026-12-14; counts only].
- **Prompt audit (part B):** every prompt sent then was audited for name-like words on the list and CPF-like numbers, and had 0 of each [inference: audit run by the builder, part B; aggregates only]. That audit could not see the holder's name, as the incident shows.
- **False positives:** the gate stopped U2 twice, both times before anything was sent. In the first, the JSON value "out" also occurred as a word on a person row. In the second, a fallback built an empty batch. The gate now checks data values, not JSON structure. Both cases are fixed and tested [doc: commit 5d12581].
- **Chained test-run incident:** the builder's shell chained one real U1 cut onto a test run in which a privacy test was failing: a name glued into a single word on a card descriptor. All 18 distinct unknown-word descriptors sent in that cut were audited, and all were companies or products. Outcome: no name on the list was sent. The gap is closed by a test [inference: builder audit, part B].

### Label quality
Rules decided about 300 (U1), 187 (U2) and 456 (U3) keys. On the items the builder reviewed, the model's labels were sensible for merchants, MCCs and investment products. Where a name is withheld, the model mostly answers `unknown` rather than guessing [inference: builder spot check, part B; no labelled ground truth].

## Inconsistencies
- The first dedupe pass matched 11 U3 pairs where part A had flagged 645 rows; after round 1 the rule matches the same 645 (R$417,474.22), and the 11 are no longer merged [data: runs/u3/cut-2026-08-31/ledger.json#counts.card_cross_id_duplicates].
- Increment 1's restatement maximum (R$425.25) is superseded by the table above [doc: build/2026-12-11-increment-1-skeleton.md#Unresolved].

## Unresolved
- **U3's 11 fee pairs (R$70.52 a month, R$775.72 in all)** have different descriptors and no counterparty id or MCC on either side, so they are not merged. If they are one fee, U3's outflow is R$775.72 too high [inference].
- **121 U3 rows had more than one candidate** at the final cut. They are folded one-to-one in a fixed greedy order; which twin pairs with which does not change the totals, since the candidates share amount and date [inference].
- **U3's closed months move by up to R$202k** at one cut after round 1, and restatements are disclosed but not yet held provisional [data: runs/u3/cut-*/ledger.json#restated_closed_months].
- **High unknown share:** U2 has 28.2% of its value unknown, U3 8.4% and U1 2.1% [data: runs/u<N>/metrics.json#unknown_share]. Measured 2026-12-15: rows with a withheld name hold 62.6% (U1), 76.6% (U2) and 75.4% (U3) of the unknown value. This is an association; whether the names would settle those rows is untested [data: docs/research/scripts/final_review_checks.py]. Leaving out internal moves, unknown is 3.6%, 42.3% and 17.1% of the money [data: docs/research/scripts/final_review_checks.py].
- **Person transfers with no stated purpose:** 10.6% (U1), 36.3% (U2) and 34.0% (U3) of value. The data cannot say what these are for. Only the owner can, through a correction [data: runs/u<N>/metrics.json#unknown_share.purpose_not_stated].
- **Sonnet is about 90% of the cost**, because Haiku sends about half its items onward. Tuning the confidence threshold or the batch prompt is the lever [inference].
- **A stored `unknown` is never asked again.** Only a correction, or the rule that marks a payee as the same holder, changes a stored label [doc: ../prototype/judgment.py].
- **Invalid model replies are stored permanently:** one invalid U3 reply became `unknown` and is replayed as such; nothing asks again automatically [inference: part B].
- **Decision evidence is capped at 20 row keys** per decision, so `--trace` from a decision back to every row it covers is complete only for keys with 20 rows or fewer [doc: ../prototype/judgment.py].
- **No guard stops a real run while privacy tests fail.** The chained-run incident above could recur; only the builder's discipline prevents it [inference].
- **Process drift:** `.claude/commands/decade-build.md` still mentions `prices.py` and the API key, which D-013 superseded. Editing it needs the owner's OK [doc: ../.claude/commands/decade-build.md].
- **Undo is not supported** for spread, cancel or track [doc: ../prototype/corrections.py].
- **Cold determinism is one sample per user**, and U3's sample predates round 1 [data: runs/u<N>/metrics.json#cold_determinism].
- **Resolved 2026-12-15, with the owner's OK:** the text of the old prompts that held the holder's name was blanked in every U1 store and in the reviewers' temporary copies. Row ids, token counts and costs stay, so decisions still point to their call. This is the one deliberate exception to the append-only rule; the triggers were restored [doc: research/scripts/purge_holder_prompts.py].

## Review log (round, finding, severity, fix or reason rejected)
| Round | Finding | Severity | Fix or reason |
|---|---|---|---|
| 0 | Part A and part B were measured with `--model claude` warm runs (PASS, run-1 2 calls, run-2 0) before the dedupe. | — | Context only |
| 1 (verifier, critic) | U3 three-row groups: CC `PAGAMENTO` (`chargeNumber` 1), BT `PAGAMENTO` (0) and a tax `OUTROS` line were counted three times. | blocker | `chargeNumber` 0/1/null mean no instalments; `transactionType` in the signature; U3 now 645 pairs, tax lines kept; tests added |
| 1 (verifier, critic) | U3's 11 earlier pairs had different descriptors. | major | Different names now need a counterparty id and MCC match; neither side has one, so they are no longer merged |
| 1 (critic) | A pending CC copy could push a posted BT copy out of the cut. | major | The posted copy is kept; test added (0 cases in the real data) |
| 1 (verifier, critic) | U1's holder name passed the allowlist (company-marked) and reached a prompt and the U1 HTML. | blocker | Holder denylist from `customer_data.json` in memory; masked before keys, prompts, HTML and analysis; contract test now checks never served, stored or sent; rescan 0 new hits |
| 1 (verifier) | Warm check post-dedupe ran with the model off, so "counted by the client" was wrong. | major | Fake-client warm checks on all users and one Claude check on U1; one result file per model, in metrics.json |
| 1 (critic) | R4 corrections were flags only, not the person's words. | major | `--correct-text` proposes one typed operation, `--confirm` stores it; refusals never applied; tests and a real U1 demo |
| 1 (verifier) | The corrections check ran before the dedupe; `spread` anchored later rows at the original start. | major | Re-run, all 4 hold over 3 later cuts; spread anchors later rows at their own month; test added |
| 1 (verifier) | Doc: gate failure on an animal-care phrase, unsourced "before dedupe" cold column, warm claim, untagged unknown-cause claim, "ambiguous" wording, missing Unresolved items. | minor | Reworded, column dropped, claims corrected and tagged, Unresolved extended, numbers updated |
| 2 | Verifier: findings 1–4 | — | fix confirmed; 79 tests, all numbers reproduce, gate PASS, 0 holder values in current outputs; EXIT yes |
| 2 | Critic: majors 1 (warm check) and 2 (R4 text corrections) | — | fix confirmed; `--correct-text` cannot apply without `--confirm`; EXIT yes |
| 2 | Critic minors: store-overclaim wording; proposal wording; budget total; raw correction text stored unmasked (local only); Claude warm row proves nothing (only the fake client shows run-1 calls, run-2 none); `result-none.json` predates `calls_counted_by`; employer masked as "Holder" may bias salary labels (unmeasured); `--start` clamp is a semantic change; `--confirm` after a newer cut fails; payees outside the top 150 refs can't be targeted by text | minor | Wording fixed; the others are listed here as unresolved for the next increment |

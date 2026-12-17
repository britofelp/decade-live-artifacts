# Build increment 1: walking skeleton (mock Open Finance → raw store → ledger → HTML)
- Phase: build
- Date: 2026-12-11
- Status: reviewed
- Question / scope: Can U1's data flow from a mock Open Finance transmitter, through an incremental sync into a raw store that is never edited, into a ledger that counts each payment once, and out to an HTML view, deterministically per monthly cut?
- Depends on: D-002, D-003, D-006, D-008, D-009, D-010, D-011, D-012 (accepted); `research/2026-12-11-q008-count-once.md`, `research/2026-12-11-q016-sync-model.md`. Does **not** depend on D-001 (no judgment layer yet).
- Agents: executor (opus, builder), test-engineer; review rounds: see Review log

## Answer
The skeleton runs end to end on U1's 13 monthly cuts (2025-08-31 → 2026-08-31) with no model calls. Warm determinism passes on the cuts checked: re-running a cut from the stored state of the previous cut gives byte-identical `ledger.json` and `index.html` with 0 model calls. The ledger reproduces Q-008's numbers on the final cut: account debits that mirror bill payments R$297,327.55 (27 of 41 payments) and the FX mirror R$41,311.60 [data: runs/u1/cut-2026-08-31/ledger.json] [doc: research/2026-12-11-q008-count-once.md#Answer]. Stage due (skeleton, 12-12): ledger record and warm determinism, both present.

## Body

### What was built (`prototype/`, stdlib only, Python 3.9)
| Part | File | What it does |
|---|---|---|
| Mock transmitter | `ofb_mock/server.py` | Local `http.server` serving one user's export **unchanged**, filtered to what was visible at the as-of cut and paginated in an OFB envelope (`data`, `links`, `meta`). Accounts by booking date; card rows from their transaction date, pending while `billPostDate` is after the cut or `0001-01-01` (D-012); bills once their due date and last payment are ≤ cut. `fromBookingDate`/`toBookingDate`, `page`/`page-size` (25, max 1000), monthly caps per (endpoint, resource, month): >7-day transaction windows 8, ≤7 days and `transactions-current` 240, others 30; over cap → 423; only 2XX non-pagination calls count. `customer_data` is never opened. |
| Sync | `sync.py` | Incremental pull from the last synced date with a 4-day overlap (bills 40 days); every response body stored byte-for-byte in `runs/<user>/store.sqlite` `raw_responses` (sha256, endpoint, params, cut); SQLite triggers abort any UPDATE or DELETE. `sync_log` records calls vs caps. |
| Ledger | `ledger.py` | Rebuilt from raw on every run. Dedupe by stable IDs (CC ∪ BT by card + transactionId, CC copy wins). Q-008 rules: bill payments are the payment unit; account debits and card credits that match a payment (±1 centavo, ±7 days, greedy 1:1) are marked mirrors and excluded; FX counted once per operation; loan releases once. D-012: pending rows kept, excluded from totals, replaced on posting (same ID, or linked by account/card + direction + amount + ±3 days). |
| Views | `views.py` | Static `runs/<user>/cut-<date>/index.html`: cashflow by month, mirror / pending counts, sync log (calls vs caps). No payee names or IDs. |
| CLI | `run.py` | `--user`, `--cut`, `--all-cuts`, `--warm-check`. Appends one ledger record per run to `runs/<user>/ledger.jsonl`. |

### Commands
- Tests: `cd prototype && python3 -m unittest discover -s tests -v`: 36 tests (23 by the builder; 13 contract tests by the test-engineer in `tests/test_contract.py`, including three that break the warm check on purpose and confirm it returns exit 1) (synthetic fixtures in `prototype/tests/fixtures/*.json`; localhost only; no API key).
- All cuts: `python3 prototype/run.py --user 1 --all-cuts`
- Warm check: `python3 prototype/run.py --user 1 --warm-check --cut 2026-06-30`
- Setup: none beyond system `python3` (3.9). The venv, `anthropic` and `prices.py` arrive with increment 2, the first with model calls; until then the ledger records 0 calls and US$0.

### Ledger (builder's run; verifier's run in Review log)
| Cut | Tx total | New | Inflow (R$) | Outflow (R$) | Mirrors (acc-bill / card-bill / FX / loan) | Pending | Matured | Calls |
|---|---|---|---|---|---|---|---|---|
| 2025-08-31 | 29 | 29 | 37,026.82 | 29,252.92 | 0/0/0/0 | 0 | 0 | 21 |
| 2025-12-31 | 1,340 | 320 | 530,296.60 | 503,061.14 | 7/5/4/1 | 135 | 54 | 29 |
| 2026-04-30 | 2,547 | 285 | 935,097.38 | 912,852.94 | 16/9/4/5 | 128 | 244 | 28 |
| 2026-08-31 | 3,617 | 315 | 1,914,028.50 | 1,930,264.61 | 27/15/4/5 | 36 | 430 | 29 |

Inflow and outflow are cumulative over the cuts' visible history. Model calls 0, tokens 0, cost US$0 on every cut; wall time under 0.7 s per cut on every run seen (builder 0.09–0.61 s, verifier 0.07–0.21 s, critic 0.11–0.41 s; machine-dependent) [data: runs/u1/ledger.jsonl]. Final cut excluded from totals: bill-payment mirrors R$297,327.55 (account) + R$2,156.94 (card), FX R$41,311.60, loan R$10.12, pending R$14,208.20 [data: runs/u1/ledger.jsonl].

### Warm determinism
| Cut | ledger.json | index.html | Model calls | Result |
|---|---|---|---|---|
| 2026-01-31 | identical | identical | 0 | PASS |
| 2026-06-30 | identical | identical | 0 | PASS |
| 2026-08-31 | identical | identical | 0 | PASS |

Outputs in `runs/u1/warm-check/cut-<k>/` [data: runs/u1/warm-check/]; reproduced by the verifier and the critic. The re-run appends raw rows (the overlap re-read) that do not change the outputs. Today this test is easy to pass because nothing in the pipeline is non-deterministic yet, and the model-call count is hardcoded to 0; it becomes meaningful when model decisions arrive (increment 2) [inference].

### Update path on U1 (D-010, D-012)
U1's `transactions_current` rows do not overlap its posted rows (852 account IDs = 848 + 4; card overlap 0), so **replaced = 0** [data: runs/u1/cut-2026-08-31/ledger.json]. The update path that runs on U1 is "matured": 430 card rows shown as pending (`billPostDate` after the cut) and posted later, 318 of them instalments (`chargeNumber` > 1) [data: critic's recount, round 1]. Both replacement cases (same ID; different ID linked) are exercised by synthetic tests only [inference: real replacement may appear on U3, which has `transactions_current` overlap].

### Assumptions (each in a module docstring)
1. Cap classes by window length (the OFB portal's endpoint classes were not read; Q-016 Unresolved).
2. Balances not served (the export holds only a snapshot balance, which would leak the future).
3. Bills visible when due date and last payment ≤ cut, so no future payment is served.
4. First sync reaches back 365 days (OFB 12 months) [doc: research/2026-12-11-q016-sync-model.md#1. Rules (Banco Central do Brasil)]. Cap numbers 8 / 240 / 30 from the same doc; the class mapping is an assumption.
5. Card rows sit in their `billPostDate` month; non-mirror card credits are inflow, not netted against spend.
6. List endpoints (accounts, cards, contracts) are built from export IDs plus a few metadata fields; account numbers and names omitted.

### Stubbed / not yet built
No judgment layer (categories, counterparties, D-001), no model calls, no `prices.py`, U2 and U3 not run, contract items due 12-13 (cold determinism, flips, cost vs change, unknown share) and 12-14 (corrections) not started.

### Next increment
Increment 2: run U2 and U3 through the same skeleton (expect real `replaced` rows on U3), then the first judgment step: rules + Claude cascade for categories (D-004, assumes D-001 proposed), with `prices.py`, the venv, and the cost and flip measures due 12-13.

## Inconsistencies
- `docs/03-data-reality.md` notes cards should be cut by `billPostDate` (D-003); the mock shows card rows from their transaction date and treats them as pending until `billPostDate` (D-012). Totals still follow `billPostDate`, so D-003's rule holds for totals [inference].
- The privacy gate fails on `ledger.json` (check 4 flags any pretty-printed JSON). The file holds no names or IDs, is local and git-ignored, and is never sent externally (D-006).

## Unresolved
- **Closed months get restated** (critic m1): a checking debit that pays a card bill counts as outflow until its bill payment becomes visible (bills appear at max(due date, last payment); U1 pays up to 61 days early), so 9 of 12 cuts change the previous month's outflow at the next cut, by at most R$425.25. Must be handled in the flip / R4 measures (12-13): count it as a disclosed restatement, or hold bill-payment-like debits as provisional.
- **Loan mirror rule is looser than Q-008 §7** (m3): any debit within ±1 centavo / ±7 days mirrors a release, so U1's 5 coincidental matches (R$10.12) are excluded. Restrict in increment 2.
- **Ledger record has one `tokens` field**, the contract asks for tokens in / out (m4). Split with the first model call (increment 2), test included.
- **Same-ID replacement can be miscounted** when the non-current copy is still pending (m8); **a foreign amount with no `brazilianAmount` is counted as BRL** (m9). Both 0 on U1; fix before U3.
- **Before U3:** 1,440 BT-only foreign-currency rows use BT's BRL value unchecked; 14 card `transactions_current` rows share IDs with CC (the real same-ID replacement case); 48 sentinel dates.
- Snapshot (future) balance fields in loan and exchange bodies sit in raw; the ledger ignores them and a judgment layer must too.
- `mock_counters.json` persists: more than 8 full re-runs on one `runs/` folder hit the 423 cap. The HTML pins the sync table to the first sync run of a cut (by design, for byte-stability).
- Real `replaced` rows untested on real data until U3 runs.
- Endpoint frequency classes are an assumption.

## Review log
| Round | Finding | Severity | Fix or reason rejected |
|---|---|---|---|
| 1 | Verifier: 36 tests pass; fresh cold run byte-identical to the builder's (26/26 files); all doc numbers reproduce; warm check PASS ×3; raw store triggers and sha256 OK; privacy checks clean | — | EXIT yes |
| 1 | Critic: no blocker or major; 11 minors (restated months, instalment count, loan rule, token split, wall time, warm-check tag, hardcoded calls, same-ID count, FX without BRL, pinned sync table, untagged claims) | minor | Doc corrected for m2, m5, m6, m11; m1, m3, m4, m7, m8, m9 listed in Unresolved for increment 2 |

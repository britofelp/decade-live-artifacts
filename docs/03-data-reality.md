# Data reality check (preliminary)
- Phase: research (seed)
- Date: 2026-12-09
- Status: **unreviewed, preliminary**. Numbers come from inline read-only runs by an Explore agent. No script was saved, so **nothing here may be cited as final** until `/decade-research` reproduces it with scripts in `docs/research/scripts/`.
- Question / scope: do the brainstorm's assumptions hold on the real exports?
- Depends on: `01-brainstorm-state.md`
- Agents: Explore (data), 2026-12-09

## Answer
The data breaks most of the brainstorm's mechanics:
- The PIX counterparty ID is filled in but not a stable identity.
- Card "merchant" names are mostly category labels.
- Installments come from structured fields, not "03/10" text.
- Card-bill payments appear 2–3 times.
- **There is one snapshot per user**, so the incremental "time cuts" have to be simulated and designed.

Notation:
- U1 = openfinance-1 (Nubank), U2 = openfinance-2 (Itaú), U3 = openfinance-3 (XP).
- `acc.tx` = `accounts[].transactions[]`
- `cc.tx` = `credit_cards[].transactions[]`
- `bill.tx` = `credit_cards[].bills[].transactions[]`
- `cur` = `transactions_current[]`

## Inventory
| | U1 | U2 | U3 |
|---|---|---|---|
| acc.tx (cur) | 848 (4) | 775 (13) | 919 (8) |
| acc.tx date range | 2025-08-12 → 2026-08-11 | 2025-08-11 → 2026-08-08 | 2025-08-12 → 2026-08-29 |
| cards / cc.tx / bills / bill.tx | 4 / 2080 / 36 / 2539 | 3 / 1032 / 18 / 900 | 5 / 1520 / 54 / 2268 |
| non-BRL card rows | 25 (USD) | 0 | 2,684 (10 currencies) |
| credit_operations | 2 overdraft | 1 overdraft | 3 overdraft + 1 mortgage |
| exchanges | 4 | 0 | 3 |

## Field names
These correct our notes. Source: OFB specs in `02-prior-art.md`.
- Accounts: the transaction kind is `type` (PIX, TED, BOLETO, TRANSFERENCIA_MESMA_INSTITUICAO, OPERACAO_CREDITO, …), not `transactionType`. Direction is `creditDebitType`. Counterparty fields: `partieCnpjCpf`, `partiePersonType`, `partieNumber`, `partieBranchCode`.
- Cards: `transactionType` (PAGAMENTO, TARIFA, ESTORNO, CASHBACK, OUTROS…). Installments: `chargeIdentificator` (number) and `chargeNumber` (total). `paymentType` is A_VISTA or A_PRAZO. Also `payeeMCC`, `billId`, `billPostDate`, `billForecastDate`.
- Amounts are positive strings with 2 or 4 decimals; direction is only in `creditDebitType`.

## Brainstorm assumptions vs data
| Assumption | Verdict | Evidence (aggregates) |
|---|---|---|
| PIX counterparty CPF/CNPJ is a stable key | PARTIAL | Filled on 98–100% of PIX rows. But one person, including the account holder, appears under several IDs (holder-name rows spread over 7 IDs in U1). Fixed monthly streams switch payee CNPJ mid-series (U3 boleto, U2 PIX). Equal-amount streams split across IDs: 9 / 11 / 14. |
| Merchant cleanup + type + amount band as fallback key | CONTRADICTED for cards | 24 generic category labels ("Restaurante", "Transporte"…) cover 83% / 79% / 69% of card rows. One label spans up to 37 MCCs. `payeeMCC` is null on 10% / 2% / 23%. U2 has 213 PIX rows named only "Pix". |
| Dedupe across cuts by transaction ID | CAN'T TELL (one snapshot) | IDs are unique within a list. The same ID appears in cc.tx and bill.tx (1,885 / 900 / 701), with differing `billForecastDate`, `billPostDate` and sometimes `transactionDateTime`. U3 has 9 exact duplicates. Content-based dedupe would delete real installments (1,527 same-content rows in U3). |
| Installments parsed from "03/10" | CONTRADICTED | Use `chargeIdentificator`/`chargeNumber` (683 / 273 / 72 rows). The text form exists only in U1 (≤17 rows). In account text, "NN/NN" is usually a date. Installments repeat the purchase date, so time cuts must use `billPostDate`. |
| Own-account transfers matchable | PARTIAL | Holder CPF equals counterparty on 7 / 13 / 115 rows. Holder name appears under other IDs. Own account numbers never appear. |
| Rent PIX = same counterparty + monthly + stable amount | MOSTLY CONTRADICTED | 0–1 such person streams per user. Many person counterparties have money flowing both ways (rent vs loan vs family can't be told apart). The real fixed monthly payments are BOLETO and OPERACAO_CREDITO. |
| Card spend + checking debits = outflow | CONTRADICTED | Bill payments match a checking debit (28/41, 12/15, 50/52) **and** reappear as card PAGAMENTO credits. Exchanges and mortgage payments are also mirrored in account rows. |

## Other traps
- **One snapshot per user.** The three folders are three users at three banks, not successive cuts. `meta.requestDateTime` varies by endpoint (up to ~60 days apart).
- **Future-dated or pending items:**
  - `billForecastDate` beyond the request month: 3 / 75 / 39.
  - `billPostDate = 0001-01-01` sentinel: 46 rows in U3.
  - `TRANSACAO_PROCESSANDO` status.
  - `transactions_current` overlaps `transactions` only in U3.
- **FX:** in U3 bill.tx, foreign-currency rows have `brazilianAmount` < `amount` (wrong BRL values). The cc.tx copy is consistent, so use cc.tx for FX.
- **Bill totals ≠ sum of their bill.tx rows** (9/36, 1/18, 15/54 match).
- **Labels and fields:**
  - U1 account `detail.data.currency` says USD while every row is BRL.
  - `partiePersonType` is mostly empty in U1; infer person vs company from ID length.
- **Card times:** card times are often date-only (`00:00`/`03:00`).

## What this means for the process
New open questions Q-006 to Q-010 (see `open-questions.md`). The first `/decade-research` runs should reproduce the rows above with saved scripts, Q-008 first.

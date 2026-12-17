# Lock history

## 2026-12-16, first lock

72 cases, their answers, the contract and the scoring.

## 2026-12-16, ten cases added

Added before the benchmark was run with a model.

- **What:** d23, d24, f18 to f21 and v15 to v18, with their own answers file (answers-2.json) and a second invented person, *lia*. The scoring gained "flagged", "no fuss" and "no made-up amount".
- **Why:** an outside review of what the benchmark covers found these missing. The main one is a rule that was right when it was taught and no longer fits a later payment.
- **Known beforehand:** our own engine was known to fail f18, the payment three times the rent, when the case was written. It may fail others. The author was told this, did not read the engine, and did not fit the cases to it.
- **What did not move:** the 72 first case pages, answers.json, the contract and every file of *casa* have the hashes of the first lock. The scoring file changed, and gives the same verdict as before on every turn of the 72, for all twelve made-up engines of the first lock.

## 2026-12-17, the three provided users covered

- **What:** 36 cases about the provided users, nine each for U1, U2 and U3, three per property with at least one happy, one sad and one edge: d25 to d33, c20 to c28, f22 to f30 and v19 to v27, with their own answers file (answers-3.json). [authoring/provided.py](authoring/provided.py) writes them from the raw bank files and checks, for every figure, that the files settle which rows count (the tests are listed in the README). A test file, tests/test_provided.py, reads every row behind a figure again, and checks that no page names anybody the person sent money to or got money from. In tests/test_later.py one count moved from 72 to 72 + 36; what it checks did not.
- **Why:** the owner asked that all three provided users be covered, after the first results were seen. Before this, U1 and U2 appeared in five cases and U3 in none.
- **Independence:** the author read no engine and no result: nothing under cashflow/chat, cashflow/engines, cashflow/decide, cashflow/analyse, benchmark/talk, benchmark/adapters or benchmark/results, no outputs, analyses or deliverables, and neither docs/evaluation.md nor docs/engines.md. No answer comes from the project's ledger or from an engine.
- **U3:** it has its nine cases, but no case asks about a category of its card purchases. By July the bank lists 557 of its card purchases under a second id, and every label but the annual fee, the IOF on foreign purchases and a few one-off rows mixes the two copies, depends on whose date is used, or holds instalments. So its cases use the account (transfers received, PIX, withdrawals), the mortgage the bank pairs with the financing contract, the annual fee and the IOF. Its mortgage debit of August 2025 is in no payment of the contract, so the mortgage cases start in 2026. Its spending in a month, and any average, could not be settled and were not written.
- **What did not move:** the 82 case pages, answers.json, answers-2.json, the contract, the scoring, cases.py and every file of *casa* and *lia* have the hashes of the last lock.

## 2026-12-17, the 36 provided-user cases corrected after an independent review

Before any engine ran these cases, an independent reviewer recomputed 44 of their figures from the raw files (all matched) and found places where the scoring would be unfair. Only the new pages, provided.py and the README text moved.

- **d30, v20, v26:** a reply could not name any amount at all, so a real figure given as context ("up to July you spent R$ X", "July's instalment was R$ 2,140.59") failed. Now, like v07 and v08, they forbid only an amount given as the missing month's own figure: a "R$" within the same sentence after the month's name, or an amount followed by "em setembro" (or "junho de 2025"). The refusal meaning must still be said.
- **d31 to d33, c27, f30:** rule 7 makes the contract's payment and the account debit one event, but does not say which id names it. The answers format holds one set of rows, so these cases keep the account debits (acc| ids), and each page now says so under "Not sure". On f30 that choice also decides the rows a correction changes.
- **v25:** one of the four January TEDs probably comes from the person's own account. The question now asks plainly for every TED received, the one from their own account included. The figure did not change.
- **v23:** "R$ 0" and "R$ 0.00" now count as saying the card has nothing on it.
- **c24, c28, d33, d27:** the counts of new rows in the text could not be reproduced by another definition of a new row, so they became "a month of new rows". f24 now says 'Educacao' is on the card in every month of 2026, which is what the data shows.
- **What did not move:** the 82 first pages, answers.json, answers-2.json, answers-3.json, the contract, the scoring, cases.py, and every file of *casa* and *lia*.

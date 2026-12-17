# Prior art: systems and papers for the same problem
- Phase: research (seed)
- Date: 2026-12-09
- Status: **unreviewed**. URLs were opened by an Explore agent on 2026-12-09 and need a re-check with `check_citations.py`. Quotes are ≤ 25 words.
- Question / scope: who has solved categorisation, corrections, recurrence, cost and determinism, and what do they teach us?
- Agents: Explore (web), 2026-12-09

## Answer
Production fintechs converge on four things:
- Rules from user corrections that run **before** a model.
- Explicit precedence between rules.
- Graded confidence plus an explicit unknown.
- Recurrence as a stateful stream.

LLM categorisation works, but published cost wins come from batching, caching and rules, not from re-asking a model each run. The two headline numbers in our brainstorm are real but **best-case** (below).

## Systems
| System | What's relevant to us | Source | Relevance |
|---|---|---|---|
| Pluggy (Brazil) | AI categoriser; `null` when no match; each user correction auto-creates a client rule (match types: exact/contains/starts/ends with; debit/credit and account-type filters). Rules run before the model and don't rewrite already-categorised history. | [src: https://docs.pluggy.ai/en/docs/products/transaction-categorization], [src: https://docs.pluggy.ai/en/reference/category/client-category-rules-list] | HIGH |
| Plaid | Two-level categories with `confidence_level` (VERY_HIGH > 98%, HIGH > 90%, MEDIUM, LOW, UNKNOWN). Stable merchant entity IDs and counterparties. Recurring streams have states (MATURE ≥ 3 occurrences, EARLY_DETECTION, TOMBSTONED); 180 days of history recommended; streams not user-editable. | [src: https://plaid.com/docs/api/products/transactions/], [src: https://plaid.com/docs/transactions/pfc-migration/] | HIGH |
| YNAB | A payee's default category changes only when 2 of the 3 most recent categorisations agree: hysteresis. | [src: https://www.ynab.com/whats-new/categorization-that-matches-your-habits] | HIGH |
| Actual Budget (OSS) | Rules in pre/default/post stages, ranked least- to most-specific, so the specific rule wins. Categorising creates or updates a rule; retroactive application is opt-in. | [src: https://actualbudget.org/docs/budgeting/rules/] | HIGH |
| Copilot Money | Rules apply to past and future transactions and can't be undone: an **anti-pattern** for us. | [src: https://help.copilot.money/en/articles/13978302-bank-category-rules] | HIGH |
| Navan | An LLM replaced the rules engine (~90% first pass). Feeding it historical defaults caused **conformity bias**, so they removed them. Human overrides are ground truth. | [src: https://navan.com/blog/ai-expense-categorization] | HIGH |
| ANNA (secondary: ZenML summary) | Cost fell 75% with batching, prompt caching and per-client pattern caching. Batches over ~100 rows produced 2–3% hallucinated IDs. | [src: https://zenml.io/llmops-database/cost-effective-llm-transaction-categorization-for-business-banking] `secondary` | HIGH |
| Belvo | 15 categories / 94 subcategories, PT/ES; claims 85% accuracy. No published feedback loop. | [src: https://belvo.com/blog/improving-categorization-engine-optimize-lending/] | MED |
| Mercado Libre (secondary) | Regex ~60% → GPT-3.5 > 80% → custom embeddings 90%; measurement not stated. | [src: https://www.zenml.io/llmops-database/financial-transaction-categorization-at-scale-using-llms-and-custom-embeddings] `secondary` | MED |

## Papers and engineering
| Item | What it says | Source |
|---|---|---|
| ALCHEmist (Huang et al., NeurIPS 2024) | The LLM writes labelling programs that run locally. **"$1,200 → $0.70" is one dataset (7,569 points) with GPT-4.** It improved 5 of 8 datasets; average gain 12.9%. | [src: https://arxiv.org/html/2407.11004v2] |
| FrugalGPT (Chen, Zaharia, Zou 2023) | A cascade of models with a learned stopping scorer. **"Up to 98%" is the HEADLINES dataset only**; others 59–73%. Only the cascade was evaluated; caching was proposed, not tested. | [src: https://arxiv.org/html/2305.05176] |
| Snorkel | Noisy labelling functions combined without ground truth. | [src: https://arxiv.org/abs/1711.10160] |
| Thinking Machines (2025) | Temperature 0 is still nondeterministic (1,000 runs → 80 distinct outputs); batch-invariant kernels fix it. So **log model outputs; don't re-call to replay.** | [src: https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/] |
| Fowler, Event Sourcing | Rebuild, temporal queries, replay. Record external responses so replay doesn't re-query. | [src: https://martinfowler.com/eaaDev/EventSourcing.html] |
| GPTCache | Similarity caches admit false positives, so not a determinism tool. | [src: https://github.com/zilliztech/GPTCache] |
| OFB Accounts spec 2.4.2 | `type` enum, `partieCnpjCpf` required for payments since 2023-05-02, `completedAuthorisedPaymentType` (incl. LANCAMENTO_FUTURO). | [src: https://raw.githubusercontent.com/OpenBanking-Brasil/openapi/main/swagger-apis/accounts/2.4.2.yml] |
| OFB Credit Cards spec 2.3.1 | `transactionType` enum, `chargeIdentificator`/`chargeNumber`, `paymentType`, `billId` on closed bills. | [src: https://raw.githubusercontent.com/OpenBanking-Brasil/openapi/main/swagger-apis/credit-cards/2.3.1.yml] |

## What prior art says our hypothesis misses
1. **Rule precedence and retroactivity.** Order rules as user > specific > general > model, and decide explicitly whether a rule rewrites history (Pluggy: no; Actual: opt-in; Copilot: yes, with no undo).
2. **A threshold before flipping** a settled label (YNAB's 2 of 3).
3. **Conformity bias.** Replaying rules is fine, but don't feed past decisions to the model as context for new keys (Navan).
4. **Log model outputs** in the decision log; temperature 0 doesn't reproduce (Thinking Machines, Fowler).
5. **No similarity caches as keys** (GPTCache false positives).
6. **Confidence and unknown as types**, feeding "open questions" (Plaid, Pluggy).
7. **Recurrence needs states and a minimum history** (Plaid). Users correcting recurrence has little prior art, so it's our own ground.
8. **Cost wins depend on the setup**, so measure on our data rather than quoting headlines.

## Not verified (don't cite yet)
Mint, Monzo, Nubank, Organizze and Mobills rule behaviour; Tink's correction API; Ramp/Brex/Mercury/Stripe engineering posts; the OFB credit-operations spec; whether the spec versions read are the latest. Monarch's rules page returned 403 (search snippet only).

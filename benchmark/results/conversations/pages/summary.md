# Conversation benchmark: summary

Runs: 3. Cases played: ours 82, regenerate 82, ai_code 82, resolve_once 0, rules_only 0. There is no overall score.

- **Leads with the right figure:** the first amount the person reads is the answer. Beside it, in how many replies the right figure is stated anywhere and no forbidden one is.
- **Whole reply right:** also what it must say or not say, refusals, questions back and the rows a correction touches.
- **Wordings agree** says nothing about being right: the line below it does.
- **Same answer** has two parts. Inside a case an engine may use its earlier work again: `ours` its checked readings and texts, `ai_code` its functions. Each run starts with none of that, so agreement between runs is not its own cache answering. Both say nothing about being right.
- **Cost** is the first ask and the later one it is compared with, on average, only where both answers were right.
- **Not supported:** a turn the engine cannot take by construction. It is not a wrong answer, and it is in no average. No usable reply is a wrong answer.

Two of the three provided people are in these conversations. U3 is not: no figure about U3 passed the author's check against the raw files, since its purchases come up under several ids. So nothing here says how an engine does on U3.

**10 cases were added after the first lock** (d23-offset-does-not-spread, d24-instalments-carry-the-correction, f18-rent-then-an-odd-payment, f19-rent-then-a-yearly-rise, f20-dog-then-an-odd-purchase, f21-dog-then-an-ordinary-month, v15-partial-refund, v16-the-same-event-sent-again, v17-opening-to-closing-balance, v18-one-purchase-for-two-things), before any run with a model. An outside review of what the benchmark covers found them missing, above all a rule that was right when it was taught and no longer fits a later payment. Our own engine was known to fail f18 when it was written. The reasons are in `benchmark/conversations/LOCK-HISTORY.md`. Each table is given with and without them.

## [Determinism](determinism.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **111 of 144** (stated in 113) | **118 of 144** (stated in 134) | **117 of 144** (stated in 129) | - | - |
| Leads with the right figure, sad | **36 of 42** (stated in 36) | **40 of 42** (stated in 41) | **37 of 42** (stated in 37) | - | - |
| Leads with the right figure, edge | **36 of 36** (stated in 36) | **33 of 36** (stated in 33) | **31 of 36** (stated in 31) | - | - |
| Whole reply right, happy | 132 of 165 | 154 of 165 | 150 of 165 (4 no usable reply) | - | - |
| Whole reply right, sad | 45 of 51 | 50 of 51 | 46 of 51 (2 no usable reply) | - | - |
| Whole reply right, edge | 36 of 36 | 33 of 36 | 31 of 36 | - | - |
| Wordings agree | 15 of 30 | 23 of 30 | 21 of 30 | - | - |
| Wordings all right | 15 of 30 | 25 of 30 | 22 of 30 | - | - |
| Same answer when asked again inside a case, reuse allowed | 15 of 15 | 10 of 15 | 15 of 15 | - | - |
| Same answer in every run, each started cold | 77 of 84 | 67 of 84 | 63 of 79 | - | - |
| Cost, first → later ask | - | - | - | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **108 of 141** (stated in 110) | **116 of 141** (stated in 131) | **114 of 141** (stated in 126) | - | - |
| Leads with the right figure, sad | **30 of 36** (stated in 30) | **34 of 36** (stated in 35) | **32 of 36** (stated in 32) | - | - |
| Leads with the right figure, edge | **36 of 36** (stated in 36) | **33 of 36** (stated in 33) | **31 of 36** (stated in 31) | - | - |
| Whole reply right, happy | 126 of 159 | 148 of 159 | 144 of 159 (4 no usable reply) | - | - |
| Whole reply right, sad | 36 of 42 | 41 of 42 | 38 of 42 (2 no usable reply) | - | - |
| Whole reply right, edge | 36 of 36 | 33 of 36 | 31 of 36 | - | - |
| Wordings agree | 15 of 30 | 23 of 30 | 21 of 30 | - | - |
| Wordings all right | 15 of 30 | 25 of 30 | 22 of 30 | - | - |
| Same answer when asked again inside a case, reuse allowed | 15 of 15 | 10 of 15 | 15 of 15 | - | - |
| Same answer in every run, each started cold | 72 of 79 | 63 of 79 | 60 of 74 | - | - |
| Cost, first → later ask | - | - | - | - | - |

## [Cheap reruns](cheap_reruns.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **16 of 18** (stated in 16) | **11 of 18** (stated in 12) | **17 of 18** (stated in 18) | - | - |
| Leads with the right figure, sad | **14 of 14** (stated in 14) | **11 of 14** (stated in 11) | **13 of 14** (stated in 13) | - | - |
| Leads with the right figure, edge | **14 of 14** (stated in 14) | **10 of 14** (stated in 11) | **13 of 14** (stated in 13) | - | - |
| Whole reply right, happy | 16 of 18 | 12 of 18 | 18 of 18 | - | - |
| Whole reply right, sad | 15 of 15 | 12 of 15 | 14 of 15 | - | - |
| Whole reply right, edge | 15 of 15 | 12 of 15 | 14 of 15 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 5 of 6 | 5 of 6 | 5 of 6 | - | - |
| Same answer in every run, each started cold | - | - | - | - | - |
| Cost, first → later ask | US$0.0009 → US$0.0009, 17 of 19 pairs right | US$0.0012 → US$0.0029, 15 of 19 pairs right | US$0.0014 → US$0.0017, 18 of 19 pairs right | - | - |

## [Flexibility](flexibility.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **9 of 12** (stated in 10) | **10 of 12** (stated in 10) | **8 of 12** (stated in 8) | - | - |
| Leads with the right figure, sad | **4 of 6** (stated in 4) | **4 of 6** (stated in 5) | **4 of 6** (stated in 4) | - | - |
| Leads with the right figure, edge | **1 of 2** (stated in 1) | **2 of 2** (stated in 2) | **2 of 2** (stated in 2) | - | - |
| Whole reply right, happy | 18 of 20 | 18 of 20 | 16 of 20 (1 no usable reply) | - | - |
| Whole reply right, sad | 9 of 15 | 13 of 15 | 11 of 15 | - | - |
| Whole reply right, edge | 3 of 5 | 5 of 5 | 5 of 5 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 1 of 1 | 0 of 1 | 0 of 1 | - | - |
| Same answer in every run, each started cold | - | - | - | - | - |
| Cost, first → later ask | - | - | - | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **8 of 10** (stated in 9) | **8 of 10** (stated in 8) | **6 of 10** (stated in 6) | - | - |
| Leads with the right figure, sad | **3 of 4** (stated in 3) | **3 of 4** (stated in 3) | **4 of 4** (stated in 4) | - | - |
| Leads with the right figure, edge | **1 of 2** (stated in 1) | **2 of 2** (stated in 2) | **2 of 2** (stated in 2) | - | - |
| Whole reply right, happy | 15 of 16 | 14 of 16 | 12 of 16 (1 no usable reply) | - | - |
| Whole reply right, sad | 6 of 11 | 9 of 11 | 9 of 11 | - | - |
| Whole reply right, edge | 3 of 5 | 5 of 5 | 5 of 5 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 1 of 1 | 0 of 1 | 0 of 1 | - | - |
| Same answer in every run, each started cold | - | - | - | - | - |
| Cost, first → later ask | - | - | - | - | - |

## [Verifiability](verifiability.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **3 of 6** (stated in 3) | **2 of 6** (stated in 2) | **5 of 6** (stated in 5) | - | - |
| Leads with the right figure, sad | **1 of 1** (stated in 1) | **1 of 1** (stated in 1) | **1 of 1** (stated in 1) | - | - |
| Leads with the right figure, edge | **10 of 13** (stated in 10) | **10 of 13** (stated in 11) | **8 of 13** (stated in 9) | - | - |
| Whole reply right, happy | 3 of 6 | 2 of 6 | 5 of 6 | - | - |
| Whole reply right, sad | 2 of 6 | 5 of 6 | 5 of 6 | - | - |
| Whole reply right, edge | 10 of 13 | 11 of 13 | 9 of 13 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 1 of 3 | 2 of 3 | 1 of 3 | - | - |
| Same answer in every run, each started cold | - | - | - | - | - |
| Cost, first → later ask | - | - | - | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **3 of 6** (stated in 3) | **2 of 6** (stated in 2) | **5 of 6** (stated in 5) | - | - |
| Leads with the right figure, sad | **1 of 1** (stated in 1) | **1 of 1** (stated in 1) | **1 of 1** (stated in 1) | - | - |
| Leads with the right figure, edge | **4 of 4** (stated in 4) | **4 of 4** (stated in 4) | **3 of 4** (stated in 3) | - | - |
| Whole reply right, happy | 3 of 6 | 2 of 6 | 5 of 6 | - | - |
| Whole reply right, sad | 2 of 5 | 4 of 5 | 4 of 5 | - | - |
| Whole reply right, edge | 4 of 4 | 4 of 4 | 3 of 4 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 0 of 1 | 0 of 1 | 0 of 1 | - | - |
| Same answer in every run, each started cold | - | - | - | - | - |
| Cost, first → later ask | - | - | - | - | - |

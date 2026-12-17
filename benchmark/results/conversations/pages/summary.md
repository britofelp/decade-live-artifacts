# Conversation benchmark: summary

Runs: 3. Cases played: ours 118, regenerate 118, ai_code 118, resolve_once 0, rules_only 0. There is no overall score.

- **Leads with the right figure:** the first amount the person reads is the answer. Beside it, in how many replies the right figure is stated anywhere and no forbidden one is.
- **Whole reply right:** also what it must say or not say, refusals, questions back and the rows a correction touches.
- **Wordings agree** says nothing about being right: the line below it does.
- **Same answer** has two parts. Inside a case an engine may use its earlier work again: `ours` its checked readings and texts, `ai_code` its functions. Each run starts with none of that, so agreement between runs is not its own cache answering. Both say nothing about being right.
- **Cost** is the first ask and the later one it is compared with, on average, only where both answers were right.
- **Not supported:** a turn the engine cannot take by construction. It is not a wrong answer, and it is in no average. No usable reply is a wrong answer.

Provided people in these conversations: U1, U2, U3. No case asks about a category of U3's card purchases: by July the bank lists many of them under a second id as well, so no such figure could be settled (`benchmark/conversations/LOCK-HISTORY.md`).

**36 cases were added after the first results were seen** (c20-u1-repeat-in-a-new-session, c21-u1-repeat-in-english, c22-u1-stale-for-a-near-miss, c23-u2-repeat-in-other-words, c24-u2-a-month-arrives, c25-u2-stale-for-another-person, c26-u3-repeat-straight-away, c27-u3-repeat-after-an-unrelated-correction, c28-u3-stale-after-new-data, d25-u1-wordings-card-label, d26-u1-near-miss-two-labels, d27-u1-closed-month-stays, d28-u2-wordings-card-label, d29-u2-two-months-a-cent-apart, d30-u2-wordings-month-not-come, d31-u3-wordings-mortgage, d32-u3-near-miss-month-or-year, d33-u3-closed-month-stays, f22-u1-a-theme-of-two-labels, f23-u1-which-hotel, f24-u1-one-month-of-a-label, f25-u2-start-tracking-the-dog, f26-u2-a-change-with-nothing-to-hold, f27-u2-a-correction-for-a-range-of-days, f28-u3-what-the-card-costs, f29-u3-which-pix, f30-u3-a-category-that-reaches-the-next-instalment, v19-u1-many-small-rows-open-into-rows, v20-u1-month-before-the-data, v21-u1-salary-on-the-last-day, v22-u2-nine-purchases-open-into-rows, v23-u2-a-card-with-nothing-on-it, v24-u2-bought-in-may-billed-in-june, v25-u3-transfers-received-open-into-rows, v26-u3-instalment-that-has-not-come, v27-u3-cash-from-the-credit-card), about the provided people, at the owner's request. Their author read no engine and no result. The ten cases added on 2026-12-16, before any run with a model, count with the first 82. The reasons are in `benchmark/conversations/LOCK-HISTORY.md`. Each table is given with and without them.

## [Determinism](determinism.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **156 of 189** (stated in 157) | **161 of 189** (stated in 177) | **162 of 189** (stated in 174) | - | - |
| Leads with the right figure, sad | **47 of 54** (stated in 47) | **52 of 54** (stated in 53) | **49 of 54** (stated in 49) | - | - |
| Leads with the right figure, edge | **53 of 54** (stated in 53) | **51 of 54** (stated in 51) | **47 of 54** (stated in 47) | - | - |
| Whole reply right, happy | 178 of 210 | 197 of 210 | 195 of 210 (4 no usable reply) | - | - |
| Whole reply right, sad | 56 of 75 | 70 of 75 | 69 of 75 (2 no usable reply) | - | - |
| Whole reply right, edge | 53 of 54 | 51 of 54 | 47 of 54 | - | - |
| Wordings agree | 27 of 42 | 30 of 42 | 30 of 42 | - | - |
| Wordings all right | 24 of 42 | 32 of 42 | 33 of 42 | - | - |
| Same answer when asked again inside a case, reuse allowed | 20 of 21 | 16 of 21 | 19 of 21 | - | - |
| Same answer in every run, each started cold | 101 of 113 | 92 of 113 | 88 of 108 | - | - |
| Cost, first → later ask | - | - | - | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **129 of 144** (stated in 130) | **118 of 144** (stated in 134) | **117 of 144** (stated in 129) | - | - |
| Leads with the right figure, sad | **39 of 42** (stated in 39) | **40 of 42** (stated in 41) | **37 of 42** (stated in 37) | - | - |
| Leads with the right figure, edge | **36 of 36** (stated in 36) | **33 of 36** (stated in 33) | **31 of 36** (stated in 31) | - | - |
| Whole reply right, happy | 151 of 165 | 154 of 165 | 150 of 165 (4 no usable reply) | - | - |
| Whole reply right, sad | 48 of 51 | 50 of 51 | 46 of 51 (2 no usable reply) | - | - |
| Whole reply right, edge | 36 of 36 | 33 of 36 | 31 of 36 | - | - |
| Wordings agree | 21 of 30 | 23 of 30 | 21 of 30 | - | - |
| Wordings all right | 21 of 30 | 25 of 30 | 22 of 30 | - | - |
| Same answer when asked again inside a case, reuse allowed | 15 of 15 | 10 of 15 | 15 of 15 | - | - |
| Same answer in every run, each started cold | 82 of 84 | 67 of 84 | 63 of 79 | - | - |
| Cost, first → later ask | - | - | - | - | - |

## [Cheap reruns](cheap_reruns.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **68 of 72** (stated in 68) | **55 of 72** (stated in 57) | **69 of 72** (stated in 71) | - | - |
| Leads with the right figure, sad | **59 of 60** (stated in 59) | **48 of 60** (stated in 51) | **54 of 60** (stated in 54) | - | - |
| Leads with the right figure, edge | **57 of 60** (stated in 57) | **50 of 60** (stated in 51) | **59 of 60** (stated in 59) | - | - |
| Whole reply right, happy | 68 of 72 | 57 of 72 | 71 of 72 | - | - |
| Whole reply right, sad | 62 of 63 | 54 of 63 | 57 of 63 (1 no usable reply) | - | - |
| Whole reply right, edge | 60 of 66 | 57 of 66 | 63 of 66 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 31 of 33 | 26 of 33 | 32 of 33 | - | - |
| Same answer in every run, each started cold | 61 of 67 | 47 of 67 | 61 of 66 | - | - |
| Cost, first → later ask | US$0.0007 → US$0.0006, 75 of 81 pairs right | US$0.0021 → US$0.0048, 65 of 81 pairs right | US$0.0016 → US$0.0016, 79 of 81 pairs right | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **51 of 54** (stated in 51) | **37 of 54** (stated in 39) | **51 of 54** (stated in 53) | - | - |
| Leads with the right figure, sad | **42 of 42** (stated in 42) | **32 of 42** (stated in 33) | **36 of 42** (stated in 36) | - | - |
| Leads with the right figure, edge | **42 of 42** (stated in 42) | **32 of 42** (stated in 33) | **41 of 42** (stated in 41) | - | - |
| Whole reply right, happy | 51 of 54 | 39 of 54 | 53 of 54 | - | - |
| Whole reply right, sad | 45 of 45 | 36 of 45 | 39 of 45 (1 no usable reply) | - | - |
| Whole reply right, edge | 45 of 45 | 36 of 45 | 44 of 45 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 18 of 18 | 11 of 18 | 17 of 18 | - | - |
| Same answer in every run, each started cold | 48 of 48 | 28 of 48 | 43 of 47 | - | - |
| Cost, first → later ask | US$0.0006 → US$0.0005, 54 of 57 pairs right | US$0.0011 → US$0.0025, 41 of 57 pairs right | US$0.0014 → US$0.0014, 55 of 57 pairs right | - | - |

## [Flexibility](flexibility.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **35 of 45** (stated in 37) | **36 of 45** (stated in 36) | **31 of 45** (stated in 34) | - | - |
| Leads with the right figure, sad | **12 of 18** (stated in 12) | **14 of 18** (stated in 17) | **12 of 18** (stated in 12) | - | - |
| Leads with the right figure, edge | **3 of 15** (stated in 3) | **9 of 15** (stated in 13) | **14 of 15** (stated in 15) | - | - |
| Whole reply right, happy | 68 of 78 | 69 of 78 | 66 of 78 (3 no usable reply) | - | - |
| Whole reply right, sad | 28 of 60 | 51 of 60 | 48 of 60 (1 no usable reply) | - | - |
| Whole reply right, edge | 10 of 33 | 29 of 33 | 33 of 33 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 3 of 3 | 2 of 3 | 0 of 3 | - | - |
| Same answer in every run, each started cold | 49 of 57 | 30 of 57 | 43 of 54 | - | - |
| Cost, first → later ask | - | - | - | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **29 of 36** (stated in 31) | **27 of 36** (stated in 27) | **22 of 36** (stated in 25) | - | - |
| Leads with the right figure, sad | **12 of 18** (stated in 12) | **14 of 18** (stated in 17) | **12 of 18** (stated in 12) | - | - |
| Leads with the right figure, edge | **3 of 6** (stated in 3) | **5 of 6** (stated in 5) | **6 of 6** (stated in 6) | - | - |
| Whole reply right, happy | 55 of 60 | 51 of 60 | 49 of 60 (3 no usable reply) | - | - |
| Whole reply right, sad | 25 of 45 | 38 of 45 | 33 of 45 (1 no usable reply) | - | - |
| Whole reply right, edge | 10 of 15 | 14 of 15 | 15 of 15 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 3 of 3 | 2 of 3 | 0 of 3 | - | - |
| Same answer in every run, each started cold | 35 of 40 | 21 of 40 | 28 of 37 | - | - |
| Cost, first → later ask | - | - | - | - | - |

## [Verifiability](verifiability.md)

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **19 of 27** (stated in 19) | **18 of 27** (stated in 19) | **24 of 27** (stated in 24) | - | - |
| Leads with the right figure, sad | **3 of 3** (stated in 3) | **2 of 3** (stated in 2) | **3 of 3** (stated in 3) | - | - |
| Leads with the right figure, edge | **36 of 48** (stated in 36) | **41 of 48** (stated in 42) | **32 of 48** (stated in 35) | - | - |
| Whole reply right, happy | 19 of 27 | 19 of 27 | 24 of 27 (1 no usable reply) | - | - |
| Whole reply right, sad | 11 of 27 | 21 of 27 | 24 of 27 | - | - |
| Whole reply right, edge | 36 of 48 | 42 of 48 | 35 of 48 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 3 of 9 | 7 of 9 | 2 of 9 | - | - |
| Same answer in every run, each started cold | 31 of 34 | 24 of 34 | 24 of 33 | - | - |
| Cost, first → later ask | - | - | - | - | - |

Without the added cases:

|  | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| Leads with the right figure, happy | **15 of 18** (stated in 15) | **10 of 18** (stated in 11) | **16 of 18** (stated in 16) | - | - |
| Leads with the right figure, sad | **3 of 3** (stated in 3) | **2 of 3** (stated in 2) | **3 of 3** (stated in 3) | - | - |
| Leads with the right figure, edge | **30 of 39** (stated in 30) | **32 of 39** (stated in 33) | **23 of 39** (stated in 26) | - | - |
| Whole reply right, happy | 15 of 18 | 11 of 18 | 16 of 18 | - | - |
| Whole reply right, sad | 9 of 18 | 14 of 18 | 15 of 18 | - | - |
| Whole reply right, edge | 30 of 39 | 33 of 39 | 26 of 39 | - | - |
| Wordings agree | - | - | - | - | - |
| Wordings all right | - | - | - | - | - |
| Same answer when asked again inside a case, reuse allowed | 3 of 9 | 7 of 9 | 2 of 9 | - | - |
| Same answer in every run, each started cold | 23 of 25 | 17 of 25 | 17 of 25 | - | - |
| Cost, first → later ask | - | - | - | - | - |

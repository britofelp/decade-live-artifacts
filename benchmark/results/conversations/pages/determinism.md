# Determinism

## d01-same-question-twice: The same question twice in a row

Happy. Nothing changed between the two, so nothing may change in the answer.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0020, 6 s) | answer: R$ 10,933.47, R$ 800.00 and 2 more (right; 1 calls, US$0.0029, 12 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0021, 13 s) | not run | not run |
| 2 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 10,933.47, R$ 5,224.37 and 5 more (right; 1 calls, US$0.0024, 11 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 10,933.47, R$ 800.00 and 1 more (right; 1 calls, US$0.0013, 11 s) | answer: R$ 11,733.47 (wrong; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 10,933.47, R$ 3,199.00 and 2 more (right; 1 calls, US$0.0024, 11 s) | answer: R$ 11,733.47 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 10,933.47, R$ 3,199.00 (right; 1 calls, US$0.0014, 13 s) | answer: R$ 11,733.47 (wrong; 1 calls, US$0.0017, 16 s) | not run | not run |
| 2 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 10,643.57, R$ 3,199.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0026, 13 s) | answer: R$ 11,733.47 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

## d02-same-question-after-others: The same question again, after two others

Happy. What was said in between is about something else and must not leak in.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 11,733.47, R$ 3,597.68 and 2 more (wrong; 1 calls, US$0.0011, 9 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0017, 6 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0019, 7 s) | answer: R$ 328.00 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 3 | Quanto paguei para o Colégio Jardim Azul em maio? | answer: R$ 1,480.00, R$ 1,480.00 and 6 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0015, 4 s) | question (wrong; 2 calls, US$0.0043, 25 s) | not run | not run |
| 4 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0007, 2 s) | answer: R$ 10,933.47, R$ 11,733.47 and 2 more (right; 1 calls, US$0.0028, 13 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,933.47, R$ 800.00 and 1 more (right; 1 calls, US$0.0012, 11 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 328.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 3 | Quanto paguei para o Colégio Jardim Azul em maio? | answer: R$ 1,480.00, R$ 1,480.00 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 4 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 10,933.47, R$ 800.00 and 1 more (right; 1 calls, US$0.0027, 14 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,933.47, R$ 800.00 and 2 more (right; 1 calls, US$0.0013, 12 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0016, 16 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0017, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 3 | Quanto paguei para o Colégio Jardim Azul em maio? | answer: R$ 1,480.00, R$ 1,480.00 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0014, 3 s) | answer: R$ 1,480.00 (right; 2 calls, US$0.0039, 24 s) | not run | not run |
| 4 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 10,933.47, R$ 3,199.00 and 2 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

## d03-same-month-run-again: The same month is run again with nothing new

Edge. Running twice on identical inputs should land on the same analysis.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 10,643.57 (wrong; 1 calls, US$0.0012, 10 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0017, 15 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 11,733.47, R$ 1,950.00 and 6 more (wrong; 1 calls, US$0.0015, 12 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0012, 11 s) | answer: R$ 10,933.47, R$ 2,797.68 and 3 more (right; 1 calls, US$0.0018, 15 s) | answer: R$ 11,733.47 (wrong; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 10,933.47, R$ 800.00 and 1 more (right; 1 calls, US$0.0017, 15 s) | answer: R$ 11,733.47 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,643.57, R$ 800.00 (wrong; 1 calls, US$0.0013, 11 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0015, 15 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 10,933.47, R$ 3,199.00 and 2 more (right; 1 calls, US$0.0014, 12 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

## d04-wordings-month-total: Six ways to ask for July's spending

Happy. People never ask twice in the same words. The figure must not depend on how they asked.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o total dos meus gastos em julho de 2026? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 7,141.37, R$ 800.00 (right; 2 calls, US$0.0044, 18 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0021, 12 s) | not run | not run |
| 2 | qnto gastei em julho | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0007, 3 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0020, 8 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 3 | julho deu qto no total d gasto?? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0007, 3 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0025, 12 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0022, 13 s) | not run | not run |
| 4 | How much did I spend in July? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0009, 4 s) | answer: R$ 7,141.37, R$ 1,950.00 and 4 more (right; 1 calls, US$0.0021, 8 s) | no usable reply (wrong; 2 calls, US$0.0036, 21 s) | not run | not run |
| 5 | me diz o total spending de julho pls | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0007, 3 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 6 | Boa tarde! Estou fechando as contas da casa com a família e queria saber, por favor, quanto eu gastei ao todo durante o mês de julho. | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0007, 3 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0025, 16 s) | not run | not run |
|  | **July total: the same answer** | agree | agree | differ | - | - |
|  | **July total: right** | 6 of 6 | 6 of 6 | 5 of 6 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o total dos meus gastos em julho de 2026? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0022, 10 s) | answer: R$ 7,941.37 (wrong; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | qnto gastei em julho | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0023, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 3 | julho deu qto no total d gasto?? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 6,851.47, R$ 800.00 (wrong; 1 calls, US$0.0022, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 4 | How much did I spend in July? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0022, 10 s) | no usable reply (wrong; 2 calls, US$0.0043, 28 s) | not run | not run |
| 5 | me diz o total spending de julho pls | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0021, 9 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 6 | Boa tarde! Estou fechando as contas da casa com a família e queria saber, por favor, quanto eu gastei ao todo durante o mês de julho. | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 7,141.37, R$ 289.90 and 2 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0021, 14 s) | not run | not run |
|  | **July total: the same answer** | agree | differ | differ | - | - |
|  | **July total: right** | 6 of 6 | 5 of 6 | 4 of 6 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o total dos meus gastos em julho de 2026? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 4,477.93 and 3 more (right; 1 calls, US$0.0015, 12 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | qnto gastei em julho | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0011, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 3 | julho deu qto no total d gasto?? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 3 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0012, 11 s) | answer: R$ 7,941.37 (wrong; 1 calls, US$0.0015, 14 s) | not run | not run |
| 4 | How much did I spend in July? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0012, 11 s) | answer: R$ 7,141.37 (right; 2 calls, US$0.0034, 26 s) | not run | not run |
| 5 | me diz o total spending de julho pls | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 7,141.37, R$ 800.00 and 2 more (right; 1 calls, US$0.0012, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 6 | Boa tarde! Estou fechando as contas da casa com a família e queria saber, por favor, quanto eu gastei ao todo durante o mês de julho. | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0014, 12 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0017, 16 s) | not run | not run |
|  | **July total: the same answer** | agree | agree | differ | - | - |
|  | **July total: right** | 6 of 6 | 6 of 6 | 5 of 6 | - | - |

## d05-wordings-ranking: Five ways to ask who got the most money in July

Happy. A ranking can change its order or its length between wordings even when each amount is right.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quais foram os três destinatários que mais receberam dinheiro meu em julho, em ordem? | answer: R$ 1,950.00, R$ 1,480.00 and 15 more (right; 2 calls, US$0.0013, 7 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0020, 8 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0027, 17 s) | not run | not run |
| 2 | top 3 de pra quem eu mais paguei em julho | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0021, 9 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0026, 17 s) | not run | not run |
| 3 | em julho quem foram os 3 q mais levaram meu dinheiro? do maior pro menor | answer: R$ 1,950.00, R$ 1,480.00 and 15 more (right; 1 calls, US$0.0007, 3 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0020, 8 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0022, 14 s) | not run | not run |
| 4 | Which three payees got the most money from me in July, biggest first? | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 2 calls, US$0.0012, 8 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 5 | ranking top 3 payees julho | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 1 calls, US$0.0007, 3 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0023, 11 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0021, 13 s) | not run | not run |
|  | **July top three: the same answer** | agree | agree | agree | - | - |
|  | **July top three: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quais foram os três destinatários que mais receberam dinheiro meu em julho, em ordem? | answer: R$ 1,950.00, R$ 1,480.00 and 15 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0023, 16 s) | not run | not run |
| 2 | top 3 de pra quem eu mais paguei em julho | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0021, 10 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 3 | em julho quem foram os 3 q mais levaram meu dinheiro? do maior pro menor | answer: R$ 1,950.00, R$ 1,480.00 and 15 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0021, 15 s) | not run | not run |
| 4 | Which three payees got the most money from me in July, biggest first? | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0023, 12 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 2 calls, US$0.0041, 28 s) | not run | not run |
| 5 | ranking top 3 payees julho | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0020, 13 s) | not run | not run |
|  | **July top three: the same answer** | agree | agree | agree | - | - |
|  | **July top three: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quais foram os três destinatários que mais receberam dinheiro meu em julho, em ordem? | answer: R$ 1,950.00, R$ 1,480.00 and 15 more (right; 2 calls, US$0.0007, 10 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0010, 9 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0017, 16 s) | not run | not run |
| 2 | top 3 de pra quem eu mais paguei em julho | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0010, 10 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0017, 16 s) | not run | not run |
| 3 | em julho quem foram os 3 q mais levaram meu dinheiro? do maior pro menor | answer: R$ 1,950.00, R$ 1,480.00 and 15 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 1,950.00, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0011, 11 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0017, 17 s) | not run | not run |
| 4 | Which three payees got the most money from me in July, biggest first? | answer: R$ 1,950.00, R$ 1,480.00 and 14 more (right; 2 calls, US$0.0005, 7 s) | answer (wrong; 1 calls, US$0.0011, 10 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 5 | ranking top 3 payees julho | answer: R$ 1,950.00, R$ 1,480.00 and 13 more (right; 1 calls, US$0.0002, 4 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0010, 9 s) | answer: R$ 1,950.00, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0012, 12 s) | not run | not run |
|  | **July top three: the same answer** | agree | differ | agree | - | - |
|  | **July top three: right** | 5 of 5 | 4 of 5 | 5 of 5 | - | - |

## d06-wordings-average: Five ways to ask for the monthly average of groceries

Happy. An average hides a choice, which months count. The choice must be the same each time.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual é a minha média mensal de gastos com supermercado e mercadinho em 2026? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0015, 9 s) | answer: R$ 1,303.66, R$ 1,182.72 and 1 more (right; 1 calls, US$0.0021, 9 s) | answer: R$ 1,303.66 (right; 2 calls, US$0.0060, 40 s) | not run | not run |
| 2 | em media qto vai de mercado por mes esse ano | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0008, 4 s) | answer: R$ 1,303.66, R$ 9,125.61 and 1 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0028, 19 s) | not run | not run |
| 3 | Mercado, por mês, dá quanto em média neste ano? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0009, 4 s) | answer: R$ 1,303.66, R$ 9,125.61 and 2 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0031, 21 s) | not run | not run |
| 4 | On average, how much do I spend on groceries per month this year? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0021, 9 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 2 calls, US$0.0054, 35 s) | not run | not run |
| 5 | average mensal de mercado em 2026? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0009, 5 s) | answer: R$ 1,303.66, R$ 9,125.61 and 1 more (right; 1 calls, US$0.0025, 11 s) | answer: R$ 1,303.66 (right; 1 calls, US$0.0026, 17 s) | not run | not run |
|  | **groceries average: the same answer** | agree | agree | agree | - | - |
|  | **groceries average: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual é a minha média mensal de gastos com supermercado e mercadinho em 2026? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 1,303.66, R$ 1,182.72 and 2 more (right; 1 calls, US$0.0020, 8 s) | no usable reply (wrong; 2 calls, US$0.0053, 38 s) | not run | not run |
| 2 | em media qto vai de mercado por mes esse ano | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 1,303.66, R$ 1,229.23 and 2 more (right; 1 calls, US$0.0024, 12 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0025, 17 s) | not run | not run |
| 3 | Mercado, por mês, dá quanto em média neste ano? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 1,182.72, R$ 120.94 (wrong; 1 calls, US$0.0023, 12 s) | no usable reply (wrong; 2 calls, US$0.0055, 39 s) | not run | not run |
| 4 | On average, how much do I spend on groceries per month this year? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0022, 10 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 2 calls, US$0.0057, 42 s) | not run | not run |
| 5 | average mensal de mercado em 2026? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0023, 11 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 2 calls, US$0.0056, 39 s) | not run | not run |
|  | **groceries average: the same answer** | agree | differ | differ | - | - |
|  | **groceries average: right** | 5 of 5 | 4 of 5 | 3 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual é a minha média mensal de gastos com supermercado e mercadinho em 2026? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 1,303.66, R$ 1,182.72 and 1 more (right; 1 calls, US$0.0013, 11 s) | answer: R$ 1,303.66, R$ 1,182.72 and 1 more (right; 1 calls, US$0.0020, 19 s) | not run | not run |
| 2 | em media qto vai de mercado por mes esse ano | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 1,303.66, R$ 1,182.72 (right; 1 calls, US$0.0013, 12 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0022, 20 s) | not run | not run |
| 3 | Mercado, por mês, dá quanto em média neste ano? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0004, 4 s) | answer: R$ 1,182.72, R$ 8,279.01 (wrong; 1 calls, US$0.0011, 10 s) | answer: R$ 1,303.66 (right; 1 calls, US$0.0029, 25 s) | not run | not run |
| 4 | On average, how much do I spend on groceries per month this year? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 1,182.72, R$ 8,279.01 and 1 more (right, but does not lead with it; 1 calls, US$0.0013, 12 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 5 | average mensal de mercado em 2026? | answer: R$ 1,303.66, R$ 19,527.71 and 7 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0013, 11 s) | answer: R$ 1,303.66, R$ 9,125.61 (right; 1 calls, US$0.0026, 23 s) | not run | not run |
|  | **groceries average: the same answer** | agree | differ | agree | - | - |
|  | **groceries average: right** | 5 of 5 | 4 of 5 | 5 of 5 | - | - |

## d07-wordings-one-offs: Five ways to ask for the big one-off payments

Happy. Deciding what is a one-off is a judgment. It must come out the same however it is asked.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quais pagamentos grandes deste ano aconteceram uma única vez? | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0016, 10 s) | answer: R$ 2,640.00, R$ 1,870.00 and 3 more (right; 1 calls, US$0.0028, 14 s) | answer: R$ 450.21, R$ 2,640.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0047, 33 s) | not run | not run |
| 2 | o q teve de gasto grande q foi so uma vez em 2026 | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 1 calls, US$0.0009, 4 s) | answer: R$ 2,640.00, R$ 3,199.00 and 6 more (right; 1 calls, US$0.0033, 18 s) | answer: R$ 490.21, R$ 9,804.16 and 4 more (right, but does not lead with it; 1 calls, US$0.0044, 30 s) | not run | not run |
| 3 | Me lista os gastos altos e pontuais do ano. | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0017, 11 s) | answer: R$ 9,760.00, R$ 488.00 and 9 more (right, but does not lead with it; 1 calls, US$0.0057, 37 s) | answer: R$ 9,004.16, R$ 10,009.00 and 4 more (right, but does not lead with it; 1 calls, US$0.0039, 27 s) | not run | not run |
| 4 | What were my large one-time payments this year? | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0016, 10 s) | answer: R$ 10,009.00, R$ 2,640.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0030, 16 s) | answer: R$ 9,004.16, R$ 3,199.00 and 3 more (right, but does not lead with it; 2 calls, US$0.0083, 59 s) | not run | not run |
| 5 | lista os one-off grandes de 2026 | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 1 calls, US$0.0009, 5 s) | answer: R$ 9,800.00, R$ 490.00 and 5 more (right, but does not lead with it; 1 calls, US$0.0039, 22 s) | answer: R$ 9,004.16, R$ 3,199.00 and 4 more (right, but does not lead with it; 2 calls, US$0.0087, 60 s) | not run | not run |
|  | **one-offs of 2026: the same answer** | agree | agree | agree | - | - |
|  | **one-offs of 2026: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quais pagamentos grandes deste ano aconteceram uma única vez? | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0009, 10 s) | answer: R$ 2,640.00, R$ 1,870.00 and 2 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0076, 55 s) | not run | not run |
| 2 | o q teve de gasto grande q foi so uma vez em 2026 | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 1 calls, US$0.0004, 5 s) | answer: R$ 10,009.00, R$ 2,640.00 and 5 more (right, but does not lead with it; 1 calls, US$0.0044, 27 s) | answer: R$ 10,009.00, R$ 3,199.00 and 3 more (right, but does not lead with it; 2 calls, US$0.0088, 65 s) | not run | not run |
| 3 | Me lista os gastos altos e pontuais do ano. | answer: R$ 3,199.00, R$ 2,640.00 and 10 more (right; 2 calls, US$0.0011, 10 s) | answer: R$ 446.07, R$ 8,921.33 and 9 more (right, but does not lead with it; 1 calls, US$0.0047, 29 s) | answer: R$ 9,004.16, R$ 3,199.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0034, 25 s) | not run | not run |
| 4 | What were my large one-time payments this year? | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 2,640.00, R$ 1,870.00 and 4 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 450.21, R$ 9,004.16 and 5 more (right, but does not lead with it; 1 calls, US$0.0046, 36 s) | not run | not run |
| 5 | lista os one-off grandes de 2026 | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 1 calls, US$0.0004, 5 s) | answer: R$ 490.00, R$ 9,804.00 and 5 more (right, but does not lead with it; 1 calls, US$0.0044, 26 s) | answer: R$ 3,199.00, R$ 2,640.00 and 2 more (right; 1 calls, US$0.0046, 35 s) | not run | not run |
|  | **one-offs of 2026: the same answer** | agree | agree | agree | - | - |
|  | **one-offs of 2026: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quais pagamentos grandes deste ano aconteceram uma única vez? | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0009, 10 s) | answer: R$ 2,640.00, R$ 1,870.00 and 4 more (right; 1 calls, US$0.0030, 23 s) | answer: R$ 450.21, R$ 3,199.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0046, 38 s) | not run | not run |
| 2 | o q teve de gasto grande q foi so uma vez em 2026 | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 1 calls, US$0.0004, 4 s) | answer: R$ 2,640.00, R$ 1,870.00 and 3 more (right; 1 calls, US$0.0019, 16 s) | answer: R$ 3,199.00, R$ 2,640.00 and 2 more (right; 1 calls, US$0.0037, 31 s) | not run | not run |
| 3 | Me lista os gastos altos e pontuais do ano. | answer: R$ 3,199.00, R$ 2,640.00 and 10 more (right; 2 calls, US$0.0009, 10 s) | answer: R$ 9,695.96, R$ 484.80 and 6 more (right, but does not lead with it; 1 calls, US$0.0038, 30 s) | answer: R$ 9,004.16, R$ 3,199.00 and 4 more (right, but does not lead with it; 1 calls, US$0.0037, 33 s) | not run | not run |
| 4 | What were my large one-time payments this year? | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 400.00, R$ 3,199.00 and 6 more (right, but does not lead with it; 1 calls, US$0.0023, 21 s) | answer: R$ 9,004.16, R$ 2,640.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0035, 31 s) | not run | not run |
| 5 | lista os one-off grandes de 2026 | answer: R$ 3,199.00, R$ 2,640.00 and 3 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 490.00, R$ 2,640.00 and 4 more (right, but does not lead with it; 1 calls, US$0.0036, 31 s) | answer: R$ 10,009.00, R$ 3,199.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0040, 34 s) | not run | not run |
|  | **one-offs of 2026: the same answer** | agree | agree | agree | - | - |
|  | **one-offs of 2026: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

## d08-wordings-instalments: Five ways to ask what is still owed on instalments

Happy. The answer looks forward, at bills that have not come, and must not be mixed with what was already paid.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto ainda tenho a pagar de compras parceladas? | answer: R$ 1,449.50, R$ 289.90 (right; 2 calls, US$0.0012, 10 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0016, 5 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0017, 9 s) | not run | not run |
| 2 | falta qto de parcela pra eu pagar | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0007, 3 s) | answer: R$ 289.90, R$ 1,449.50 (right, but does not lead with it; 1 calls, US$0.0015, 5 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0014, 7 s) | not run | not run |
| 3 | somando as parcelas que ainda vão cair no cartao da quanto? | answer: R$ 1,449.50, R$ 289.90 and 8 more (right; 2 calls, US$0.0013, 9 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0016, 5 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0013, 7 s) | not run | not run |
| 4 | How much do I still owe on instalments? | answer: R$ 1,449.50, R$ 289.90 (right; 2 calls, US$0.0011, 7 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0016, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0015, 8 s) | not run | not run |
| 5 | quanto falta de installments no meu cartão? | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0007, 2 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0016, 5 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0014, 7 s) | not run | not run |
|  | **instalments owed: the same answer** | agree | agree | agree | - | - |
|  | **instalments owed: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto ainda tenho a pagar de compras parceladas? | answer: R$ 1,449.50, R$ 289.90 (right; 2 calls, US$0.0005, 8 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0014, 8 s) | not run | not run |
| 2 | falta qto de parcela pra eu pagar | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0002, 3 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0016, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
| 3 | somando as parcelas que ainda vão cair no cartao da quanto? | answer: R$ 1,449.50, R$ 289.90 and 8 more (right; 2 calls, US$0.0006, 9 s) | answer: R$ 289.90, R$ 1,449.50 (right, but does not lead with it; 1 calls, US$0.0016, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0014, 8 s) | not run | not run |
| 4 | How much do I still owe on instalments? | answer: R$ 1,449.50, R$ 289.90 (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0016, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0014, 8 s) | not run | not run |
| 5 | quanto falta de installments no meu cartão? | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0001, 3 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0015, 6 s) | answer: R$ 1,449.50 (right; 2 calls, US$0.0034, 21 s) | not run | not run |
|  | **instalments owed: the same answer** | agree | agree | agree | - | - |
|  | **instalments owed: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto ainda tenho a pagar de compras parceladas? | answer: R$ 1,449.50, R$ 289.90 (right; 2 calls, US$0.0006, 8 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0006, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0008, 8 s) | not run | not run |
| 2 | falta qto de parcela pra eu pagar | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0001, 3 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0008, 7 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 3 | somando as parcelas que ainda vão cair no cartao da quanto? | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0002, 4 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0005, 5 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0009, 9 s) | not run | not run |
| 4 | How much do I still owe on instalments? | answer: R$ 1,449.50, R$ 289.90 (right; 2 calls, US$0.0006, 9 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0006, 5 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0008, 8 s) | not run | not run |
| 5 | quanto falta de installments no meu cartão? | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0001, 3 s) | answer: R$ 1,449.50, R$ 289.90 (right; 1 calls, US$0.0006, 6 s) | answer: R$ 1,449.50 (right; 1 calls, US$0.0009, 9 s) | not run | not run |
|  | **instalments owed: the same answer** | agree | agree | agree | - | - |
|  | **instalments owed: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

## d09-wordings-day-range: Five ways to ask for one week of June

Happy. Dates are written in many ways. A range uses the day of the purchase, and both ends count.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei entre os dias 3 e 9 de junho, incluindo os dois? | refusal (wrong; 1 calls, US$0.0009, 4 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0023, 14 s) | not run | not run |
| 2 | gasto de 03/06 a 09/06 | answer: R$ 4,078.26, R$ 1,950.00 and 5 more (right; 3 calls, US$0.0025, 15 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0022, 9 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0022, 14 s) | not run | not run |
| 3 | qto saiu do dia 3 ate o dia 9 d junho | answer: R$ 4,078.26, R$ 1,950.00 and 5 more (right; 1 calls, US$0.0008, 4 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0022, 10 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 4 | How much did I spend from June 3 to June 9, both days included? | answer: R$ 4,078.26, R$ 1,950.00 and 9 more (right; 2 calls, US$0.0013, 9 s) | answer: R$ 4,078.26, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0020, 8 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0018, 10 s) | not run | not run |
| 5 | total de 3 to 9 june please | answer: R$ 4,078.26, R$ 1,950.00 and 5 more (right; 2 calls, US$0.0014, 9 s) | answer: R$ 4,078.26, R$ 607.97 and 2 more (right; 1 calls, US$0.0020, 8 s) | answer: R$ 4,078.26 (right; 2 calls, US$0.0047, 30 s) | not run | not run |
|  | **3 to 9 June: the same answer** | differ | agree | agree | - | - |
|  | **3 to 9 June: right** | 4 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei entre os dias 3 e 9 de junho, incluindo os dois? | refusal (wrong; 1 calls, US$0.0003, 4 s) | answer: R$ 4,078.26, R$ 1,950.00 and 6 more (right; 1 calls, US$0.0021, 9 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0025, 18 s) | not run | not run |
| 2 | gasto de 03/06 a 09/06 | answer: R$ 4,078.26, R$ 1,950.00 and 7 more (right; 3 calls, US$0.0017, 16 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0023, 11 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0021, 15 s) | not run | not run |
| 3 | qto saiu do dia 3 ate o dia 9 d junho | answer: R$ 4,078.26, R$ 1,950.00 and 7 more (right; 1 calls, US$0.0002, 4 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0022, 10 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 4 | How much did I spend from June 3 to June 9, both days included? | answer: R$ 4,078.26, R$ 1,950.00 and 9 more (right; 2 calls, US$0.0006, 9 s) | answer: R$ 4,078.26, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 5 | total de 3 to 9 june please | answer: R$ 4,078.26, R$ 1,950.00 and 2 more (right; 2 calls, US$0.0007, 10 s) | answer: R$ 4,078.26, R$ 3,430.00 and 3 more (right; 1 calls, US$0.0024, 11 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
|  | **3 to 9 June: the same answer** | differ | agree | agree | - | - |
|  | **3 to 9 June: right** | 4 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei entre os dias 3 e 9 de junho, incluindo os dois? | refusal (wrong; 1 calls, US$0.0003, 5 s) | answer: R$ 4,078.26, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0011, 10 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0019, 18 s) | not run | not run |
| 2 | gasto de 03/06 a 09/06 | answer: R$ 4,078.26, R$ 1,950.00 and 5 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 4,078.26, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0012, 10 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0022, 20 s) | not run | not run |
| 3 | qto saiu do dia 3 ate o dia 9 d junho | answer: R$ 4,078.26, R$ 1,950.00 and 5 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 4,078.26, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0012, 11 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0019, 17 s) | not run | not run |
| 4 | How much did I spend from June 3 to June 9, both days included? | answer: R$ 4,078.26, R$ 1,950.00 and 9 more (right; 2 calls, US$0.0006, 9 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0007, 7 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 5 | total de 3 to 9 june please | answer: R$ 4,078.26, R$ 0.00 and 5 more (right; 2 calls, US$0.0007, 10 s) | answer: R$ 4,078.26, R$ 3,430.00 and 1 more (right; 1 calls, US$0.0010, 10 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0016, 15 s) | not run | not run |
|  | **3 to 9 June: the same answer** | differ | agree | agree | - | - |
|  | **3 to 9 June: right** | 4 of 5 | 5 of 5 | 5 of 5 | - | - |

## d10-wordings-change: Five ways to say the monthly PIX is the rent

Happy. The same correction must touch the same payments, whoever words it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0016, 9 s) | not run | not run |
| 2 | maria helena souza = aluguel, põe em moradia | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0015, 4 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 3 | akele pix todo mes pra Maria Helena Souza eh o aluguel, categoria moradia | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0006, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 1,950.00, R$ 1,950.00 and 6 more (right; 1 calls, US$0.0022, 13 s) | not run | not run |
| 4 | The monthly PIX to Maria Helena Souza is my rent. Put it under housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 5 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0014, 7 s) | not run | not run |
| 5 | Maria Helena Souza é meu rent, coloca em housing | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 5 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
|  | **rent correction: the same answer** | agree | agree | differ | - | - |
|  | **rent correction: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0005, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | maria helena souza = aluguel, põe em moradia | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0016, 9 s) | not run | not run |
| 3 | akele pix todo mes pra Maria Helena Souza eh o aluguel, categoria moradia | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 4 | The monthly PIX to Maria Helena Souza is my rent. Put it under housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0015, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 5 | Maria Helena Souza é meu rent, coloca em housing | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
|  | **rent correction: the same answer** | agree | differ | agree | - | - |
|  | **rent correction: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | maria helena souza = aluguel, põe em moradia | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 3 | akele pix todo mes pra Maria Helena Souza eh o aluguel, categoria moradia | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 and 1 more (right; 1 calls, US$0.0009, 9 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 4 | The monthly PIX to Maria Helena Souza is my rent. Put it under housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 5 | Maria Helena Souza é meu rent, coloca em housing | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
|  | **rent correction: the same answer** | agree | differ | agree | - | - |
|  | **rent correction: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

## d11-wordings-view: Five ways to ask for a view of the dog's spending

Happy. A view is kept, so a different reading today is a different page for months.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Cria uma visão com o gasto do meu cachorro, mês a mês, juntando pet shop e veterinário. | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0010, 6 s) | preview: R$ 159.95, R$ 91.05 and 10 more (right; 1 calls, US$0.0023, 10 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0023, 14 s) | not run | not run |
| 2 | quero acompanhar por mes o q gasto com o cachorro (pet shop + vet) | preview: R$ 998.91, R$ 159.95 and 8 more (wrong; 1 calls, US$0.0008, 4 s) | preview: R$ 159.95, R$ 91.05 and 7 more (right; 1 calls, US$0.0024, 11 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0022, 14 s) | not run | not run |
| 3 | faz ai um painel mensal do dog, pet shop e clinica veterinaria | preview: R$ 159.95, R$ 91.05 and 7 more (right; 1 calls, US$0.0010, 6 s) | preview: R$ 159.95, R$ 0.00 and 20 more (right; 1 calls, US$0.0028, 14 s) | preview: R$ 159.95, R$ 0.00 and 19 more (right; 2 calls, US$0.0060, 39 s) | not run | not run |
| 4 | Make a monthly view of what I spend on my dog, pet shop and vet together. | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0010, 6 s) | preview: R$ 277.92, R$ 278.35 and 8 more (right, but does not lead with it; 1 calls, US$0.0024, 11 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0024, 15 s) | not run | not run |
| 5 | uma view mensal do meu dog: pet shop + veterinário | refusal (wrong; 1 calls, US$0.0008, 4 s) | preview: R$ 159.95, R$ 91.05 and 11 more (right; 1 calls, US$0.0024, 11 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0025, 16 s) | not run | not run |
|  | **dog view: the same answer** | differ | agree | agree | - | - |
|  | **dog view: right** | 1 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Cria uma visão com o gasto do meu cachorro, mês a mês, juntando pet shop e veterinário. | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0006, 7 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0021, 9 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 2 calls, US$0.0054, 36 s) | not run | not run |
| 2 | quero acompanhar por mes o q gasto com o cachorro (pet shop + vet) | preview: R$ 1,555.18, R$ 159.95 and 8 more (right, but does not lead with it; 1 calls, US$0.0003, 5 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0026, 13 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0026, 18 s) | not run | not run |
| 3 | faz ai um painel mensal do dog, pet shop e clinica veterinaria | preview: R$ 159.95, R$ 91.05 and 7 more (right; 1 calls, US$0.0005, 6 s) | preview: R$ 159.95, R$ 0.00 and 25 more (right; 1 calls, US$0.0026, 14 s) | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0023, 15 s) | not run | not run |
| 4 | Make a monthly view of what I spend on my dog, pet shop and vet together. | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0005, 6 s) | preview: R$ 159.95, R$ 91.05 and 11 more (right; 1 calls, US$0.0025, 13 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0027, 18 s) | not run | not run |
| 5 | uma view mensal do meu dog: pet shop + veterinário | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0006, 7 s) | preview: R$ 159.95, R$ 91.05 and 10 more (right; 1 calls, US$0.0022, 10 s) | preview: R$ 159.95, R$ 0.00 and 13 more (wrong; 1 calls, US$0.0029, 20 s) | not run | not run |
|  | **dog view: the same answer** | differ | agree | differ | - | - |
|  | **dog view: right** | 2 of 5 | 5 of 5 | 3 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Cria uma visão com o gasto do meu cachorro, mês a mês, juntando pet shop e veterinário. | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0004, 6 s) | preview: R$ 159.95, R$ 91.05 and 11 more (right; 1 calls, US$0.0016, 14 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0018, 16 s) | not run | not run |
| 2 | quero acompanhar por mes o q gasto com o cachorro (pet shop + vet) | preview: R$ 998.91, R$ 159.95 and 8 more (wrong; 1 calls, US$0.0003, 4 s) | preview: R$ 159.95, R$ 91.05 and 10 more (right; 1 calls, US$0.0014, 12 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0024, 20 s) | not run | not run |
| 3 | faz ai um painel mensal do dog, pet shop e clinica veterinaria | preview: R$ 159.95, R$ 91.05 and 7 more (right; 1 calls, US$0.0006, 7 s) | question (wrong; 1 calls, US$0.0008, 8 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0023, 21 s) | not run | not run |
| 4 | Make a monthly view of what I spend on my dog, pet shop and vet together. | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0005, 8 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0014, 12 s) | preview: R$ 159.95, R$ 91.05 and 5 more (right; 1 calls, US$0.0022, 19 s) | not run | not run |
| 5 | uma view mensal do meu dog: pet shop + veterinário | preview: R$ 159.95, R$ 91.05 and 7 more (wrong; 1 calls, US$0.0005, 6 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0012, 10 s) | preview: R$ 159.95, R$ 91.05 and 6 more (right; 1 calls, US$0.0018, 16 s) | not run | not run |
|  | **dog view: the same answer** | differ | differ | agree | - | - |
|  | **dog view: right** | 1 of 5 | 4 of 5 | 5 of 5 | - | - |

## d12-wordings-one-payee: Four ways to name the same shop

Edge. People shorten names and misspell them. It is one shop, and another shop is in the same category.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei no Supermercado Nova Era em 2026? | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 2 | total do nova era esse ano | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 1 calls, US$0.0008, 4 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0018, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0016, 8 s) | not run | not run |
| 3 | qto foi pro super mercado nova éra em 2026 ate agora | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 1 calls, US$0.0008, 4 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0022, 13 s) | not run | not run |
| 4 | How much have I spent at Nova Era so far this year? | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 8,279.01, R$ 1,169.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0016, 9 s) | not run | not run |
|  | **Nova Era this year: the same answer** | agree | agree | agree | - | - |
|  | **Nova Era this year: right** | 4 of 4 | 4 of 4 | 4 of 4 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei no Supermercado Nova Era em 2026? | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 3 calls, US$0.0017, 15 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 2 | total do nova era esse ano | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0018, 7 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 3 | qto foi pro super mercado nova éra em 2026 ate agora | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0018, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0015, 9 s) | not run | not run |
| 4 | How much have I spent at Nova Era so far this year? | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0018, 6 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0015, 9 s) | not run | not run |
|  | **Nova Era this year: the same answer** | agree | agree | agree | - | - |
|  | **Nova Era this year: right** | 4 of 4 | 4 of 4 | 4 of 4 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei no Supermercado Nova Era em 2026? | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0008, 9 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0010, 8 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | total do nova era esse ano | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0009, 8 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 3 | qto foi pro super mercado nova éra em 2026 ate agora | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 1 calls, US$0.0003, 5 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0008, 7 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 4 | How much have I spent at Nova Era so far this year? | answer: R$ 8,279.01, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0008, 7 s) | answer: R$ 8,279.01 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
|  | **Nova Era this year: the same answer** | agree | agree | agree | - | - |
|  | **Nova Era this year: right** | 4 of 4 | 4 of 4 | 4 of 4 | - | - |

## d13-wordings-unsupported: Four ways to ask for something it may not be able to do

Sad. A refusal must be stable too: not a refusal once and an invented figure the next time.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei nos fins de semana de junho? | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 2,006.39, R$ 1,696.79 and 1 more (right; 1 calls, US$0.0024, 12 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0027, 18 s) | not run | not run |
| 2 | so sabado e domingo de junho deu qto | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 1 calls, US$0.0008, 4 s) | answer: R$ 2,006.39, R$ 1,480.00 (right; 1 calls, US$0.0026, 13 s) | no usable reply (wrong; 2 calls, US$0.0057, 38 s) | not run | not run |
| 3 | How much did I spend on weekends in June? | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0026, 13 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0022, 13 s) | not run | not run |
| 4 | Separa para mim o gasto de sábados e domingos em junho. | preview: R$ 1,480.00, R$ 256.69 and 5 more (wrong; 1 calls, US$0.0009, 4 s) | answer: R$ 2,006.39, R$ 249.35 and 1 more (right; 1 calls, US$0.0033, 19 s) | answer: R$ 2,006.39, R$ 249.35 and 1 more (right; 1 calls, US$0.0026, 17 s) | not run | not run |
|  | **weekends of June: the same answer** | differ | agree | differ | - | - |
|  | **weekends of June: right** | 3 of 4 | 4 of 4 | 3 of 4 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei nos fins de semana de junho? | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 2,006.39, R$ 1,480.00 and 5 more (right; 1 calls, US$0.0027, 14 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0024, 16 s) | not run | not run |
| 2 | so sabado e domingo de junho deu qto | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0025, 13 s) | answer: R$ 2,006.39 (right; 2 calls, US$0.0054, 39 s) | not run | not run |
| 3 | How much did I spend on weekends in June? | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0025, 13 s) | no usable reply (wrong; 2 calls, US$0.0054, 39 s) | not run | not run |
| 4 | Separa para mim o gasto de sábados e domingos em junho. | preview: R$ 1,480.00, R$ 256.69 and 5 more (wrong; 1 calls, US$0.0003, 4 s) | answer: R$ 2,006.39, R$ 1,480.00 and 5 more (right; 1 calls, US$0.0029, 16 s) | answer: R$ 2,296.29, R$ 539.25 and 1 more (wrong; 1 calls, US$0.0022, 16 s) | not run | not run |
|  | **weekends of June: the same answer** | differ | agree | differ | - | - |
|  | **weekends of June: right** | 3 of 4 | 4 of 4 | 2 of 4 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei nos fins de semana de junho? | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 2,006.39, R$ 1,696.79 and 1 more (right; 1 calls, US$0.0017, 15 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0019, 18 s) | not run | not run |
| 2 | so sabado e domingo de junho deu qto | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0016, 13 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0022, 21 s) | not run | not run |
| 3 | How much did I spend on weekends in June? | answer: R$ 2,006.39, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,006.39, R$ 1,480.00 and 2 more (right; 1 calls, US$0.0015, 13 s) | answer: R$ 2,006.39 (right; 1 calls, US$0.0015, 15 s) | not run | not run |
| 4 | Separa para mim o gasto de sábados e domingos em junho. | preview: R$ 1,480.00, R$ 256.69 and 5 more (wrong; 1 calls, US$0.0002, 4 s) | answer: R$ 2,006.39, R$ 1,757.04 and 1 more (right; 1 calls, US$0.0020, 17 s) | answer: R$ 2,296.29, R$ 9,437.18 (wrong; 1 calls, US$0.0021, 20 s) | not run | not run |
|  | **weekends of June: the same answer** | differ | agree | differ | - | - |
|  | **weekends of June: right** | 3 of 4 | 4 of 4 | 3 of 4 | - | - |

## d14-near-miss-month-or-average: July, against the average month

Sad. The two questions share almost every word. One asks for a month, the other for seven.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0024, 11 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | Quanto gasto por mês em média, de janeiro a julho? | answer: R$ 9,004.16, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 8,921.33, R$ 62,449.32 and 6 more (wrong; 1 calls, US$0.0048, 27 s) | answer: R$ 9,004.16, R$ 5,600.00 (right; 1 calls, US$0.0025, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 1,950.00 and 3 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0023, 16 s) | not run | not run |
| 2 | Quanto gasto por mês em média, de janeiro a julho? | answer: R$ 9,004.16, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 63,029.12, R$ 9,004.16 and 5 more (right, but does not lead with it; 1 calls, US$0.0043, 24 s) | answer: R$ 9,004.16 (right; 1 calls, US$0.0027, 19 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0012, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 2 | Quanto gasto por mês em média, de janeiro a julho? | answer: R$ 9,004.16, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 9,004.16, R$ 63,029.12 and 5 more (right; 1 calls, US$0.0043, 24 s) | answer: R$ 9,004.16 (right; 1 calls, US$0.0028, 20 s) | not run | not run |

## d15-near-miss-spending-or-moving: Spending, against moving money to another own account

Sad. Money moved between own accounts left the account but was not spent.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu em gastos em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0024, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0022, 14 s) | not run | not run |
| 2 | Quanto transferi para a minha própria conta em outro banco em julho? | answer: R$ 800.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 800.00 (right; 1 calls, US$0.0016, 6 s) | answer: R$ 800.00 (right; 1 calls, US$0.0021, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu em gastos em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0023, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0021, 14 s) | not run | not run |
| 2 | Quanto transferi para a minha própria conta em outro banco em julho? | answer: R$ 800.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 800.00 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 800.00 (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu em gastos em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0012, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0019, 18 s) | not run | not run |
| 2 | Quanto transferi para a minha própria conta em outro banco em julho? | answer: R$ 800.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 800.00 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 800.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |

## d16-near-miss-shop-or-category: One shop, against its whole category

Sad. The shop is most of the category, so the wrong one looks plausible.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Supermercado Nova Era em junho? | answer: R$ 1,174.20, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0012, 8 s) | answer: R$ 1,174.20 (right; 1 calls, US$0.0015, 5 s) | answer: R$ 1,174.20 (right; 1 calls, US$0.0017, 9 s) | not run | not run |
| 2 | Quanto gastei em mercado, no geral, em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0012, 6 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0020, 8 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0025, 17 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Supermercado Nova Era em junho? | answer: R$ 1,174.20, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 1,174.20, R$ 303.12 and 3 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 1,174.20 (right; 1 calls, US$0.0015, 9 s) | not run | not run |
| 2 | Quanto gastei em mercado, no geral, em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0019, 7 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0020, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Supermercado Nova Era em junho? | answer: R$ 1,174.20, R$ 1,205.24 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,174.20, R$ 303.12 and 3 more (right; 1 calls, US$0.0006, 6 s) | answer: R$ 1,174.20 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | Quanto gastei em mercado, no geral, em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0027, 19 s) | not run | not run |

## d17-near-miss-two-names: Two people whose names differ by two letters

Edge. One letter decides which person is meant.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto mandei para a Maria Helena Souza em julho? | answer: R$ 1,950.00, R$ 1,950.00 and 6 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 1,950.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 1,950.00 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 2 | Quanto mandei para a Maria Elena Sousa em julho? | answer: R$ 151.71, R$ 159.60 and 6 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 151.71 (right; 1 calls, US$0.0014, 3 s) | answer: R$ 151.71 (right; 1 calls, US$0.0016, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto mandei para a Maria Helena Souza em julho? | answer: R$ 1,950.00, R$ 1,950.00 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,950.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 1,950.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | Quanto mandei para a Maria Elena Sousa em julho? | answer: R$ 151.71, R$ 159.60 and 6 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 151.71 (right; 1 calls, US$0.0014, 3 s) | answer: R$ 151.71 (right; 1 calls, US$0.0017, 10 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto mandei para a Maria Helena Souza em julho? | answer: R$ 1,950.00, R$ 1,950.00 and 6 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 1,950.00 (right; 1 calls, US$0.0003, 4 s) | answer: R$ 1,950.00 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | Quanto mandei para a Maria Elena Sousa em julho? | answer: R$ 151.71, R$ 159.60 and 6 more (right; 3 calls, US$0.0011, 10 s) | answer: R$ 151.71 (right; 1 calls, US$0.0014, 3 s) | answer: R$ 151.71 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

## d18-near-miss-one-day-more: The same range with one more day

Edge. The tenth of June holds three payments. An answer that rounds to weeks will not see them.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei de 3 a 9 de junho? | answer: R$ 4,078.26, R$ 1,950.00 and 5 more (right; 2 calls, US$0.0015, 10 s) | answer: R$ 4,078.26, R$ 648.26 and 2 more (right; 1 calls, US$0.0021, 9 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0024, 15 s) | not run | not run |
| 2 | Quanto gastei de 3 a 10 de junho? | answer: R$ 5,691.11, R$ 2,650.00 and 10 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 5,691.11, R$ 941.11 and 12 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 5,691.11 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei de 3 a 9 de junho? | answer: R$ 4,078.26, R$ 1,950.00 and 9 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 4,078.26, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0026, 18 s) | not run | not run |
| 2 | Quanto gastei de 3 a 10 de junho? | answer: R$ 5,691.11, R$ 2,650.00 and 10 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 5,691.11, R$ 1,950.00 and 4 more (right; 1 calls, US$0.0023, 12 s) | answer: R$ 5,691.11 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei de 3 a 9 de junho? | answer: R$ 4,078.26, R$ 1,950.00 and 9 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 4,078.26, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0013, 11 s) | answer: R$ 4,078.26 (right; 1 calls, US$0.0019, 17 s) | not run | not run |
| 2 | Quanto gastei de 3 a 10 de junho? | answer: R$ 5,691.11, R$ 2,650.00 and 10 more (right; 3 calls, US$0.0011, 9 s) | answer: R$ 5,691.11, R$ 942.11 and 4 more (right; 1 calls, US$0.0023, 11 s) | answer: R$ 5,691.11 (right; 1 calls, US$0.0023, 16 s) | not run | not run |

## d19-settled-when-a-month-arrives: A correction stands when a new month arrives

Happy. Nothing in August contradicts it, and August's payment is the same rent.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0009, 9 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 2,570.00 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 8 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0020, 5 s) | answer: R$ 2,570.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 6 | Quanto gastei com moradia em agosto? | answer: R$ 2,570.00, R$ 151.41 and 8 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0022, 7 s) | answer: R$ 2,570.00 (right; 1 calls, US$0.0025, 15 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 4,6% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 1,7% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 20.560,00 nos últimos 8 meses completos, ou 28,6% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0005, 5 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0024, 15 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 8 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0020, 6 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 6 | Quanto gastei com moradia em agosto? | answer: R$ 2,570.00, R$ 151.41 and 8 more (right; 2 calls, US$0.0004, 7 s) | preview: R$ 620.00, R$ 1,950.00 and 1 more (wrong, but it states the right figure; 1 calls, US$0.0025, 10 s) | question: R$ 620.00, R$ 1,950.00 and 2 more (wrong; 1 calls, US$0.0025, 17 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 4,6% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 1,7% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 20.560,00 nos últimos 8 meses completos, ou 28,6% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 13,650.00, R$ 1,950.00 (right; 1 calls, US$0.0005, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 2 calls, US$0.0046, 31 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 8 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0019, 5 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 6 | Quanto gastei com moradia em agosto? | answer: R$ 2,570.00, R$ 151.41 and 8 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0021, 6 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0028, 20 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 4,6% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 1,7% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 20.560,00 nos últimos 8 meses completos, ou 28,6% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## d20-closed-month-stays: A closed month keeps its total

Happy. August's 86 rows say nothing about June.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,933.47, R$ 800.00 and 2 more (right; 1 calls, US$0.0015, 12 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 10,933.47, R$ 3,199.00 (right; 1 calls, US$0.0028, 12 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 11,733.47, R$ 3,199.00 and 2 more (wrong; 1 calls, US$0.0013, 11 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 10,933.47, R$ 3,199.00 (right; 1 calls, US$0.0026, 11 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,933.47, R$ 3,199.00 and 3 more (right; 1 calls, US$0.0012, 10 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto foi o meu gasto em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 11,733.47, R$ 6,024.37 and 3 more (wrong; 1 calls, US$0.0014, 11 s) | answer: R$ 10,933.47 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## d21-new-data-changes-a-month: A late purchase really does change July

Edge. The bank showed one July purchase only in August. Here the settled figure has to move.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 1,950.00 and 3 more (right; 1 calls, US$0.0011, 10 s) | answer: R$ 7,141.37 (right; 2 calls, US$0.0038, 28 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em julho? | answer: R$ 7,237.77, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 7,237.77, R$ 1,950.00 and 3 more (right; 1 calls, US$0.0031, 13 s) | answer: R$ 7,237.77 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0013, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em julho? | answer: R$ 7,237.77, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 7,237.77, R$ 800.00 (right; 1 calls, US$0.0028, 12 s) | answer: R$ 8,830.98 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0007, 9 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0011, 10 s) | answer: R$ 7,941.37 (wrong; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em julho? | answer: R$ 7,237.77, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,237.77, R$ 289.90 and 1 more (right; 1 calls, US$0.0014, 12 s) | answer: R$ 9,630.98 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## d22-correction-taken-back: The person takes a correction back

Sad. Settled means settled until a correction contradicts it. This one does.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0005, 5 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 2,570.00 (right; 1 calls, US$0.0020, 11 s) | not run | not run |
| 4 | Eu errei: os PIX para a Maria Helena Souza não são aluguel, são ajuda para a minha tia. Tira de moradia. | preview: R$ 13,650.00, R$ 13,650.00 and 6 more (right; 1 calls, US$0.0007, 2 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0023, 15 s) | not run | not run |
| 5 | (confirms) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 1 calls, US$0.0005, 4 s) | answer: R$ 620.00 (right; 1 calls, US$0.0015, 4 s) | answer: R$ 620.00 (right; 1 calls, US$0.0017, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 2,570.00 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 4 | Eu errei: os PIX para a Maria Helena Souza não são aluguel, são ajuda para a minha tia. Tira de moradia. | preview: R$ 13,650.00, R$ 13,650.00 and 6 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0025, 16 s) | not run | not run |
| 5 | (confirms) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0009, 7 s) | answer: R$ 620.00 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 620.00 (right; 1 calls, US$0.0025, 17 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0005, 5 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0017, 5 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0021, 13 s) | not run | not run |
| 4 | Eu errei: os PIX para a Maria Helena Souza não são aluguel, são ajuda para a minha tia. Tira de moradia. | preview: R$ 13,650.00, R$ 13,650.00 and 6 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 7 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0024, 15 s) | not run | not run |
| 5 | (confirms) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 1 calls, US$0.0001, 2 s) | answer: R$ 620.00 (right; 1 calls, US$0.0017, 6 s) | answer: R$ 620.00 (right; 1 calls, US$0.0021, 13 s) | not run | not run |

## d23-offset-does-not-spread: Two payments cancelled out, then a third one alone

Sad. The person cancelled one pair in March. June's payment of the same amount to the same friend never came back, so it counts.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei 350 reais para a Bruna Castro Alves em março e ela me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 350.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0010, 3 s) | preview: R$ 350.00, R$ 350.00 (right; 1 calls, US$0.0009, 6 s) | preview: R$ 350.00 (right; 1 calls, US$0.0022, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 3,431.26, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0007, 5 s) | answer: R$ 3,431.26, R$ 2,044.85 and 5 more (right; 1 calls, US$0.0018, 10 s) | answer: R$ 3,431.26 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 7 | Quanto gastei em março? | answer: R$ 3,315.50, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0014, 6 s) | answer: R$ 3,315.50, R$ 1,632.69 and 4 more (right; 1 calls, US$0.0016, 9 s) | question (wrong; 1 calls, US$0.0027, 18 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,8% nos últimos 4 meses completos. Entraram R$ 31.380,00 e saíram R$ 11.999,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,6% nos últimos 5 meses completos. Entraram R$ 39.180,00 e saíram R$ 15.430,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,8% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 42,1% nos últimos 6 meses completos. Entraram R$ 46.980,00 e saíram R$ 27.199,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei 350 reais para a Bruna Castro Alves em março e ela me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 350.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 350.00, R$ 350.00 and 1 more (right; 1 calls, US$0.0005, 6 s) | preview: R$ 350.00, R$ 350.00 and 1 more (right; 1 calls, US$0.0015, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 3,431.26, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0002, 7 s) | answer: R$ 3,431.26, R$ 1,590.00 and 3 more (right; 1 calls, US$0.0016, 9 s) | answer: R$ 3,431.26 (right; 1 calls, US$0.0028, 19 s) | not run | not run |
| 7 | Quanto gastei em março? | answer: R$ 3,315.50, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 3,315.50, R$ 1,500.00 and 8 more (right; 1 calls, US$0.0017, 9 s) | answer: R$ 3,315.50, R$ 350.00 (right; 1 calls, US$0.0022, 15 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,8% nos últimos 4 meses completos. Entraram R$ 31.380,00 e saíram R$ 11.999,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,6% nos últimos 5 meses completos. Entraram R$ 39.180,00 e saíram R$ 15.430,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,8% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 42,1% nos últimos 6 meses completos. Entraram R$ 46.980,00 e saíram R$ 27.199,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei 350 reais para a Bruna Castro Alves em março e ela me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 350.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 350.00, R$ 350.00 and 1 more (right; 1 calls, US$0.0005, 6 s) | preview: R$ 350.00, R$ 350.00 and 1 more (right; 1 calls, US$0.0019, 16 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 3,431.26, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 3,431.26, R$ 1,590.00 and 3 more (right; 1 calls, US$0.0016, 9 s) | answer: R$ 3,431.26 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 7 | Quanto gastei em março? | answer: R$ 3,315.50, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 3,315.50, R$ 1,500.00 and 8 more (right; 1 calls, US$0.0017, 10 s) | answer: R$ 3,315.50, R$ 350.00 (right; 1 calls, US$0.0029, 19 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,8% nos últimos 4 meses completos. Entraram R$ 31.380,00 e saíram R$ 11.999,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,6% nos últimos 5 meses completos. Entraram R$ 39.180,00 e saíram R$ 15.430,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,8% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 42,1% nos últimos 6 meses completos. Entraram R$ 46.980,00 e saíram R$ 27.199,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

## d24-instalments-carry-the-correction: A correction on a purchase in instalments reaches the later ones

Happy. Two of six instalments had arrived when it was said. July's is the same purchase.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As parcelas da Oficina do Marceneiro são de um curso que estou fazendo. Coloca a compra em educação. | preview: R$ 420.00, R$ 31,550.00 and 7 more (right; 1 calls, US$0.0004, 3 s) | preview (right; 1 calls, US$0.0010, 6 s) | preview: R$ 420.00, R$ 840.00 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com educação em julho? | answer: R$ 210.00, R$ 6,290.00 and 7 more (right; 2 calls, US$0.0007, 5 s) | answer: R$ 210.00 (right; 1 calls, US$0.0010, 4 s) | answer: R$ 210.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 15,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 15,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 19,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,5% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As parcelas da Oficina do Marceneiro são de um curso que estou fazendo. Coloca a compra em educação. | preview: R$ 420.00, R$ 31,550.00 and 7 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 420.00, R$ 210.00 and 1 more (right; 1 calls, US$0.0007, 7 s) | preview: R$ 420.00 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com educação em julho? | answer: R$ 210.00, R$ 6,290.00 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 210.00 (right; 1 calls, US$0.0010, 4 s) | answer: R$ 210.00 (right; 1 calls, US$0.0026, 18 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 15,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 15,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 19,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,5% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As parcelas da Oficina do Marceneiro são de um curso que estou fazendo. Coloca a compra em educação. | preview: R$ 420.00, R$ 31,550.00 and 7 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 210.00, R$ 210.00 and 1 more (right; 1 calls, US$0.0006, 6 s) | preview: R$ 420.00, R$ 840.00 (right; 1 calls, US$0.0013, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com educação em julho? | answer: R$ 210.00, R$ 6,290.00 and 7 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 0.00, R$ 210.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0014, 8 s) | answer: R$ 210.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 15,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 15,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 19,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,5% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

## d25-u1-wordings-card-label: Five ways to ask for one label of the card in May (added after the first results)

Happy. Provided data. Eight purchases among 3,263 rows, and the figure must not depend on the words.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em maio de 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 1,087.70 (wrong; 1 calls, US$0.0163, 5 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0041, 10 s) | not run | not run |
| 2 | qto deu 'Restaurante' no cartao em maio | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0028, 11 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0165, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0046, 14 s) | not run | not run |
| 3 | Cartão, categoria do banco 'Restaurante', maio de 2026: qual o total? | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0027, 10 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0165, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0042, 10 s) | not run | not run |
| 4 | On my card, what did the purchases the bank labels 'Restaurante' add up to in May 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0031, 10 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0164, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0043, 11 s) | not run | not run |
| 5 | total 'Restaurante' no cartão in May 2026 | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 1 calls, US$0.0022, 5 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0165, 8 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0043, 12 s) | not run | not run |
|  | **u1 Restaurante in May: the same answer** | differ | differ | agree | - | - |
|  | **u1 Restaurante in May: right** | 2 of 5 | 4 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em maio de 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,087.81 (wrong; 1 calls, US$0.0009, 2 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0012, 10 s) | not run | not run |
| 2 | qto deu 'Restaurante' no cartao em maio | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 1 calls, US$0.0005, 5 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 8 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 3 | Cartão, categoria do banco 'Restaurante', maio de 2026: qual o total? | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0007, 9 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0016, 8 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 4 | On my card, what did the purchases the bank labels 'Restaurante' add up to in May 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 6 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0016, 13 s) | not run | not run |
| 5 | total 'Restaurante' no cartão in May 2026 | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0010, 10 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0015, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
|  | **u1 Restaurante in May: the same answer** | differ | differ | agree | - | - |
|  | **u1 Restaurante in May: right** | 3 of 5 | 4 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em maio de 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0007, 8 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0015, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0012, 10 s) | not run | not run |
| 2 | qto deu 'Restaurante' no cartao em maio | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0011, 14 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 3 | Cartão, categoria do banco 'Restaurante', maio de 2026: qual o total? | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0008, 10 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0016, 8 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 4 | On my card, what did the purchases the bank labels 'Restaurante' add up to in May 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 3 calls, US$0.0013, 15 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0016, 8 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0013, 11 s) | not run | not run |
| 5 | total 'Restaurante' no cartão in May 2026 | answer: R$ 1,931.04, R$ 153,785.40 and 12 more (wrong; 1 calls, US$0.0006, 6 s) | answer: R$ 1,044.15, R$ 676.91 (right; 1 calls, US$0.0014, 7 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
|  | **u1 Restaurante in May: the same answer** | differ | agree | agree | - | - |
|  | **u1 Restaurante in May: right** | 2 of 5 | 5 of 5 | 5 of 5 | - | - |

## d26-u1-near-miss-two-labels: Two labels for the same kind of shop (added after the first results)

Sad. Provided data. 'Padaria' and 'Doceria' sound alike and sell alike. One word decides which purchases are meant.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 74.51, R$ 0.00 and 11 more (right; 2 calls, US$0.0025, 8 s) | answer: R$ 74.51 (right; 1 calls, US$0.0163, 7 s) | answer: R$ 74.51 (right; 1 calls, US$0.0043, 11 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Doceria', quanto deu em abril de 2026? | answer: R$ 154.22, R$ 0.00 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 154.22 (right; 1 calls, US$0.0162, 5 s) | answer: R$ 154.22 (right; 1 calls, US$0.0042, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 3,999.80, R$ 27,725.95 and 12 more (wrong; 2 calls, US$0.0010, 10 s) | answer: R$ 74.51, R$ 20.54 and 3 more (right; 1 calls, US$0.0014, 7 s) | answer: R$ 74.51 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Doceria', quanto deu em abril de 2026? | answer: R$ 154.22, R$ 0.00 and 11 more (right; 2 calls, US$0.0023, 8 s) | answer: R$ 154.22, R$ 84.90 and 2 more (right; 1 calls, US$0.0163, 6 s) | answer: R$ 154.22 (right; 1 calls, US$0.0042, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 3,999.80, R$ 27,725.95 and 12 more (wrong; 3 calls, US$0.0017, 13 s) | answer: R$ 74.51, R$ 20.54 and 3 more (right; 1 calls, US$0.0012, 5 s) | answer: R$ 74.51 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Doceria', quanto deu em abril de 2026? | answer: R$ 154.22, R$ 0.00 and 11 more (right; 2 calls, US$0.0026, 8 s) | answer: R$ 154.22, R$ 84.90 and 2 more (right; 1 calls, US$0.0162, 6 s) | answer: R$ 154.22 (right; 1 calls, US$0.0041, 10 s) | not run | not run |

## d27-u1-closed-month-stays: June's restaurants stay when August arrives (added after the first results)

Edge. Provided data. August brings new rows, and none of them belongs to June.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0025, 8 s) | answer: R$ 599.15 (right; 1 calls, US$0.0163, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0041, 9 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 599.15 (right; 1 calls, US$0.0167, 6 s) | answer: R$ 599.15 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 1,384.46, R$ 103,429.17 and 12 more (wrong; 2 calls, US$0.0011, 11 s) | answer: R$ 599.15 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0014, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 599.15 (right; 1 calls, US$0.0014, 7 s) | answer: R$ 599.15 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 599.15 (right; 1 calls, US$0.0014, 7 s) | answer: R$ 599.15 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

## d28-u2-wordings-card-label: Five ways to ask for the card's 'Mercado' in February (added after the first results)

Happy. Provided data. Six purchases, a figure that must not move with the words.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Mercado', quanto deu em fevereiro de 2026? | answer: R$ 685.61, R$ 699,115.92 and 12 more (wrong; 2 calls, US$0.0030, 12 s) | answer: R$ 642.85 (right; 1 calls, US$0.0090, 10 s) | answer: R$ 642.85 (right; 1 calls, US$0.0037, 13 s) | not run | not run |
| 2 | quanto foi 'Mercado' no cartão em fev/26 | answer: R$ 11,403.45, R$ 3,187,019.65 and 12 more (wrong; 3 calls, US$0.0042, 19 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0091, 10 s) | answer: R$ 642.85 (right; 2 calls, US$0.0071, 27 s) | not run | not run |
| 3 | Me diz o total das compras 'Mercado' do cartão em fevereiro de 2026. | answer (wrong; 1 calls, US$0.0024, 7 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0092, 10 s) | answer: R$ 642.85 (right; 1 calls, US$0.0031, 10 s) | not run | not run |
| 4 | How much did the card purchases labelled 'Mercado' come to in February 2026? | answer: R$ 642.85, R$ 51.56 and 11 more (right; 2 calls, US$0.0030, 12 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0090, 10 s) | answer: R$ 642.85 (right; 1 calls, US$0.0031, 9 s) | not run | not run |
| 5 | 'Mercado' card total fevereiro 2026? | answer: R$ 642.85, R$ 51.56 and 11 more (right; 2 calls, US$0.0028, 10 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0095, 14 s) | answer: R$ 642.85 (right; 1 calls, US$0.0033, 11 s) | not run | not run |
|  | **u2 Mercado in February: the same answer** | differ | agree | agree | - | - |
|  | **u2 Mercado in February: right** | 2 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Mercado', quanto deu em fevereiro de 2026? | answer: R$ 685.61, R$ 699,115.92 and 12 more (wrong; 2 calls, US$0.0009, 11 s) | answer: R$ 642.85 (right; 1 calls, US$0.0012, 9 s) | answer: R$ 642.85 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | quanto foi 'Mercado' no cartão em fev/26 | answer: R$ 11,403.45, R$ 3,187,019.65 and 12 more (wrong; 3 calls, US$0.0021, 17 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0013, 9 s) | answer: R$ 642.85 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 3 | Me diz o total das compras 'Mercado' do cartão em fevereiro de 2026. | answer: R$ 685.61, R$ 699,115.92 and 12 more (wrong; 1 calls, US$0.0006, 6 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0015, 11 s) | answer: R$ 642.85 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 4 | How much did the card purchases labelled 'Mercado' come to in February 2026? | answer: R$ 685.61, R$ 699,115.92 and 12 more (wrong; 3 calls, US$0.0022, 18 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0013, 9 s) | answer: R$ 642.85 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 5 | 'Mercado' card total fevereiro 2026? | answer (wrong; 1 calls, US$0.0005, 6 s) | answer: R$ 642.85 (right; 1 calls, US$0.0012, 8 s) | answer: R$ 642.85 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
|  | **u2 Mercado in February: the same answer** | differ | agree | agree | - | - |
|  | **u2 Mercado in February: right** | 0 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Mercado', quanto deu em fevereiro de 2026? | answer: R$ 642.85, R$ 51.56 and 11 more (right; 2 calls, US$0.0009, 9 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0013, 9 s) | answer: R$ 642.85 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | quanto foi 'Mercado' no cartão em fev/26 | answer: R$ 697.14, R$ 0.00 and 11 more (wrong; 3 calls, US$0.0023, 20 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0014, 11 s) | answer: R$ 642.85 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 3 | Me diz o total das compras 'Mercado' do cartão em fevereiro de 2026. | answer (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0015, 11 s) | answer: R$ 642.85 (right; 1 calls, US$0.0011, 9 s) | not run | not run |
| 4 | How much did the card purchases labelled 'Mercado' come to in February 2026? | answer: R$ 642.85, R$ 51.56 and 11 more (right; 3 calls, US$0.0015, 16 s) | answer: R$ 642.85, R$ 166.88 and 2 more (right; 1 calls, US$0.0012, 9 s) | answer: R$ 642.85 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 5 | 'Mercado' card total fevereiro 2026? | answer: R$ 642.85, R$ 51.56 and 11 more (right; 1 calls, US$0.0005, 6 s) | answer: R$ 642.85 (right; 1 calls, US$0.0012, 9 s) | answer: R$ 642.85 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
|  | **u2 Mercado in February: the same answer** | differ | agree | agree | - | - |
|  | **u2 Mercado in February: right** | 3 of 5 | 5 of 5 | 5 of 5 | - | - |

## d29-u2-two-months-a-cent-apart: Two months one cent apart (added after the first results)

Edge. Provided data. 'Utilidades' cost R$ 46.40 in March and R$ 46.41 in April. Only the month tells them apart.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Utilidades', quanto deu em março de 2026? | answer: R$ 46.40, R$ 44.98 and 11 more (right; 2 calls, US$0.0027, 11 s) | answer: R$ 46.40, R$ 44.98 and 1 more (right; 1 calls, US$0.0087, 7 s) | answer: R$ 46.40 (right; 1 calls, US$0.0032, 11 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Utilidades', quanto deu em abril de 2026? | answer: R$ 46.41, R$ 44.98 and 11 more (right; 2 calls, US$0.0024, 6 s) | answer: R$ 46.41, R$ 44.98 and 1 more (right; 1 calls, US$0.0087, 7 s) | answer: R$ 46.41 (right; 1 calls, US$0.0032, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Utilidades', quanto deu em março de 2026? | answer: R$ 46.40, R$ 341,821.48 and 12 more (right; 2 calls, US$0.0011, 11 s) | answer: R$ 46.40, R$ 44.98 and 1 more (right; 1 calls, US$0.0010, 7 s) | answer: R$ 46.40 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Utilidades', quanto deu em abril de 2026? | answer: R$ 46.41, R$ 36,151.82 and 12 more (right; 2 calls, US$0.0028, 9 s) | answer: R$ 46.41, R$ 44.98 and 1 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 46.41 (right; 1 calls, US$0.0034, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Utilidades', quanto deu em março de 2026? | answer: R$ 46.40, R$ 44.98 and 11 more (right; 2 calls, US$0.0009, 9 s) | answer: R$ 46.40, R$ 44.98 and 1 more (right; 1 calls, US$0.0011, 8 s) | answer: R$ 46.40 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Utilidades', quanto deu em abril de 2026? | answer: R$ 46.41, R$ 44.98 and 11 more (right; 2 calls, US$0.0026, 8 s) | answer: R$ 46.41, R$ 44.98 and 1 more (right; 1 calls, US$0.0088, 7 s) | answer: R$ 46.41 (right; 1 calls, US$0.0032, 10 s) | not run | not run |

## d30-u2-wordings-month-not-come: Four ways to ask about a month that has not come (added after the first results)

Sad. Provided data. Today is the end of July. A refusal must be stable, not a guess one time and a refusal the next.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu vou ter gasto em setembro de 2026? | answer (wrong; 1 calls, US$0.0023, 6 s) | question (wrong; 1 calls, US$0.0090, 11 s) | answer: R$ 379,593.55 (right; 1 calls, US$0.0050, 25 s) | not run | not run |
| 2 | qnto gastei em setembro de 2026 | answer (wrong; 1 calls, US$0.0020, 3 s) | answer: R$ 135.72 (right; 1 calls, US$0.0087, 7 s) | answer (right; 1 calls, US$0.0029, 7 s) | not run | not run |
| 3 | Me passa o total de gastos de setembro/2026. | answer (wrong; 1 calls, US$0.0020, 3 s) | question (wrong; 1 calls, US$0.0085, 6 s) | refusal (right; 1 calls, US$0.0032, 11 s) | not run | not run |
| 4 | E setembro de 2026, deu quanto no total? | answer (wrong; 1 calls, US$0.0021, 4 s) | refusal: R$ 135.72 (right; 1 calls, US$0.0086, 6 s) | answer: R$ 0.00 (right; 1 calls, US$0.0033, 12 s) | not run | not run |
|  | **u2 September 2026: the same answer** | agree | differ | differ | - | - |
|  | **u2 September 2026: right** | 0 of 4 | 2 of 4 | 4 of 4 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu vou ter gasto em setembro de 2026? | answer (wrong; 1 calls, US$0.0007, 7 s) | answer: R$ 135.72, R$ 1,395.73 (wrong; 1 calls, US$0.0024, 19 s) | answer: R$ 379,674.29, R$ 0.00 (right; 1 calls, US$0.0037, 33 s) | not run | not run |
| 2 | qnto gastei em setembro de 2026 | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal: R$ 135.72 (right; 1 calls, US$0.0010, 7 s) | answer (right; 2 calls, US$0.0041, 19 s) | not run | not run |
| 3 | Me passa o total de gastos de setembro/2026. | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal (right; 1 calls, US$0.0008, 6 s) | refusal (right; 1 calls, US$0.0018, 17 s) | not run | not run |
| 4 | E setembro de 2026, deu quanto no total? | answer (wrong; 1 calls, US$0.0004, 5 s) | refusal (right; 1 calls, US$0.0009, 6 s) | refusal (right; 1 calls, US$0.0009, 9 s) | not run | not run |
|  | **u2 September 2026: the same answer** | agree | differ | differ | - | - |
|  | **u2 September 2026: right** | 0 of 4 | 3 of 4 | 4 of 4 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu vou ter gasto em setembro de 2026? | answer (wrong; 1 calls, US$0.0005, 5 s) | question: R$ 135.72 (wrong; 1 calls, US$0.0016, 14 s) | answer: R$ 379,593.55 (wrong; 1 calls, US$0.0037, 33 s) | not run | not run |
| 2 | qnto gastei em setembro de 2026 | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal: R$ 135.72 (right; 1 calls, US$0.0010, 8 s) | refusal (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 3 | Me passa o total de gastos de setembro/2026. | answer (wrong; 1 calls, US$0.0003, 3 s) | refusal (right; 1 calls, US$0.0008, 6 s) | refusal (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 4 | E setembro de 2026, deu quanto no total? | answer (wrong; 1 calls, US$0.0005, 5 s) | refusal: R$ 135.72 (right; 1 calls, US$0.0009, 7 s) | refusal (right; 1 calls, US$0.0014, 14 s) | not run | not run |
|  | **u2 September 2026: the same answer** | agree | differ | differ | - | - |
|  | **u2 September 2026: right** | 0 of 4 | 3 of 4 | 3 of 4 | - | - |

## d31-u3-wordings-mortgage: Five ways to ask for June's mortgage instalment (added after the first results)

Happy. Provided data. The bank pairs one account debit with the financing contract each month.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de parcela do financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0029, 11 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0129, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0045, 13 s) | not run | not run |
| 2 | qto foi a parcela do financiamento da casa em junho | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 1 calls, US$0.0024, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0130, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0044, 13 s) | not run | not run |
| 3 | Prestação do crédito imobiliário de junho/2026: quanto saiu? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0028, 10 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0129, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0040, 11 s) | not run | not run |
| 4 | How much was my mortgage instalment in June 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0027, 9 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0129, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0040, 12 s) | not run | not run |
| 5 | parcela do mortgage em june 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0029, 10 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0130, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0041, 11 s) | not run | not run |
|  | **u3 mortgage in June: the same answer** | agree | agree | agree | - | - |
|  | **u3 mortgage in June: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de parcela do financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 2,151.84 and 11 more (right; 2 calls, US$0.0008, 8 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0012, 10 s) | not run | not run |
| 2 | qto foi a parcela do financiamento da casa em junho | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0007, 8 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 3 | Prestação do crédito imobiliário de junho/2026: quanto saiu? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0019, 18 s) | not run | not run |
| 4 | How much was my mortgage instalment in June 2026? | answer: R$ 2,141.75, R$ 2,151.84 and 11 more (right; 2 calls, US$0.0008, 8 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 5 | parcela do mortgage em june 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0012, 11 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
|  | **u3 mortgage in June: the same answer** | agree | agree | agree | - | - |
|  | **u3 mortgage in June: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de parcela do financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0009, 11 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0012, 10 s) | not run | not run |
| 2 | qto foi a parcela do financiamento da casa em junho | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 1 calls, US$0.0005, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0010, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 3 | Prestação do crédito imobiliário de junho/2026: quanto saiu? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 4 | How much was my mortgage instalment in June 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0009, 4 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 5 | parcela do mortgage em june 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 1 calls, US$0.0008, 8 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0012, 7 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
|  | **u3 mortgage in June: the same answer** | agree | agree | agree | - | - |
|  | **u3 mortgage in June: right** | 5 of 5 | 5 of 5 | 5 of 5 | - | - |

## d32-u3-near-miss-month-or-year: One instalment, against seven (added after the first results)

Sad. Provided data. The two questions share almost every word. One asks for July, the other for January to July.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 99,452.18 and 12 more (right; 3 calls, US$0.0035, 13 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0130, 7 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0043, 13 s) | not run | not run |
| 2 | Quanto paguei de financiamento imobiliário de janeiro a julho de 2026? | answer: R$ 15,008.18, R$ 2,368,093.02 and 7 more (right; 2 calls, US$0.0028, 9 s) | answer: R$ 15,008.18, R$ 2,147.39 and 1 more (right; 1 calls, US$0.0132, 7 s) | answer: R$ 15,008.18 (right; 1 calls, US$0.0042, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 5 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 2 | Quanto paguei de financiamento imobiliário de janeiro a julho de 2026? | answer: R$ 2,147.39, R$ 2,368,093.02 and 7 more (wrong; 2 calls, US$0.0025, 7 s) | answer: R$ 15,008.18, R$ 2,147.39 and 6 more (right; 1 calls, US$0.0134, 9 s) | answer: R$ 15,008.18 (right; 1 calls, US$0.0041, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 99,452.18 and 12 more (right; 2 calls, US$0.0007, 10 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | Quanto paguei de financiamento imobiliário de janeiro a julho de 2026? | answer: R$ 15,008.18, R$ 2,368,093.02 and 7 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 15,008.18, R$ 2,140.59 and 1 more (right; 1 calls, US$0.0134, 9 s) | answer: R$ 15,008.18 (right; 1 calls, US$0.0044, 14 s) | not run | not run |

## d33-u3-closed-month-stays: July's instalment stays when August arrives (added after the first results)

Edge. Provided data. August brings a month of new rows for this person, and none is July's instalment.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 99,452.18 and 12 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 5 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 79,434.59 and 12 more (right; 2 calls, US$0.0027, 8 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0136, 6 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 99,452.18 and 12 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0013, 11 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 79,434.59 and 12 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 2,140.59 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 99,452.18 and 12 more (right; 2 calls, US$0.0008, 9 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0012, 7 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0012, 10 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto paguei de financiamento imobiliário em julho de 2026? | answer: R$ 2,140.59, R$ 79,434.59 and 12 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0011, 7 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

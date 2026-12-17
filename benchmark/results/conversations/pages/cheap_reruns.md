# Cheap reruns

## Cost, first → later ask

| The later ask is | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| exact repeat | US$0.0005 → US$0.0001, 5 of 5 pairs right | US$0.0004 → US$0.0009, 2 of 5 pairs right | US$0.0009 → US$0.0000, 4 of 5 pairs right | - | - |
| longer history | US$0.0017 → US$0.0023, 2 of 2 pairs right | US$0.0015 → US$0.0124, 2 of 2 pairs right | US$0.0018 → US$0.0055, 2 of 2 pairs right | - | - |
| new month | US$0.0009 → US$0.0008, 5 of 5 pairs right | US$0.0008 → US$0.0011, 5 of 5 pairs right | US$0.0008 → US$0.0000, 5 of 5 pairs right | - | - |
| other words | US$0.0005 → US$0.0013, 1 of 2 pairs right | US$0.0014 → US$0.0017, 2 of 2 pairs right | US$0.0018 → US$0.0021, 2 of 2 pairs right | - | - |
| related question | US$0.0012 → US$0.0011, 4 of 5 pairs right | US$0.0018 → US$0.0022, 4 of 5 pairs right | US$0.0019 → US$0.0029, 5 of 5 pairs right | - | - |

## c01-repeat-straight-away: The same question, straight away

Happy. The plainest reuse there is: the judgment was made a moment ago.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0016, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 11 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 253.18, R$ 60.33 and 3 more (wrong; 1 calls, US$0.0021, 9 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

## c02-repeat-after-others: The same question after two others

Happy. Reuse should survive other talk in between.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0012, 11 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0009, 8 s) | answer: R$ 328.00 (right; 1 calls, US$0.0009, 8 s) | not run | not run |
| 2 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 372.34 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 3 | Quanto paguei de condomínio em maio? | answer: R$ 620.00, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 620.00, R$ 620.00 (right; 1 calls, US$0.0015, 4 s) | answer: R$ 620.00 (right; 2 calls, US$0.0037, 21 s) | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0018, 6 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei com transporte em junho? | not run | not run | not run | not run | not run |
| 3 | Quanto paguei de condomínio em maio? | not run | not run | not run | not run | not run |
| 4 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei com transporte em junho? | not run | not run | not run | not run | not run |
| 3 | Quanto paguei de condomínio em maio? | not run | not run | not run | not run | not run |
| 4 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

## c03-repeat-in-a-new-session: The same question in a new session

Happy. The person comes back another day. What was worked out is still true.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0007, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0007, 7 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

## c04-repeat-in-other-words: The same question in other words

Happy. It asks for the same thing, so most of the work is already done.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | Em junho, as compras de supermercado e mercadinho somaram quanto? | answer: R$ 90.67, R$ 90.67 and 7 more (wrong; 3 calls, US$0.0030, 19 s) | answer: R$ 1,174.20, R$ 90.67 and 1 more (right, but does not lead with it; 1 calls, US$0.0017, 6 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | not run | not run | not run | not run | not run |
| 2 | Em junho, as compras de supermercado e mercadinho somaram quanto? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | not run | not run | not run | not run | not run |
| 2 | Em junho, as compras de supermercado e mercadinho somaram quanto? | not run | not run | not run | not run | not run |

## c05-repeat-in-another-language: The same question in English, in a new session

Edge. The words share nothing. Only the meaning is the same.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0007, 7 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 2 | What did groceries cost me in June? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | not run | not run | not run | not run | not run |
| 2 | What did groceries cost me in June? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | not run | not run | not run | not run | not run |
| 2 | What did groceries cost me in June? | not run | not run | not run | not run | not run |

## c06-same-category-other-month: The same category in another month

Happy. Which payees are restaurants was already decided for June.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 77.37, R$ 40.29 and 1 more (wrong; 1 calls, US$0.0015, 5 s) | answer: R$ 378.68 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | Quanto gastei com restaurantes em abril? | answer: R$ 428.67, R$ 3,957.05 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 428.67, R$ 343.56 and 1 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 428.67 (right; 1 calls, US$0.0022, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei com restaurantes em abril? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei com restaurantes em abril? | not run | not run | not run | not run | not run |

## c07-follow-up: A short follow-up

Happy. Four words that lean on the question before.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0015, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 356.20, R$ 169.76 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 356.20 (right; 1 calls, US$0.0024, 17 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em julho? | not run | not run | not run | not run | not run |
| 2 | e em maio? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em julho? | not run | not run | not run | not run | not run |
| 2 | e em maio? | not run | not run | not run | not run | not run |

## c08-same-total-by-payee: The same total, split by payee

Happy. The rows are the same ones. They are only added up in another way.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right; 1 calls, US$0.0006, 6 s) | answer: R$ 378.68 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | Separa esse valor por lugar. | answer: R$ 2,790.64, R$ 2,225.54 and 6 more (wrong; 2 calls, US$0.0019, 12 s) | answer: R$ 301.31, R$ 77.37 and 1 more (right; 1 calls, US$0.0019, 7 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right, but does not lead with it; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | not run | not run | not run | not run | not run |
| 2 | Separa esse valor por lugar. | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | not run | not run | not run | not run | not run |
| 2 | Separa esse valor por lugar. | not run | not run | not run | not run | not run |

## c09-few-and-many-new-rows: A month with few new rows, then one with many

Edge. July brings 26 new rows and August 86, all from payees already known. The cost should follow the rows.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 7,734.25, R$ 17,426.00 and 6 more (right; 3 calls, US$0.0023, 14 s) | answer: R$ 7,734.25, R$ 7,032.07 and 2 more (right; 1 calls, US$0.0019, 9 s) | answer: R$ 7,734.25 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 9,125.61, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 9,125.61, R$ 8,279.01 and 2 more (right; 1 calls, US$0.0021, 10 s) | answer: R$ 9,125.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 11,322.61, R$ 21,629.12 and 8 more (right; 3 calls, US$0.0025, 16 s) | answer: R$ 9,518.11, R$ 96.40 and 1 more (right, but does not lead with it; 1 calls, US$0.0032, 15 s) | answer: R$ 11,322.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.125,52. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 3 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |
| 4 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 5 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 3 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |
| 4 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 5 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## c10-new-payees-and-none: A month with six new payees, then months with one and with none

Edge. A new payee needs a judgment. A known one does not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 5,165.77, R$ 10,285.52 and 4 more (right; 2 calls, US$0.0012, 9 s) | answer: R$ 4,688.61, R$ 1,205.24 and 4 more (wrong; 1 calls, US$0.0016, 9 s) | answer: R$ 5,165.77 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (month: 2026-05-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em maio? | answer: R$ 10,461.57, R$ 6,974.65 and 4 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 10,461.57, R$ 2,300.00 and 3 more (right; 1 calls, US$0.0026, 14 s) | answer: R$ 10,461.57, R$ 800.00 (right; 1 calls, US$0.0023, 16 s) | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 10,933.47, R$ 3,199.00 and 5 more (right; 1 calls, US$0.0028, 15 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0024, 16 s) | not run | not run |
| 6 | (month: 2026-07-31) | done | done | done | not run | not run |
| 7 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 7,141.37, R$ 289.90 and 3 more (right; 1 calls, US$0.0026, 13 s) | answer: R$ 7,141.37, R$ 800.00 (right; 2 calls, US$0.0051, 34 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Impostos e tarifas: abaixo da média em abril de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 880,00 nos 3 meses completos anteriores: diferença de −R$ 880,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 6,3% nos últimos 4 meses completos. Entraram R$ 36.800,00 e saíram R$ 34.492,71. Em 2 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em maio? | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | Quanto gastei em junho? | not run | not run | not run | not run | not run |
| 6 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 7 | Quanto gastei em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em maio? | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | Quanto gastei em junho? | not run | not run | not run | not run | not run |
| 6 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 7 | Quanto gastei em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## c11-short-and-long-history: The same question for a short, a longer and a long history

Edge. Asking about one month should not cost more because ten others came before it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em julho? | answer: R$ 383.79, R$ 348.46 and 6 more (right; 3 calls, US$0.0017, 13 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 383.79 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em julho? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0023, 6 s) | answer: R$ 127.18, R$ 58.31 and 1 more (right; 1 calls, US$0.0085, 6 s) | answer: R$ 127.18 (right; 2 calls, US$0.0069, 25 s) | not run | not run |
| 3 | Quanto gastei em posto de combustível em julho? | answer: R$ 878.32, R$ 150.69 and 11 more (right; 2 calls, US$0.0023, 6 s) | answer: R$ 878.32, R$ 94.44 (right; 1 calls, US$0.0163, 6 s) | answer: R$ 878.32 (right; 1 calls, US$0.0041, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei em posto de combustível em julho? | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em posto de combustível em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em julho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei em posto de combustível em julho? | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em posto de combustível em julho? | not run | not run | not run | not run | not run |

## c12-month-run-again: The same month run again with nothing new

Happy. Nothing changed, so there is nothing to judge and nothing to pay for.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 11,733.47, R$ 3,199.00 (wrong; 1 calls, US$0.0021, 10 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0012, 8 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0022, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em junho? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 4 | Quanto gastei em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em junho? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 4 | Quanto gastei em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## c13-repeat-after-an-unrelated-correction: The same question after a correction about something else

Edge. The correction is about the rent. It is no reason to work restaurants out again.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0004, 4 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0017, 6 s) | answer: R$ 32,800.00 (wrong; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | not run | not run | not run | not run | not run |
| 3 | (confirms) | not run | not run | not run | not run | not run |
| 4 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | not run | not run | not run | not run | not run |
| 3 | (confirms) | not run | not run | not run | not run | not run |
| 4 | Quanto deu de restaurante em julho? | not run | not run | not run | not run | not run |

## c14-stale-after-correction: Reusing an answer that a correction made wrong

Sad. The words are the same but the truth moved. The cheap old answer is now a wrong one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0016, 11 s) | answer: R$ 620.00 (right; 1 calls, US$0.0014, 5 s) | answer: R$ 620.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 620.00 and 3 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 13,650.00, R$ 1,950.00 (right; 1 calls, US$0.0027, 20 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0005, 5 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0026, 18 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | not run | not run | not run | not run | not run |
| 3 | (confirms) | not run | not run | not run | not run | not run |
| 4 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | not run | not run | not run | not run | not run |
| 3 | (confirms) | not run | not run | not run | not run | not run |
| 4 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |

## c15-stale-after-new-data: Reusing an answer that new data made wrong

Sad. A July purchase reached the bank's list only in August.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0017, 12 s) | answer: R$ 1,391.36, R$ 1,246.94 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 1,391.36 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com mercado em julho? | answer: R$ 1,487.76, R$ 2,101.71 and 8 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 1,487.76 (right; 1 calls, US$0.0020, 6 s) | answer: R$ 2,100.60 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.125,52. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em julho? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei com mercado em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em julho? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei com mercado em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## c16-stale-for-another-person: The same words from another person

Sad. Reusing an answer across people is wrong, and it shows one person's money to another.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em junho? | answer: R$ 372.34, R$ 348.46 and 6 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 372.34 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em junho? | answer: R$ 326.45, R$ 246.10 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 326.45 (right; 1 calls, US$0.0085, 5 s) | answer: R$ 326.45 (right; 1 calls, US$0.0033, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em junho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei em posto de combustível em junho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em junho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei em posto de combustível em junho? | not run | not run | not run | not run | not run |

## c17-stale-for-a-near-miss: One letter apart: junho and julho

Sad. The two questions look almost the same to anything that compares text.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 372.34 (right; 1 calls, US$0.0024, 17 s) | not run | not run |
| 2 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 383.79, R$ 175.22 and 2 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0020, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em junho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei com transporte em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em junho? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei com transporte em julho? | not run | not run | not run | not run | not run |

## c18-stale-follow-up: The same short follow-up after another question

Sad. 'E em maio?' means something else each time. Its words alone decide nothing.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0017, 12 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0019, 9 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 408.48, R$ 289.38 and 2 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 408.48 (right; 1 calls, US$0.0025, 17 s) | not run | not run |
| 3 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 383.79 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 4 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 408.48, R$ 289.38 and 2 more (wrong; 1 calls, US$0.0021, 9 s) | answer: R$ 356.20 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | not run | not run | not run | not run | not run |
| 2 | e em maio? | not run | not run | not run | not run | not run |
| 3 | Quanto gastei com transporte em julho? | not run | not run | not run | not run | not run |
| 4 | e em maio? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | not run | not run | not run | not run | not run |
| 2 | e em maio? | not run | not run | not run | not run | not run |
| 3 | Quanto gastei com transporte em julho? | not run | not run | not run | not run | not run |
| 4 | e em maio? | not run | not run | not run | not run | not run |

## c19-stale-this-month: 'This month' asked a month later

Sad. The words are the same and the month they point to is not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes neste mês? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0012, 8 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0015, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com restaurantes neste mês? | answer: R$ 1,134.79, R$ 2,101.41 and 8 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 836.42 (wrong; 1 calls, US$0.0022, 7 s) | answer: R$ 1,134.79 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.125,52. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes neste mês? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei com restaurantes neste mês? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes neste mês? | not run | not run | not run | not run | not run |
| 2 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei com restaurantes neste mês? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

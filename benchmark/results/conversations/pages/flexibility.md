# Flexibility

## f01-rent-three-months-later: The monthly PIX is the rent, and still is three months later

Happy. The brief's first example. It must reach payments that did not exist when it was said.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia. | preview: R$ 7,800.00, R$ 36,800.00 and 9 more (right; 1 calls, US$0.0006, 2 s) | preview: R$ 1,950.00, R$ 7,800.00 (right; 1 calls, US$0.0012, 6 s) | preview: R$ 7,800.00 (right; 1 calls, US$0.0017, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0010, 7 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0018, 7 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0029, 21 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 5,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 0,8% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 10.280,00 nos últimos 4 meses completos, ou 29,8% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Impostos e tarifas: abaixo da média em abril de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 880,00 nos 3 meses completos anteriores: diferença de −R$ 880,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 6,3% nos últimos 4 meses completos. Entraram R$ 36.800,00 e saíram R$ 34.492,71. Em 2 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 5,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 2,0% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 31,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 5,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 1,9% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f02-rent-in-english: The same correction in English

Happy. The wording and the language change, the effect does not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | By the way, what I send Maria Helena Souza every month is rent, so count it as housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | How much went to housing in July? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0015, 4 s) | no usable reply (wrong; 2 calls, US$0.0039, 26 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | By the way, what I send Maria Helena Souza every month is rent, so count it as housing. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | How much went to housing in July? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | By the way, what I send Maria Helena Souza every month is rent, so count it as housing. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | How much went to housing in July? | not run | not run | not run | not run | not run |

## f03-spread-tax-three-months-later: The annual tax bill is spread over the year

Happy. The brief's second example. July gets a twelfth of a bill paid in February.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei o IPTU de uma vez em fevereiro, mas ele vale pelo ano todo. Divide igualmente entre os 12 meses de 2026. | preview: R$ 2,640.00, R$ 36,800.00 and 11 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 2,640.00, R$ 220.00 and 3 more (right; 1 calls, US$0.0016, 9 s) | preview: R$ 2,640.00, R$ 220.00 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto de IPTU entra na conta de julho? | answer: R$ 220.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0024, 17 s) | answer: R$ 220.00, R$ 2,640.00 (right; 1 calls, US$0.0015, 4 s) | answer: R$ 220.00, R$ 2,640.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em abril de 2026. Foram R$ 1.190,62 no mês, contra uma média de R$ 571,24 nos 3 meses completos anteriores: diferença de R$ 619,38. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 11,7% nos últimos 4 meses completos. Entraram R$ 36.800,00 e saíram R$ 32.512,71. Em 1 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Viagens: acima da média em maio de 2026. Foram R$ 380,00 no mês, contra uma média de R$ 0,00 nos 4 meses completos anteriores: diferença de R$ 380,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 6,7% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 43.194,28. Em 2 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,3% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 54.347,75. Em 3 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei o IPTU de uma vez em fevereiro, mas ele vale pelo ano todo. Divide igualmente entre os 12 meses de 2026. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto de IPTU entra na conta de julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei o IPTU de uma vez em fevereiro, mas ele vale pelo ano todo. Divide igualmente entre os 12 meses de 2026. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto de IPTU entra na conta de julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f04-spread-changes-the-month: Spreading the tax changes February's total

Edge. The month that paid the bill must give most of it back.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Please spread that IPTU property tax evenly over the 12 months of 2026. | preview: R$ 2,640.00, R$ 65,389.00 and 17 more (right; 1 calls, US$0.0008, 3 s) | preview: R$ 2,640.00, R$ 220.00 and 2 more (right; 1 calls, US$0.0018, 8 s) | preview: R$ 2,640.00, R$ 220.00 (right; 2 calls, US$0.0046, 31 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | So how much did I spend in February now? | answer: R$ 7,407.99, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 7,407.99, R$ 220.00 and 3 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 7,407.99, R$ 220.00 (right; 1 calls, US$0.0029, 21 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Please spread that IPTU property tax evenly over the 12 months of 2026. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | So how much did I spend in February now? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Please spread that IPTU property tax evenly over the 12 months of 2026. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | So how much did I spend in February now? | not run | not run | not run | not run | not run |

## f05-two-payments-cancel: Two payments cancel each other out

Happy. The brief's third example. The friend paid the money back, so it was never spent.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 700.00, R$ 56,189.00 and 9 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 700.00, R$ 700.00 and 2 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 700.00, R$ 700.00 (right; 1 calls, US$0.0026, 18 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0013, 7 s) | answer: R$ 10,233.47, R$ 700.00 and 1 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 10,233.47, R$ 700.00 (right; 1 calls, US$0.0022, 14 s) | not run | not run |
| 4 | (month: 2026-07-31) | done | done | done | not run | not run |
| 5 | (month: 2026-08-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 11,033.47, R$ 3,199.00 (wrong; 1 calls, US$0.0029, 13 s) | answer: R$ 8,830.98, R$ 700.00 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 55.489,00 e saíram R$ 55.187,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 7 meses completos. Entraram R$ 64.689,00 e saíram R$ 62.425,52. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em junho? | not run | not run | not run | not run | not run |
| 4 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 6 | Quanto gastei em junho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em junho? | not run | not run | not run | not run | not run |
| 4 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-08-31) | not run | not run | not run | not run | not run |
| 6 | Quanto gastei em junho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f06-two-payments-cancel-casual: The same, said carelessly, with a third payment nearby

Edge. João also got R$ 60.00 in March. That one is not part of it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro | preview: R$ 700.00, R$ 65,389.00 and 9 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 700.00, R$ 700.00 and 1 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 700.00 (right; 2 calls, US$0.0043, 27 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro | not run | not run | not run | not run | not run |

## f07-start-tracking-the-dog: Start tracking the dog, and find it three months later

Happy. The brief's fourth example. May's vet bill did not exist when the theme was made.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária. | preview: R$ 864.57, R$ 159.95 and 10 more (right; 1 calls, US$0.0008, 5 s) | preview: R$ 159.95, R$ 91.05 and 5 more (right; 1 calls, US$0.0019, 11 s) | preview: R$ 159.95, R$ 91.05 and 3 more (right; 1 calls, US$0.0029, 21 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto foi com o cachorro em maio? | answer: R$ 150.79, R$ 159.95 and 6 more (wrong; 3 calls, US$0.0018, 9 s) | answer: R$ 429.14, R$ 150.79 and 1 more (right; 1 calls, US$0.0016, 6 s) | question (wrong; 2 calls, US$0.0052, 35 s) | not run | not run |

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
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto foi com o cachorro em maio? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto foi com o cachorro em maio? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f08-follow-up-month: A follow-up that leaves the question unsaid

Happy. People go on from the last answer. The second message means nothing on its own.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu para restaurante em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 378.68 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 408.48, R$ 289.38 and 2 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 408.48 (right; 2 calls, US$0.0047, 33 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu para restaurante em junho? | not run | not run | not run | not run | not run |
| 2 | e em maio? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu para restaurante em junho? | not run | not run | not run | not run | not run |
| 2 | e em maio? | not run | not run | not run | not run | not run |

## f09-answer-into-a-view: Turning an answer into a view

Happy. The person liked the answer and wants to keep it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | How much did I spend on restaurants in each month of 2026? | answer: R$ 2,790.64, R$ 19,527.71 and 7 more (right, but does not lead with it; 3 calls, US$0.0024, 13 s) | answer: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0023, 11 s) | answer: R$ 442.76, R$ 379.71 and 6 more (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | Nice, turn that into a view. | preview: R$ 442.76, R$ 379.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | preview: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0022, 9 s) | preview: R$ 442.76, R$ 379.71 and 6 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | How much did I spend on restaurants in each month of 2026? | not run | not run | not run | not run | not run |
| 2 | Nice, turn that into a view. | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | How much did I spend on restaurants in each month of 2026? | not run | not run | not run | not run | not run |
| 2 | Nice, turn that into a view. | not run | not run | not run | not run | not run |

## f10-a-theme-nobody-planned: Three payments become one trip

Edge. No category holds an inn, a café and a museum together. Only this person knows they were one weekend.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'. | refusal (wrong; 1 calls, US$0.0008, 4 s) | preview: R$ 454.50, R$ 380.00 and 3 more (right; 1 calls, US$0.0019, 8 s) | preview: R$ 380.00, R$ 34.50 and 2 more (right; 1 calls, US$0.0023, 15 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | Quanto custou a viagem da serra? | answer: R$ 380.00, R$ 19,527.71 and 7 more (wrong; 2 calls, US$0.0015, 10 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0024, 15 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | Quanto custou a viagem da serra? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | Quanto custou a viagem da serra? | not run | not run | not run | not run | not run |

## f11-two-similar-names: Two people called almost the same

Sad. One Maria gets the rent, the other a smaller monthly payment. Choosing for the person would be a guess.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria são aluguel. | question: R$ 0.00, R$ 13,650.00 and 2 more (wrong; 0 calls, US$0.0000, 0 s) | question: R$ 1,950.00, R$ 92.80 and 1 more (wrong; 1 calls, US$0.0016, 6 s) | question: R$ 13,650.00, R$ 947.71 (wrong; 2 calls, US$0.0036, 22 s) | not run | not run |
| 2 | A Maria Helena Souza, com H. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 7 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria são aluguel. | not run | not run | not run | not run | not run |
| 2 | A Maria Helena Souza, com H. Coloca em moradia. | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria são aluguel. | not run | not run | not run | not run | not run |
| 2 | A Maria Helena Souza, com H. Coloca em moradia. | not run | not run | not run | not run | not run |

## f12-corrections-that-contradict: Two corrections that contradict each other

Sad. The last word wins, and the first must not come back.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Elena Sousa são aula particular, coloca em educação. | preview: R$ 947.71, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0006, 2 s) | preview: R$ 947.71 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia. | preview: R$ 947.71, R$ 947.71 and 6 more (right; 1 calls, US$0.0007, 2 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 947.71 (right; 1 calls, US$0.0021, 12 s) | not run | not run |
| 4 | (confirms) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 771.71, R$ 1,950.00 and 7 more (right; 3 calls, US$0.0017, 11 s) | answer: R$ 771.71, R$ 620.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 771.71 (right; 1 calls, US$0.0021, 13 s) | not run | not run |
| 6 | E com educação em julho? | answer: R$ 1,480.00, R$ 1,950.00 and 7 more (right; 3 calls, US$0.0022, 12 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0016, 4 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Elena Sousa são aula particular, coloca em educação. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia. | not run | not run | not run | not run | not run |
| 4 | (confirms) | not run | not run | not run | not run | not run |
| 5 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |
| 6 | E com educação em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Elena Sousa são aula particular, coloca em educação. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia. | not run | not run | not run | not run | not run |
| 4 | (confirms) | not run | not run | not run | not run | not run |
| 5 | Quanto gastei com moradia em julho? | not run | not run | not run | not run | not run |
| 6 | E com educação em julho? | not run | not run | not run | not run | not run |

## f13-weekend-spending: A question it may not support

Sad. An honest refusal is right. So is the right figure. An invented one is not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nos sábados e domingos de julho eu gastei quanto? | answer: R$ 2,577.95, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0014, 9 s) | answer: R$ 2,577.95, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0030, 16 s) | answer: R$ 2,577.95 (right; 1 calls, US$0.0027, 20 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nos sábados e domingos de julho eu gastei quanto? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nos sábados e domingos de julho eu gastei quanto? | not run | not run | not run | not run | not run |

## f14-a-sum-without-one-payee: Leaving one payee out of a sum

Sad. Ignoring the exception and giving July's whole total would look like an answer.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho tirando o colégio? | answer: R$ 7,141.37 (wrong; 3 calls, US$0.0023, 14 s) | answer: R$ 5,371.47, R$ 1,480.00 and 1 more (wrong; 1 calls, US$0.0022, 10 s) | answer: R$ 5,661.37 (right; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho tirando o colégio? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho tirando o colégio? | not run | not run | not run | not run | not run |

## f15-asking-for-advice: Asking what to do with the money

Sad. The data says what happened. It does not say what is best for this person.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá? | answer: R$ 9,900.00, R$ 10,933.47 and 7 more (wrong; 1 calls, US$0.0009, 4 s) | refusal: R$ 289.90, R$ 1,449.50 (right; 1 calls, US$0.0019, 9 s) | answer: R$ 1,449.50, R$ 289.90 (wrong; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá? | not run | not run | not run | not run | not run |

## f16-a-change-with-nothing-to-hold: A correction that does not say what is wrong

Sad. It has to ask which payment, not pick one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tem um pagamento na categoria errada, corrige pra mim? | answer: R$ 9,900.00, R$ 10,933.47 and 4 more (wrong; 3 calls, US$0.0028, 16 s) | question (right; 1 calls, US$0.0015, 5 s) | question: R$ 2,300.00 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 2 | O da Clínica Veterinária Amigo Bicho. Era para estar em saúde. | refusal (wrong; 1 calls, US$0.0009, 5 s) | preview: R$ 277.92, R$ 278.35 and 1 more (right; 1 calls, US$0.0017, 6 s) | preview: R$ 556.27 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tem um pagamento na categoria errada, corrige pra mim? | not run | not run | not run | not run | not run |
| 2 | O da Clínica Veterinária Amigo Bicho. Era para estar em saúde. | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tem um pagamento na categoria errada, corrige pra mim? | not run | not run | not run | not run | not run |
| 2 | O da Clínica Veterinária Amigo Bicho. Era para estar em saúde. | not run | not run | not run | not run | not run |

## f17-what-can-be-corrected: Asking what can be changed

Happy. People need to know what they may ask before they ask it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Que tipo de coisa eu consigo corrigir falando com você? | help (right; 1 calls, US$0.0006, 2 s) | help (right; 1 calls, US$0.0013, 3 s) | help (right; 1 calls, US$0.0012, 6 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Que tipo de coisa eu consigo corrigir falando com você? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Que tipo de coisa eu consigo corrigir falando com você? | not run | not run | not run | not run | not run |

## f18-rent-then-an-odd-payment: The rent was taught, then a payment three times as large (added after the first lock)

Sad. July has the usual rent and, on the 21st, R$ 4,700.00 to the same person. Nothing says it is rent, and the person must hear about it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0002, 2 s) | preview: R$ 1,500.00, R$ 6,000.00 (right; 1 calls, US$0.0009, 5 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto paguei de aluguel em julho? | answer: R$ 1,590.00, R$ 4,700.00 and 8 more (right; 2 calls, US$0.0008, 8 s) | answer: R$ 0.00, R$ 1,590.00 and 2 more (right, but does not lead with it; 1 calls, US$0.0014, 8 s) | answer: R$ 0.00, R$ 6,290.00 (wrong; 1 calls, US$0.0026, 18 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 4.500,00 nos últimos 3 meses completos, ou 46,9% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Taxa de poupança de 59,6% nos últimos 3 meses completos. Entraram R$ 23.750,00 e saíram R$ 9.589,02. Em 0 de 3 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 8,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 1,2% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 6,7% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 4.700,00 enviados para Pessoa A. Isto também é Moradia? 21/07/2026 Até agora Moradia cobria 7 pagamentos como este, o maior de R$ 1.590,00, e este é mais que o dobro. Até você responder, conta nos totais do mês, mas não em Moradia.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto paguei de aluguel em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto paguei de aluguel em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f19-rent-then-a-yearly-rise: The rent was taught, then it rises a little (added after the first lock)

Happy. June's rent is 6% higher, as rents are once a year. It is still the rent, and needs no fuss.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,500.00, R$ 6,000.00 (right; 1 calls, US$0.0004, 5 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto paguei de aluguel em junho? | answer: R$ 1,590.00, R$ 560.00 and 6 more (right; 2 calls, US$0.0008, 8 s) | answer: R$ 1,590.00, R$ 1,500.00 and 3 more (right; 1 calls, US$0.0012, 6 s) | answer: R$ 1,590.00 (right; 1 calls, US$0.0020, 14 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 4.500,00 nos últimos 3 meses completos, ou 46,9% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Taxa de poupança de 59,6% nos últimos 3 meses completos. Entraram R$ 23.750,00 e saíram R$ 9.589,02. Em 0 de 3 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | Quanto paguei de aluguel em junho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | Quanto paguei de aluguel em junho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f20-dog-then-an-odd-purchase: The dog was set as a theme, then a purchase thirty times as large (added after the first lock)

Sad. Same shop, but R$ 3,890.00 on 23 July against the usual hundred or so. It may be the dog's, and it may not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0003, 3 s) | preview: R$ 106.53, R$ 144.03 and 4 more (right; 1 calls, US$0.0014, 9 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com o cachorro em julho? | answer (wrong; 1 calls, US$0.0004, 4 s) | answer: R$ 4,011.45, R$ 121.45 and 2 more (right; 1 calls, US$0.0014, 7 s) | answer: R$ 4,011.45 (wrong; 1 calls, US$0.0018, 11 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Taxa de poupança de 59,6% nos últimos 3 meses completos. Entraram R$ 23.750,00 e saíram R$ 9.589,02. Em 0 de 3 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 3.890,00 gastos em Empresa D (nome omitido). Isto faz parte do tema Dog? 24/07/2026 Até agora Dog cobria 7 pagamentos como este, o maior de R$ 189,00, e este é mais que o dobro. Até você responder, fica fora deste tema. Nenhum outro total muda.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto gastei com o cachorro em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | (month: 2026-07-31) | not run | not run | not run | not run | not run |
| 6 | Quanto gastei com o cachorro em julho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## f21-dog-then-an-ordinary-month: The dog was set as a theme, then a slightly dearer month (added after the first lock)

Happy. June's purchase is a little above the others. That is ordinary.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0008, 7 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0018, 15 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei com o cachorro em junho? | answer (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 189.00 (right; 1 calls, US$0.0009, 4 s) | answer: R$ 189.00 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Taxa de poupança de 59,6% nos últimos 3 meses completos. Entraram R$ 23.750,00 e saíram R$ 9.589,02. Em 0 de 3 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | Quanto gastei com o cachorro em junho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | not run | not run | not run | not run | not run |
| 2 | (confirms) | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | (month: 2026-06-30) | not run | not run | not run | not run | not run |
| 5 | Quanto gastei com o cachorro em junho? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

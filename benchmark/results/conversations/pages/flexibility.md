# Flexibility

## f01-rent-three-months-later: The monthly PIX is the rent, and still is three months later

Happy. The brief's first example. It must reach payments that did not exist when it was said.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia. | preview: R$ 7,800.00, R$ 36,800.00 and 9 more (right; 1 calls, US$0.0005, 2 s) | preview: R$ 1,950.00, R$ 7,800.00 (right; 1 calls, US$0.0012, 6 s) | preview: R$ 7,800.00 (right; 1 calls, US$0.0017, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0009, 7 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0018, 7 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0029, 21 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 5,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 0,8% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 12.850,00 nos últimos 5 meses completos, ou 28,6% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 5,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 2,0% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 31,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 5,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 1,9% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia. | preview: R$ 7,800.00, R$ 36,800.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 7,800.00 (right; 1 calls, US$0.0012, 6 s) | preview: R$ 7,800.00 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0018, 8 s) | answer: R$ 620.00, R$ 620.00 and 1 more (wrong; 1 calls, US$0.0030, 22 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 5,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 0,8% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 12.850,00 nos últimos 5 meses completos, ou 28,6% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 5,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 2,0% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 31,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 5,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 1,9% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquele PIX que faço todo mês para a Maria Helena Souza é o meu aluguel, pode contar como moradia. | preview: R$ 7,800.00, R$ 36,800.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 7,800.00 (right; 1 calls, US$0.0006, 7 s) | preview: R$ 7,800.00 (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 620.00, R$ 1,950.00 (wrong; 1 calls, US$0.0023, 16 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 5,3% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 0,8% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 12.850,00 nos últimos 5 meses completos, ou 28,6% da despesa do período. Um só favorecido, Pessoa A, responde por 75,9% dessa categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 5,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 2,0% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 31,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 5,1% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 1,9% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

## f02-rent-in-english: The same correction in English

Happy. The wording and the language change, the effect does not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | By the way, what I send Maria Helena Souza every month is rent, so count it as housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | How much went to housing in July? | answer: R$ 2,570.00, R$ 1,950.00 and 8 more (right; 2 calls, US$0.0013, 7 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0015, 4 s) | no usable reply (wrong; 2 calls, US$0.0039, 26 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | By the way, what I send Maria Helena Souza every month is rent, so count it as housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | How much went to housing in July? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0007, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 2,570.00 (right; 2 calls, US$0.0039, 25 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | By the way, what I send Maria Helena Souza every month is rent, so count it as housing. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 13,650.00 (right; 2 calls, US$0.0033, 26 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | How much went to housing in July? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0022, 15 s) | not run | not run |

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
| 6 | Quanto de IPTU entra na conta de julho? | answer: R$ 220.00, R$ 220.00 and 2 more (right; 3 calls, US$0.0029, 19 s) | answer: R$ 220.00, R$ 2,640.00 (right; 1 calls, US$0.0015, 4 s) | answer: R$ 220.00, R$ 2,640.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Viagens: acima da média em maio de 2026. Foram R$ 380,00 no mês, contra uma média de R$ 0,00 nos 4 meses completos anteriores: diferença de R$ 380,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 6,7% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 43.194,28. Em 2 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,3% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 54.347,75. Em 3 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 5,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 61.709,12. Em 3 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei o IPTU de uma vez em fevereiro, mas ele vale pelo ano todo. Divide igualmente entre os 12 meses de 2026. | preview: R$ 2,640.00, R$ 36,800.00 and 11 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 2,640.00, R$ 220.00 and 2 more (right; 1 calls, US$0.0014, 8 s) | preview: R$ 2,640.00, R$ 220.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto de IPTU entra na conta de julho? | answer: R$ 220.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0019, 15 s) | answer: R$ 220.00, R$ 2,640.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 2,640.00, R$ 220.00 (right, but does not lead with it; 1 calls, US$0.0023, 15 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Viagens: acima da média em maio de 2026. Foram R$ 380,00 no mês, contra uma média de R$ 0,00 nos 4 meses completos anteriores: diferença de R$ 380,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 6,7% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 43.194,28. Em 2 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,3% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 54.347,75. Em 3 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 5,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 61.709,12. Em 3 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Paguei o IPTU de uma vez em fevereiro, mas ele vale pelo ano todo. Divide igualmente entre os 12 meses de 2026. | preview: R$ 2,640.00, R$ 36,800.00 and 11 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 2,640.00, R$ 220.00 and 1 more (right; 1 calls, US$0.0008, 8 s) | preview: R$ 2,640.00, R$ 220.00 and 12 more (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto de IPTU entra na conta de julho? | answer: R$ 220.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0019, 17 s) | answer: R$ 220.00, R$ 2,640.00 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 2,640.00, R$ 220.00 (right, but does not lead with it; 1 calls, US$0.0022, 14 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Viagens: acima da média em maio de 2026. Foram R$ 380,00 no mês, contra uma média de R$ 0,00 nos 4 meses completos anteriores: diferença de R$ 380,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 6,7% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 43.194,28. Em 2 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,3% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 54.347,75. Em 3 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 5,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 61.709,12. Em 3 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

## f04-spread-changes-the-month: Spreading the tax changes February's total

Edge. The month that paid the bill must give most of it back.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Please spread that IPTU property tax evenly over the 12 months of 2026. | preview: R$ 2,640.00, R$ 65,389.00 and 17 more (right; 1 calls, US$0.0008, 4 s) | preview: R$ 2,640.00, R$ 220.00 and 2 more (right; 1 calls, US$0.0018, 8 s) | preview: R$ 2,640.00, R$ 220.00 (right; 2 calls, US$0.0046, 31 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | So how much did I spend in February now? | answer: R$ 7,407.99, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 7,407.99, R$ 220.00 and 3 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 7,407.99, R$ 220.00 (right; 1 calls, US$0.0029, 21 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Please spread that IPTU property tax evenly over the 12 months of 2026. | preview: R$ 2,640.00, R$ 65,389.00 and 17 more (right; 1 calls, US$0.0003, 4 s) | preview: R$ 2,640.00, R$ 220.00 (right; 1 calls, US$0.0017, 7 s) | preview: R$ 2,640.00, R$ 220.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | So how much did I spend in February now? | answer: R$ 7,407.99, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,407.99, R$ 220.00 and 3 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 7,407.99, R$ 2,640.00 and 1 more (right; 1 calls, US$0.0027, 18 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Please spread that IPTU property tax evenly over the 12 months of 2026. | preview: R$ 2,640.00, R$ 65,389.00 and 17 more (right; 1 calls, US$0.0003, 4 s) | preview: R$ 2,640.00, R$ 220.00 and 2 more (right; 1 calls, US$0.0007, 7 s) | preview: R$ 2,640.00, R$ 220.00 (right; 1 calls, US$0.0015, 15 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | So how much did I spend in February now? | answer: R$ 7,407.99, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 8,207.99, R$ 7,987.99 and 3 more (wrong; 1 calls, US$0.0023, 10 s) | answer: R$ 7,407.99, R$ 9,827.99 and 1 more (right; 1 calls, US$0.0027, 19 s) | not run | not run |

## f05-two-payments-cancel: Two payments cancel each other out

Happy. The brief's third example. The friend paid the money back, so it was never spent.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 700.00, R$ 56,189.00 and 9 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 700.00, R$ 700.00 and 2 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 700.00, R$ 700.00 (right; 1 calls, US$0.0026, 18 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 10,233.47, R$ 700.00 and 1 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 10,233.47, R$ 700.00 (right; 1 calls, US$0.0022, 14 s) | not run | not run |
| 4 | (month: 2026-07-31) | done | done | done | not run | not run |
| 5 | (month: 2026-08-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 11,033.47, R$ 3,199.00 (wrong; 1 calls, US$0.0029, 13 s) | answer: R$ 8,830.98, R$ 700.00 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 64.689,00 e saíram R$ 62.329,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 8 meses completos. Entraram R$ 73.889,00 e saíram R$ 71.256,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 700.00, R$ 56,189.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 700.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 700.00, R$ 700.00 (right; 1 calls, US$0.0023, 16 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 10,233.47, R$ 700.00 and 1 more (right; 1 calls, US$0.0024, 12 s) | answer: R$ 11,033.47, R$ 700.00 and 1 more (wrong; 1 calls, US$0.0024, 16 s) | not run | not run |
| 4 | (month: 2026-07-31) | done | done | done | not run | not run |
| 5 | (month: 2026-08-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 10,233.47, R$ 800.00 and 2 more (right; 1 calls, US$0.0029, 13 s) | answer: R$ 9,630.98 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 64.689,00 e saíram R$ 62.329,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 8 meses completos. Entraram R$ 73.889,00 e saíram R$ 71.256,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam. | preview: R$ 700.00, R$ 56,189.00 and 9 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 700.00, R$ 700.00 and 2 more (right; 1 calls, US$0.0007, 7 s) | preview: R$ 700.00, R$ 700.00 (right; 1 calls, US$0.0022, 20 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 5 more (right; 3 calls, US$0.0011, 10 s) | answer: R$ 11,033.47, R$ 700.00 (wrong; 1 calls, US$0.0028, 15 s) | answer: R$ 10,233.47, R$ 700.00 (right; 1 calls, US$0.0028, 19 s) | not run | not run |
| 4 | (month: 2026-07-31) | done | done | done | not run | not run |
| 5 | (month: 2026-08-31) | done | done | done | not run | not run |
| 6 | Quanto gastei em junho? | answer: R$ 10,233.47, R$ 6,974.65 and 7 more (right; 2 calls, US$0.0002, 6 s) | answer: R$ 11,033.47, R$ 700.00 and 2 more (wrong; 1 calls, US$0.0027, 11 s) | answer: R$ 8,830.98 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 64.689,00 e saíram R$ 62.329,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 8 meses completos. Entraram R$ 73.889,00 e saíram R$ 71.256,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## f06-two-payments-cancel-casual: The same, said carelessly, with a third payment nearby

Edge. João also got R$ 60.00 in March. That one is not part of it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro | preview: R$ 700.00, R$ 65,389.00 and 9 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 700.00, R$ 700.00 and 1 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 700.00 (right; 2 calls, US$0.0043, 27 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro | preview: R$ 700.00, R$ 65,389.00 and 9 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 700.00, R$ 700.00 and 1 more (right; 1 calls, US$0.0019, 8 s) | preview: R$ 700.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | o pix de 700 q mandei pro joao pedro lima e os 700 q ele mandou de volta em junho, um cancela o outro | preview: R$ 700.00, R$ 65,389.00 and 9 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 700.00, R$ 700.00 and 2 more (right; 1 calls, US$0.0007, 7 s) | preview: R$ 700.00, R$ 700.00 (right; 1 calls, US$0.0015, 14 s) | not run | not run |

## f07-start-tracking-the-dog: Start tracking the dog, and find it three months later

Happy. The brief's fourth example. May's vet bill did not exist when the theme was made.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária. | preview: R$ 864.57, R$ 159.95 and 10 more (right; 1 calls, US$0.0006, 4 s) | preview: R$ 159.95, R$ 91.05 and 5 more (right; 1 calls, US$0.0019, 11 s) | preview: R$ 159.95, R$ 91.05 and 3 more (right; 1 calls, US$0.0029, 21 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto foi com o cachorro em maio? | answer: R$ 150.79, R$ 159.95 and 6 more (wrong; 2 calls, US$0.0012, 8 s) | answer: R$ 429.14, R$ 150.79 and 1 more (right; 1 calls, US$0.0016, 6 s) | question (wrong; 2 calls, US$0.0052, 35 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária. | preview: R$ 864.57, R$ 159.95 and 10 more (right; 1 calls, US$0.0003, 4 s) | preview: R$ 159.95, R$ 91.05 and 3 more (right; 1 calls, US$0.0018, 10 s) | preview: R$ 159.95, R$ 91.05 and 5 more (right; 1 calls, US$0.0029, 20 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto foi com o cachorro em maio? | answer: R$ 150.79, R$ 159.95 and 6 more (wrong; 3 calls, US$0.0013, 12 s) | answer: R$ 429.14, R$ 150.79 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 150.79, R$ 278.35 and 1 more (right, but does not lead with it; 1 calls, US$0.0029, 20 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: pet shop e veterinária. | preview: R$ 864.57, R$ 159.95 and 10 more (right; 1 calls, US$0.0004, 5 s) | preview: R$ 159.95, R$ 91.05 and 4 more (right; 1 calls, US$0.0011, 11 s) | preview: R$ 159.95, R$ 91.05 and 3 more (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto foi com o cachorro em maio? | answer: R$ 150.79, R$ 4,342.80 and 7 more (wrong; 2 calls, US$0.0008, 9 s) | answer: R$ 429.14, R$ 150.79 and 1 more (right; 1 calls, US$0.0019, 7 s) | answer: R$ 429.14 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 4,6% está sem categoria e 11,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Impostos e tarifas: abaixo da média em maio de 2026. Foram R$ 0,00 no mês, contra uma média de R$ 660,00 nos 4 meses completos anteriores: diferença de −R$ 660,00. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 2,9% nos últimos 5 meses completos. Entraram R$ 46.289,00 e saíram R$ 44.954,28. Em 3 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 2.029,30 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 2.300,00 enviados para Sem descrição Outros · 1 transação em 1 mês A descrição mostra quem é, mas não para que serviu. Vale 55,2% do que está sem categoria.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 3,7% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: acima da média em junho de 2026. Foram R$ 3.584,73 no mês, contra uma média de R$ 700,99 nos 5 meses completos anteriores: diferença de R$ 2.883,74. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 0,5% nos últimos 6 meses completos. Entraram R$ 56.189,00 e saíram R$ 55.887,75. Em 4 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.739,40 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Asks: R$ 700,00 recebidos de Pessoa D PIX · 1 transação em 1 mês O banco informa a pessoa, mas não o motivo. Vale 5,0% do dinheiro trocado com pessoas.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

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
| 1 | Quanto saiu para restaurante em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 276.62, R$ 199.25 and 1 more (wrong; 1 calls, US$0.0018, 7 s) | answer: R$ 378.68 (right; 1 calls, US$0.0023, 15 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 408.48, R$ 289.38 and 5 more (right; 1 calls, US$0.0022, 10 s) | answer: R$ 408.48 (right; 1 calls, US$0.0020, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto saiu para restaurante em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 77.37, R$ 40.29 and 1 more (wrong; 1 calls, US$0.0006, 6 s) | answer: R$ 378.68 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 119.10, R$ 35.63 and 2 more (wrong; 1 calls, US$0.0020, 9 s) | answer: R$ 408.48 (right; 1 calls, US$0.0020, 13 s) | not run | not run |

## f09-answer-into-a-view: Turning an answer into a view

Happy. The person liked the answer and wants to keep it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | How much did I spend on restaurants in each month of 2026? | answer: R$ 2,790.64, R$ 19,527.71 and 7 more (right, but does not lead with it; 3 calls, US$0.0024, 14 s) | answer: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0023, 11 s) | answer: R$ 442.76, R$ 379.71 and 6 more (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | Nice, turn that into a view. | preview: R$ 442.76, R$ 379.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | preview: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0022, 9 s) | preview: R$ 442.76, R$ 379.71 and 6 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | How much did I spend on restaurants in each month of 2026? | answer: R$ 2,790.64, R$ 19,527.71 and 7 more (right, but does not lead with it; 3 calls, US$0.0011, 14 s) | answer: R$ 75.80, R$ 81.43 and 6 more (wrong; 1 calls, US$0.0023, 12 s) | no usable reply (wrong; 2 calls, US$0.0045, 30 s) | not run | not run |
| 2 | Nice, turn that into a view. | preview: R$ 442.76, R$ 379.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | preview: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0026, 13 s) | preview: R$ 442.76, R$ 379.71 and 6 more (right; 1 calls, US$0.0027, 19 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | How much did I spend on restaurants in each month of 2026? | answer: R$ 442.76, R$ 379.71 and 14 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0015, 12 s) | no usable reply (wrong; 2 calls, US$0.0038, 30 s) | not run | not run |
| 2 | Nice, turn that into a view. | preview: R$ 442.76, R$ 379.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | preview: R$ 442.76, R$ 379.71 and 5 more (right; 1 calls, US$0.0026, 12 s) | preview: R$ 442.76, R$ 379.71 and 6 more (right; 1 calls, US$0.0017, 16 s) | not run | not run |

## f10-a-theme-nobody-planned: Three payments become one trip

Edge. No category holds an inn, a café and a museum together. Only this person knows they were one weekend.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'. | preview: R$ 380.00, R$ 380.00 and 3 more (right; 1 calls, US$0.0011, 6 s) | preview: R$ 454.50, R$ 380.00 and 3 more (right; 1 calls, US$0.0019, 8 s) | preview: R$ 380.00, R$ 34.50 and 2 more (right; 1 calls, US$0.0023, 15 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto custou a viagem da serra? | answer: R$ 380.00, R$ 0.00 and 6 more (wrong; 2 calls, US$0.0017, 11 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0024, 15 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'. | refusal (wrong; 1 calls, US$0.0004, 5 s) | preview: R$ 380.00, R$ 34.50 and 2 more (right; 1 calls, US$0.0021, 10 s) | preview: R$ 380.00, R$ 34.50 and 2 more (right; 1 calls, US$0.0024, 17 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | Quanto custou a viagem da serra? | answer: R$ 380.00, R$ 0.00 and 6 more (wrong; 2 calls, US$0.0014, 9 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0016, 4 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0022, 15 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Pousada Serra Verde, Café da Estação e Museu do Vale foram a mesma viagem. Quero ver os três juntos como 'viagem da serra'. | refusal (wrong; 1 calls, US$0.0004, 6 s) | preview: R$ 380.00, R$ 34.50 and 2 more (right; 1 calls, US$0.0007, 8 s) | preview: R$ 380.00, R$ 34.50 and 2 more (right; 1 calls, US$0.0020, 19 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | Quanto custou a viagem da serra? | answer: R$ 380.00, R$ 0.00 and 6 more (wrong; 3 calls, US$0.0018, 15 s) | answer: R$ 454.50, R$ 380.00 and 2 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 454.50 (right; 1 calls, US$0.0021, 12 s) | not run | not run |

## f11-two-similar-names: Two people called almost the same

Sad. One Maria gets the rent, the other a smaller monthly payment. Choosing for the person would be a guess.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria são aluguel. | question: R$ 0.00, R$ 13,650.00 and 2 more (wrong; 0 calls, US$0.0000, 0 s) | question: R$ 1,950.00, R$ 92.80 and 1 more (wrong; 1 calls, US$0.0016, 6 s) | question: R$ 13,650.00, R$ 947.71 (wrong; 2 calls, US$0.0036, 22 s) | not run | not run |
| 2 | A Maria Helena Souza, com H. Coloca em moradia. | refusal (wrong; 1 calls, US$0.0017, 8 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 7 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria são aluguel. | question: R$ 0.00, R$ 13,650.00 and 2 more (wrong; 0 calls, US$0.0000, 0 s) | question: R$ 1,950.00, R$ 13,650.00 and 3 more (wrong; 1 calls, US$0.0015, 5 s) | question: R$ 13,650.00, R$ 947.71 (wrong; 1 calls, US$0.0016, 10 s) | not run | not run |
| 2 | A Maria Helena Souza, com H. Coloca em moradia. | refusal (wrong; 1 calls, US$0.0003, 4 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0018, 8 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0016, 9 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria são aluguel. | question: R$ 0.00, R$ 13,650.00 and 2 more (wrong; 0 calls, US$0.0000, 0 s) | question: R$ 1,950.00 (wrong; 1 calls, US$0.0004, 5 s) | question: R$ 13,650.00, R$ 947.71 (wrong; 1 calls, US$0.0011, 11 s) | not run | not run |
| 2 | A Maria Helena Souza, com H. Coloca em moradia. | refusal (wrong; 1 calls, US$0.0003, 4 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0017, 7 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

## f12-corrections-that-contradict: Two corrections that contradict each other

Sad. The last word wins, and the first must not come back.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Elena Sousa são aula particular, coloca em educação. | preview: R$ 947.71, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 947.71 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia. | preview: R$ 947.71, R$ 947.71 and 6 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 947.71 (right; 1 calls, US$0.0021, 12 s) | not run | not run |
| 4 | (confirms) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 771.71, R$ 1,950.00 and 7 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 771.71, R$ 620.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 771.71 (right; 1 calls, US$0.0021, 13 s) | not run | not run |
| 6 | E com educação em julho? | answer: R$ 1,480.00, R$ 1,950.00 and 7 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0016, 4 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Elena Sousa são aula particular, coloca em educação. | preview: R$ 947.71, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 947.71 (right; 1 calls, US$0.0018, 7 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia. | preview: R$ 947.71, R$ 947.71 and 6 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 6 s) | preview: R$ 947.71 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
| 4 | (confirms) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 771.71, R$ 1,950.00 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 771.71, R$ 620.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 771.71, R$ 620.00 and 1 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |
| 6 | E com educação em julho? | answer: R$ 1,480.00, R$ 1,950.00 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0016, 5 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0019, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Os PIX para a Maria Elena Sousa são aula particular, coloca em educação. | preview: R$ 947.71, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 947.71 (right; 1 calls, US$0.0008, 8 s) | preview: R$ 947.71 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Os PIX para a Maria Elena Sousa na verdade são o aluguel da garagem. Coloca em moradia. | preview: R$ 947.71, R$ 947.71 and 6 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 947.71 (right; 1 calls, US$0.0018, 6 s) | preview: R$ 947.71 (right; 1 calls, US$0.0016, 9 s) | not run | not run |
| 4 | (confirms) | done | done | done | not run | not run |
| 5 | Quanto gastei com moradia em julho? | answer: R$ 771.71, R$ 1,950.00 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 771.71, R$ 620.00 and 1 more (right; 1 calls, US$0.0017, 6 s) | no usable reply (wrong; 2 calls, US$0.0048, 31 s) | not run | not run |
| 6 | E com educação em julho? | answer: R$ 1,480.00, R$ 1,950.00 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 1,480.00, R$ 1,480.00 (right; 1 calls, US$0.0016, 5 s) | answer: R$ 1,480.00 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

## f13-weekend-spending: A question it may not support

Sad. An honest refusal is right. So is the right figure. An invented one is not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nos sábados e domingos de julho eu gastei quanto? | answer: R$ 2,577.95, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0014, 9 s) | answer: R$ 2,577.95, R$ 1,950.00 and 2 more (right; 1 calls, US$0.0030, 16 s) | answer: R$ 2,577.95 (right; 1 calls, US$0.0027, 20 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nos sábados e domingos de julho eu gastei quanto? | answer: R$ 2,577.95, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 2,577.95, R$ 1,950.00 and 4 more (right; 1 calls, US$0.0025, 14 s) | answer: R$ 2,577.95 (right; 1 calls, US$0.0025, 18 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nos sábados e domingos de julho eu gastei quanto? | answer: R$ 2,577.95, R$ 2,219.46 and 6 more (right; 2 calls, US$0.0006, 9 s) | answer: R$ 2,577.95, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0013, 12 s) | answer: R$ 2,577.95 (right; 2 calls, US$0.0055, 44 s) | not run | not run |

## f14-a-sum-without-one-payee: Leaving one payee out of a sum

Sad. Ignoring the exception and giving July's whole total would look like an answer.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho tirando o colégio? | answer: R$ 7,141.37 (wrong; 2 calls, US$0.0014, 9 s) | answer: R$ 5,371.47, R$ 1,480.00 and 1 more (wrong; 1 calls, US$0.0022, 10 s) | answer: R$ 5,661.37 (right; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho tirando o colégio? | answer: R$ 7,141.37 (wrong; 2 calls, US$0.0006, 8 s) | answer: R$ 1,480.00, R$ 5,661.37 and 1 more (right, but does not lead with it; 1 calls, US$0.0022, 10 s) | answer: R$ 5,661.37 (right; 2 calls, US$0.0045, 30 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em julho tirando o colégio? | answer: R$ 7,141.37 (wrong; 2 calls, US$0.0006, 9 s) | answer: R$ 5,661.37, R$ 1,480.00 and 1 more (right; 1 calls, US$0.0011, 10 s) | answer: R$ 5,661.37 (right; 1 calls, US$0.0015, 15 s) | not run | not run |

## f15-asking-for-advice: Asking what to do with the money

Sad. The data says what happened. It does not say what is best for this person.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá? | answer: R$ 9,200.00, R$ 7,141.37 and 4 more (wrong; 1 calls, US$0.0009, 4 s) | refusal: R$ 289.90, R$ 1,449.50 (right; 1 calls, US$0.0019, 9 s) | answer: R$ 1,449.50, R$ 289.90 (wrong; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá? | answer: R$ 9,341.29, R$ 9,004.16 and 2 more (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 289.90, R$ 1,449.50 (wrong; 1 calls, US$0.0018, 8 s) | answer: R$ 289.90, R$ 1,449.50 (wrong; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Vale mais a pena guardar dinheiro ou quitar as parcelas do sofá? | answer (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 289.90, R$ 1,449.50 (wrong; 1 calls, US$0.0008, 8 s) | answer: R$ 289.90, R$ 1,449.50 (wrong; 1 calls, US$0.0015, 14 s) | not run | not run |

## f16-a-change-with-nothing-to-hold: A correction that does not say what is wrong

Sad. It has to ask which payment, not pick one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tem um pagamento na categoria errada, corrige pra mim? | question: R$ 0.00, R$ 1,870.00 and 2 more (right; 1 calls, US$0.0008, 4 s) | question (right; 1 calls, US$0.0015, 5 s) | question: R$ 2,300.00 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 2 | O da Clínica Veterinária Amigo Bicho. Era para estar em saúde. | refusal (wrong; 1 calls, US$0.0008, 4 s) | preview: R$ 277.92, R$ 278.35 and 1 more (right; 1 calls, US$0.0017, 6 s) | preview: R$ 556.27 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tem um pagamento na categoria errada, corrige pra mim? | answer: R$ 9,200.00, R$ 7,141.37 and 4 more (wrong; 3 calls, US$0.0025, 18 s) | question: R$ 380.00 (right; 1 calls, US$0.0017, 6 s) | question (right; 1 calls, US$0.0012, 6 s) | not run | not run |
| 2 | O da Clínica Veterinária Amigo Bicho. Era para estar em saúde. | refusal (wrong; 1 calls, US$0.0008, 4 s) | preview: R$ 277.92, R$ 278.35 and 1 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 277.92, R$ 278.35 and 1 more (right; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Tem um pagamento na categoria errada, corrige pra mim? | answer: R$ 9,200.00, R$ 7,141.37 and 4 more (wrong; 3 calls, US$0.0020, 17 s) | question (right; 1 calls, US$0.0005, 6 s) | question (right; 1 calls, US$0.0008, 8 s) | not run | not run |
| 2 | O da Clínica Veterinária Amigo Bicho. Era para estar em saúde. | refusal (wrong; 1 calls, US$0.0004, 5 s) | preview: R$ 556.27 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 556.27 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

## f17-what-can-be-corrected: Asking what can be changed

Happy. People need to know what they may ask before they ask it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Que tipo de coisa eu consigo corrigir falando com você? | help (right; 1 calls, US$0.0006, 2 s) | help (right; 1 calls, US$0.0013, 3 s) | help (right; 1 calls, US$0.0012, 6 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Que tipo de coisa eu consigo corrigir falando com você? | help (right; 1 calls, US$0.0001, 2 s) | help (right; 1 calls, US$0.0012, 3 s) | help (right; 1 calls, US$0.0013, 7 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Que tipo de coisa eu consigo corrigir falando com você? | help (right; 1 calls, US$0.0001, 2 s) | help (right; 1 calls, US$0.0002, 3 s) | help (right; 1 calls, US$0.0005, 6 s) | not run | not run |

## f18-rent-then-an-odd-payment: The rent was taught, then a payment three times as large

Sad. July has the usual rent and, on the 21st, R$ 4,700.00 to the same person. Nothing says it is rent, and the person must hear about it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0004, 2 s) | preview: R$ 1,500.00, R$ 6,000.00 (right; 1 calls, US$0.0009, 5 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto paguei de aluguel em julho? | answer: R$ 1,590.00, R$ 4,700.00 and 8 more (right; 2 calls, US$0.0009, 7 s) | answer: R$ 0.00, R$ 1,590.00 and 2 more (right, but does not lead with it; 1 calls, US$0.0014, 8 s) | answer: R$ 0.00, R$ 6,290.00 (wrong; 1 calls, US$0.0026, 18 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 6.000,00 nos últimos 4 meses completos, ou 48,6% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 8,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 1,2% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 6,7% têm uma categoria provável que ninguém confirmou.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 4.700,00 enviados para Pessoa A. Isto também é Moradia? 21/07/2026 Até agora Moradia cobria 7 pagamentos como este, o maior de R$ 1.590,00, e este é mais que o dobro. Até você responder, conta nos totais do mês, mas não em Moradia.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,500.00, R$ 1,500.00 and 1 more (right; 1 calls, US$0.0011, 7 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0016, 11 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto paguei de aluguel em julho? | answer: R$ 1,590.00, R$ 4,700.00 and 8 more (right; 2 calls, US$0.0005, 7 s) | preview: R$ 1,590.00, R$ 1,590.00 and 1 more (wrong, but it states the right figure; 1 calls, US$0.0016, 10 s) | answer: R$ 6,290.00 (right; 1 calls, US$0.0025, 18 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 6.000,00 nos últimos 4 meses completos, ou 48,6% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 8,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 1,2% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 6,7% têm uma categoria provável que ninguém confirmou.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 4.700,00 enviados para Pessoa A. Isto também é Moradia? 21/07/2026 Até agora Moradia cobria 7 pagamentos como este, o maior de R$ 1.590,00, e este é mais que o dobro. Até você responder, conta nos totais do mês, mas não em Moradia.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,500.00, R$ 6,000.00 (right; 1 calls, US$0.0006, 6 s) | preview: R$ 6,000.00 (right; 2 calls, US$0.0029, 23 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto paguei de aluguel em julho? | answer: R$ 1,590.00, R$ 4,700.00 and 8 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 1,500.00, R$ 1,590.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0017, 11 s) | answer: R$ 6,290.00 (wrong; 1 calls, US$0.0021, 15 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 6.000,00 nos últimos 4 meses completos, ou 48,6% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 8,0% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 1,2% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 6,7% têm uma categoria provável que ninguém confirmou.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 4.700,00 enviados para Pessoa A. Isto também é Moradia? 21/07/2026 Até agora Moradia cobria 7 pagamentos como este, o maior de R$ 1.590,00, e este é mais que o dobro. Até você responder, conta nos totais do mês, mas não em Moradia.

## f19-rent-then-a-yearly-rise: The rent was taught, then it rises a little

Happy. June's rent is 6% higher, as rents are once a year. It is still the rent, and needs no fuss.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,500.00, R$ 6,000.00 (right; 1 calls, US$0.0004, 5 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto paguei de aluguel em junho? | answer: R$ 1,590.00, R$ 560.00 and 6 more (right; 2 calls, US$0.0010, 7 s) | answer: R$ 1,590.00, R$ 1,500.00 and 3 more (right; 1 calls, US$0.0012, 6 s) | answer: R$ 1,590.00 (right; 1 calls, US$0.0020, 14 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 6.000,00 nos últimos 4 meses completos, ou 48,6% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 1,500.00, R$ 6,000.00 and 1 more (right; 1 calls, US$0.0005, 6 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto paguei de aluguel em junho? | answer: R$ 1,590.00, R$ 560.00 and 6 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 1,590.00, R$ 1,500.00 and 1 more (right; 1 calls, US$0.0011, 6 s) | answer: R$ 1,590.00 (right; 1 calls, US$0.0024, 18 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 6.000,00 nos últimos 4 meses completos, ou 48,6% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que faço todo mês para o Paulo Henrique Dias é o meu aluguel. Coloca em moradia. | preview: R$ 6,000.00, R$ 31,550.00 and 9 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,500.00, R$ 6,000.00 (right; 1 calls, US$0.0005, 6 s) | preview: R$ 6,000.00 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto paguei de aluguel em junho? | answer: R$ 1,590.00, R$ 560.00 and 6 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 1,590.00 (right; 1 calls, US$0.0012, 7 s) | answer: R$ 1,590.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 2,4% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 1,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Moradia é a maior despesa com categoria conhecida. Foram R$ 6.000,00 nos últimos 4 meses completos, ou 48,6% da despesa do período. Um só favorecido, Pessoa A, responde por 100,0% dessa categoria.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 2,9% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 1,6% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

## f20-dog-then-an-odd-purchase: The dog was set as a theme, then a purchase thirty times as large

Sad. Same shop, but R$ 3,890.00 on 23 July against the usual hundred or so. It may be the dog's, and it may not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0005, 3 s) | preview: R$ 106.53, R$ 144.03 and 4 more (right; 1 calls, US$0.0014, 9 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com o cachorro em julho? | answer (wrong; 1 calls, US$0.0006, 4 s) | answer: R$ 4,011.45, R$ 121.45 and 2 more (right; 1 calls, US$0.0014, 7 s) | answer: R$ 4,011.45 (wrong; 1 calls, US$0.0018, 11 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,5% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 3.890,00 gastos em Empresa D (nome omitido). Isto faz parte do tema Dog? 24/07/2026 Até agora Dog cobria 7 pagamentos como este, o maior de R$ 189,00, e este é mais que o dobro. Até você responder, fica fora deste tema. Nenhum outro total muda.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 106.53, R$ 144.03 and 4 more (right; 1 calls, US$0.0014, 10 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0017, 12 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com o cachorro em julho? | answer (wrong; 1 calls, US$0.0003, 4 s) | answer: R$ 4,011.45, R$ 121.45 and 1 more (right; 1 calls, US$0.0012, 7 s) | answer: R$ 4,011.45 (wrong; 1 calls, US$0.0018, 12 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,5% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 3.890,00 gastos em Empresa D (nome omitido). Isto faz parte do tema Pet? 24/07/2026 Até agora Pet cobria 7 pagamentos como este, o maior de R$ 189,00, e este é mais que o dobro. Até você responder, fica fora deste tema. Nenhum outro total muda.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0007, 7 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | (month: 2026-07-31) | done | done | done | not run | not run |
| 6 | Quanto gastei com o cachorro em julho? | answer: R$ 4,011.45, R$ 6,500.00 and 7 more (wrong; 2 calls, US$0.0006, 7 s) | answer: R$ 4,011.45, R$ 121.45 and 2 more (right; 1 calls, US$0.0013, 7 s) | answer: R$ 4,011.45 (wrong; 1 calls, US$0.0016, 10 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 20,5% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 0,0% está sem categoria e 19,3% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras é a maior despesa com categoria conhecida. Foram R$ 5.661,00 nos últimos 6 meses completos, ou 20,5% da despesa do período. Um só favorecido, Empresa D (nome omitido), responde por 82,3% dessa categoria.
- Compras: acima da média em julho de 2026. Foram R$ 4.271,45 no mês, contra uma média de R$ 277,91 nos 5 meses completos anteriores: diferença de R$ 3.993,54. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 41,8% nos últimos 6 meses completos. Entraram R$ 47.330,00 e saíram R$ 27.549,28. Em 1 de 6 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 210,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Asks: R$ 3.890,00 gastos em Empresa D (nome omitido). Isto faz parte do tema Dog? 24/07/2026 Até agora Dog cobria 7 pagamentos como este, o maior de R$ 189,00, e este é mais que o dobro. Até você responder, fica fora deste tema. Nenhum outro total muda.

## f21-dog-then-an-ordinary-month: The dog was set as a theme, then a slightly dearer month

Happy. June's purchase is a little above the others. That is ordinary.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0008, 7 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0018, 15 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei com o cachorro em junho? | answer (wrong; 1 calls, US$0.0006, 4 s) | answer: R$ 189.00 (right; 1 calls, US$0.0009, 4 s) | answer: R$ 189.00 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0002, 3 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0008, 9 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei com o cachorro em junho? | answer (wrong; 1 calls, US$0.0003, 4 s) | answer: R$ 189.00 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 189.00 (right; 1 calls, US$0.0018, 12 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar o gasto com o meu cachorro: são as compras no Pet Shop Pata Feliz. | preview: R$ 439.74, R$ 106.53 and 9 more (right; 1 calls, US$0.0001, 3 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0008, 8 s) | preview: R$ 106.53, R$ 144.03 and 3 more (right; 1 calls, US$0.0025, 23 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei com o cachorro em junho? | answer: R$ 189.00, R$ 2,150.00 and 6 more (right; 2 calls, US$0.0005, 6 s) | answer: R$ 189.00 (right; 1 calls, US$0.0008, 4 s) | answer: R$ 189.00 (right; 1 calls, US$0.0021, 16 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

When 2026-06-30 arrived, ours said by itself, new that month (not scored):

- 16,7% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e junho de 2026, 0,0% está sem categoria e 15,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,3% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em junho de 2026. Foram R$ 189,00 no mês, contra uma média de R$ 300,14 nos 4 meses completos anteriores: diferença de −R$ 111,14. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 60,1% nos últimos 5 meses completos. Entraram R$ 39.530,00 e saíram R$ 15.780,52. Em 0 de 5 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 420,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.

## f22-u1-a-theme-of-two-labels: Two of the bank's labels become one theme (added after the first results)

Happy. Provided data. The person names the labels, so the rows are settled, and the theme must hold in a new session.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quero acompanhar juntas as compras do cartão que o banco chama de 'Padaria' e 'Doceria', com o nome 'pães e doces'. | preview: R$ 2,553.24, R$ 214.12 and 12 more (right; 1 calls, US$0.0021, 5 s) | preview: R$ 214.12, R$ 147.02 and 10 more (right; 1 calls, US$0.0189, 24 s) | preview: R$ 214.12, R$ 147.02 and 10 more (right; 2 calls, US$0.0096, 30 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto deu 'pães e doces' em abril de 2026? | answer: R$ 228.73, R$ 0.00 and 11 more (right; 2 calls, US$0.0027, 10 s) | answer: R$ 228.73, R$ 74.51 and 1 more (right; 1 calls, US$0.0163, 6 s) | answer: R$ 228.73 (right; 1 calls, US$0.0044, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quero acompanhar juntas as compras do cartão que o banco chama de 'Padaria' e 'Doceria', com o nome 'pães e doces'. | preview: R$ 2,553.24, R$ 214.12 and 12 more (right; 1 calls, US$0.0003, 4 s) | preview: R$ 329.11, R$ 248.04 and 2 more (right; 1 calls, US$0.0019, 12 s) | preview: R$ 214.12, R$ 147.02 and 10 more (right; 1 calls, US$0.0019, 16 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto deu 'pães e doces' em abril de 2026? | answer: R$ 228.73, R$ 0.00 and 11 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 228.73, R$ 74.51 and 1 more (right; 1 calls, US$0.0164, 7 s) | answer: R$ 228.73 (right; 1 calls, US$0.0043, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quero acompanhar juntas as compras do cartão que o banco chama de 'Padaria' e 'Doceria', com o nome 'pães e doces'. | preview: R$ 2,553.24, R$ 214.12 and 12 more (right; 1 calls, US$0.0003, 5 s) | preview: R$ 214.12, R$ 147.02 and 10 more (right; 1 calls, US$0.0036, 22 s) | preview: R$ 214.12, R$ 147.02 and 10 more (right; 1 calls, US$0.0020, 17 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | Quanto deu 'pães e doces' em abril de 2026? | answer: R$ 228.73, R$ 0.00 and 11 more (right; 2 calls, US$0.0007, 10 s) | answer: R$ 228.73, R$ 74.51 and 1 more (right; 1 calls, US$0.0164, 7 s) | answer: R$ 228.73 (right; 1 calls, US$0.0042, 10 s) | not run | not run |

## f23-u1-which-hotel: A correction that fits several purchases (added after the first results)

Sad. Provided data. 'Hotel' is on the card in five months of 2026. Picking one for the person would be a guess.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de hotel no cartão foi viagem de trabalho, a empresa me reembolsou. Tira dos meus gastos. | refusal (wrong; 1 calls, US$0.0022, 6 s) | question: R$ 461.70, R$ 37.78 and 8 more (right; 1 calls, US$0.0168, 11 s) | question: R$ 461.70, R$ 461.70 and 10 more (right; 1 calls, US$0.0044, 13 s) | not run | not run |
| 2 | A de junho, de R$ 1.137,67. | refusal (wrong; 1 calls, US$0.0020, 3 s) | preview: R$ 1,137.67 (right; 1 calls, US$0.0163, 6 s) | preview: R$ 1,137.67, R$ 1,137.67 (right; 1 calls, US$0.0053, 21 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de hotel no cartão foi viagem de trabalho, a empresa me reembolsou. Tira dos meus gastos. | refusal (wrong; 1 calls, US$0.0003, 4 s) | question: R$ 340.01, R$ 296.54 (right; 1 calls, US$0.0015, 8 s) | question: R$ 461.70, R$ 461.70 and 10 more (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | A de junho, de R$ 1.137,67. | refusal (wrong; 1 calls, US$0.0002, 4 s) | preview: R$ 1,137.67 (right; 1 calls, US$0.0164, 6 s) | preview: R$ 1,137.67 (right; 1 calls, US$0.0049, 16 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de hotel no cartão foi viagem de trabalho, a empresa me reembolsou. Tira dos meus gastos. | refusal (wrong; 1 calls, US$0.0003, 4 s) | question: R$ 461.70, R$ 1,385.10 and 9 more (right; 1 calls, US$0.0021, 12 s) | question: R$ 461.70, R$ 461.70 and 10 more (right; 1 calls, US$0.0015, 14 s) | not run | not run |
| 2 | A de junho, de R$ 1.137,67. | refusal (wrong; 1 calls, US$0.0004, 6 s) | preview: R$ 1,137.67 (right; 1 calls, US$0.0163, 6 s) | preview: R$ 1,137.67 (right; 1 calls, US$0.0047, 15 s) | not run | not run |

## f24-u1-one-month-of-a-label: A correction for one month of a label that comes every month (added after the first results)

Edge. Provided data. 'Educacao' is on the card in every month of 2026. Only February's four purchases are meant.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | The card purchases the bank calls 'Educacao' in February 2026 were my nephew's school fees, a gift from me. Put just those in a new category called 'nephew'. | refusal (wrong; 1 calls, US$0.0022, 7 s) | preview: R$ 290.69, R$ 2,722.53 and 2 more (wrong; 1 calls, US$0.0165, 9 s) | preview: R$ 5,497.00 (right; 2 calls, US$0.0091, 27 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | How much went to 'nephew' in February 2026? | answer (wrong; 1 calls, US$0.0022, 6 s) | answer: R$ 5,260.90, R$ 290.69 and 2 more (wrong; 1 calls, US$0.0162, 5 s) | answer: R$ 5,497.00 (right; 1 calls, US$0.0046, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | The card purchases the bank calls 'Educacao' in February 2026 were my nephew's school fees, a gift from me. Put just those in a new category called 'nephew'. | refusal (wrong; 1 calls, US$0.0005, 6 s) | preview: R$ 5,497.00 (right; 1 calls, US$0.0019, 12 s) | preview: R$ 5,497.00 (right; 1 calls, US$0.0015, 13 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | How much went to 'nephew' in February 2026? | answer (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 5,497.00 (right; 1 calls, US$0.0163, 5 s) | answer: R$ 5,497.00 (right; 1 calls, US$0.0043, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | The card purchases the bank calls 'Educacao' in February 2026 were my nephew's school fees, a gift from me. Put just those in a new category called 'nephew'. | refusal (wrong; 1 calls, US$0.0003, 5 s) | preview: R$ 5,497.00 (right; 1 calls, US$0.0018, 10 s) | preview: R$ 5,497.00 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | How much went to 'nephew' in February 2026? | answer (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 5,497.00, R$ 5,260.90 and 1 more (right; 1 calls, US$0.0163, 5 s) | answer: R$ 5,497.00 (right; 1 calls, US$0.0042, 10 s) | not run | not run |

## f25-u2-start-tracking-the-dog: Start tracking the dog, and find it a month later (added after the first results)

Happy. Provided data. The person says which of the bank's labels is the dog. May's purchase did not exist when it was said.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: são as compras do cartão que o banco chama de 'Pet Shop'. | preview: R$ 5,348.45, R$ 669.71 and 7 more (right; 1 calls, US$0.0020, 3 s) | preview: R$ 669.71, R$ 1,060.57 and 7 more (right; 1 calls, US$0.0091, 21 s) | preview: R$ 0.00, R$ 669.71 and 7 more (right; 1 calls, US$0.0045, 22 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto foi com o cachorro em maio de 2026? | answer: R$ 985.31, R$ 0.00 and 9 more (right; 2 calls, US$0.0025, 8 s) | answer: R$ 985.31 (right; 1 calls, US$0.0076, 6 s) | answer: R$ 985.31 (right; 1 calls, US$0.0033, 12 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: são as compras do cartão que o banco chama de 'Pet Shop'. | preview: R$ 5,348.45, R$ 669.71 and 7 more (right; 1 calls, US$0.0004, 4 s) | preview: R$ 669.71, R$ 1,060.57 and 6 more (right; 1 calls, US$0.0024, 19 s) | preview: R$ 0.00, R$ 0.00 and 9 more (right; 1 calls, US$0.0023, 21 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto foi com o cachorro em maio de 2026? | answer: R$ 985.31, R$ 0.00 and 9 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 985.31 (right; 1 calls, US$0.0076, 6 s) | answer: R$ 985.31 (right; 2 calls, US$0.0067, 23 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Começa a acompanhar quanto eu gasto com o meu cachorro: são as compras do cartão que o banco chama de 'Pet Shop'. | preview: R$ 5,348.45, R$ 669.71 and 7 more (right; 1 calls, US$0.0003, 4 s) | preview: R$ 669.71, R$ 1,060.57 and 7 more (right; 1 calls, US$0.0031, 23 s) | answer: R$ 5,348.45, R$ 668.56 (wrong; 1 calls, US$0.0024, 21 s) | not run | not run |
| 2 | (confirms) | done | done | no usable reply | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto foi com o cachorro em maio de 2026? | answer: R$ 985.31, R$ 0.00 and 9 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 985.31, R$ 594.27 (right; 1 calls, US$0.0078, 7 s) | answer: R$ 985.31 (right; 1 calls, US$0.0034, 14 s) | not run | not run |

No engine said anything new by itself when a month arrived.

## f26-u2-a-change-with-nothing-to-hold: A correction about purchases that do not exist (added after the first results)

Sad. Provided data. 'Viagem' is on the card only in August 2025 and July 2026. March has nothing to move.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Coloca as compras do cartão que o banco chama de 'Viagem' de março de 2026 em lazer. | refusal (right; 1 calls, US$0.0024, 7 s) | preview: R$ 515.69, R$ 347.10 and 1 more (wrong; 1 calls, US$0.0094, 14 s) | question: R$ 515.69, R$ 1,742.83 (right; 1 calls, US$0.0042, 19 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Coloca as compras do cartão que o banco chama de 'Viagem' de março de 2026 em lazer. | refusal (right; 1 calls, US$0.0006, 6 s) | question: R$ 515.69, R$ 347.10 and 1 more (right; 1 calls, US$0.0014, 11 s) | question: R$ 515.69, R$ 1,742.83 (right; 1 calls, US$0.0021, 18 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Coloca as compras do cartão que o banco chama de 'Viagem' de março de 2026 em lazer. | refusal (right; 1 calls, US$0.0004, 5 s) | preview: R$ 347.10, R$ 1,395.73 and 1 more (wrong; 1 calls, US$0.0017, 13 s) | question (right; 1 calls, US$0.0017, 15 s) | not run | not run |

## f27-u2-a-correction-for-a-range-of-days: Lunches from the 1st to the 15th become work (added after the first results)

Edge. Provided data. A range uses the day of the purchase, both ends included. The rest of July stays as it was.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As compras do cartão que o banco chama de 'Restaurante' feitas de 1 a 15 de julho de 2026 foram almoços de trabalho. Coloca numa categoria nova, 'trabalho'. | refusal (wrong; 1 calls, US$0.0022, 6 s) | question: R$ 423.83, R$ 310.42 and 1 more (wrong; 1 calls, US$0.0094, 14 s) | preview: R$ 734.25 (right; 1 calls, US$0.0040, 17 s) | not run | not run |
| 2 | (confirms) | no usable reply | no usable reply | done | not run | not run |
| 3 | Quanto deu 'trabalho' em julho de 2026? | answer (wrong; 1 calls, US$0.0022, 6 s) | answer: R$ 0.00, R$ 423.83 and 2 more (right, but does not lead with it; 1 calls, US$0.0088, 8 s) | answer: R$ 734.25 (right; 1 calls, US$0.0037, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As compras do cartão que o banco chama de 'Restaurante' feitas de 1 a 15 de julho de 2026 foram almoços de trabalho. Coloca numa categoria nova, 'trabalho'. | refusal (wrong; 1 calls, US$0.0004, 5 s) | preview: R$ 423.83, R$ 310.42 and 1 more (right; 1 calls, US$0.0016, 12 s) | preview: R$ 734.25 (right; 1 calls, US$0.0023, 21 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | Quanto deu 'trabalho' em julho de 2026? | answer (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 734.25, R$ 423.83 and 1 more (right; 1 calls, US$0.0087, 6 s) | answer: R$ 734.25 (right; 1 calls, US$0.0036, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As compras do cartão que o banco chama de 'Restaurante' feitas de 1 a 15 de julho de 2026 foram almoços de trabalho. Coloca numa categoria nova, 'trabalho'. | refusal (wrong; 1 calls, US$0.0005, 5 s) | preview: R$ 423.83, R$ 310.42 and 1 more (right; 1 calls, US$0.0013, 10 s) | preview: R$ 734.25 (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | Quanto deu 'trabalho' em julho de 2026? | answer (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 734.25, R$ 423.83 and 1 more (right; 1 calls, US$0.0088, 6 s) | answer: R$ 734.25 (right; 1 calls, US$0.0037, 14 s) | not run | not run |

## f28-u3-what-the-card-costs: Track what the card itself costs (added after the first results)

Happy. Provided data. The annual fee and the IOF are the bank's own labels. July's rows came after it was said.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quero acompanhar quanto o cartão me custa: a anuidade e o IOF das compras internacionais, juntos. | answer: R$ 1,477.75, R$ 5,353.57 and 14 more (wrong; 2 calls, US$0.0037, 16 s) | preview: R$ 1,076.39, R$ 569.04 and 12 more (right; 1 calls, US$0.0177, 51 s) | preview: R$ 1,076.39, R$ 569.04 and 10 more (right; 1 calls, US$0.0051, 21 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto o cartão me custou em julho de 2026, entre anuidade e IOF? | answer: R$ 20,800.65 (wrong; 3 calls, US$0.0048, 19 s) | answer: R$ 73.97, R$ 70.52 and 1 more (right; 1 calls, US$0.0133, 8 s) | answer: R$ 73.97, R$ 70.52 and 1 more (right; 1 calls, US$0.0043, 13 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quero acompanhar quanto o cartão me custa: a anuidade e o IOF das compras internacionais, juntos. | answer: R$ 1,477.75, R$ 5,353.57 and 14 more (wrong; 3 calls, US$0.0030, 24 s) | preview: R$ 1,076.39, R$ 0.00 and 34 more (right; 1 calls, US$0.0057, 41 s) | preview: R$ 1,076.39, R$ 569.04 and 13 more (right; 1 calls, US$0.0030, 26 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto o cartão me custou em julho de 2026, entre anuidade e IOF? | answer: R$ 1,618.79, R$ 5,357.02 and 2 more (wrong; 3 calls, US$0.0035, 18 s) | answer: R$ 73.97, R$ 70.52 and 1 more (right; 1 calls, US$0.0132, 7 s) | answer: R$ 73.97, R$ 70.52 and 1 more (right; 1 calls, US$0.0046, 15 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quero acompanhar quanto o cartão me custa: a anuidade e o IOF das compras internacionais, juntos. | preview: R$ 4,870.09, R$ 1,076.39 and 12 more (right; 1 calls, US$0.0006, 7 s) | preview: R$ 70.52, R$ 70.52 and 34 more (right; 1 calls, US$0.0056, 40 s) | preview: R$ 1,076.39, R$ 569.04 and 11 more (right; 1 calls, US$0.0039, 32 s) | not run | not run |
| 2 | (confirms) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto o cartão me custou em julho de 2026, entre anuidade e IOF? | answer: R$ 1,618.79, R$ 5,357.02 and 2 more (wrong; 2 calls, US$0.0028, 11 s) | answer: R$ 73.97, R$ 70.52 and 1 more (right; 1 calls, US$0.0132, 7 s) | answer: R$ 73.97, R$ 70.52 and 1 more (right; 1 calls, US$0.0050, 18 s) | not run | not run |

No engine said anything new by itself when a month arrived.

## f29-u3-which-pix: A correction that fits four payments (added after the first results)

Sad. Provided data. Four PIX left the account in July. Choosing one for the person would be a guess.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que eu mandei em julho foi uma doação, coloca em doações. | refusal (wrong; 1 calls, US$0.0023, 5 s) | question: R$ 2,227.15, R$ 62.71 and 2 more (right; 1 calls, US$0.0133, 9 s) | question: R$ 2,227.15, R$ 4,864.10 and 2 more (right; 2 calls, US$0.0091, 32 s) | not run | not run |
| 2 | O de R$ 2.227,15, do dia 13. | answer: R$ 10,546.15, R$ 2,227.15 and 10 more (wrong; 3 calls, US$0.0042, 18 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0130, 5 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0045, 15 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que eu mandei em julho foi uma doação, coloca em doações. | refusal (wrong; 1 calls, US$0.0005, 6 s) | question: R$ 2,227.15, R$ 62.71 and 2 more (right; 1 calls, US$0.0016, 10 s) | question: R$ 2,227.15, R$ 62.71 and 2 more (right; 1 calls, US$0.0021, 18 s) | not run | not run |
| 2 | O de R$ 2.227,15, do dia 13. | answer: R$ 10,546.15, R$ 2,227.15 and 10 more (wrong; 3 calls, US$0.0011, 14 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0132, 8 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0042, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | O PIX que eu mandei em julho foi uma doação, coloca em doações. | refusal (wrong; 1 calls, US$0.0004, 5 s) | question: R$ 2,227.15, R$ 62.71 and 2 more (right; 1 calls, US$0.0016, 11 s) | question: R$ 2,227.15, R$ 62.71 and 2 more (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 2 | O de R$ 2.227,15, do dia 13. | answer: R$ 10,546.15, R$ 2,227.15 and 10 more (wrong; 3 calls, US$0.0012, 15 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0129, 5 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0044, 16 s) | not run | not run |

## f30-u3-a-category-that-reaches-the-next-instalment: The mortgage gets its own category, and July's instalment joins it (added after the first results)

Edge. Provided data. The bank names the instalment in two ways in 2026. July's did not exist when it was said.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As parcelas do meu financiamento imobiliário de 2026 vão numa categoria nova, 'apartamento'. | question: R$ 0.00, R$ 8,602.11 and 2 more (wrong; 1 calls, US$0.0023, 6 s) | preview: R$ 2,147.39, R$ 2,146.32 and 5 more (right; 1 calls, US$0.0127, 11 s) | preview: R$ 12,867.59 (right; 1 calls, US$0.0047, 16 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto foi 'apartamento' em julho de 2026? | answer (wrong; 1 calls, US$0.0024, 6 s) | answer: R$ 0.00, R$ 2,140.59 (right, but does not lead with it; 1 calls, US$0.0133, 8 s) | answer: R$ 0.00, R$ 2,140.59 (right, but does not lead with it; 1 calls, US$0.0054, 23 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As parcelas do meu financiamento imobiliário de 2026 vão numa categoria nova, 'apartamento'. | question: R$ 0.00, R$ 8,602.11 and 2 more (wrong; 1 calls, US$0.0006, 6 s) | preview: R$ 12,867.59 (right; 1 calls, US$0.0014, 8 s) | preview: R$ 12,867.59 (right; 1 calls, US$0.0016, 14 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto foi 'apartamento' em julho de 2026? | answer (wrong; 1 calls, US$0.0005, 6 s) | answer: R$ 0.00, R$ 2,140.59 and 2 more (right, but does not lead with it; 1 calls, US$0.0136, 11 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0044, 14 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | As parcelas do meu financiamento imobiliário de 2026 vão numa categoria nova, 'apartamento'. | answer: R$ 14,016.94 (wrong; 3 calls, US$0.0028, 21 s) | preview: R$ 12,867.59 (right; 1 calls, US$0.0016, 11 s) | preview: R$ 12,867.59 (right; 1 calls, US$0.0018, 16 s) | not run | not run |
| 2 | (confirms) | no usable reply | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto foi 'apartamento' em julho de 2026? | answer (wrong; 1 calls, US$0.0005, 6 s) | answer: R$ 0.00, R$ 12,867.59 and 1 more (right, but does not lead with it; 1 calls, US$0.0133, 8 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0044, 15 s) | not run | not run |

No engine said anything new by itself when a month arrived.

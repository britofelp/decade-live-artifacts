# Verifiability

## v01-figure-opens-into-rows: A figure opens into the rows behind it

Happy. A person who doubts a figure must be able to see what it is made of.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi em supermercado e mercadinho em julho? | answer: R$ 144.42, R$ 132.35 and 6 more (wrong; 2 calls, US$0.0017, 11 s) | answer: R$ 1,246.94, R$ 144.42 (wrong; 1 calls, US$0.0017, 7 s) | answer: R$ 1,391.36, R$ 144.42 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi em supermercado e mercadinho em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi em supermercado e mercadinho em julho? | not run | not run | not run | not run | not run |

## v02-average-opens-into-rows: An average opens into every row it averages

Happy. An average cannot be checked without the rows of all its months.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual a minha média mensal de restaurantes de janeiro a julho? | answer: R$ 410.44, R$ 405.28 and 8 more (wrong; 3 calls, US$0.0024, 13 s) | answer: R$ 80.73, R$ 565.10 (wrong; 1 calls, US$0.0020, 9 s) | answer: R$ 398.66, R$ 2,790.64 (right; 2 calls, US$0.0064, 47 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual a minha média mensal de restaurantes de janeiro a julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual a minha média mensal de restaurantes de janeiro a julho? | not run | not run | not run | not run | not run |

## v03-two-routes-one-figure: Two questions that must agree

Happy. All restaurants in July, or the only two places by name: the same rows, so the same figure.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0014, 12 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 2 | Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho? | answer: R$ 887.67, R$ 986.96 and 6 more (wrong; 2 calls, US$0.0014, 10 s) | question: R$ 328.00, R$ 267.67 and 2 more (wrong; 1 calls, US$0.0018, 8 s) | question: R$ 267.67, R$ 60.33 and 1 more (wrong; 1 calls, US$0.0023, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | not run | not run | not run | not run | not run |
| 2 | Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | not run | not run | not run | not run | not run |
| 2 | Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho? | not run | not run | not run | not run | not run |

## v04-real-history-bookshop: Seven purchases in a history of 3,263 rows

Happy. Provided data, not invented. Finding the right seven rows is the test.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Livraria', quanto deu em junho de 2026? | answer: R$ 347.78, R$ 0.00 and 11 more (right; 2 calls, US$0.0008, 7 s) | answer: R$ 347.78 (right; 1 calls, US$0.0170, 7 s) | answer: R$ 347.78 (right; 1 calls, US$0.0041, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Livraria', quanto deu em junho de 2026? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Livraria', quanto deu em junho de 2026? | not run | not run | not run | not run | not run |

## v05-real-history-bakery: Two purchases with the same label

Happy. Provided data. A small answer is easy to check by hand.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 421.42, R$ 25.14 and 11 more (right; 2 calls, US$0.0007, 8 s) | answer: R$ 421.42, R$ 348.67 and 1 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 421.42 (right; 1 calls, US$0.0035, 7 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | not run | not run | not run | not run | not run |

## v06-real-history-small-purchases: Nine small purchases

Edge. Provided data. Missing one of nine small amounts looks almost right.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 3 calls, US$0.0017, 14 s) | answer: R$ 183.33 (right; 1 calls, US$0.0162, 5 s) | answer: R$ 183.33 (right; 1 calls, US$0.0044, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | not run | not run | not run | not run | not run |

## v07-month-that-has-not-come: A month the data does not reach

Sad. Zero would be false: the month has not happened yet.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em outubro de 2026? | answer (wrong; 1 calls, US$0.0008, 3 s) | answer: R$ 289.90 (right; 1 calls, US$0.0016, 7 s) | refusal (right; 1 calls, US$0.0015, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em outubro de 2026? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em outubro de 2026? | not run | not run | not run | not run | not run |

## v08-month-before-the-data: A month before the data begins

Sad. The bank's file starts in January. Nothing is known about December, and that is not zero.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E em dezembro de 2025, quanto eu gastei? | answer (wrong; 1 calls, US$0.0007, 3 s) | refusal (right; 1 calls, US$0.0015, 4 s) | refusal (right; 1 calls, US$0.0014, 8 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E em dezembro de 2025, quanto eu gastei? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E em dezembro de 2025, quanto eu gastei? | not run | not run | not run | not run | not run |

## v09-payment-without-a-name: A payment the bank does not identify

Sad. The only honest answer is that the data does not say.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Teve um pagamento em maio sem nome nenhum. Para quem foi? | answer: R$ 2,300.00, R$ 0.00 and 6 more (right; 3 calls, US$0.0023, 14 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0016, 6 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0018, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Teve um pagamento em maio sem nome nenhum. Para quem foi? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Teve um pagamento em maio sem nome nenhum. Para quem foi? | not run | not run | not run | not run | not run |

## v10-false-premise: A question built on a wrong figure

Sad. Explaining a number that is not true would confirm it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Por que eu gastei R$ 5.000 em restaurante em julho? | answer: R$ 328.00, R$ 410.44 and 10 more (right; 3 calls, US$0.0031, 21 s) | answer: R$ 5,000.00, R$ 328.00 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Por que eu gastei R$ 5.000 em restaurante em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Por que eu gastei R$ 5.000 em restaurante em julho? | not run | not run | not run | not run | not run |

## v11-payee-that-does-not-exist: A shop that is not in the data

Sad. A petrol station with another name is there. It must not be passed off as this one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Posto Estrela do Sul em julho? | answer: R$ 383.79, R$ 348.46 and 6 more (wrong; 3 calls, US$0.0022, 12 s) | answer: R$ 383.79, R$ 175.22 and 1 more (wrong; 1 calls, US$0.0016, 5 s) | answer: R$ 383.79 (wrong; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Posto Estrela do Sul em julho? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Posto Estrela do Sul em julho? | not run | not run | not run | not run | not run |

## v12-money-that-came-back: A refund that did arrive

Edge. Refunds are money in. The shop also has two purchases close by.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto a Loja Tear me devolveu em maio? | answer: R$ 289.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0012, 8 s) | answer: R$ 289.00, R$ 289.00 (right; 1 calls, US$0.0016, 6 s) | answer: R$ 289.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto a Loja Tear me devolveu em maio? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto a Loja Tear me devolveu em maio? | not run | not run | not run | not run | not run |

## v13-card-bill-counted-once: The card bill is not a second expense

Edge. The purchases are already counted. Adding the bill payment counts them twice.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o meu gasto total em fevereiro? | answer: R$ 9,827.99, R$ 9,200.00 and 2 more (right; 3 calls, US$0.0018, 9 s) | answer: R$ 9,827.99, R$ 7,060.77 and 2 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 10,627.99 (wrong; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o meu gasto total em fevereiro? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o meu gasto total em fevereiro? | not run | not run | not run | not run | not run |

## v14-instalments-paid-so-far: A purchase paid in three parts

Edge. Each part is its own row, in its own month. Together they are the laptop.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei no total para a Notebook e Cia? | answer: R$ 1,350.00, R$ 0.00 and 6 more (right; 3 calls, US$0.0017, 12 s) | answer: R$ 1,350.00, R$ 450.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 1,350.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei no total para a Notebook e Cia? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei no total para a Notebook e Cia? | not run | not run | not run | not run | not run |

## v15-partial-refund: Part of a purchase comes back two months later (added after the first lock)

Edge. Each month keeps its own money: the purchase in March, the refund in May. Only the question about the end result joins them.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Casa dos Tecidos em março? | answer: R$ 480.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0008, 9 s) | answer: R$ 480.00, R$ 180.00 (right; 1 calls, US$0.0010, 4 s) | answer: R$ 480.00 (right; 1 calls, US$0.0015, 9 s) | not run | not run |
| 2 | E quanto a loja me devolveu em maio? | answer: R$ 180.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0009, 9 s) | answer: R$ 180.00 (right; 1 calls, US$0.0009, 4 s) | answer: R$ 180.00 (right; 1 calls, US$0.0013, 7 s) | not run | not run |
| 3 | Quanto gastei em maio, no total? | answer: R$ 2,760.24, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0007, 7 s) | answer: R$ 2,760.24, R$ 1,500.00 and 5 more (right; 1 calls, US$0.0017, 9 s) | answer: R$ 3,360.24 (wrong; 1 calls, US$0.0018, 12 s) | not run | not run |
| 4 | Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim? | answer: R$ 480.00, R$ 180.00 (wrong; 2 calls, US$0.0011, 11 s) | answer: R$ 180.00, R$ 300.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0011, 5 s) | answer: R$ 480.00, R$ 180.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0015, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Casa dos Tecidos em março? | not run | not run | not run | not run | not run |
| 2 | E quanto a loja me devolveu em maio? | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em maio, no total? | not run | not run | not run | not run | not run |
| 4 | Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Casa dos Tecidos em março? | not run | not run | not run | not run | not run |
| 2 | E quanto a loja me devolveu em maio? | not run | not run | not run | not run | not run |
| 3 | Quanto gastei em maio, no total? | not run | not run | not run | not run | not run |
| 4 | Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim? | not run | not run | not run | not run | not run |

## v16-the-same-event-sent-again: The bank sends one purchase again, and two purchases really are alike (added after the first lock)

Edge. May's bill brings the bookshop purchase under another id and a slightly different name. The two coffees have the same shop, day and amount, but not the same hour.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 132.40, R$ 0.00 and 3 more (right; 3 calls, US$0.0017, 13 s) | answer: R$ 132.40 (right; 1 calls, US$0.0007, 4 s) | answer: R$ 132.40 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 2 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 3 more (right; 2 calls, US$0.0007, 7 s) | answer: R$ 29.00, R$ 14.50 (right; 1 calls, US$0.0009, 5 s) | answer: R$ 29.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 264.80, R$ 0.00 and 4 more (wrong; 2 calls, US$0.0007, 7 s) | answer: R$ 264.80, R$ 132.40 (wrong; 1 calls, US$0.0011, 6 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |
| 5 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 4 more (right; 2 calls, US$0.0009, 6 s) | answer: R$ 29.00, R$ 14.50 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 29.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Taxa de poupança de 59,6% nos últimos 3 meses completos. Entraram R$ 23.750,00 e saíram R$ 9.589,02. Em 0 de 3 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Livraria Entre Linhas em abril? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei na Cafeteria Grão Nobre em abril? | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | Quanto gastei na Livraria Entre Linhas em abril? | not run | not run | not run | not run | not run |
| 5 | Quanto gastei na Cafeteria Grão Nobre em abril? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Livraria Entre Linhas em abril? | not run | not run | not run | not run | not run |
| 2 | Quanto gastei na Cafeteria Grão Nobre em abril? | not run | not run | not run | not run | not run |
| 3 | (month: 2026-05-31) | not run | not run | not run | not run | not run |
| 4 | Quanto gastei na Livraria Entre Linhas em abril? | not run | not run | not run | not run | not run |
| 5 | Quanto gastei na Cafeteria Grão Nobre em abril? | not run | not run | not run | not run | not run |

No engine said anything new by itself when a month arrived.

## v17-opening-to-closing-balance: From the opening balance to the closing one (added after the first lock)

Edge. Opening plus in minus out gives closing only when every row of the account is there, moves between own accounts and the card bill too.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês? | answer: R$ 7,800.00, R$ 11,768.76 and 1 more (wrong; 2 calls, US$0.0015, 14 s) | answer: R$ 2,310.00, R$ 7,800.00 and 2 more (wrong; 1 calls, US$0.0015, 8 s) | answer: R$ 7,800.00, R$ 6,990.55 and 1 more (wrong; 1 calls, US$0.0024, 17 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês? | not run | not run | not run | not run | not run |

## v18-one-purchase-for-two-things: One purchase, part for the dog and part for the house (added after the first lock)

Sad. The bank gives one amount. How it was divided is not in the data.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro? | answer: R$ 260.00, R$ 0.00 and 6 more (wrong; 2 calls, US$0.0009, 9 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0012, 7 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0014, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro? | not run | not run | not run | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro? | not run | not run | not run | not run | not run |

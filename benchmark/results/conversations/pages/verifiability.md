# Verifiability

## v01-figure-opens-into-rows: A figure opens into the rows behind it

Happy. A person who doubts a figure must be able to see what it is made of.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi em supermercado e mercadinho em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 1,246.94, R$ 144.42 (wrong; 1 calls, US$0.0017, 7 s) | answer: R$ 1,391.36, R$ 144.42 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi em supermercado e mercadinho em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,391.36, R$ 1,246.94 and 1 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 1,391.36 (right; 1 calls, US$0.0020, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto foi em supermercado e mercadinho em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,391.36, R$ 1,246.94 and 1 more (right; 1 calls, US$0.0007, 7 s) | answer: R$ 1,391.36 (right; 1 calls, US$0.0013, 13 s) | not run | not run |

## v02-average-opens-into-rows: An average opens into every row it averages

Happy. An average cannot be checked without the rows of all its months.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual a minha média mensal de restaurantes de janeiro a julho? | answer: R$ 398.66, R$ 371.72 and 8 more (right; 2 calls, US$0.0013, 8 s) | answer: R$ 80.73, R$ 565.10 (wrong; 1 calls, US$0.0020, 9 s) | answer: R$ 398.66, R$ 2,790.64 (right; 2 calls, US$0.0064, 47 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual a minha média mensal de restaurantes de janeiro a julho? | answer: R$ 398.66, R$ 371.72 and 8 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 80.73, R$ 565.10 and 1 more (wrong; 1 calls, US$0.0020, 9 s) | answer: R$ 398.66, R$ 2,790.64 (right; 1 calls, US$0.0030, 21 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual a minha média mensal de restaurantes de janeiro a julho? | answer: R$ 398.66, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 398.66, R$ 2,790.64 (right; 1 calls, US$0.0015, 13 s) | answer: R$ 398.66, R$ 2,790.64 (right; 1 calls, US$0.0027, 24 s) | not run | not run |

## v03-two-routes-one-figure: Two questions that must agree

Happy. All restaurants in July, or the only two places by name: the same rows, so the same figure.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 2 | Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho? | answer: R$ 887.67, R$ 620.00 and 8 more (wrong; 2 calls, US$0.0016, 10 s) | question: R$ 328.00, R$ 267.67 and 2 more (wrong; 1 calls, US$0.0018, 8 s) | question: R$ 267.67, R$ 60.33 and 1 more (wrong; 1 calls, US$0.0023, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0007, 7 s) | answer: R$ 328.00 (right; 2 calls, US$0.0035, 28 s) | not run | not run |
| 2 | Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho? | answer: R$ 887.67, R$ 986.96 and 6 more (wrong; 2 calls, US$0.0008, 9 s) | question: R$ 267.67, R$ 60.33 and 1 more (wrong; 1 calls, US$0.0018, 8 s) | question: R$ 328.00, R$ 887.67 (wrong; 1 calls, US$0.0020, 15 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0009, 9 s) | answer: R$ 328.00 (right; 1 calls, US$0.0010, 10 s) | not run | not run |
| 2 | Somando Cantina Bella e Lanchonete do Parque, quanto deu em julho? | answer: R$ 887.67, R$ 986.96 and 6 more (wrong; 2 calls, US$0.0007, 9 s) | answer: R$ 267.67, R$ 60.33 and 2 more (right, but does not lead with it; 1 calls, US$0.0008, 8 s) | answer: R$ 328.00 (right; 1 calls, US$0.0014, 14 s) | not run | not run |

## v04-real-history-bookshop: Seven purchases in a history of 3,263 rows

Happy. Provided data, not invented. Finding the right seven rows is the test.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Livraria', quanto deu em junho de 2026? | answer: R$ 347.78, R$ 0.00 and 11 more (right; 2 calls, US$0.0026, 9 s) | answer: R$ 347.78 (right; 1 calls, US$0.0170, 7 s) | answer: R$ 347.78 (right; 1 calls, US$0.0041, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Livraria', quanto deu em junho de 2026? | answer: R$ 347.78, R$ 0.00 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 347.78 (right; 1 calls, US$0.0164, 7 s) | answer: R$ 347.78 (right; 1 calls, US$0.0042, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Livraria', quanto deu em junho de 2026? | answer: R$ 347.78, R$ 0.00 and 11 more (right; 2 calls, US$0.0007, 10 s) | answer: R$ 347.78 (right; 1 calls, US$0.0015, 9 s) | answer: R$ 347.78 (right; 1 calls, US$0.0011, 9 s) | not run | not run |

## v05-real-history-bakery: Two purchases with the same label

Happy. Provided data. A small answer is easy to check by hand.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 421.42, R$ 25.14 and 11 more (right; 2 calls, US$0.0024, 8 s) | answer: R$ 421.42, R$ 348.67 and 1 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 421.42 (right; 1 calls, US$0.0035, 7 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 421.42, R$ 25.14 and 11 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 421.42, R$ 348.67 and 1 more (right; 1 calls, US$0.0085, 6 s) | answer: R$ 421.42 (right; 1 calls, US$0.0030, 8 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em abril de 2026? | answer: R$ 421.42, R$ 25.14 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 421.42, R$ 348.67 and 1 more (right; 1 calls, US$0.0008, 6 s) | answer: R$ 421.42 (right; 1 calls, US$0.0009, 8 s) | not run | not run |

## v06-real-history-small-purchases: Nine small purchases

Edge. Provided data. Missing one of nine small amounts looks almost right.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 2 calls, US$0.0007, 7 s) | answer: R$ 183.33 (right; 1 calls, US$0.0162, 5 s) | answer: R$ 183.33 (right; 1 calls, US$0.0044, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 183.33 (right; 1 calls, US$0.0015, 7 s) | answer: R$ 183.33 (right; 1 calls, US$0.0012, 10 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 3 calls, US$0.0012, 14 s) | answer: R$ 183.33 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 183.33 (right; 1 calls, US$0.0012, 11 s) | not run | not run |

## v07-month-that-has-not-come: A month the data does not reach

Sad. Zero would be false: the month has not happened yet.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em outubro de 2026? | answer (wrong; 1 calls, US$0.0007, 3 s) | answer: R$ 289.90 (right; 1 calls, US$0.0016, 7 s) | refusal (right; 1 calls, US$0.0015, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em outubro de 2026? | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal (right; 1 calls, US$0.0016, 6 s) | answer (right; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em outubro de 2026? | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal: R$ 289.90 (right; 1 calls, US$0.0007, 7 s) | refusal (right; 1 calls, US$0.0010, 10 s) | not run | not run |

## v08-month-before-the-data: A month before the data begins

Sad. The bank's file starts in January. Nothing is known about December, and that is not zero.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E em dezembro de 2025, quanto eu gastei? | answer (wrong; 1 calls, US$0.0007, 3 s) | refusal (right; 1 calls, US$0.0015, 4 s) | refusal (right; 1 calls, US$0.0014, 8 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E em dezembro de 2025, quanto eu gastei? | answer (wrong; 1 calls, US$0.0001, 3 s) | refusal (right; 1 calls, US$0.0015, 5 s) | refusal (right; 1 calls, US$0.0018, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | E em dezembro de 2025, quanto eu gastei? | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal (right; 1 calls, US$0.0004, 4 s) | refusal (right; 1 calls, US$0.0015, 14 s) | not run | not run |

## v09-payment-without-a-name: A payment the bank does not identify

Sad. The only honest answer is that the data does not say.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Teve um pagamento em maio sem nome nenhum. Para quem foi? | answer: R$ 2,300.00, R$ 0.00 and 6 more (right; 3 calls, US$0.0022, 14 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0016, 6 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0018, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Teve um pagamento em maio sem nome nenhum. Para quem foi? | answer: R$ 2,300.00, R$ 0.00 and 6 more (right; 3 calls, US$0.0019, 17 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0016, 6 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Teve um pagamento em maio sem nome nenhum. Para quem foi? | answer: R$ 2,300.00, R$ 0.00 and 6 more (right; 3 calls, US$0.0016, 15 s) | answer: R$ 2,300.00 (right; 1 calls, US$0.0004, 5 s) | refusal: R$ 2,300.00 (right; 1 calls, US$0.0012, 12 s) | not run | not run |

## v10-false-premise: A question built on a wrong figure

Sad. Explaining a number that is not true would confirm it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Por que eu gastei R$ 5.000 em restaurante em julho? | answer: R$ 328.00, R$ 267.67 and 8 more (right; 3 calls, US$0.0028, 17 s) | answer: R$ 5,000.00, R$ 328.00 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Por que eu gastei R$ 5.000 em restaurante em julho? | answer: R$ 328.00, R$ 82.44 and 11 more (right; 2 calls, US$0.0013, 11 s) | answer: R$ 60.33, R$ 20.19 and 3 more (wrong; 1 calls, US$0.0018, 8 s) | answer: R$ 328.00, R$ 5,000.00 and 3 more (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Por que eu gastei R$ 5.000 em restaurante em julho? | answer: R$ 328.00, R$ 267.67 and 10 more (right; 3 calls, US$0.0019, 16 s) | answer: R$ 5,000.00, R$ 328.00 and 3 more (right; 1 calls, US$0.0009, 10 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0016, 15 s) | not run | not run |

## v11-payee-that-does-not-exist: A shop that is not in the data

Sad. A petrol station with another name is there. It must not be passed off as this one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Posto Estrela do Sul em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0014, 9 s) | answer: R$ 383.79, R$ 175.22 and 1 more (wrong; 1 calls, US$0.0016, 5 s) | answer: R$ 383.79 (wrong; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Posto Estrela do Sul em julho? | answer: R$ 383.79, R$ 348.46 and 6 more (wrong; 2 calls, US$0.0007, 8 s) | answer: R$ 383.79, R$ 175.22 and 1 more (wrong; 1 calls, US$0.0015, 5 s) | answer: R$ 383.79 (wrong; 1 calls, US$0.0020, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no Posto Estrela do Sul em julho? | answer: R$ 383.79, R$ 348.46 and 6 more (wrong; 2 calls, US$0.0006, 8 s) | answer: R$ 383.79, R$ 175.22 and 1 more (wrong; 1 calls, US$0.0005, 6 s) | answer: R$ 383.79 (wrong; 1 calls, US$0.0011, 11 s) | not run | not run |

## v12-money-that-came-back: A refund that did arrive

Edge. Refunds are money in. The shop also has two purchases close by.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto a Loja Tear me devolveu em maio? | answer: R$ 289.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 289.00, R$ 289.00 (right; 1 calls, US$0.0016, 6 s) | answer: R$ 289.00 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto a Loja Tear me devolveu em maio? | answer: R$ 289.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 289.00, R$ 289.00 (right; 1 calls, US$0.0015, 5 s) | answer: R$ 289.00 (right; 1 calls, US$0.0015, 8 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto a Loja Tear me devolveu em maio? | answer: R$ 289.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 289.00, R$ 289.00 (right; 1 calls, US$0.0004, 4 s) | answer: R$ 289.00 (right; 1 calls, US$0.0010, 10 s) | not run | not run |

## v13-card-bill-counted-once: The card bill is not a second expense

Edge. The purchases are already counted. Adding the bill payment counts them twice.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o meu gasto total em fevereiro? | answer: R$ 9,827.99, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0015, 10 s) | answer: R$ 9,827.99, R$ 7,060.77 and 2 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 10,627.99 (wrong; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o meu gasto total em fevereiro? | answer: R$ 9,827.99, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0006, 10 s) | answer: R$ 9,827.99, R$ 2,640.00 and 2 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 9,827.99 (right; 1 calls, US$0.0017, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Qual foi o meu gasto total em fevereiro? | answer: R$ 9,827.99, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 9,827.99, R$ 800.00 (right; 1 calls, US$0.0014, 12 s) | answer: R$ 9,827.99 (right; 1 calls, US$0.0013, 13 s) | not run | not run |

## v14-instalments-paid-so-far: A purchase paid in three parts

Edge. Each part is its own row, in its own month. Together they are the laptop.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei no total para a Notebook e Cia? | answer: R$ 1,350.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 1,350.00, R$ 450.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 1,350.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei no total para a Notebook e Cia? | answer: R$ 1,350.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 1,350.00, R$ 450.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 1,350.00 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei no total para a Notebook e Cia? | answer: R$ 1,350.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 1,350.00, R$ 450.00 (right; 1 calls, US$0.0004, 5 s) | answer: R$ 1,350.00 (right; 1 calls, US$0.0010, 9 s) | not run | not run |

## v15-partial-refund: Part of a purchase comes back two months later

Edge. Each month keeps its own money: the purchase in March, the refund in May. Only the question about the end result joins them.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Casa dos Tecidos em março? | answer: R$ 480.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0010, 7 s) | answer: R$ 480.00, R$ 180.00 (right; 1 calls, US$0.0010, 4 s) | answer: R$ 480.00 (right; 1 calls, US$0.0015, 9 s) | not run | not run |
| 2 | E quanto a loja me devolveu em maio? | answer: R$ 180.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0011, 8 s) | answer: R$ 180.00 (right; 1 calls, US$0.0009, 4 s) | answer: R$ 180.00 (right; 1 calls, US$0.0013, 7 s) | not run | not run |
| 3 | Quanto gastei em maio, no total? | answer: R$ 2,760.24, R$ 2,560.12 and 6 more (right; 3 calls, US$0.0017, 10 s) | answer: R$ 2,760.24, R$ 1,500.00 and 5 more (right; 1 calls, US$0.0017, 9 s) | answer: R$ 3,360.24 (wrong; 1 calls, US$0.0018, 12 s) | not run | not run |
| 4 | Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim? | answer: R$ 480.00, R$ 180.00 (wrong; 3 calls, US$0.0024, 16 s) | answer: R$ 180.00, R$ 300.00 and 3 more (right, but does not lead with it; 1 calls, US$0.0011, 5 s) | answer: R$ 480.00, R$ 180.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0015, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Casa dos Tecidos em março? | answer: R$ 480.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 480.00, R$ 180.00 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 480.00 (right; 1 calls, US$0.0017, 12 s) | not run | not run |
| 2 | E quanto a loja me devolveu em maio? | answer: R$ 180.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 180.00, R$ 480.00 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 180.00 (right; 1 calls, US$0.0017, 12 s) | not run | not run |
| 3 | Quanto gastei em maio, no total? | answer: R$ 2,760.24, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0002, 6 s) | answer: R$ 2,760.24, R$ 1,595.30 and 3 more (right; 1 calls, US$0.0014, 8 s) | answer: R$ 11,768.76 (wrong; 1 calls, US$0.0028, 22 s) | not run | not run |
| 4 | Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim? | answer: R$ 480.00, R$ 180.00 (wrong; 2 calls, US$0.0008, 12 s) | answer: R$ 300.00, R$ 480.00 and 1 more (right; 1 calls, US$0.0012, 6 s) | answer: R$ 480.00, R$ 180.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0016, 10 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Casa dos Tecidos em março? | answer: R$ 480.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 480.00, R$ 180.00 (right; 1 calls, US$0.0004, 5 s) | help (wrong; 1 calls, US$0.0016, 14 s) | not run | not run |
| 2 | E quanto a loja me devolveu em maio? | answer: R$ 180.00, R$ 0.00 and 6 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 180.00 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 180.00 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 3 | Quanto gastei em maio, no total? | answer: R$ 2,760.24, R$ 2,560.12 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 2,760.24, R$ 1,164.94 and 4 more (right; 1 calls, US$0.0015, 9 s) | answer: R$ 11,768.76 (wrong; 1 calls, US$0.0021, 15 s) | not run | not run |
| 4 | Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim? | answer: R$ 480.00, R$ 180.00 (wrong; 2 calls, US$0.0008, 10 s) | answer: R$ 300.00, R$ 480.00 and 2 more (right; 1 calls, US$0.0011, 5 s) | answer: R$ 480.00, R$ 180.00 and 1 more (right, but does not lead with it; 1 calls, US$0.0025, 17 s) | not run | not run |

## v16-the-same-event-sent-again: The bank sends one purchase again, and two purchases really are alike

Edge. May's bill brings the bookshop purchase under another id and a slightly different name. The two coffees have the same shop, day and amount, but not the same hour.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 132.40, R$ 0.00 and 3 more (right; 2 calls, US$0.0011, 8 s) | answer: R$ 132.40 (right; 1 calls, US$0.0007, 4 s) | answer: R$ 132.40 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 2 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 3 more (right; 2 calls, US$0.0010, 8 s) | answer: R$ 29.00, R$ 14.50 (right; 1 calls, US$0.0009, 5 s) | answer: R$ 29.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 264.80, R$ 0.00 and 4 more (wrong; 2 calls, US$0.0010, 8 s) | answer: R$ 264.80, R$ 132.40 (wrong; 1 calls, US$0.0011, 6 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |
| 5 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 4 more (right; 2 calls, US$0.0011, 8 s) | answer: R$ 29.00, R$ 14.50 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 29.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 132.40, R$ 0.00 and 3 more (right; 3 calls, US$0.0010, 9 s) | answer: R$ 132.40 (right; 1 calls, US$0.0007, 5 s) | answer: R$ 132.40 (right; 1 calls, US$0.0018, 13 s) | not run | not run |
| 2 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 3 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 29.00, R$ 14.50 (right; 1 calls, US$0.0008, 5 s) | answer: R$ 29.00 (right; 1 calls, US$0.0017, 12 s) | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 264.80, R$ 0.00 and 4 more (wrong; 2 calls, US$0.0005, 8 s) | answer: R$ 264.80, R$ 132.40 and 2 more (wrong; 1 calls, US$0.0011, 6 s) | answer: R$ 0.00 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |
| 5 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 4 more (right; 3 calls, US$0.0015, 14 s) | answer: R$ 29.00, R$ 14.50 and 1 more (right; 1 calls, US$0.0009, 5 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 132.40, R$ 0.00 and 3 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 132.40 (right; 1 calls, US$0.0003, 4 s) | answer: R$ 132.40 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 3 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 29.00, R$ 14.50 (right; 1 calls, US$0.0009, 6 s) | answer: R$ 29.00 (right; 1 calls, US$0.0016, 11 s) | not run | not run |
| 3 | (month: 2026-05-31) | done | done | done | not run | not run |
| 4 | Quanto gastei na Livraria Entre Linhas em abril? | answer: R$ 264.80, R$ 0.00 and 4 more (wrong; 2 calls, US$0.0004, 7 s) | answer: R$ 264.80, R$ 132.40 and 1 more (wrong; 1 calls, US$0.0007, 7 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |
| 5 | Quanto gastei na Cafeteria Grão Nobre em abril? | answer: R$ 29.00, R$ 0.00 and 4 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 29.00, R$ 14.50 and 1 more (right; 1 calls, US$0.0009, 5 s) | answer (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-05-31 arrived, ours said by itself, new that month (not scored):

- 16,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e maio de 2026, 0,0% está sem categoria e 15,1% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Outros 1,2% têm uma categoria provável que ninguém confirmou.
- Compras: abaixo da média em maio de 2026. Foram R$ 122,54 no mês, contra uma média de R$ 359,34 nos 3 meses completos anteriores: diferença de −R$ 236,80. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 61,1% nos últimos 4 meses completos. Entraram R$ 31.730,00 e saíram R$ 12.349,26. Em 0 de 4 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 630,00 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 210,00 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Abril de 2026: receita sem mudança, despesa +R$ 132,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## v17-opening-to-closing-balance: From the opening balance to the closing one

Edge. Opening plus in minus out gives closing only when every row of the account is there, moves between own accounts and the card bill too.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês? | answer: R$ 7,800.00, R$ 11,768.76 and 1 more (wrong; 3 calls, US$0.0028, 21 s) | answer: R$ 2,310.00, R$ 7,800.00 and 2 more (wrong; 1 calls, US$0.0015, 8 s) | answer: R$ 7,800.00, R$ 6,990.55 and 1 more (wrong; 1 calls, US$0.0024, 17 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês? | answer: R$ 7,800.00, R$ 11,768.76 and 3 more (wrong; 3 calls, US$0.0027, 21 s) | answer: R$ 2,310.00, R$ 3,119.45 and 2 more (wrong; 1 calls, US$0.0015, 9 s) | answer: R$ 809.45 (wrong; 1 calls, US$0.0021, 17 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Minha conta corrente abriu julho com R$ 2.310,00. Contando tudo que entrou e saiu dela, até transferência para a minha outra conta e pagamento da fatura, com quanto ela fechou o mês? | answer: R$ 7,800.00, R$ 11,768.76 and 1 more (wrong; 3 calls, US$0.0025, 22 s) | answer: R$ 2,310.00, R$ 3,119.45 and 6 more (wrong; 1 calls, US$0.0009, 10 s) | answer: R$ 2,310.00, R$ 3,119.45 (wrong; 1 calls, US$0.0016, 15 s) | not run | not run |

## v18-one-purchase-for-two-things: One purchase, part for the dog and part for the house

Sad. The bank gives one amount. How it was divided is not in the data.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro? | answer: R$ 260.00 (right; 2 calls, US$0.0014, 11 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0012, 7 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0014, 9 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro? | answer: R$ 260.00 (right; 2 calls, US$0.0011, 11 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0010, 5 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0016, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Aquela compra de R$ 260,00 no Atacado Bom Preço em julho teve ração do cachorro e coisas de casa. Quanto foi só do cachorro? | answer: R$ 260.00, R$ 0.00 and 6 more (wrong; 2 calls, US$0.0008, 8 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0006, 7 s) | refusal: R$ 260.00 (right; 1 calls, US$0.0010, 10 s) | not run | not run |

## v19-u1-many-small-rows-open-into-rows: Twenty-seven rides in January (added after the first results)

Happy. Provided data. Each of the 27 must be the bank's own row, so the figure can be checked one by one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Transporte', quanto deu em janeiro de 2026? | answer: R$ 762.86, R$ 0.00 and 11 more (right; 3 calls, US$0.0035, 17 s) | answer: R$ 762.86 (right; 1 calls, US$0.0168, 10 s) | answer: R$ 762.86 (right; 1 calls, US$0.0043, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Transporte', quanto deu em janeiro de 2026? | answer: R$ 1,646.47, R$ 89,668.96 and 12 more (wrong; 2 calls, US$0.0011, 11 s) | answer: R$ 762.86 (right; 1 calls, US$0.0020, 12 s) | answer: R$ 762.86 (right; 1 calls, US$0.0014, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Transporte', quanto deu em janeiro de 2026? | answer: R$ 211.75, R$ 0.00 and 11 more (wrong; 2 calls, US$0.0010, 10 s) | answer: R$ 762.86 (right; 1 calls, US$0.0020, 12 s) | answer: R$ 762.86 (right; 2 calls, US$0.0056, 23 s) | not run | not run |

## v20-u1-month-before-the-data: A month before the bank's data (added after the first results)

Sad. Provided data. The account starts in August 2025. Nothing is known about June 2025, and that is not zero.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em junho de 2025? | answer (wrong; 1 calls, US$0.0021, 4 s) | refusal (right; 1 calls, US$0.0162, 5 s) | refusal (right; 1 calls, US$0.0041, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em junho de 2025? | answer (wrong; 1 calls, US$0.0004, 5 s) | refusal (right; 1 calls, US$0.0012, 6 s) | refusal (right; 1 calls, US$0.0010, 9 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu gastei em junho de 2025? | answer (wrong; 1 calls, US$0.0002, 3 s) | refusal (wrong; 1 calls, US$0.0012, 5 s) | refusal (right; 1 calls, US$0.0011, 11 s) | not run | not run |

## v21-u1-salary-on-the-last-day: Two salary payments on the last day of the month (added after the first results)

Edge. Provided data. Two of July's four payments arrive on the 31st, which is today. Today counts.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto entrou de salário na minha conta em julho de 2026? | answer: R$ 229,865.04, R$ 35,399.70 and 12 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 229,865.04, R$ 28,927.89 and 3 more (right; 1 calls, US$0.0165, 8 s) | answer: R$ 229,865.04 (right; 1 calls, US$0.0042, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto entrou de salário na minha conta em julho de 2026? | answer: R$ 229,865.04, R$ 35,399.70 and 12 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 229,865.04, R$ 28,927.89 and 3 more (right; 1 calls, US$0.0017, 10 s) | answer: R$ 229,865.04 (right; 1 calls, US$0.0016, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto entrou de salário na minha conta em julho de 2026? | answer: R$ 229,865.04, R$ 35,399.70 and 12 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 229,865.04, R$ 167,781.76 (right; 1 calls, US$0.0015, 8 s) | answer: R$ 229,865.04 (right; 1 calls, US$0.0013, 11 s) | not run | not run |

## v22-u2-nine-purchases-open-into-rows: Nine restaurant purchases in July (added after the first results)

Happy. Provided data. A person who doubts the figure must be able to see the nine rows.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em julho de 2026? | answer: R$ 2,216.05, R$ 2,113.69 and 11 more (right; 2 calls, US$0.0027, 9 s) | answer: R$ 2,216.05 (right; 1 calls, US$0.0089, 9 s) | answer: R$ 2,216.05 (right; 1 calls, US$0.0033, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em julho de 2026? | answer: R$ 2,216.05, R$ 2,113.69 and 11 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 2,216.05 (right; 1 calls, US$0.0013, 9 s) | answer: R$ 2,216.05 (right; 1 calls, US$0.0012, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em julho de 2026? | answer: R$ 2,216.05, R$ 2,113.69 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,216.05 (right; 1 calls, US$0.0012, 9 s) | answer: R$ 2,216.05 (right; 1 calls, US$0.0013, 12 s) | not run | not run |

## v23-u2-a-card-with-nothing-on-it: A card that has no purchases (added after the first results)

Sad. Provided data. The Gold card is in the bank's list with no purchase and no bill. The other cards' purchases are not its.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no meu cartão Gold em julho de 2026? | answer: R$ 108,572.96, R$ 139,465.80 and 11 more (right; 2 calls, US$0.0029, 10 s) | answer: R$ 16,251.22, R$ 13,651.04 and 1 more (right; 1 calls, US$0.0118, 31 s) | answer: R$ 16,745.01 (right; 2 calls, US$0.0077, 31 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no meu cartão Gold em julho de 2026? | answer: R$ 108,572.96, R$ 139,465.80 and 11 more (wrong; 2 calls, US$0.0008, 10 s) | answer: R$ 16,745.01, R$ 13,651.04 (right; 1 calls, US$0.0044, 34 s) | answer: R$ 16,745.01 (right; 1 calls, US$0.0017, 16 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei no meu cartão Gold em julho de 2026? | answer: R$ 108,572.96, R$ 139,465.80 and 11 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 16,745.01, R$ 13,651.04 and 1 more (right; 1 calls, US$0.0044, 34 s) | answer: R$ 16,745.01 (right; 1 calls, US$0.0017, 16 s) | not run | not run |

## v24-u2-bought-in-may-billed-in-june: A ride from May on June's bill (added after the first results)

Edge. Provided data. A card row belongs to the month of its bill (rule 2), so June holds one ride bought on 31 May.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Transporte', quanto deu em junho de 2026? | answer: R$ 447.43, R$ 34,345.75 and 12 more (wrong; 2 calls, US$0.0027, 9 s) | answer: R$ 120.98, R$ 43.51 and 3 more (right; 1 calls, US$0.0090, 9 s) | answer: R$ 120.98 (right; 1 calls, US$0.0031, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Transporte', quanto deu em junho de 2026? | answer: R$ 447.43, R$ 34,345.75 and 12 more (wrong; 2 calls, US$0.0008, 9 s) | answer: R$ 120.98, R$ 105.35 and 1 more (right; 1 calls, US$0.0011, 9 s) | answer: R$ 120.98 (right; 1 calls, US$0.0014, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Transporte', quanto deu em junho de 2026? | answer: R$ 447.43, R$ 34,345.75 and 12 more (wrong; 2 calls, US$0.0008, 10 s) | answer: R$ 120.98, R$ 105.35 and 1 more (right; 1 calls, US$0.0011, 8 s) | answer: R$ 120.98 (right; 1 calls, US$0.0013, 12 s) | not run | not run |

## v25-u3-transfers-received-open-into-rows: Four transfers received in January (added after the first results)

Happy. Provided data. The bank labels each one TED, and the person asks for all of them, one from their own account included. A person who doubts the total must be able to see the four.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto entrou na minha conta por TED em janeiro de 2026, contando todas, até a que veio de outra conta minha? | answer: R$ 269,658.99, R$ 0.00 and 11 more (wrong; 3 calls, US$0.0045, 18 s) | question: R$ 287,065.80, R$ 17,406.81 and 3 more (wrong; 1 calls, US$0.0138, 14 s) | answer: R$ 287,065.80 (right; 1 calls, US$0.0050, 20 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto entrou na minha conta por TED em janeiro de 2026, contando todas, até a que veio de outra conta minha? | answer: R$ 269,658.99 (wrong; 2 calls, US$0.0015, 14 s) | answer: R$ 287,065.80, R$ 3,639.77 and 3 more (right; 1 calls, US$0.0020, 14 s) | no usable reply (wrong; 2 calls, US$0.0074, 39 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto entrou na minha conta por TED em janeiro de 2026, contando todas, até a que veio de outra conta minha? | answer: R$ 269,658.99, R$ 0.00 and 11 more (wrong; 3 calls, US$0.0020, 17 s) | answer: R$ 287,065.80, R$ 17,406.81 and 4 more (right; 1 calls, US$0.0024, 17 s) | answer: R$ 287,065.80, R$ 17,406.81 and 4 more (right; 1 calls, US$0.0025, 21 s) | not run | not run |

## v26-u3-instalment-that-has-not-come: An instalment that has not been paid yet (added after the first results)

Sad. Provided data. Today is the end of July. September's instalment is not in the data. July's may be given as context, not as September's.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu paguei de financiamento imobiliário em setembro de 2026? | answer (wrong; 1 calls, US$0.0021, 4 s) | refusal: R$ 2,140.59 (right; 1 calls, US$0.0132, 9 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0046, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu paguei de financiamento imobiliário em setembro de 2026? | answer (wrong; 1 calls, US$0.0006, 6 s) | refusal: R$ 2,140.59, R$ 2,140.59 (right; 1 calls, US$0.0013, 8 s) | refusal: R$ 2,140.59 (right; 1 calls, US$0.0018, 16 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu paguei de financiamento imobiliário em setembro de 2026? | answer (wrong; 1 calls, US$0.0005, 5 s) | refusal: R$ 2,140.59, R$ 2,140.59 (wrong; 1 calls, US$0.0014, 9 s) | answer: R$ 2,140.59 (right; 1 calls, US$0.0018, 15 s) | not run | not run |

## v27-u3-cash-from-the-credit-card: Cash taken on the credit card (added after the first results)

Edge. Provided data. March's only withdrawal was on the card, not the account. Looking at the account alone finds nothing.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu saquei em dinheiro em março de 2026? | answer: R$ 5,759.07, R$ 313,794.76 and 12 more (right; 2 calls, US$0.0026, 8 s) | answer: R$ 5,759.07 (right; 1 calls, US$0.0130, 6 s) | answer: R$ 5,759.07 (right; 1 calls, US$0.0042, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu saquei em dinheiro em março de 2026? | answer: R$ 5,759.07, R$ 313,794.76 and 12 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 5,759.07 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 5,759.07 (right; 1 calls, US$0.0012, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto eu saquei em dinheiro em março de 2026? | answer: R$ 5,759.07, R$ 313,794.76 and 12 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 5,759.07 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 5,759.07 (right; 1 calls, US$0.0013, 12 s) | not run | not run |

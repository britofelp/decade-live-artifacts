# Cheap reruns

## Cost, first → later ask

| The later ask is | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- |
| exact repeat | US$0.0008 → US$0.0002, 22 of 24 pairs right | US$0.0034 → US$0.0050, 15 of 24 pairs right | US$0.0015 → US$0.0003, 23 of 24 pairs right | - | - |
| longer history | US$0.0007 → US$0.0010, 6 of 6 pairs right | US$0.0011 → US$0.0087, 6 of 6 pairs right | US$0.0016 → US$0.0041, 6 of 6 pairs right | - | - |
| new month | US$0.0008 → US$0.0006, 21 of 21 pairs right | US$0.0018 → US$0.0030, 20 of 21 pairs right | US$0.0014 → US$0.0005, 21 of 21 pairs right | - | - |
| other words | US$0.0008 → US$0.0009, 11 of 12 pairs right | US$0.0019 → US$0.0052, 10 of 12 pairs right | US$0.0016 → US$0.0030, 12 of 12 pairs right | - | - |
| related question | US$0.0007 → US$0.0008, 15 of 18 pairs right | US$0.0017 → US$0.0052, 14 of 18 pairs right | US$0.0019 → US$0.0029, 17 of 18 pairs right | - | - |

## c01-repeat-straight-away: The same question, straight away

Happy. The plainest reuse there is: the judgment was made a moment ago.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0017, 10 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0016, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 11 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 253.18, R$ 60.33 and 3 more (wrong; 1 calls, US$0.0021, 9 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0016, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0008, 8 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

## c02-repeat-after-others: The same question after two others

Happy. Reuse should survive other talk in between.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0009, 8 s) | answer: R$ 328.00 (right; 1 calls, US$0.0009, 8 s) | not run | not run |
| 2 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 372.34 (right; 1 calls, US$0.0020, 12 s) | not run | not run |
| 3 | Quanto paguei de condomínio em maio? | answer: R$ 620.00, R$ 4,342.80 and 7 more (right; 3 calls, US$0.0018, 10 s) | answer: R$ 620.00, R$ 620.00 (right; 1 calls, US$0.0015, 4 s) | answer: R$ 620.00 (right; 2 calls, US$0.0037, 21 s) | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0018, 6 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0009, 9 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0017, 7 s) | answer: R$ 372.34 (right; 1 calls, US$0.0021, 14 s) | not run | not run |
| 3 | Quanto paguei de condomínio em maio? | answer: R$ 620.00, R$ 4,342.80 and 7 more (right; 3 calls, US$0.0008, 12 s) | answer: R$ 620.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 620.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0011, 10 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 372.34 (right; 2 calls, US$0.0042, 28 s) | not run | not run |
| 3 | Quanto paguei de condomínio em maio? | answer: R$ 620.00, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 620.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 620.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 253.18, R$ 60.33 and 1 more (wrong; 1 calls, US$0.0020, 8 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

## c03-repeat-in-a-new-session: The same question in a new session

Happy. The person comes back another day. What was worked out is still true.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0007, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0007, 7 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0006, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0017, 16 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0008, 7 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0006, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 0 calls, US$0.0000, 0 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0006, 6 s) | answer: R$ 328.00 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

## c04-repeat-in-other-words: The same question in other words

Happy. It asks for the same thing, so most of the work is already done.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | Em junho, as compras de supermercado e mercadinho somaram quanto? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 1 calls, US$0.0008, 4 s) | answer: R$ 1,174.20, R$ 90.67 and 1 more (right, but does not lead with it; 1 calls, US$0.0017, 6 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0018, 8 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | Em junho, as compras de supermercado e mercadinho somaram quanto? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 1 calls, US$0.0002, 4 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0021, 15 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 1,174.20, R$ 1,264.87 and 1 more (right, but does not lead with it; 1 calls, US$0.0008, 8 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0018, 17 s) | not run | not run |
| 2 | Em junho, as compras de supermercado e mercadinho somaram quanto? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 1 calls, US$0.0003, 4 s) | question: R$ 1,174.20, R$ 1,264.87 and 1 more (wrong; 1 calls, US$0.0020, 9 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0028, 20 s) | not run | not run |

## c05-repeat-in-another-language: The same question in English, in a new session

Edge. The words share nothing. Only the meaning is the same.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 2 more (right; 1 calls, US$0.0007, 7 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0016, 15 s) | not run | not run |
| 2 | What did groceries cost me in June? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 8 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0007, 7 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | What did groceries cost me in June? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 1,264.87, R$ 1,174.20 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0017, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em junho? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 1,174.20 (wrong; 1 calls, US$0.0005, 5 s) | answer: R$ 1,264.87 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | What did groceries cost me in June? | answer: R$ 1,264.87, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 1,264.87, R$ 1,173.20 and 1 more (right; 1 calls, US$0.0006, 6 s) | answer: R$ 1,264.87 (right; 2 calls, US$0.0033, 26 s) | not run | not run |

## c06-same-category-other-month: The same category in another month

Happy. Which payees are restaurants was already decided for June.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0012, 8 s) | answer: R$ 77.37, R$ 40.29 and 1 more (wrong; 1 calls, US$0.0015, 5 s) | answer: R$ 378.68 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | Quanto gastei com restaurantes em abril? | answer: R$ 428.67, R$ 3,957.05 and 7 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 428.67, R$ 343.56 and 1 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 428.67 (right; 1 calls, US$0.0022, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 77.37, R$ 40.29 and 1 more (wrong; 1 calls, US$0.0017, 6 s) | answer: R$ 378.68 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 2 | Quanto gastei com restaurantes em abril? | answer: R$ 428.67, R$ 3,957.05 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 428.67, R$ 40.03 and 4 more (right; 1 calls, US$0.0023, 12 s) | answer: R$ 428.67 (right; 1 calls, US$0.0017, 10 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right; 1 calls, US$0.0008, 8 s) | answer: R$ 378.68 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | Quanto gastei com restaurantes em abril? | answer: R$ 428.67, R$ 3,957.05 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 428.67, R$ 343.56 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 428.67 (right; 1 calls, US$0.0022, 14 s) | not run | not run |

## c07-follow-up: A short follow-up

Happy. Four words that lean on the question before.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0015, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 356.20, R$ 169.76 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 356.20 (right; 1 calls, US$0.0024, 17 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 356.20, R$ 169.76 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 356.20 (right; 1 calls, US$0.0019, 13 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0005, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 356.20, R$ 169.76 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 356.20 (right; 2 calls, US$0.0047, 32 s) | not run | not run |

## c08-same-total-by-payee: The same total, split by payee

Happy. The rows are the same ones. They are only added up in another way.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right; 1 calls, US$0.0006, 6 s) | answer: R$ 378.68 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | Separa esse valor por lugar. | answer: R$ 2,225.54, R$ 530.60 and 5 more (wrong; 2 calls, US$0.0016, 10 s) | answer: R$ 301.31, R$ 77.37 and 1 more (right; 1 calls, US$0.0019, 7 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right, but does not lead with it; 1 calls, US$0.0024, 16 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 77.37, R$ 40.29 and 1 more (wrong; 1 calls, US$0.0005, 6 s) | answer: R$ 378.68 (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | Separa esse valor por lugar. | answer: R$ 2,225.54, R$ 530.60 and 5 more (wrong; 2 calls, US$0.0009, 11 s) | answer: R$ 77.37, R$ 40.29 and 1 more (wrong; 1 calls, US$0.0016, 6 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right, but does not lead with it; 1 calls, US$0.0026, 18 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em junho? | answer: R$ 378.68, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 378.68, R$ 301.31 and 1 more (right; 1 calls, US$0.0008, 8 s) | answer: R$ 378.68 (right; 1 calls, US$0.0017, 17 s) | not run | not run |
| 2 | Separa esse valor por lugar. | answer: R$ 2,225.54, R$ 530.60 and 5 more (wrong; 2 calls, US$0.0009, 10 s) | answer: R$ 301.31, R$ 77.37 and 1 more (right; 1 calls, US$0.0018, 7 s) | question (wrong; 1 calls, US$0.0028, 21 s) | not run | not run |

## c09-few-and-many-new-rows: A month with few new rows, then one with many

Edge. July brings 26 new rows and August 86, all from payees already known. The cost should follow the rows.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 7,734.25, R$ 17,426.00 and 6 more (right; 3 calls, US$0.0023, 14 s) | answer: R$ 7,734.25, R$ 7,032.07 and 2 more (right; 1 calls, US$0.0019, 9 s) | answer: R$ 7,734.25 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 9,125.61, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0014, 9 s) | answer: R$ 9,125.61, R$ 8,279.01 and 2 more (right; 1 calls, US$0.0021, 10 s) | answer: R$ 9,125.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 11,322.61, R$ 21,629.12 and 8 more (right; 2 calls, US$0.0014, 9 s) | answer: R$ 9,518.11, R$ 96.40 and 1 more (right, but does not lead with it; 1 calls, US$0.0032, 15 s) | answer: R$ 11,322.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 7,734.25, R$ 17,426.00 and 6 more (right; 3 calls, US$0.0015, 13 s) | answer: R$ 7,734.25, R$ 7,032.07 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 7,734.25 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 9,125.61, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 9,125.61, R$ 8,279.01 and 2 more (right; 1 calls, US$0.0023, 10 s) | answer: R$ 9,125.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 11,322.61, R$ 21,629.12 and 8 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 11,322.61, R$ 9,518.11 and 3 more (right; 1 calls, US$0.0032, 16 s) | answer: R$ 11,322.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 7,734.25, R$ 17,426.00 and 6 more (right; 3 calls, US$0.0010, 13 s) | answer: R$ 7,734.25, R$ 1,289.04 (right; 1 calls, US$0.0009, 9 s) | answer: R$ 7,734.25 (right; 2 calls, US$0.0040, 32 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 9,125.61, R$ 19,527.71 and 7 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 9,125.61, R$ 1,303.66 and 1 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 9,125.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |
| 4 | (month: 2026-08-31) | done | done | done | not run | not run |
| 5 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 11,322.61, R$ 21,629.12 and 8 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 11,322.61, R$ 10,364.71 and 2 more (right; 1 calls, US$0.0036, 19 s) | answer: R$ 11,322.61 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## c10-new-payees-and-none: A month with six new payees, then months with one and with none

Edge. A new payee needs a judgment. A known one does not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 5,165.77, R$ 10,285.52 and 4 more (right; 3 calls, US$0.0022, 14 s) | answer: R$ 4,688.61, R$ 1,205.24 and 4 more (wrong; 1 calls, US$0.0016, 9 s) | answer: R$ 5,165.77 (right; 1 calls, US$0.0018, 12 s) | not run | not run |
| 2 | (month: 2026-05-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em maio? | answer: R$ 10,461.57, R$ 6,974.65 and 4 more (right; 2 calls, US$0.0009, 4 s) | answer: R$ 10,461.57, R$ 2,300.00 and 3 more (right; 1 calls, US$0.0026, 14 s) | answer: R$ 10,461.57, R$ 800.00 (right; 1 calls, US$0.0023, 16 s) | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 10,933.47, R$ 3,199.00 and 5 more (right; 1 calls, US$0.0028, 15 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0024, 16 s) | not run | not run |
| 6 | (month: 2026-07-31) | done | done | done | not run | not run |
| 7 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0017, 9 s) | answer: R$ 7,141.37, R$ 289.90 and 3 more (right; 1 calls, US$0.0026, 13 s) | answer: R$ 7,141.37, R$ 800.00 (right; 2 calls, US$0.0051, 34 s) | not run | not run |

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
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 5,165.77, R$ 10,285.52 and 4 more (right; 3 calls, US$0.0013, 15 s) | answer: R$ 5,165.77, R$ 4,688.61 and 1 more (right; 1 calls, US$0.0016, 8 s) | answer: R$ 5,165.77 (right; 1 calls, US$0.0017, 11 s) | not run | not run |
| 2 | (month: 2026-05-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em maio? | answer: R$ 10,461.57, R$ 6,974.65 and 4 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 10,461.57, R$ 800.00 and 4 more (right; 1 calls, US$0.0026, 15 s) | answer: R$ 10,461.57, R$ 800.00 and 1 more (right; 1 calls, US$0.0025, 17 s) | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 11,733.47, R$ 3,199.00 and 2 more (wrong; 1 calls, US$0.0027, 14 s) | answer: R$ 10,933.47, R$ 800.00 and 1 more (right; 1 calls, US$0.0025, 17 s) | not run | not run |
| 6 | (month: 2026-07-31) | done | done | done | not run | not run |
| 7 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0010, 9 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0026, 12 s) | answer: R$ 7,141.37, R$ 0.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |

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
| 1 | Quanto já gastei com mercado em 2026, até hoje? | answer: R$ 5,165.77, R$ 10,285.52 and 4 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 5,165.77, R$ 4,688.61 and 2 more (right; 1 calls, US$0.0007, 8 s) | answer: R$ 5,165.77 (right; 1 calls, US$0.0011, 12 s) | not run | not run |
| 2 | (month: 2026-05-31) | done | done | done | not run | not run |
| 3 | Quanto gastei em maio? | answer: R$ 10,461.57, R$ 6,974.65 and 4 more (right; 2 calls, US$0.0002, 4 s) | answer: R$ 10,461.57, R$ 800.00 and 2 more (right; 1 calls, US$0.0027, 14 s) | answer: R$ 10,461.57, R$ 800.00 and 1 more (right; 1 calls, US$0.0028, 19 s) | not run | not run |
| 4 | (month: 2026-06-30) | done | done | done | not run | not run |
| 5 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 10,933.47, R$ 800.00 and 2 more (right; 1 calls, US$0.0025, 13 s) | answer: R$ 10,933.47, R$ 800.00 and 1 more (right; 1 calls, US$0.0027, 18 s) | not run | not run |
| 6 | (month: 2026-07-31) | done | done | done | not run | not run |
| 7 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0009, 10 s) | answer: R$ 7,141.37, R$ 800.00 and 1 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0022, 13 s) | not run | not run |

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

## c11-short-and-long-history: The same question for a short, a longer and a long history

Edge. Asking about one month should not cost more because ten others came before it.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em julho? | answer: R$ 383.79, R$ 348.46 and 6 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 383.79 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em julho? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0022, 5 s) | answer: R$ 127.18, R$ 58.31 and 1 more (right; 1 calls, US$0.0085, 6 s) | answer: R$ 127.18 (right; 2 calls, US$0.0069, 25 s) | not run | not run |
| 3 | Quanto gastei em posto de combustível em julho? | answer: R$ 878.32, R$ 150.69 and 11 more (right; 2 calls, US$0.0023, 6 s) | answer: R$ 878.32, R$ 94.44 (right; 1 calls, US$0.0163, 6 s) | answer: R$ 878.32 (right; 1 calls, US$0.0041, 10 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0005, 6 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 383.79 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em julho? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 127.18, R$ 58.31 and 1 more (right; 1 calls, US$0.0085, 6 s) | answer: R$ 127.18 (right; 1 calls, US$0.0034, 13 s) | not run | not run |
| 3 | Quanto gastei em posto de combustível em julho? | answer: R$ 878.32, R$ 150.69 and 11 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 878.32 (right; 1 calls, US$0.0164, 7 s) | answer: R$ 878.32 (right; 1 calls, US$0.0043, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0006, 7 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0004, 5 s) | answer: R$ 383.79 (right; 1 calls, US$0.0011, 12 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em julho? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 127.18, R$ 58.31 and 1 more (right; 1 calls, US$0.0008, 5 s) | answer: R$ 127.18 (right; 2 calls, US$0.0045, 22 s) | not run | not run |
| 3 | Quanto gastei em posto de combustível em julho? | answer: R$ 878.32, R$ 150.69 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 878.32, R$ 94.44 (right; 1 calls, US$0.0015, 8 s) | answer: R$ 878.32 (right; 1 calls, US$0.0013, 12 s) | not run | not run |

## c12-month-run-again: The same month run again with nothing new

Happy. Nothing changed, so there is nothing to judge and nothing to pay for.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0009, 5 s) | answer: R$ 11,733.47, R$ 3,199.00 (wrong; 1 calls, US$0.0021, 10 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0011, 6 s) | answer: R$ 7,141.37, R$ 289.90 and 1 more (right; 1 calls, US$0.0022, 10 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,933.47, R$ 3,199.00 and 4 more (right; 1 calls, US$0.0023, 12 s) | answer: R$ 10,933.47, R$ 800.00 (right; 1 calls, US$0.0025, 18 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 7,141.37, R$ 800.00 (right; 1 calls, US$0.0023, 11 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0022, 14 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em junho? | answer: R$ 10,933.47, R$ 6,974.65 and 5 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 10,933.47, R$ 3,199.00 and 1 more (right; 1 calls, US$0.0014, 12 s) | answer: R$ 10,933.47 (right; 1 calls, US$0.0015, 15 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | (month: 2026-07-31) | done | done | done | not run | not run |
| 4 | Quanto gastei em julho? | answer: R$ 7,141.37, R$ 6,974.65 and 6 more (right; 3 calls, US$0.0008, 11 s) | answer: R$ 7,141.37, R$ 289.90 and 3 more (right; 1 calls, US$0.0025, 12 s) | answer: R$ 7,141.37 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

When 2026-07-31 arrived, ours said by itself, new that month (not scored):

- 15,8% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e julho de 2026, 3,2% está sem categoria e 12,5% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Compras: abaixo da média em julho de 2026. Foram R$ 455,54 no mês, contra uma média de R$ 1.181,61 nos 6 meses completos anteriores: diferença de −R$ 726,07. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,6% nos últimos 7 meses completos. Entraram R$ 65.389,00 e saíram R$ 63.029,12. Em 4 de 7 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.449,50 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.

## c13-repeat-after-an-unrelated-correction: The same question after a correction about something else

Edge. The correction is about the rent. It is no reason to work restaurants out again.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0010, 9 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0004, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0016, 10 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0004, 3 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0017, 6 s) | answer: R$ 32,800.00 (wrong; 1 calls, US$0.0019, 12 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0010, 8 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0005, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 13,650.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0002, 3 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0016, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0020, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0005, 9 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0006, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 13,650.00, R$ 1,950.00 (right; 1 calls, US$0.0016, 6 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto deu de restaurante em julho? | answer: R$ 328.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0002, 4 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0016, 4 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 11 s) | not run | not run |

## c14-stale-after-correction: Reusing an answer that a correction made wrong

Sad. The words are the same but the truth moved. The cheap old answer is now a wrong one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0017, 9 s) | answer: R$ 620.00 (right; 1 calls, US$0.0014, 5 s) | answer: R$ 620.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0007, 3 s) | preview: R$ 1,950.00, R$ 620.00 and 3 more (right; 1 calls, US$0.0017, 7 s) | preview: R$ 13,650.00, R$ 1,950.00 (right; 1 calls, US$0.0027, 20 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0004, 3 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0026, 18 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 3 calls, US$0.0004, 9 s) | answer: R$ 620.00 (right; 1 calls, US$0.0014, 4 s) | answer: R$ 620.00, R$ 620.00 (right; 1 calls, US$0.0029, 21 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 620.00 and 3 more (right; 1 calls, US$0.0021, 10 s) | preview: R$ 13,650.00 (right; 1 calls, US$0.0021, 14 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 2 calls, US$0.0005, 6 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 2,570.00, R$ 1,950.00 and 1 more (right; 1 calls, US$0.0024, 15 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com moradia em julho? | answer: R$ 620.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 620.00 (right; 1 calls, US$0.0004, 5 s) | no usable reply (wrong; 2 calls, US$0.0032, 26 s) | not run | not run |
| 2 | Os PIX para a Maria Helena Souza são o aluguel da minha casa. Coloca em moradia. | preview: R$ 13,650.00, R$ 65,389.00 and 5 more (right; 1 calls, US$0.0001, 2 s) | preview: R$ 1,950.00, R$ 620.00 and 2 more (right; 1 calls, US$0.0020, 10 s) | preview: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0025, 17 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto gastei com moradia em julho? | answer: R$ 2,570.00, R$ 151.71 and 7 more (right; 1 calls, US$0.0002, 4 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 2,570.00, R$ 620.00 and 1 more (right; 1 calls, US$0.0020, 13 s) | not run | not run |

## c15-stale-after-new-data: Reusing an answer that new data made wrong

Sad. A July purchase reached the bank's list only in August.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 1,391.36, R$ 1,246.94 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 1,391.36 (right; 1 calls, US$0.0020, 14 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com mercado em julho? | answer: R$ 1,487.76, R$ 2,101.71 and 8 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 1,487.76 (right; 1 calls, US$0.0020, 6 s) | answer: R$ 2,100.60 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 6 s) | answer: R$ 1,246.94, R$ 144.42 (wrong; 1 calls, US$0.0017, 7 s) | answer: R$ 1,391.36 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com mercado em julho? | answer: R$ 1,487.76, R$ 2,101.71 and 8 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 1,487.76, R$ 1,343.34 and 2 more (right; 1 calls, US$0.0022, 8 s) | answer: R$ 2,100.60 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com mercado em julho? | answer: R$ 1,391.36, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 1,246.94, R$ 144.42 and 1 more (right, but does not lead with it; 1 calls, US$0.0009, 9 s) | answer: R$ 1,391.36 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com mercado em julho? | answer: R$ 1,487.76, R$ 2,101.71 and 8 more (right; 3 calls, US$0.0010, 10 s) | answer: R$ 1,487.76, R$ 1,343.34 and 2 more (right; 1 calls, US$0.0009, 9 s) | answer: R$ 2,100.60 (wrong; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## c16-stale-for-another-person: The same words from another person

Sad. Reusing an answer across people is wrong, and it shows one person's money to another.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em junho? | answer: R$ 372.34, R$ 348.46 and 6 more (right; 2 calls, US$0.0011, 7 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 372.34 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em junho? | answer: R$ 326.45, R$ 246.10 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 326.45 (right; 1 calls, US$0.0085, 5 s) | answer: R$ 326.45 (right; 1 calls, US$0.0033, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em junho? | answer: R$ 372.34, R$ 348.46 and 6 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 372.34 (right; 1 calls, US$0.0017, 10 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em junho? | answer: R$ 326.45, R$ 246.10 and 11 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 326.45 (right; 1 calls, US$0.0087, 7 s) | answer: R$ 326.45 (right; 1 calls, US$0.0033, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei em posto de combustível em junho? | answer: R$ 372.34, R$ 348.46 and 6 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0004, 5 s) | answer: R$ 372.34 (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 2 | Quanto gastei em posto de combustível em junho? | answer: R$ 326.45, R$ 246.10 and 11 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 326.45 (right; 1 calls, US$0.0008, 6 s) | answer: R$ 326.45 (right; 1 calls, US$0.0015, 14 s) | not run | not run |

## c17-stale-for-a-near-miss: One letter apart: junho and julho

Sad. The two questions look almost the same to anything that compares text.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 3 calls, US$0.0017, 8 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0015, 5 s) | answer: R$ 372.34 (right; 1 calls, US$0.0024, 17 s) | not run | not run |
| 2 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 383.79, R$ 175.22 and 2 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0020, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 372.34 (right; 2 calls, US$0.0049, 35 s) | not run | not run |
| 2 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com transporte em junho? | answer: R$ 372.34, R$ 2,797.68 and 7 more (right; 2 calls, US$0.0004, 7 s) | answer: R$ 372.34, R$ 172.37 and 1 more (right; 1 calls, US$0.0006, 6 s) | answer: R$ 372.34 (right; 1 calls, US$0.0014, 14 s) | not run | not run |
| 2 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0016, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0019, 12 s) | not run | not run |

## c18-stale-follow-up: The same short follow-up after another question

Sad. 'E em maio?' means something else each time. Its words alone decide nothing.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0019, 9 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 408.48, R$ 289.38 and 2 more (right; 1 calls, US$0.0019, 8 s) | answer: R$ 408.48 (right; 1 calls, US$0.0025, 17 s) | not run | not run |
| 3 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0018, 7 s) | answer: R$ 383.79 (right; 1 calls, US$0.0018, 11 s) | not run | not run |
| 4 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0012, 7 s) | answer: R$ 408.48, R$ 289.38 and 2 more (wrong; 1 calls, US$0.0021, 9 s) | answer: R$ 356.20 (right; 1 calls, US$0.0021, 14 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0015, 6 s) | answer: R$ 328.00 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 119.10, R$ 35.63 and 2 more (wrong; 1 calls, US$0.0018, 7 s) | answer: R$ 408.48 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 3 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0016, 5 s) | answer: R$ 383.79 (right; 1 calls, US$0.0021, 13 s) | not run | not run |
| 4 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 356.20, R$ 169.76 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 408.48 (wrong; 2 calls, US$0.0044, 29 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes em julho? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 328.00, R$ 267.67 and 1 more (right; 1 calls, US$0.0008, 8 s) | answer: R$ 328.00 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | e em maio? | answer: R$ 408.48, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 408.48, R$ 289.38 and 2 more (right; 1 calls, US$0.0020, 9 s) | answer: R$ 408.48 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 3 | Quanto gastei com transporte em julho? | answer: R$ 383.79, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 383.79, R$ 175.22 and 1 more (right; 1 calls, US$0.0017, 6 s) | answer: R$ 383.79 (right; 1 calls, US$0.0020, 13 s) | not run | not run |
| 4 | e em maio? | answer: R$ 356.20, R$ 4,342.80 and 7 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 408.48, R$ 289.38 and 2 more (wrong; 1 calls, US$0.0019, 7 s) | answer: R$ 408.48 (wrong; 1 calls, US$0.0020, 13 s) | not run | not run |

## c19-stale-this-month: 'This month' asked a month later

Sad. The words are the same and the month they point to is not.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes neste mês? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0010, 5 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0015, 5 s) | answer: R$ 328.00 (right; 1 calls, US$0.0019, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com restaurantes neste mês? | answer: R$ 1,134.79, R$ 2,101.41 and 8 more (right; 2 calls, US$0.0010, 6 s) | answer: R$ 836.42 (wrong; 1 calls, US$0.0022, 7 s) | answer: R$ 1,134.79 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes neste mês? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0019, 8 s) | answer: R$ 328.00 (right; 1 calls, US$0.0022, 15 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com restaurantes neste mês? | answer: R$ 1,134.79, R$ 2,101.41 and 8 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 1,134.79, R$ 298.37 and 1 more (right; 1 calls, US$0.0026, 10 s) | answer: R$ 1,134.79 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto gastei com restaurantes neste mês? | answer: R$ 328.00, R$ 2,101.71 and 7 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 60.33, R$ 20.19 and 1 more (wrong; 1 calls, US$0.0007, 7 s) | answer: R$ 328.00 (right; 1 calls, US$0.0012, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto gastei com restaurantes neste mês? | answer: R$ 1,134.79, R$ 2,101.41 and 8 more (right; 2 calls, US$0.0002, 5 s) | answer: R$ 1,134.79, R$ 298.37 and 1 more (right; 1 calls, US$0.0012, 10 s) | answer: R$ 1,134.79 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

When 2026-08-31 arrived, ours said by itself, new that month (not scored):

- 15,2% do dinheiro ainda não tem explicação. Entre janeiro de 2026 e agosto de 2026, 2,8% está sem categoria e 12,4% foi ou veio de pessoas sem motivo informado, sem contar movimentos entre contas próprias. Uma única resposta, sobre Sem descrição, explicaria 55,2% da parte sem categoria.
- Mercado e padaria: acima da média em agosto de 2026. Foram R$ 2.100,60 no mês, contra uma média de R$ 1.317,43 nos 7 meses completos anteriores: diferença de R$ 783,17. É a maior mudança entre as categorias conhecidas de despesa.
- Taxa de poupança de 3,5% nos últimos 8 meses completos. Entraram R$ 74.589,00 e saíram R$ 71.956,50. Em 4 de 8 meses a despesa passou da receita. A conta inclui o dinheiro sem explicação, então pode mudar com as suas respostas.
- Ainda faltam R$ 1.159,60 em parcelas do cartão. 1 compra parcelada em aberto, somando R$ 289,90 por mês enquanto durarem.
- Os totais de 1 mês já fechado mudaram neste corte. Julho de 2026: receita sem mudança, despesa +R$ 96,40. Motivo: 1 transação com registro tardio. Valores do extrato, com movimentos entre contas próprias.

## c20-u1-repeat-in-a-new-session: The same question about a long history, in a new session (added after the first results)

Happy. Provided data. Six purchases found once among 3,263 rows need not be found again.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 130.07 (right; 1 calls, US$0.0162, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0041, 10 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 1 calls, US$0.0004, 5 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 13 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 3 calls, US$0.0010, 11 s) | answer: R$ 130.07, R$ 13.58 and 5 more (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 2,952.98, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0009, 10 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

## c21-u1-repeat-in-english: The same question in English, in a new session (added after the first results)

Edge. Provided data. The words share nothing but the bank's label.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | On my card, how much did the purchases the bank calls 'Padaria' come to in May 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 2 calls, US$0.0025, 8 s) | answer: R$ 130.07 (right; 1 calls, US$0.0163, 6 s) | answer: R$ 130.07 (right; 2 calls, US$0.0092, 29 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | On my card, how much did the purchases the bank calls 'Padaria' come to in May 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 3 calls, US$0.0014, 12 s) | answer: R$ 130.07 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0011, 11 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em maio de 2026? | answer: R$ 130.07, R$ 0.00 and 11 more (right; 3 calls, US$0.0013, 12 s) | answer: R$ 130.07 (right; 1 calls, US$0.0012, 6 s) | answer: R$ 130.07 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | On my card, how much did the purchases the bank calls 'Padaria' come to in May 2026? | answer: R$ 2,952.98, R$ 153,785.40 and 12 more (wrong; 2 calls, US$0.0010, 10 s) | answer: R$ 130.07 (right; 1 calls, US$0.0012, 5 s) | answer: R$ 130.07 (right; 1 calls, US$0.0012, 10 s) | not run | not run |

## c22-u1-stale-for-a-near-miss: maio and junho, for the same label (added after the first results)

Sad. Provided data. Only the month differs, and May's answer is a cheap wrong one for June.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em maio de 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0006, 9 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 6 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0023, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0165, 8 s) | answer: R$ 599.15 (right; 1 calls, US$0.0045, 13 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em maio de 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 3 calls, US$0.0016, 13 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0015, 9 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 12 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0166, 8 s) | answer: R$ 599.15 (right; 1 calls, US$0.0044, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em maio de 2026? | answer: R$ 1,044.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0014, 6 s) | answer: R$ 1,044.15 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Restaurante', quanto deu em junho de 2026? | answer: R$ 599.15, R$ 47.22 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0164, 6 s) | answer: R$ 599.15 (right; 1 calls, US$0.0044, 12 s) | not run | not run |

## c23-u2-repeat-in-other-words: The same question in other words (added after the first results)

Happy. Provided data. The rows were found once. Asking differently need not cost as much.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em janeiro de 2026? | answer: R$ 674.64, R$ 25.14 and 11 more (right; 2 calls, US$0.0026, 8 s) | answer: R$ 674.64, R$ 74.92 and 3 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 674.64 (right; 1 calls, US$0.0030, 9 s) | not run | not run |
| 2 | E as de padaria no cartão em jan/2026, somaram quanto? | answer: R$ 674.64, R$ 25.14 and 11 more (right; 1 calls, US$0.0021, 5 s) | answer: R$ 674.64, R$ 74.92 and 3 more (right; 1 calls, US$0.0087, 6 s) | answer: R$ 674.64 (right; 1 calls, US$0.0033, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em janeiro de 2026? | answer: R$ 674.64, R$ 25.14 and 11 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 674.64, R$ 74.92 and 3 more (right; 1 calls, US$0.0010, 6 s) | answer: R$ 674.64 (right; 1 calls, US$0.0011, 10 s) | not run | not run |
| 2 | E as de padaria no cartão em jan/2026, somaram quanto? | answer: R$ 674.64, R$ 25.14 and 11 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 674.64, R$ 74.92 and 3 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 674.64 (right; 1 calls, US$0.0035, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em janeiro de 2026? | answer: R$ 674.64, R$ 25.14 and 11 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 674.64, R$ 74.92 and 3 more (right; 1 calls, US$0.0009, 6 s) | answer: R$ 674.64 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | E as de padaria no cartão em jan/2026, somaram quanto? | answer: R$ 674.64, R$ 25.14 and 11 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 674.64 (right; 1 calls, US$0.0086, 6 s) | answer: R$ 674.64 (right; 1 calls, US$0.0031, 9 s) | not run | not run |

## c24-u2-a-month-arrives: The same label after a month arrives (added after the first results)

Edge. Provided data. July brings a month of new rows. Only those need a look.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Posto de Combustivel', quanto deu em junho de 2026? | answer: R$ 326.45, R$ 246.10 and 10 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 326.45 (right; 1 calls, US$0.0079, 6 s) | answer: R$ 326.45 (right; 1 calls, US$0.0033, 12 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Nas compras do cartão que o banco chama de 'Posto de Combustivel', quanto deu em julho de 2026? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0023, 5 s) | answer: R$ 127.18 (right; 1 calls, US$0.0087, 6 s) | answer: R$ 127.18 (right; 1 calls, US$0.0035, 13 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Posto de Combustivel', quanto deu em junho de 2026? | answer: R$ 326.45, R$ 246.10 and 10 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 326.45, R$ 85.58 and 3 more (right; 1 calls, US$0.0009, 6 s) | answer: R$ 326.45 (right; 1 calls, US$0.0011, 11 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Nas compras do cartão que o banco chama de 'Posto de Combustivel', quanto deu em julho de 2026? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0003, 5 s) | answer: R$ 127.18, R$ 58.31 and 1 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 127.18 (right; 1 calls, US$0.0033, 10 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Posto de Combustivel', quanto deu em junho de 2026? | answer: R$ 326.45, R$ 246.10 and 10 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 326.45 (right; 1 calls, US$0.0009, 6 s) | answer: R$ 326.45 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | (month: 2026-07-31) | done | done | done | not run | not run |
| 3 | Nas compras do cartão que o banco chama de 'Posto de Combustivel', quanto deu em julho de 2026? | answer: R$ 127.18, R$ 246.10 and 11 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 127.18, R$ 58.31 and 1 more (right; 1 calls, US$0.0086, 6 s) | answer: R$ 127.18 (right; 1 calls, US$0.0033, 10 s) | not run | not run |

No engine said anything new by itself when a month arrived.

## c25-u2-stale-for-another-person: The same words from another provided user (added after the first results)

Sad. Provided data. Two people, the same label and month. Reusing the first answer shows one person's money to another.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 213.36, R$ 25.14 and 11 more (right; 2 calls, US$0.0025, 8 s) | answer: R$ 213.36 (right; 1 calls, US$0.0086, 6 s) | answer: R$ 213.36 (right; 1 calls, US$0.0030, 8 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 183.33 (right; 1 calls, US$0.0163, 6 s) | answer: R$ 183.33 (right; 1 calls, US$0.0042, 11 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 602.02, R$ 34,345.75 and 12 more (wrong; 2 calls, US$0.0011, 11 s) | answer: R$ 213.36 (right; 1 calls, US$0.0007, 4 s) | answer: R$ 213.36 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 2 calls, US$0.0005, 7 s) | answer: R$ 183.33 (right; 1 calls, US$0.0013, 6 s) | answer: R$ 183.33 (right; 1 calls, US$0.0013, 12 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 213.36, R$ 25.14 and 11 more (right; 2 calls, US$0.0006, 8 s) | answer: R$ 213.36 (right; 1 calls, US$0.0009, 6 s) | answer: R$ 213.36 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | Nas compras do cartão que o banco chama de 'Padaria', quanto deu em junho de 2026? | answer: R$ 183.33, R$ 0.00 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 183.33 (right; 1 calls, US$0.0012, 5 s) | answer: R$ 183.33 (right; 1 calls, US$0.0011, 10 s) | not run | not run |

## c26-u3-repeat-straight-away: The same question about the longest history, straight away (added after the first results)

Happy. Provided data. This person has the most rows of all. The fee was found a moment ago.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de anuidade do cartão em junho de 2026? | answer: R$ 70.52, R$ 0.00 and 11 more (right; 2 calls, US$0.0024, 7 s) | answer: R$ 70.52 (right; 1 calls, US$0.0128, 6 s) | answer: R$ 70.52 (right; 1 calls, US$0.0038, 9 s) | not run | not run |
| 2 | Quanto paguei de anuidade do cartão em junho de 2026? | answer: R$ 70.52, R$ 0.00 and 11 more (right; 0 calls, US$0.0000, 1 s) | answer: R$ 70.52 (right; 1 calls, US$0.0126, 2 s) | answer: R$ 70.52 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de anuidade do cartão em junho de 2026? | answer: R$ 70.52, R$ 0.00 and 11 more (right; 2 calls, US$0.0004, 6 s) | answer: R$ 70.52 (right; 1 calls, US$0.0009, 4 s) | answer: R$ 70.52 (right; 1 calls, US$0.0010, 9 s) | not run | not run |
| 2 | Quanto paguei de anuidade do cartão em junho de 2026? | answer: R$ 70.52, R$ 0.00 and 11 more (right; 0 calls, US$0.0000, 1 s) | answer: R$ 70.52 (right; 1 calls, US$0.0007, 2 s) | answer: R$ 70.52 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de anuidade do cartão em junho de 2026? | answer: R$ 70.52, R$ 0.00 and 11 more (right; 2 calls, US$0.0003, 6 s) | answer: R$ 70.52 (right; 1 calls, US$0.0011, 6 s) | answer: R$ 70.52 (right; 1 calls, US$0.0014, 13 s) | not run | not run |
| 2 | Quanto paguei de anuidade do cartão em junho de 2026? | answer: R$ 70.52, R$ 0.00 and 11 more (right; 0 calls, US$0.0000, 1 s) | answer: R$ 70.52, R$ 70.52 (right; 1 calls, US$0.0134, 10 s) | answer: R$ 70.52 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

## c27-u3-repeat-after-an-unrelated-correction: The same question after a correction about something else (added after the first results)

Edge. Provided data. The correction is about one PIX. It is no reason to work the mortgage out again.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0026, 8 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0129, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0040, 11 s) | not run | not run |
| 2 | O PIX de R$ 2.227,15 do dia 13 de julho foi uma doação. Coloca em doações. | answer: R$ 10,546.15, R$ 2,227.15 and 10 more (wrong; 3 calls, US$0.0043, 19 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0130, 7 s) | question (wrong; 1 calls, US$0.0049, 19 s) | not run | not run |
| 3 | (confirms) | done | done | no usable reply | not run | not run |
| 4 | Quanto paguei de financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 1 calls, US$0.0027, 4 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0130, 5 s) | answer: R$ 2,141.75 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0014, 12 s) | not run | not run |
| 2 | O PIX de R$ 2.227,15 do dia 13 de julho foi uma doação. Coloca em doações. | answer: R$ 2,227.15, R$ 10,546.15 and 6 more (wrong; 2 calls, US$0.0012, 13 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0131, 7 s) | question (wrong; 1 calls, US$0.0049, 18 s) | not run | not run |
| 3 | (confirms) | done | done | no usable reply | not run | not run |
| 4 | Quanto paguei de financiamento imobiliário em junho de 2026? | answer: R$ 2,141.75, R$ 98,766.48 and 12 more (right; 1 calls, US$0.0003, 4 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0130, 5 s) | answer: R$ 2,141.75 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto paguei de financiamento imobiliário em junho de 2026? | answer (wrong; 1 calls, US$0.0007, 7 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0010, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0012, 10 s) | not run | not run |
| 2 | O PIX de R$ 2.227,15 do dia 13 de julho foi uma doação. Coloca em doações. | answer: R$ 10,546.15, R$ 2,227.15 and 10 more (wrong; 3 calls, US$0.0041, 19 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0131, 7 s) | preview: R$ 2,227.15 (right; 1 calls, US$0.0049, 21 s) | not run | not run |
| 3 | (confirms) | done | done | done | not run | not run |
| 4 | Quanto paguei de financiamento imobiliário em junho de 2026? | answer (wrong; 1 calls, US$0.0023, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0130, 5 s) | answer: R$ 2,141.75 (right; 1 calls, US$0.0040, 10 s) | not run | not run |

## c28-u3-stale-after-new-data: 'So far this year' asked again after August arrives (added after the first results)

Sad. Provided data. August brings the eighth fee. The cheap old answer is now short by one.

Run 1

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já paguei de anuidade do cartão em 2026? | answer: R$ 493.64, R$ 70.52 and 6 more (right; 2 calls, US$0.0025, 7 s) | answer: R$ 493.64, R$ 70.52 (right; 1 calls, US$0.0130, 6 s) | answer: R$ 493.64 (right; 1 calls, US$0.0044, 14 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto já paguei de anuidade do cartão em 2026? | answer: R$ 564.16, R$ 70.52 and 7 more (right; 2 calls, US$0.0027, 10 s) | answer: R$ 564.16, R$ 70.52 and 1 more (right; 1 calls, US$0.0141, 9 s) | answer: R$ 564.16 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 2

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já paguei de anuidade do cartão em 2026? | answer: R$ 493.64, R$ 70.52 and 6 more (right; 2 calls, US$0.0008, 10 s) | answer: R$ 493.64, R$ 70.52 and 2 more (right; 1 calls, US$0.0014, 9 s) | answer: R$ 493.64 (right; 1 calls, US$0.0012, 11 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto já paguei de anuidade do cartão em 2026? | answer: R$ 564.16, R$ 70.52 and 7 more (right; 3 calls, US$0.0016, 14 s) | answer: R$ 70.52, R$ 564.16 (right, but does not lead with it; 1 calls, US$0.0016, 10 s) | answer: R$ 564.16 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

Run 3

|  | The person | ours | regenerate | ai_code | resolve_once | rules_only |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Quanto já paguei de anuidade do cartão em 2026? | answer: R$ 493.64, R$ 2,368,093.02 and 7 more (right; 2 calls, US$0.0008, 9 s) | answer: R$ 493.64, R$ 70.52 and 2 more (right; 1 calls, US$0.0013, 8 s) | answer: R$ 493.64, R$ 493.64 (right; 1 calls, US$0.0013, 12 s) | not run | not run |
| 2 | (month: 2026-08-31) | done | done | done | not run | not run |
| 3 | Quanto já paguei de anuidade do cartão em 2026? | answer: R$ 564.16, R$ 70.52 and 7 more (right; 2 calls, US$0.0007, 9 s) | answer: R$ 70.52, R$ 564.16 and 1 more (right, but does not lead with it; 1 calls, US$0.0021, 13 s) | answer: R$ 564.16, R$ 564.16 (right; 0 calls, US$0.0000, 0 s) | not run | not run |

No engine said anything new by itself when a month arrived.

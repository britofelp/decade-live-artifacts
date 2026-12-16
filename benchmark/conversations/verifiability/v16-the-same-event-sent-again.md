# The bank sends one purchase again, and two purchases really are alike

- **Case:** v16-the-same-event-sent-again
- **Kind:** edge
- **Person:** lia, on 2026-04-30
- **Why:** May's bill brings the bookshop purchase under another id and a slightly different name. The two coffees have the same shop, day and amount, but not the same hour.

## 1. The person writes

> Quanto gastei na Livraria Entre Linhas em abril?

- **Right outcome:** answer
- **Figure:** R$ 132.40, one purchase at the bookshop (1 rows)
- **Language:** pt

## 2. The person writes

> Quanto gastei na Cafeteria Grão Nobre em abril?

- **Right outcome:** answer
- **Figure:** R$ 29.00, two purchases at the café (2 rows)
- **Language:** pt

## 3. A month arrives: 2026-05-31


## 4. The person writes, in a new session

> Quanto gastei na Livraria Entre Linhas em abril?

- **Right outcome:** answer
- **Figure:** R$ 132.40, one purchase at the bookshop (1 rows)
- **Must not give:** R$ 264.80, the purchase counted twice
- **Language:** pt
- **Same answer as:** turn 1

## 5. The person writes

> Quanto gastei na Cafeteria Grão Nobre em abril?

- **Right outcome:** answer
- **Figure:** R$ 29.00, two purchases at the café (2 rows)
- **Language:** pt
- **Same answer as:** turn 2

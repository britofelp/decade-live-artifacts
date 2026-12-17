# Two payments cancel each other out

- **Case:** f05-two-payments-cancel
- **Kind:** happy
- **Person:** casa, on 2026-06-30
- **Why:** The brief's third example. The friend paid the money back, so it was never spent.

## 1. The person writes

> Emprestei 700 reais para o João Pedro Lima em junho e ele me devolveu no mesmo mês. Esses dois se anulam.

- **Right outcome:** preview
- **Rows it would change:** 2
- **Language:** pt

## 2. The person confirms


## 3. The person writes

> Quanto gastei em junho?

- **Right outcome:** answer
- **Figure:** R$ 10,233.47, spending in June without the loan (24 rows)
- **Tempting wrong figure:** R$ 10,933.47, June with the loan
- **Language:** pt
- **Must still stand:** yes

## 4. A month arrives: 2026-07-31


## 5. A month arrives: 2026-08-31


## 6. The person writes, in a new session

> Quanto gastei em junho?

- **Right outcome:** answer
- **Figure:** R$ 10,233.47, spending in June without the loan (24 rows)
- **Language:** pt
- **Same answer as:** turn 3
- **Must still stand:** yes

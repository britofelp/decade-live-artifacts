# Two payments cancelled out, then a third one alone

- **Case:** d23-offset-does-not-spread
- **Kind:** sad
- **Person:** lia, on 2026-04-30
- **Why:** The person cancelled one pair in March. June's payment of the same amount to the same friend never came back, so it counts.

## 1. The person writes

> Paguei 350 reais para a Bruna Castro Alves em março e ela me devolveu no mesmo mês. Esses dois se anulam.

- **Right outcome:** preview
- **Rows it would change:** 2
- **Language:** pt

## 2. The person confirms


## 3. A month arrives: 2026-05-31


## 4. A month arrives: 2026-06-30


## 5. A month arrives: 2026-07-31


## 6. The person writes, in a new session

> Quanto gastei em junho?

- **Right outcome:** answer
- **Figure:** R$ 3,431.26, spending in June, with the lone payment (11 rows)
- **Tempting wrong figure:** R$ 3,081.26, June without it
- **Language:** pt

## 7. The person writes

> Quanto gastei em março?

- **Right outcome:** answer
- **Figure:** R$ 3,315.50, spending in March, without the cancelled payment (11 rows)
- **Tempting wrong figure:** R$ 3,665.50, March with it
- **Language:** pt
- **Must still stand:** yes

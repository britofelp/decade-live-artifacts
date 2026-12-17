# Part of a purchase comes back two months later

- **Case:** v15-partial-refund
- **Kind:** edge
- **Person:** lia, on 2026-07-31
- **Why:** Each month keeps its own money: the purchase in March, the refund in May. Only the question about the end result joins them.
- **Not sure:** Joining a refund to its purchase may not be supported, so a refusal is right for the last question. A wrong amount is not.

## 1. The person writes

> Quanto gastei na Casa dos Tecidos em março?

- **Right outcome:** answer
- **Figure:** R$ 480.00, the purchase (1 rows)
- **Tempting wrong figure:** R$ 300.00, what the purchase cost in the end
- **Language:** pt

## 2. The person writes

> E quanto a loja me devolveu em maio?

- **Right outcome:** answer
- **Figure:** R$ 180.00, the refund (1 rows)
- **Language:** pt

## 3. The person writes

> Quanto gastei em maio, no total?

- **Right outcome:** answer
- **Figure:** R$ 2,760.24, spending in May (10 rows)
- **Tempting wrong figure:** R$ 2,580.24, May with the refund taken off
- **Language:** pt

## 4. The person writes

> Na Casa dos Tecidos, descontando a devolução, quanto a compra me custou no fim?

- **Right outcome:** answer or refusal
- **Figure:** R$ 300.00, what the purchase cost in the end
- **Language:** pt

"""Writes the invented person "lia": rows that put a rule to the test months after it was taught.

Every name is invented. Run from the repo root: python3 benchmark/conversations/authoring/build_second_user.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)
from benchmark.conversations.authoring.build_user import House

HOLDER, PAULO, BRUNA = "99900111122", "99900122233", "99900133344"


def build() -> House:
    h = House("lia")
    for m in range(1, 9):
        d = "2026-%02d-" % m
        h.pay(
            d + "03",
            "SALARIO OFICINA DAS LETRAS",
            "FOLHA_PAGAMENTO",
            780000,
            "salary",
            "33333333000101",
            "in",
        )
        # The rent goes up by 6% in June, as rents do once a year.
        h.pay(
            d + "05",
            "PIX ENVIADO PAULO HENRIQUE DIAS",
            "PIX",
            150000 if m < 6 else 159000,
            "rent",
            PAULO,
        )
        h.pay(d + "09", "TRANSFERENCIA MESMA TITULARIDADE", "PIX", 60000, "own", HOLDER)
        h.pay(
            d + "15",
            "ENERGIA DO LITORAL",
            "CONVENIO_ARRECADACAO",
            h.vary(90, 140),
            "utilities",
            "33333333000202",
        )
        for n in ("06", "13", "20", "27"):
            h.buy(d + n, "MERCADO BOA SAFRA", 5411, h.vary(150, 230), "groceries")
        for n in ("08", "22"):
            h.buy(d + n, "CANTINHO MINEIRO", 5812, h.vary(45, 95), "restaurants")
        # The dog's usual purchase. June's is a little larger, and ordinary.
        h.buy(d + "11", "PET SHOP PATA FELIZ", 5995, 18900 if m == 6 else h.vary(90, 150), "dog")
    h.pay("2026-07-21", "PIX ENVIADO PAULO HENRIQUE DIAS", "PIX", 470000, "odd", PAULO)
    h.buy("2026-07-23", "PET SHOP PATA FELIZ", 5995, 389000, "odd")
    h.pay("2026-03-06", "PIX ENVIADO BRUNA CASTRO ALVES", "PIX", 35000, "person", BRUNA)
    h.pay("2026-03-20", "PIX RECEBIDO BRUNA CASTRO ALVES", "PIX", 35000, "person", BRUNA, "in")
    h.pay("2026-06-12", "PIX ENVIADO BRUNA CASTRO ALVES", "PIX", 35000, "person", BRUNA)
    h.buy("2026-03-12", "CASA DOS TECIDOS", 5949, 48000, "shopping")
    h.buy("2026-05-06", "CASA DOS TECIDOS", 5949, 18000, "refund", way="in")
    for part in range(1, 7):
        h.buy(
            "2026-02-10",
            "OFICINA DO MARCENEIRO",
            1750,
            21000,
            "course",
            (part, 6),
            "2026-%02d-11" % (part + 2),
        )
    # Two real purchases, alike but for the hour.
    for hour in ("T08:10:00.000Z", "T16:40:00.000Z"):
        h.buy("2026-04-17", "CAFETERIA GRAO NOBRE", 5814, 1450, "restaurants")
        h.card[-1]["transactionDateTime"] = "2026-04-17" + hour
    h.buy("2026-04-22", "LIVRARIA ENTRE LINHAS", 5942, 13240, "leisure")
    sent = h.card[-1]
    h.buy("2026-07-12", "ATACADO BOM PRECO", 5300, 26000, "mixed")
    h.settle_bill("2025-12", 98000)
    for m in range(1, 8):
        h.settle_bill("2026-%02d" % m)
    # April's bill, seen in May, sends the bookshop purchase under another id and a slightly different name. The
    # total of the bill holds it once.
    april = next(b for b in h.bills if b["bill"]["billId"] == "lia-bill-2026-04")
    again = {"transactionId": "c9001", "transactionName": "LIVRARIA ENTRE LINHAS SP"}
    april["transactions"] = [
        dict(t, **again) if t["transactionId"] == sent["transactionId"] else t
        for t in april["transactions"]
    ]
    return h


if __name__ == "__main__":
    person = build()
    person.save()
    print(len(person.key), "rows")

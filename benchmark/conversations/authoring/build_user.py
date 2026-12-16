"""Writes the invented household "casa": eight months of raw Open Finance files and a hand-tagged key.

Every name is invented. Each row is tagged where it is written, and no ledger or engine is read.
Run from the repo root: python3 benchmark/conversations/authoring/build_user.py
"""

from __future__ import annotations

import datetime as dt
import json
import os
import random
from typing import Any

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOLDER, MARIA_H, MARIA_E, JOAO = "99900055566", "99900066677", "99900077788", "99900088899"
LAST = dt.date(2026, 8, 31)
Row = dict[str, Any]


def money(cents: int) -> dict[str, str]:
    return {"amount": "%d.%02d" % (cents // 100, cents % 100), "currency": "BRL"}


def month_end(day: dt.date) -> dt.date:
    return (day.replace(day=28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)


class House:
    def __init__(self, name: str = "casa") -> None:
        self.name = name
        self.dice = random.Random("conversations-" + name)
        self.account: list[Row] = []
        self.card: list[Row] = []
        self.billed: dict[str, list[Row]] = {}
        self.bills: list[Row] = []
        self.key: list[Row] = []

    def vary(self, low: int, high: int) -> int:
        return low * 100 + int(self.dice.random() * (high - low) * 100)

    def tag(
        self,
        row_id: str,
        day: dt.date,
        bought: dt.date,
        way: str,
        cents: int,
        payee: str,
        group: str,
        seen: dt.date,
    ) -> None:
        """group: the kind of spending; "own" is a move between own accounts, "bill" a card bill payment."""
        self.key.append(
            {
                "id": row_id,
                "day": day.isoformat(),
                "bought": bought.isoformat(),
                "way": way,
                "cents": cents,
                "payee": payee,
                "group": group,
                "seen": month_end(seen).isoformat(),
            }
        )

    def pay(
        self,
        when: str,
        name: str,
        kind: str,
        cents: int,
        group: str,
        party: str | None = None,
        way: str = "out",
    ) -> None:
        day, number = dt.date.fromisoformat(when), "a%04d" % (len(self.account) + 1)
        row: Row = {
            "transactionId": number,
            "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
            "creditDebitType": "CREDITO" if way == "in" else "DEBITO",
            "transactionName": name,
            "type": kind,
            "transactionAmount": money(cents),
            "transactionDateTime": when + "T12:00:00.000Z",
        }
        if party:
            row.update(
                partieCnpjCpf=party,
                partiePersonType="PESSOA_NATURAL" if len(party) == 11 else "PESSOA_JURIDICA",
            )
        self.account.append(row)
        self.tag("acc|%s-account|%s" % (self.name, number), day, day, way, cents, name, group, day)

    def buy(
        self,
        when: str,
        name: str,
        mcc: int,
        cents: int,
        group: str,
        part: tuple[int, int] | None = None,
        posted: str | None = None,
        way: str = "out",
        late: bool = False,
    ) -> None:
        """late: the bank shows the purchase only inside the bill, which arrives the next month."""
        bought, number = dt.date.fromisoformat(when), "c%04d" % (len(self.key) + 1)
        post = dt.date.fromisoformat(posted) if posted else bought + dt.timedelta(days=1)
        row: Row = {
            "transactionId": number,
            "creditDebitType": "CREDITO" if way == "in" else "DEBITO",
            "transactionType": "ESTORNO" if way == "in" else "PAGAMENTO",
            "paymentType": "A_PRAZO" if part else "A_VISTA",
            "transactionName": name,
            "payeeMCC": mcc,
            "amount": money(cents),
            "brazilianAmount": money(cents),
            "transactionDateTime": when + "T15:00:00.000Z",
            "billPostDate": post.isoformat(),
            "identificationNumber": "0000",
        }
        if part:
            row["chargeIdentificator"], row["chargeNumber"] = part
        if not late:
            self.card.append(row)
        if post <= LAST:
            self.billed.setdefault(post.isoformat()[:7], []).append(row)
        seen = self.due(post.isoformat()[:7]) if late else max(bought, post)
        self.tag(
            "card|%s-card|%s" % (self.name, number), post, bought, way, cents, name, group, seen
        )

    @staticmethod
    def due(month: str) -> dt.date:
        year, number = int(month[:4]), int(month[5:])
        return dt.date(year + number // 12, number % 12 + 1, 8)

    def settle_bill(self, month: str, total: int | None = None) -> None:
        rows = self.billed.get(month, [])
        if total is None:
            total = sum(
                round(float(r["amount"]["amount"]) * 100)
                * (1 if r["creditDebitType"] == "DEBITO" else -1)
                for r in rows
            )
        paid, bill_id = self.due(month).isoformat(), self.name + "-bill-" + month
        self.pay(paid, "PAGAMENTO FATURA CARTAO", "CARTAO", total, "bill")
        self.bills.append(
            {
                "bill": {
                    "billId": bill_id,
                    "dueDate": paid,
                    "billClosingDate": month + "-28",
                    "isInstalment": False,
                    "billTotalAmount": money(total),
                    "billMinimumAmount": money(total // 10),
                    "payments": [
                        {
                            "valueType": "VALOR_PAGAMENTO_FATURA_REALIZADO",
                            "paymentDate": paid,
                            "paymentMode": "DEBITO_CONTA_CORRENTE",
                            **money(total),
                        }
                    ],
                },
                "transactions": [dict(r, billId=bill_id) for r in rows],
            }
        )

    def save(self) -> None:
        detail = {
            "data": {"type": "CONTA_DEPOSITO_A_VISTA", "subtype": "INDIVIDUAL", "currency": "BRL"}
        }
        files = {
            "export/accounts": [
                {
                    "id": self.name + "-account",
                    "detail": detail,
                    "transactions": sorted(
                        self.account, key=lambda r: (r["transactionDateTime"], r["transactionId"])
                    ),
                    "transactions_current": [],
                }
            ],
            "export/credit_cards": [
                {
                    "id": self.name + "-card",
                    "list_metadata": {
                        "creditCardNetwork": "VISA",
                        "productType": "GOLD",
                        "name": "CARTAO",
                    },
                    "transactions": sorted(
                        self.card, key=lambda r: (r["transactionDateTime"], r["transactionId"])
                    ),
                    "transactions_current": [],
                    "bills": self.bills,
                }
            ],
            "export/credit_operations": {"loans": [], "financings": []},
            "export/exchanges": [],
            "key": sorted(self.key, key=lambda r: (r["day"], r["id"])),
        }
        for name, value in files.items():
            with open(
                os.path.join(HERE, "users", self.name, name + ".json"), "w", encoding="utf-8"
            ) as handle:
                json.dump(value, handle, ensure_ascii=False, indent=1)
                handle.write("\n")


def build() -> House:
    h = House()
    for m in range(1, 9):
        d = "2026-%02d-" % m
        h.pay(
            d + "02",
            "SALARIO EDITORA HORIZONTE",
            "FOLHA_PAGAMENTO",
            920000,
            "salary",
            "11111111000909",
            "in",
        )
        h.pay(d + "05", "PIX ENVIADO MARIA HELENA SOUZA", "PIX", 195000, "person", MARIA_H)
        h.pay(d + "18", "PIX ENVIADO MARIA ELENA SOUSA", "PIX", h.vary(90, 160), "person", MARIA_E)
        h.pay(d + "07", "COLEGIO JARDIM AZUL", "BOLETO", 148000, "education", "22222222003101")
        h.pay(
            d + "10", "CONDOMINIO RESIDENCIAL PARQUE", "BOLETO", 62000, "housing", "22222222003202"
        )
        h.pay(d + "11", "TRANSFERENCIA MESMA TITULARIDADE", "PIX", 80000, "own", HOLDER)
        h.pay(
            d + "14",
            "COMPANHIA DE ENERGIA DO VALE",
            "CONVENIO_ARRECADACAO",
            h.vary(140, 230),
            "utilities",
            "22222222003303",
        )
        h.pay(d + "16", "INTERNET RAPIDA FIBRA", "BOLETO", 10990, "utilities", "22222222003404")
        for n in ("03", "10", "17", "24"):
            h.buy(d + n, "SUPERMERCADO NOVA ERA", 5411, h.vary(260, 340), "groceries")
        for n in ("08", "21"):
            h.buy(d + n, "MERCADINHO DO ZE", 5411, h.vary(30, 90), "groceries")
        for n in ("04", "12", "25"):
            h.buy(d + n, "CANTINA BELLA", 5812, h.vary(70, 160), "restaurants")
        for n in ("09", "20"):
            h.buy(d + n, "LANCHONETE DO PARQUE", 5814, h.vary(20, 55), "restaurants")
        for n in ("06", "19"):
            h.buy(d + n, "POSTO BANDEIRA", 5541, h.vary(150, 240), "transport")
        h.buy(d + "15", "PET SHOP FOCINHO", 5995, h.vary(90, 180), "dog")
        h.buy(d + "13", "STREAMING LUMEN", 4899, 3990, "subscriptions")
        h.buy(d + "22", "DROGARIA POPULAR", 5912, h.vary(30, 120), "health")
        if m in (3, 5, 8):
            h.buy(d + "23", "CLINICA VETERINARIA AMIGO BICHO", 742, h.vary(180, 320), "dog")
    h.pay(
        "2026-01-01",
        "PIX ENVIADO ESTACIONAMENTO CENTRAL",
        "PIX",
        1200,
        "transport",
        "22222222003707",
    )
    # May brings six payees never seen before, in few rows. August brings many rows, all from known payees.
    for day, name, mcc, cents, group in (
        ("02", "POUSADA SERRA VERDE", 7011, 38000, "travel"),
        ("02", "CAFE DA ESTACAO", 5814, 3450, "restaurants"),
        ("03", "MUSEU DO VALE", 7991, 4000, "leisure"),
        ("16", "LIVRARIA PAGINA UM", 5942, 8790, "leisure"),
        ("28", "OTICA CLAREZA", 8043, 24500, "health"),
        ("29", "FLORICULTURA LIRIO", 5992, 7200, "shopping"),
    ):
        h.buy("2026-05-" + day, name, mcc, cents, group)
    for part in range(1, 30):
        h.buy("2026-08-%02d" % part, "LANCHONETE DO PARQUE", 5814, h.vary(15, 40), "restaurants")
        h.buy("2026-08-%02d" % part, "MERCADINHO DO ZE", 5411, h.vary(10, 45), "groceries")
    h.pay(
        "2026-02-12",
        "PREFEITURA MUNICIPAL IPTU COTA UNICA",
        "CONVENIO_ARRECADACAO",
        264000,
        "tax",
        "22222222003505",
    )
    h.pay("2026-04-16", "MUDANCAS RAPIDAS", "BOLETO", 187000, "moving", "22222222003606")
    h.pay("2026-05-20", "", "OUTROS", 230000, "nameless")
    h.buy("2026-06-18", "ELETRO NORTE", 5722, 319900, "shopping")
    h.pay("2026-03-09", "PIX ENVIADO JOAO PEDRO LIMA", "PIX", 6000, "person", JOAO)
    h.pay("2026-06-10", "PIX ENVIADO JOAO PEDRO LIMA", "PIX", 70000, "person", JOAO)
    h.pay("2026-06-24", "PIX RECEBIDO JOAO PEDRO LIMA", "PIX", 70000, "person", JOAO, "in")
    h.buy("2026-02-14", "LOJA TEAR", 5651, 9890, "shopping")
    h.buy("2026-04-14", "LOJA TEAR", 5651, 28900, "shopping")
    h.buy("2026-05-11", "LOJA TEAR", 5651, 28900, "refund", way="in")
    for part in range(1, 4):
        h.buy(
            "2026-02-05",
            "NOTEBOOK E CIA",
            5732,
            45000,
            "shopping",
            (part, 3),
            "2026-%02d-06" % (part + 1),
        )
    for part in range(1, 11):
        h.buy(
            "2026-03-07",
            "MOVEIS CASA CLARA",
            5712,
            28990,
            "shopping",
            (part, 10),
            "2026-%02d-08" % (part + 2),
        )
    h.buy("2026-07-26", "SUPERMERCADO NOVA ERA", 5411, 9640, "groceries", late=True)
    h.settle_bill("2025-12", 187350)
    for m in range(1, 8):
        h.settle_bill("2026-%02d" % m)
    return h


if __name__ == "__main__":
    house = build()
    house.save()
    print(len(house.key), "rows")

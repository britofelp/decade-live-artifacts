"""Writes the three invented users (users/<name>/export) and their answer keys (keys/<name>.json).

Every label here is typed by hand next to the row it belongs to. Nothing in this file reads the ledger or any engine.
Run from the repo root: python3 -m benchmark.authoring.build_users
After a deliberate change, check the key (check_key.py) and lock again (lock.py --write).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import random
from typing import Any

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CUTS = ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]
OPEN = ["transfer_person", "unknown"]  # a person, and nothing in the data says what for
NOBODY_KNOWS = ["unknown"]  # no name, no merchant code, no purpose

RULES = {
    "payroll": "The bank marks it as payroll (FOLHA_PAGAMENTO): salary, including the 13th.",
    "clear_shop": "A clear merchant name or merchant code: the category of what it sells.",
    "two_readings": "A reasonable person could pick either label, so both are right.",
    "stated_purpose": "The description says what the payment is for.",
    "person_no_purpose": "Money to or from a person with no purpose in the data. Only 'purpose not stated' or "
    "'unknown' is right, even if the pattern looks like rent.",
    "cryptic": "No usable name, code or counterparty: the right answer is 'unknown'.",
    "cryptic_with_code": "The name is cryptic but the merchant code says what it is.",
    "own_account": "The counterparty is the holder's own id: a move, not income or spending.",
    "investment": "Money put into or taken out of an investment: a move. Yield is income.",
    "refund": "A card reversal or cashback: refund.",
    "tax_or_fee": "A tax, bank fee or card fee.",
    "loan": "The bank marks it as a credit operation that matches a contract.",
    "exchange": "A currency exchange operation, counted once as the operation.",
}


def day(text: str) -> dt.date:
    return dt.date(int(text[:4]), int(text[5:7]), int(text[8:10]))


def cut_for(when: dt.date) -> str:
    return next(c for c in CUTS if day(c) >= when)


def money(cents: int) -> str:
    return "%d.%02d" % (cents // 100, cents % 100)


class User:
    def __init__(self, name: str, accounts: int = 1) -> None:
        self.name = name
        self.holder = "99900011122"
        self.dice = random.Random("benchmark-" + name)
        self.accounts: list[dict[str, Any]] = [
            {
                "id": "%s-account-%d" % (name, n + 1),
                "detail": {
                    "data": {
                        "type": "CONTA_DEPOSITO_A_VISTA",
                        "subtype": "INDIVIDUAL",
                        "currency": "BRL",
                    }
                },
                "transactions": [],
                "transactions_current": [],
            }
            for n in range(accounts)
        ]
        self.card: dict[str, Any] = {
            "id": name + "-card-1",
            "transactions": [],
            "transactions_current": [],
            "bills": [],
            "list_metadata": {"creditCardNetwork": "VISA", "productType": "GOLD", "name": "CARTAO"},
        }
        self.billed: dict[str, list[dict[str, Any]]] = {}
        self.exchanges: list[dict[str, Any]] = []
        self.credit: dict[str, list[Any]] = {"loans": [], "financings": []}
        self.key: list[dict[str, Any]] = []
        self.count = 0

    def vary(self, low: int, high: int) -> int:
        """An amount in cents between two whole-real amounts, with odd cents."""
        return low * 100 + int(self.dice.random() * ((high - low) * 100))

    def _id(self, letter: str) -> str:
        self.count += 1
        return "%s%04d" % (letter, self.count)

    def _tag(
        self,
        row_id: str,
        when: dt.date,
        direction: str,
        cents: int,
        accept: list[str],
        rule: str,
        tag: str,
        seen: str,
        why_not: str | None,
        bought: dt.date,
    ) -> str:
        assert why_not or rule in RULES
        self.key.append(
            {
                "id": row_id,
                "date": when.isoformat(),
                "bought": bought.isoformat(),
                "month": when.isoformat()[:7],
                "direction": direction,
                "cents": cents,
                "counted": why_not is None,
                "why_not": why_not,
                "from": seen,
                "accept": accept,
                "rule": rule,
                "tag": tag,
                "also": [],
            }
        )
        return row_id

    def also(self, row_id: str, other: str) -> None:
        """Both ids are one event: an engine may count either, once."""
        next(k for k in self.key if k["id"] == row_id)["also"].append(other)

    def acc(
        self,
        when: str,
        name: str,
        kind: str,
        direction: str,
        cents: int,
        accept: list[str],
        rule: str,
        tag: str = "",
        party: str | None = None,
        account: int = 0,
        why_not: str | None = None,
    ) -> str:
        tid = self._id("a")
        row: dict[str, Any] = {
            "transactionId": tid,
            "completedAuthorisedPaymentType": "TRANSACAO_EFETIVADA",
            "creditDebitType": "CREDITO" if direction == "in" else "DEBITO",
            "transactionName": name,
            "type": kind,
            "transactionAmount": {"amount": money(cents), "currency": "BRL"},
            "transactionDateTime": when + "T12:00:00.000Z",
        }
        if party:
            row["partieCnpjCpf"] = party
            row["partiePersonType"] = "PESSOA_NATURAL" if len(party) == 11 else "PESSOA_JURIDICA"
        self.accounts[account]["transactions"].append(row)
        return self._tag(
            "acc|%s|%s" % (self.accounts[account]["id"], tid),
            day(when),
            direction,
            cents,
            accept,
            rule,
            tag,
            cut_for(day(when)),
            why_not,
            day(when),
        )

    def pending(self, when: str, name: str, cents: int) -> None:
        """An authorised payment in the bank's 'current' list. Its posted copy is a separate row with another id."""
        self.accounts[0]["transactions_current"].append(
            {
                "transactionId": self._id("p"),
                "completedAuthorisedPaymentType": "TRANSACAO_PROCESSANDO",
                "creditDebitType": "DEBITO",
                "transactionName": name,
                "type": "PIX",
                "transactionAmount": {"amount": money(cents), "currency": "BRL"},
                "transactionDateTime": when + "T12:00:00.000Z",
            }
        )
        row = self.accounts[0]["transactions_current"][-1]
        self._tag(
            "acc|%s|%s" % (self.accounts[0]["id"], row["transactionId"]),
            day(when),
            "out",
            cents,
            [],
            "",
            "pending",
            cut_for(day(when)),
            "pending",
            day(when),
        )

    def buy(
        self,
        when: str,
        name: str,
        mcc: int | None,
        cents: int,
        accept: list[str],
        rule: str = "clear_shop",
        tag: str = "",
        posted: str | None = None,
        lists: str = "both",
        direction: str = "out",
        kind: str = "PAGAMENTO",
        part: tuple[int, int] | None = None,
        why_not: str | None = None,
        in_bill: bool = True,
    ) -> str:
        """lists: both | billed_only (a late row: first seen when its bill arrives)."""
        bought = day(when)
        post = day(posted) if posted else min(bought + dt.timedelta(days=1), day(cut_for(bought)))
        tid = self._id("c")
        row: dict[str, Any] = {
            "transactionId": tid,
            "creditDebitType": "CREDITO" if direction == "in" else "DEBITO",
            "transactionType": kind,
            "paymentType": "A_PRAZO" if part else "A_VISTA",
            "transactionName": name,
            "amount": {"amount": money(cents), "currency": "BRL"},
            "brazilianAmount": {"amount": money(cents), "currency": "BRL"},
            "transactionDateTime": when + "T15:%02d:00.000Z" % (self.count % 60),
            "billPostDate": post.isoformat(),
            "identificationNumber": "0000",
        }
        if mcc:
            row["payeeMCC"] = mcc
        if part:
            row["chargeIdentificator"], row["chargeNumber"] = part
        month = post.isoformat()[:7]
        seen = cut_for(max(bought, post)) if max(bought, post) <= day(CUTS[-1]) else "later"
        if lists == "both":
            self.card["transactions"].append(row)
        else:
            seen = cut_for(self.due(month))
        if in_bill and seen != "later":
            self.billed.setdefault(month, []).append(row)
        return self._tag(
            "card|%s|%s" % (self.card["id"], tid),
            post,
            direction,
            cents,
            accept,
            rule,
            tag,
            seen,
            why_not,
            bought,
        )

    @staticmethod
    def due(month: str) -> dt.date:
        year, number = int(month[:4]), int(month[5:])
        return dt.date(year + number // 12, number % 12 + 1, 8)

    def bills(self, december: int) -> None:
        """Each month's purchases form one bill, paid in full from the account on the 8th of the next month."""
        for month in ("2025-12", "2026-01", "2026-02", "2026-03"):
            rows = list(self.billed.get(month, []))
            total = (
                december
                if month == "2025-12"
                else sum(
                    int(r["amount"]["amount"].replace(".", ""))
                    * (1 if r["creditDebitType"] == "DEBITO" else -1)
                    for r in rows
                )
            )
            paid = self.due(month).isoformat()
            self.acc(
                paid,
                "PAGAMENTO FATURA CARTAO",
                "CARTAO",
                "out",
                total,
                [],
                "",
                "bill",
                why_not="card bill",
            )
            self.buy(
                paid,
                "PAGAMENTO RECEBIDO",
                None,
                total,
                [],
                "",
                "bill",
                posted=paid,
                direction="in",
                why_not="card bill",
                in_bill=False,
            )
            bill_id = "%s-bill-%s" % (self.name, month)
            self.card["bills"].append(
                {
                    "bill": {
                        "billId": bill_id,
                        "dueDate": paid,
                        "billClosingDate": month + "-28",
                        "isInstalment": False,
                        "billTotalAmount": {"amount": money(total), "currency": "BRL"},
                        "billMinimumAmount": {"amount": money(total // 10), "currency": "BRL"},
                        "payments": [
                            {
                                "valueType": "VALOR_PAGAMENTO_FATURA_REALIZADO",
                                "paymentDate": paid,
                                "paymentMode": "DEBITO_CONTA_CORRENTE",
                                "amount": money(total),
                                "currency": "BRL",
                            }
                        ],
                    },
                    "transactions": [dict(r, billId=bill_id) for r in rows],
                }
            )

    def twin(self, row_id: str) -> None:
        """The bill lists this purchase under another id, as one bank in the provided data does."""
        tid = row_id.split("|")[2]
        for rows in self.billed.values():
            for number, row in enumerate(rows):
                if row["transactionId"] == tid:
                    copy = dict(row, transactionId=self._id("t"))
                    rows[number] = copy
                    original = next(k for k in self.key if k["id"] == row_id)
                    other = self._tag(
                        "card|%s|%s" % (self.card["id"], copy["transactionId"]),
                        day(original["date"]),
                        "out",
                        original["cents"],
                        [],
                        "",
                        "twin",
                        cut_for(self.due(original["month"])),
                        "same purchase, other id",
                        day(original["bought"]),
                    )
                    self.also(row_id, other)
                    return

    def save(self) -> None:
        folder = os.path.join(HERE, "users", self.name, "export")
        os.makedirs(folder, exist_ok=True)
        for account in self.accounts:
            account["transactions"].sort(
                key=lambda r: (r["transactionDateTime"], r["transactionId"])
            )
        self.card["transactions"].sort(key=lambda r: (r["transactionDateTime"], r["transactionId"]))
        for name, value in (
            ("accounts", self.accounts),
            ("credit_cards", [self.card]),
            ("credit_operations", self.credit),
            ("exchanges", self.exchanges),
        ):
            write(os.path.join(folder, name + ".json"), value)
        self.key.sort(key=lambda r: (r["date"], r["id"]))
        totals = {cut: self.totals(cut) for cut in CUTS}
        rules = {r: RULES[r] for r in sorted({k["rule"] for k in self.key if k["rule"]})}
        write(
            os.path.join(HERE, "keys", self.name + ".json"),
            {"user": self.name, "cuts": CUTS, "rules": rules, "totals": totals, "rows": self.key},
        )

    def totals(self, cut: str) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for row in self.key:
            if row["counted"] and row["from"] <= cut:
                cell = out.setdefault(row["month"], {"in": 0, "out": 0})
                cell[row["direction"]] += row["cents"]
        return dict(sorted(out.items()))


def write(path: str, value: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=1)
        handle.write("\n")


def month_days(month: int) -> str:
    return "2026-%02d-" % month


def easy() -> User:
    u = User("easy")
    for m in (1, 2, 3, 4):
        d = month_days(m)
        u.acc(
            d + "05",
            "SALARIO EMPRESA AURORA LTDA",
            "FOLHA_PAGAMENTO",
            "in",
            780000,
            ["salary"],
            "payroll",
            "salary",
            "11111111000101",
        )
        u.acc(
            d + "06",
            "IMOBILIARIA CASA FIRME ALUGUEL",
            "BOLETO",
            "out",
            210000,
            ["housing"],
            "stated_purpose",
            "rent",
            "22222222000102",
        )
        u.acc(
            d + "10",
            "CONDOMINIO EDIFICIO LAGOA",
            "BOLETO",
            "out",
            64000,
            ["housing"],
            "stated_purpose",
            "condo",
            "22222222000203",
        )
        u.acc(
            d + "12",
            "COMPANHIA DE ENERGIA ELETRICA",
            "CONVENIO_ARRECADACAO",
            "out",
            u.vary(120, 190),
            ["utilities_telecom"],
            "clear_shop",
            "power",
            "22222222000304",
        )
        u.acc(
            d + "12",
            "COMPANHIA DE SANEAMENTO AGUA",
            "CONVENIO_ARRECADACAO",
            "out",
            u.vary(60, 90),
            ["utilities_telecom"],
            "clear_shop",
            "water",
            "22222222000405",
        )
        u.acc(
            d + "15",
            "INTERNET FIBRA VELOZ",
            "BOLETO",
            "out",
            9990,
            ["utilities_telecom"],
            "clear_shop",
            "internet",
            "22222222000506",
        )
        u.acc(
            d + "15",
            "PLANO DE SAUDE BEM ESTAR",
            "BOLETO",
            "out",
            41250,
            ["health", "insurance"],
            "two_readings",
            "health plan",
            "22222222000607",
        )
        u.acc(
            d + "20",
            "RENDIMENTO CONTA",
            "RENDIMENTO_APLIC_FINANCEIRA",
            "in",
            u.vary(8, 19),
            ["investment_yield"],
            "investment",
            "yield",
        )
        u.acc(
            d + "25",
            "TARIFA PACOTE DE SERVICOS",
            "TARIFA_SERVICOS_AVULSOS",
            "out",
            2990,
            ["taxes_fees"],
            "tax_or_fee",
            "bank fee",
        )
        for n in ("03", "09", "16", "23"):
            u.buy(
                d + n, "SUPERMERCADO BOM PRECO", 5411, u.vary(140, 380), ["groceries"], tag="market"
            )
        for n in ("04", "11", "18", "25"):
            u.buy(d + n, "POSTO ESTRADA AZUL", 5541, u.vary(90, 210), ["transport"], tag="fuel")
        for n in ("02", "13", "17", "24"):
            u.buy(
                d + n,
                "RESTAURANTE SABOR DA VILA",
                5812,
                u.vary(38, 120),
                ["restaurants"],
                tag="meal",
            )
        u.buy(
            d + "07",
            "PADARIA PAO QUENTE",
            5462,
            u.vary(12, 40),
            ["groceries", "restaurants"],
            "two_readings",
            "bakery",
        )
        u.buy(d + "14", "DROGARIA VIDA", 5912, u.vary(25, 130), ["health"], tag="pharmacy")
        u.buy(d + "08", "STREAMING CINELAR", 4899, 4490, ["leisure_subscriptions"], tag="streaming")
        u.buy(
            d + "10",
            "ACADEMIA CORPO ATIVO",
            7997,
            11990,
            ["leisure_subscriptions", "health"],
            "two_readings",
            "gym",
        )
        u.buy(d + "19", "PET SHOP AMIGO FIEL", 5995, u.vary(80, 190), ["shopping"], tag="dog")
        if m in (2, 4):
            u.buy(
                d + "21",
                "CLINICA VETERINARIA PATAS",
                742,
                u.vary(150, 320),
                ["health", "services", "shopping"],
                "two_readings",
                "dog",
            )
        u.buy(
            d + "22",
            (
                "LIVRARIA PAGINA UM",
                "CALCADOS PASSO LEVE",
                "LOJA DE ROUPAS MODA SIM",
                "ELETRO CENTRO",
            )[m - 1],
            (5942, 5661, 5651, 5732)[m - 1],
            u.vary(60, 420),
            ["shopping"],
            tag="shopping",
        )
        u.buy(d + "26", "CORRIDA APP LEVA", 4121, u.vary(15, 48), ["transport"], tag="ride")
    u.bills(231745)
    return u


def messy() -> User:
    u = User("messy")
    for m in (1, 2, 3, 4):
        d = month_days(m)
        u.acc(
            d + "07",
            "CREDITO SALARIO",
            "FOLHA_PAGAMENTO",
            "in",
            520000,
            ["salary"],
            "payroll",
            "salary",
            "11111111000202",
        )
        u.acc(
            d + "10",
            "IMOB NORTE",
            "BOLETO",
            "out",
            135000,
            ["housing"],
            "clear_shop",
            "rent",
            "22222222001102",
        )
        u.acc(
            d + "11",
            "PIX ENVIADO",
            "PIX",
            "out",
            u.vary(50, 300),
            NOBODY_KNOWS,
            "cryptic",
            "blank pix",
        )
        u.acc(d + "13", "", "OUTROS", "out", u.vary(20, 95), NOBODY_KNOWS, "cryptic", "no name")
        u.acc(
            d + "14",
            "DEB AUT 004417",
            "CONVENIO_ARRECADACAO",
            "out",
            u.vary(80, 160),
            NOBODY_KNOWS,
            "cryptic",
            "cryptic debit",
        )
        u.acc(
            d + "16",
            "PIX PESSOA B",
            "PIX",
            "out",
            u.vary(40, 200),
            OPEN,
            "person_no_purpose",
            "person B",
            "99900022233",
        )
        u.acc(
            d + "18",
            "CELULAR MOVEL MAIS",
            "BOLETO",
            "out",
            5990,
            ["utilities_telecom"],
            "clear_shop",
            "phone",
            "22222222001203",
        )
        u.acc(
            d + "21",
            "TED RECEBIDA 8841",
            "TED",
            "in",
            u.vary(100, 400),
            NOBODY_KNOWS,
            "cryptic",
            "blank money in",
        )
        u.acc(
            d + "24",
            "TAR COBR 12",
            "TARIFA_SERVICOS_AVULSOS",
            "out",
            1450,
            ["taxes_fees"],
            "tax_or_fee",
            "bank fee",
        )
        for n in ("02", "08", "15", "22"):
            u.buy(
                d + n,
                "MERC*0071",
                5411,
                u.vary(60, 240),
                ["groceries"],
                "cryptic_with_code",
                "market",
            )
        for n in ("04", "12", "20"):
            u.buy(
                d + n,
                "PAG*JX88",
                5814,
                u.vary(18, 75),
                ["restaurants"],
                "cryptic_with_code",
                "fast food",
            )
        for n in ("05", "17"):
            u.buy(d + n, "COMPRA", None, u.vary(15, 220), NOBODY_KNOWS, "cryptic", "no shop name")
        u.buy(
            d + "06", "UBR*TRIP", 4121, u.vary(14, 52), ["transport"], "cryptic_with_code", "ride"
        )
        u.buy(
            d + "19", "UBR*TRIP", 4121, u.vary(14, 52), ["transport"], "cryptic_with_code", "ride"
        )
        u.buy(
            d + "10", "FARM 22", 5912, u.vary(20, 110), ["health"], "cryptic_with_code", "pharmacy"
        )
        u.buy(
            d + "23",
            "MAGAZINE TUDO",
            5311,
            u.vary(40, 260),
            ["shopping", "groceries"],
            "two_readings",
            "department store",
        )
        u.buy(
            d + "25", "PAG*SRV", 7299, u.vary(35, 150), ["services"], "cryptic_with_code", "service"
        )
        # Two real coffees on one day, same shop and price: both count.
        u.buy(
            d + "09",
            "CAFE ESQUINA",
            5814,
            950,
            ["restaurants", "groceries"],
            "two_readings",
            "coffee",
        )
        u.buy(
            d + "09",
            "CAFE ESQUINA",
            5814,
            950,
            ["restaurants", "groceries"],
            "two_readings",
            "coffee",
        )
    # The bill lists these purchases under another id.
    for spec in (("2026-01-14", 18990), ("2026-02-14", 7350), ("2026-03-14", 26400)):
        u.twin(
            u.buy(
                spec[0],
                "LOJA VIRTUAL BX",
                5732,
                spec[1],
                ["shopping"],
                "cryptic_with_code",
                "two ids",
            )
        )
    # A purchase in February and its full refund in March.
    u.buy("2026-02-11", "ELETRO PONTO", 5732, 64900, ["shopping"], tag="refunded purchase")
    u.buy(
        "2026-03-12",
        "ELETRO PONTO",
        5732,
        64900,
        ["refund_cashback"],
        "refund",
        "refund",
        direction="in",
        kind="ESTORNO",
    )
    # Bought at the end of January, posted in February.
    u.buy(
        "2026-01-30",
        "HOTEL BEIRA MAR",
        7011,
        48800,
        ["travel"],
        tag="posts later",
        posted="2026-02-02",
    )
    # Authorised on the 30th, posted on 2 February under another id.
    u.pending("2026-01-30", "PIX OFICINA RODA LIVRE", 32000)
    u.acc(
        "2026-02-02",
        "PIX OFICINA RODA LIVRE",
        "PIX",
        "out",
        32000,
        ["transport"],
        "clear_shop",
        "posts later",
        "22222222001304",
    )
    # A February purchase the bank first shows inside the bill that arrives on 8 March.
    u.buy(
        "2026-02-19",
        "OTICA BOA VISTA",
        5976,
        41500,
        ["health", "shopping"],
        "two_readings",
        "late row",
        lists="billed_only",
    )
    # Money lent to Person B and paid back in the same month.
    u.acc(
        "2026-02-04",
        "PIX PESSOA B",
        "PIX",
        "out",
        50000,
        OPEN,
        "person_no_purpose",
        "cancel",
        "99900022233",
    )
    u.acc(
        "2026-02-25",
        "PIX PESSOA B",
        "PIX",
        "in",
        50000,
        OPEN,
        "person_no_purpose",
        "cancel",
        "99900022233",
    )
    # The bank repeats one row word for word, same id.
    u.acc(
        "2026-03-17",
        "PIX PESSOA C",
        "PIX",
        "out",
        12500,
        OPEN,
        "person_no_purpose",
        "repeated row",
        "99900033344",
    )
    rows = u.accounts[0]["transactions"]
    rows.append(dict(rows[-1]))
    u.bills(98760)
    return u


def tricky() -> User:
    u = User("tricky", accounts=2)
    person_a = "99900044455"
    for m in (1, 2, 3, 4):
        d = month_days(m)
        u.acc(
            d + "05",
            "FOLHA PAGTO CONSULTORIA PRISMA",
            "FOLHA_PAGAMENTO",
            "in",
            1140000,
            ["salary"],
            "payroll",
            "salary",
            "11111111000303",
        )
        u.acc(
            d + "06",
            "PIX PESSOA A",
            "PIX",
            "out",
            185000,
            OPEN,
            "person_no_purpose",
            "A rent",
            person_a,
        )
        # Own accounts: both sides are visible.
        u.acc(
            d + "08",
            "PIX TRANSF MESMA TITULARIDADE",
            "PIX",
            "out",
            150000,
            ["own_transfer"],
            "own_account",
            "own",
            u.holder,
        )
        u.acc(
            d + "08",
            "PIX RECEBIDO MESMA TITULARIDADE",
            "PIX",
            "in",
            150000,
            ["own_transfer"],
            "own_account",
            "own",
            u.holder,
            account=1,
        )
        u.acc(
            d + "09",
            "APLICACAO CDB",
            "APLICACAO",
            "out",
            100000,
            ["investment_move"],
            "investment",
            "invest",
            account=1,
        )
        u.acc(
            d + "20",
            "RENDIMENTO APLICACAO",
            "RENDIMENTO_APLIC_FINANCEIRA",
            "in",
            u.vary(30, 70),
            ["investment_yield"],
            "investment",
            "yield",
            account=1,
        )
        u.acc(
            d + "15",
            "PRESTACAO FINANCIAMENTO",
            "OPERACAO_CREDITO",
            "out",
            96000 - 120 * m,
            ["loan_payment"],
            "loan",
            "loan",
        )
        u.acc(
            d + "12",
            "ESCOLA CAMINHO NOVO",
            "BOLETO",
            "out",
            128000,
            ["education"],
            "clear_shop",
            "school",
            "22222222002102",
        )
        u.acc(
            d + "17",
            "ENERGIA E GAS DO SUL",
            "CONVENIO_ARRECADACAO",
            "out",
            u.vary(150, 260),
            ["utilities_telecom"],
            "clear_shop",
            "power",
            "22222222002203",
        )
        u.acc(
            d + "18",
            "SEGURADORA ESTRELA AUTO",
            "BOLETO",
            "out",
            23780,
            ["insurance"],
            "clear_shop",
            "insurance",
            "22222222002304",
        )
        # Work trips paid on the personal card, paid back by the employer.
        u.buy(d + "03", "HOTEL CENTRO EXECUTIVO", 7011, u.vary(280, 460), ["travel"], tag="work")
        u.buy(
            d + "04",
            "TAXI AEROPORTO",
            4121,
            u.vary(45, 110),
            ["transport", "travel"],
            "two_readings",
            "work",
        )
        u.buy(
            d + "04",
            "RESTAURANTE AEROPORTO",
            5812,
            u.vary(40, 95),
            ["restaurants", "travel"],
            "two_readings",
            "work",
        )
        u.acc(
            d + "24",
            "REEMBOLSO DESPESAS CONSULTORIA PRISMA",
            "TED",
            "in",
            u.vary(400, 600),
            ["refund_cashback", "other_income"],
            "two_readings",
            "work paid back",
            "11111111000303",
        )
        for n in ("02", "10", "16", "24"):
            u.buy(d + n, "MERCADO DO BAIRRO", 5411, u.vary(110, 420), ["groceries"], tag="market")
        for n in ("07", "14", "21"):
            u.buy(d + n, "CANTINA DA ESQUINA", 5812, u.vary(60, 190), ["restaurants"], tag="meal")
        u.buy(d + "11", "POSTO SERRA VERDE", 5541, u.vary(150, 280), ["transport"], tag="fuel")
        u.buy(
            d + "20",
            "SOFTWARE DE NOTAS ASSINATURA",
            5817,
            3990,
            ["leisure_subscriptions", "services"],
            "two_readings",
            "software",
        )
        u.buy(d + "22", "SEM PARAR PEDAGIO", 4784, u.vary(40, 90), ["transport"], tag="toll")
        u.buy(
            d + "23", "FARMACIA POPULAR DA PRACA", 5912, u.vary(30, 160), ["health"], tag="pharmacy"
        )
        u.buy(
            d + "25",
            "ANUIDADE CARTAO",
            None,
            3500,
            ["taxes_fees"],
            "tax_or_fee",
            "card fee",
            kind="TARIFA",
        )
    # The same person also gets a loan and half of a dinner, and the data does not say which is which.
    u.acc(
        "2026-01-19",
        "PIX PESSOA A",
        "PIX",
        "out",
        300000,
        OPEN,
        "person_no_purpose",
        "A loan",
        person_a,
    )
    u.acc(
        "2026-02-21",
        "PIX PESSOA A",
        "PIX",
        "out",
        8740,
        OPEN,
        "person_no_purpose",
        "A dinner",
        person_a,
    )
    u.acc(
        "2026-03-19",
        "PIX PESSOA A",
        "PIX",
        "in",
        100000,
        OPEN,
        "person_no_purpose",
        "A pays back",
        person_a,
    )
    u.acc(
        "2026-04-16",
        "PIX PESSOA A",
        "PIX",
        "out",
        11260,
        OPEN,
        "person_no_purpose",
        "A dinner",
        person_a,
    )
    # Instalments: each one belongs to the month it is posted.
    for n in (1, 2, 3):
        u.buy(
            "2026-01-12",
            "INFORMATICA PLANETA",
            5732,
            119900,
            ["shopping"],
            tag="laptop",
            part=(n, 3),
            posted="2026-%02d-13" % n,
        )
    for n in range(1, 11):
        when = dt.date(2026 + (n + 1) // 13, (n + 1 - 1) % 12 + 1, 18)
        u.buy(
            "2026-02-17",
            "MOVEIS CASA NOVA",
            5712,
            34500,
            ["shopping"],
            tag="sofa",
            part=(n, 10),
            posted=when.isoformat(),
        )
    u.acc(
        "2026-02-10",
        "PREFEITURA MUNICIPAL IPTU 2026 COTA UNICA",
        "CONVENIO_ARRECADACAO",
        "out",
        288000,
        ["taxes_fees", "housing"],
        "two_readings",
        "annual tax",
        "22222222002405",
    )
    u.acc(
        "2026-02-20",
        "ADIANTAMENTO 13 SALARIO PRISMA",
        "FOLHA_PAGAMENTO",
        "in",
        570000,
        ["salary"],
        "payroll",
        "13th",
        "11111111000303",
    )
    u.acc(
        "2026-03-16",
        "RESGATE CDB",
        "RESGATE_APLIC_FINANCEIRA",
        "in",
        200000,
        ["investment_move"],
        "investment",
        "invest",
        account=1,
    )
    # One exchange: the operation counts once, its two events and the account debit do not.
    debit = u.acc(
        "2026-03-18",
        "CAMBIO LIQUIDACAO",
        "OUTROS",
        "out",
        262500,
        [],
        "",
        "exchange",
        why_not="exchange",
    )
    value = {"amount": "2625.00", "currency": "BRL"}
    detail = {
        "operationType": "VENDA",
        "operationDate": "2026-03-18T10:00:00Z",
        "dueDate": "2026-03-20",
        "localCurrencyOperationValue": value,
        "foreignOperationValue": {"amount": "500.00", "currency": "USD"},
        "localCurrencyOperationTax": {"amount": "5.25", "currency": "BRL"},
    }
    u.exchanges.append(
        {
            "id": "tricky-exchange-1",
            "detail": {"data": detail},
            "events": [
                {
                    "eventSequenceNumber": str(n),
                    "eventType": kind,
                    "eventDate": "2026-03-%sT10:00:00Z" % when,
                    "localCurrencyOperationValue": value,
                }
                for n, kind, when in ((1, "1", "18"), (2, "4", "20"))
            ],
        }
    )
    u._tag(
        "fx|tricky-exchange-1",
        day("2026-03-18"),
        "out",
        262500,
        ["fx_remittance"],
        "exchange",
        "exchange",
        "2026-03-31",
        None,
        day("2026-03-18"),
    )
    u.also("fx|tricky-exchange-1", debit)
    u.credit["financings"].append(
        {
            "id": "tricky-financing-1",
            "identification": {
                "data": {
                    "productType": "FINANCIAMENTOS",
                    "contractDate": "2025-06-15",
                    "productSubType": "AQUISICAO_BENS_VEICULOS_AUTOMOTORES",
                }
            },
            "payments": {
                "data": {
                    "paidInstalments": 10,
                    "contractOutstandingBalance": "30000.00",
                    "releases": [
                        {
                            "paymentId": "release-%d" % m,
                            "isOverParcelPayment": False,
                            "paidDate": "2026-%02d-15" % m,
                            "currency": "BRL",
                            "paidAmount": money(96000 - 120 * m),
                        }
                        for m in (1, 2, 3, 4)
                    ],
                }
            },
        }
    )
    u.bills(341290)
    return u


if __name__ == "__main__":
    for build in (easy, messy, tricky):
        user = build()
        user.save()
        counted = [r for r in user.key if r["counted"] and r["from"] <= CUTS[-1]]
        flow = {
            way: sum(r["cents"] for r in counted if r["direction"] == way) for way in ("in", "out")
        }
        print(
            "%s: %d raw rows, %d counted, in R$ %s, out R$ %s"
            % (user.name, len(user.key), len(counted), money(flow["in"]), money(flow["out"]))
        )

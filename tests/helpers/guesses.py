"""A person whose large payments the fake model can only guess."""

from __future__ import annotations

import json
import os

from tests.helpers.world import CUTS, World, acc, card

from cashflow.web import ui_data as ud

CAR, BOSS, SMALL, BROKER = "10000000000011", "20000000000022", "30000000000033", "40000000000044"
LAST = CUTS[4]


def export():
    tx = []
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [
            acc(
                "pay-%d" % n,
                m + "-05",
                "Salario GRUNTCO LTDA",
                "9000.00",
                "FOLHA_PAGAMENTO",
                "CREDITO",
                BOSS,
            ),
            acc(
                "food-%d" % n,
                m + "-06",
                "Pix enviado ZORBLAT PAGAMENTOS LTDA",
                "5000.00",
                cp="11222333000144",
            ),
            acc("tiny-%d" % n, m + "-07", "Pix enviado WIBBLE PAGAMENTOS LTDA", "3.00", cp=SMALL),
        ]
    tx += [
        acc("car-0", "2026-01-12", "Pix enviado VROOMEX LTDA", "4000.00", cp=CAR),
        acc("back-0", "2026-02-12", "Pix enviado GRUNTCO LTDA", "6000.00", cp=BOSS),
        acc("fund-0", "2026-02-13", "Pix enviado STONKO LTDA", "7000.00", cp=BROKER),
        acc("car-1", "2026-04-12", "Pix enviado VROOMEX LTDA", "2500.00", cp=CAR),
    ]
    return tx, [card("mk-1", "2026-02-09", "Mercado", "5411")]


GUESSES = {
    "default": "shopping",
    "labels": {
        "pix enviado vroomex ltda": "transport",
        "pix enviado gruntco ltda": "services",
        "pix enviado wibble pagamentos ltda": "health",
        "pix enviado stonko ltda": "investment_move",
    },
    "medium": [
        "pix enviado vroomex ltda",
        "pix enviado gruntco ltda",
        "pix enviado wibble pagamentos ltda",
        "pix enviado stonko ltda",
    ],
}


class Guessed(World):
    def build(self, root):
        super().build(root)
        tx, cards = export()
        self.write("accounts", [{"id": "A", "transactions": tx}])
        self.write("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])
        self.fx = os.path.join(self.root, "guesses.json")
        with open(self.fx, "w", encoding="utf-8") as f:
            json.dump(GUESSES, f)
        return self

    def main(self, *a, model=None):
        return super().main(*a, model=model or "fake:" + self.fx)

    def view(self, cut=LAST):
        return ud.View(self.db(), "U7", cut)


def row(v, tid):
    return next(e for e in v.rows if e["key"].endswith("|" + tid))

"""The page over an export where one person is paid in two ways and a second one is paid too."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from unittest import mock

from tests.helpers import page_world as tu
from tests.helpers import world as tj
from tests.helpers.world import CPF, CUTS, PERSON, acc

PLAIN = tj.export
OTHER = "URSULINA FROMAGE"  # invented


def export():
    tx, cards = PLAIN()
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx.append(acc("oth-%d" % n, m + "-18", "Pix enviado " + OTHER, "60.00", cp="99911122233"))
        tx.append(
            acc(
                "sal-%d" % n,
                m + "-25",
                "Pix recebido " + OTHER,
                "90.00",
                direction="CREDITO",
                cp="99911122233",
            )
        )
        if n >= 2:  # the same person, paid another way from the third cut on
            tx.append(
                acc("ted-%d" % n, m + "-20", "TED enviada " + PERSON, "700.00", "TED", cp=CPF)
            )
    return tx, cards


class Review(tu.Ui):
    rows_of = staticmethod(export)

    def setUp(self):
        p = mock.patch.object(tj, "export", self.rows_of)
        p.start()
        self.addCleanup(p.stop)
        super().setUp()
        self.claude = self.app.client = tu.Asker()
        self.app.model = "fake"

    def view(self, c):
        self.app.page(7, c)
        return self.app.views[(7, c)]

    def rows(self, c, part, direction="out"):
        return [
            e
            for e in self.view(c).rows
            if any(e["key"].endswith(x) or "|%s-" % x in e["key"] for x in (part,))
            and e["direction"] == direction
        ]

    def paid(self, c):
        """Rows paid to PERSON, by any means."""
        return [e for e in self.view(c).rows if e["cp_id"] == CPF and e["direction"] == "out"]

    def stored(self, sql, path=None):
        with closing(sqlite3.connect(path or self.app._path(7))) as c:
            return c.execute(sql).fetchall()

    def relabel(self, name, part="Person", direction="out", **more):
        """Reply about the person the request names, by pseudonym."""

        def reply(b):
            who = [
                i
                for i in b["refs"]
                if i["direction"] == direction
                and (i["name"] in b["request"] or len(b["refs"]) == 1)
            ]
            return dict({"op": "reclassify", "ref": who[0]["ref"], "label": name}, **more)

        self.claude.reply = reply

    def yes(self, p):
        return self.app.decide(7, p["id"], p["token"], True)

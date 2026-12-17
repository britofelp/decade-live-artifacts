"""A subscription is one payee with a steady amount, never a kind of shop. Invented data."""

from cashflow.web import texts
from cashflow.web import ui_data as ud
from tests.helpers.world import CUTS, acc, card


def test_only_one_payee_with_a_steady_amount(env):
    tx, cards = [], []
    for n, c in enumerate(CUTS):
        m = c[:7]
        tx += [
            acc(
                "gym-%d" % n,
                m + "-05",
                "Debito GYMNASTIX LTDA",
                "99.00",
                "BOLETO",
                cp="12121212000144",
            )
        ]
        cards += [
            card("tv-%d" % n, m + "-06", "FLIXORAMA", "4899", "40.00"),
            card("kind-%d" % n, m + "-07", "Assinatura e Streaming", "4899", "30.00"),
            card("util-%d" % n, m + "-08", "Utilidades", "4814", "128.00"),
            card(
                "pers-%d" % n, m + "-09", "Servicos Pessoais", "7997", "191.10" if n else "10791.42"
            ),
            card("app-%d" % n, m + "-10", "ZIPPYGAMES", "7997", "%d.00" % (20 + 60 * n)),
        ]
    env.write("accounts", [{"id": "A", "transactions": tx}])
    env.write("credit_cards", [{"id": "K", "transactions": cards, "bills": []}])
    for c in CUTS:
        env.cut(c)
    with texts.use("en"):
        s = ud.subscriptions(ud.View(env.db(), "U7", CUTS[4]))
    assert [i["cents"] for i in s["items"]] == [9900, 4000]
    assert "gymnastix" in s["items"][0]["name"].lower()
    assert s["total"] == 13900

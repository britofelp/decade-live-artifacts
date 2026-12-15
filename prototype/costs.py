"""Facts that help a person decide about their own spending. Code computes them; nothing here says what to cut."""

from decimal import Decimal

import judgment as jd
import privacy as pv
import report
import ui_data as ud
from util import brl

ABOVE, AT_LEAST = 20, 10000  # a category is listed if its month is 20% and R$ 100.00 above its own average
KINDS = {"bank_and_card_fees": "Tarifas do banco e do cartão", "interest": "Juros, multas e encargos", "iof": "IOF",
         "likely_iof_by_its_size": "Provável IOF, reconhecido só pelo tamanho do valor"}


def charge(e, descriptor):
    """Which bank cost a row is, or None: a tax such as IPTU is not one."""
    words, kind = set(pv.tokens(descriptor)), e["tx_type"] or ""
    if "iof" in words:
        return "iof"
    if words & {"juros", "encargos", "multa"} or "JUROS" in kind:
        return "interest"
    if kind.startswith("TARIFA") or words & {"anuidade", "tarifa"}:
        return "bank_and_card_fees"
    return "likely_iof_by_its_size" if e.get("fx_check") == "tax_sized" else None


def facts(v, label):
    """-> (facts for the model, [(name, value)] for the page, the headlines among them, names used)."""
    show, head, names = [], [], []

    def line(name, text, main=False):
        show.append((name, text))
        if main:
            head.append((name, text))

    subs = ud.subscriptions(v)
    out = {"subscriptions_and_fixed_debits": {
        "typical_month": brl(subs["total"]), "items": len(subs["items"]),
        "largest": [{"name": i["name"], "typical_month": brl(i["cents"])} for i in subs["items"][:5]]}}
    names += [i["name"] for i in subs["items"][:5]]
    line("Assinaturas e débitos fixos, por mês", "%s em %d" % (ud.brl_pt(subs["total"]), len(subs["items"])), True)
    for i in subs["items"][:5]:
        line("Por mês, " + i["name"], ud.brl_pt(i["cents"]))

    rec = ud.recurring(v)
    big = rec["items"][:5]
    codes = [i["scope"].split(":")[2] for i in big]
    out["average_monthly_spending"] = {
        "value": brl(rec["total"]), "months": rec["n"], "from": rec["from"], "to": rec["to"], "one_off_part": brl(rec["one"]),
        "largest": [dict({"category": label(c), "value": brl(i["cents"])}, **purpose(c)) for c, i in zip(codes, big)]}
    line("Despesa média por mês, de %s a %s (%s)" % (ud.month_pt(rec["from"]), ud.month_pt(rec["to"]), ud.plural(
        rec["n"], "mês", "meses")), ud.brl_pt(rec["total"]), True)
    line("Parte da média que são pagamentos pontuais", ud.brl_pt(rec["one"]))
    for i in big:
        line("Média por mês, " + i["name"], ud.brl_pt(i["cents"]))

    if len(v.earlier) >= ud.ENOUGH:
        up = []
        for lab in sorted({e["label"] for e, _, _ in v.parts if e["direction"] == "out"} - set(ud.OPEN)):
            ser = v.series("label:out:" + lab)
            now, avg = ser[v.ref_month], v.avg(ser, v.earlier)
            if avg > 0 and now - avg >= AT_LEAST and 100 * now >= (100 + ABOVE) * avg:
                up.append((avg - now, lab, now, avg))
        out["above_own_average"] = {
            "month": v.ref_month, "compared_with_months": len(v.earlier), "listed_from_percent": ABOVE, "listed_from_value": brl(AT_LEAST),
            "categories": [{"category": label(lab), "value": brl(now), "average": brl(avg), "above_by": brl(-d),
                            "above_by_percent": report.pct(Decimal(-d) / avg)} for d, lab, now, avg in sorted(up)[:5]]}
        line("Categorias acima da própria média em %s (a partir de %d%% e %s)" % (
            ud.month_pt(v.ref_month), ABOVE, ud.brl_pt(AT_LEAST)), str(len(up)), True)
        out["above_own_average"]["count"] = len(up)
        for d, lab, now, avg in sorted(up)[:5]:
            line("%s em %s" % (v.label(lab), ud.month_pt(v.ref_month)), "%s, %s (%s) acima da média de %s dos %d meses completos anteriores" % (
                ud.brl_pt(now), ud.brl_pt(-d), ud.pct_pt(Decimal(-d) / avg), ud.brl_pt(avg), len(v.earlier)))

    raw = dict(v.conn.execute("SELECT key, descriptor FROM ledger_entries"))
    got = {k: [0, 0] for k in KINDS}
    for e, _, c in v.parts:
        k = e["direction"] == "out" and e["label"] == "taxes_fees" and charge(e, raw.get(e["key"]) or "")
        if k:
            got[k][0] += c
            got[k][1] += 1
    out["bank_costs"] = {"from": v.months[0], "to": v.cm, "total": brl(sum(c for c, _ in got.values()))}
    line("Tarifas, juros e IOF em todo o período", ud.brl_pt(sum(c for c, _ in got.values())), True)
    for k, name in KINDS.items():
        out["bank_costs"][k] = {"value": brl(got[k][0]), "transactions": got[k][1]}
        if got[k][1] or k != "likely_iof_by_its_size":
            line(name, "%s em %s" % (ud.brl_pt(got[k][0]), ud.plural(got[k][1], "transação", "transações")))
    return out, show, head, names


def purpose(lab):
    """What to say beside a category or payee whose purpose the bank does not give."""
    return {"purpose": "not given by the bank"} if lab in jd.OPEN else {}

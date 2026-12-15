"""Page data for the web UI (ui.py): one user at one cut, as plain dicts. No HTTP here and no model call anywhere.

Every total starts from analyse()'s rows (ledger + decision log) and is checked against analyse()'s own totals; what is
paid regularly comes from report.commitments, the questions from report.top_unknown. Amounts are integer cents. Text
for the reader is in Brazilian Portuguese. People are the store's pseudonyms; decision keys, ledger keys (they hold
bank ids) and raw descriptors stay on the server: the page gets opaque refs.

As of a cut: a view is computed from an in-memory copy of the store holding only what existed at that cut. An answer
given while looking at April is a correction given at the April cut: it covers the payee's older and later rows, in
every cut from April on, and is not there when the reader goes back to March.
"""
import re
import sqlite3
import statistics
from decimal import Decimal

import corrections
import decisions as dec
import judgment as jd
import privacy as pv
import report
from analysis import _add_months, placed, raw_id
from util import month_end, parse_day

LABELS = {
    "salary": "Salário", "investment_yield": "Rendimentos", "refund_cashback": "Reembolsos e cashback",
    "other_income": "Outras receitas", "transfer_person": "Transferências pessoais",
    "own_transfer": "Entre contas próprias", "investment_move": "Aplicações e resgates",
    "card_bill": "Fatura de cartão", "fx_remittance": "Câmbio", "loan_payment": "Empréstimos e financiamentos",
    "housing": "Moradia", "utilities_telecom": "Contas da casa e telefonia", "groceries": "Mercado e padaria",
    "restaurants": "Restaurantes", "transport": "Transporte", "travel": "Viagens", "health": "Saúde",
    "education": "Educação", "shopping": "Compras", "leisure_subscriptions": "Lazer, streaming e software",
    "services": "Serviços", "insurance": "Seguros", "taxes_fees": "Impostos e tarifas", "cash": "Dinheiro em espécie",
    "unknown": "Sem categoria",
}
OPEN = ("unknown", "transfer_person")  # labels that do not say what the money was for
MONTHS = ("janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro").split()
ACCENTS = {"comercio": "comércio", "servicos": "serviços", "servico": "serviço", "eletronicos": "eletrônicos",
           "saude": "saúde", "farmacia": "farmácia", "credito": "crédito", "debito": "débito", "cartao": "cartão",
           "imobiliario": "imobiliário", "transferencia": "transferência", "automatico": "automático",
           "educacao": "educação", "construcao": "construção", "aplicacao": "aplicação", "vestuario": "vestuário",
           "agua": "água", "gas": "gás", "codigo": "código", "holder": "titular"}
REASONS = {  # the rules' reasons, as stored (English) -> as shown
    "exchange operation": "operação de câmbio", "loan payment listed by the lender": "parcela informada pelo credor",
    "credit on the card that is not a bill payment": "crédito no cartão que não é pagamento de fatura",
    "card fee or tax by type or descriptor": "tarifa ou imposto, pelo tipo ou pela descrição",
    "foreign rows whose BRL value is the size of the IOF tax": "compra no exterior com valor do tamanho do IOF",
    "generic label and no MCC: nothing identifies the merchant": "descrição genérica e sem código de atividade (MCC)",
    "bank marks this counterparty as the same holder": "o banco marca este favorecido como o próprio titular",
    "new evidence: bank marks this counterparty as the same holder":
        "dado novo: o banco passou a marcar este favorecido como o próprio titular",
    "bank charge by type or descriptor": "cobrança do banco, pelo tipo ou pela descrição",
    "descriptor says insurance": "a descrição diz seguro",
    "descriptor says refund or cashback": "a descrição diz estorno, reembolso ou cashback",
    "descriptor says yield": "a descrição diz rendimento, juros ou dividendos",
    "descriptor says investment or brokerage": "a descrição diz investimento ou corretora",
    "transfer with a person; purpose not stated": "transferência com uma pessoa; o banco não informa o motivo",
    "card payment with no matching bill payment": "pagamento de cartão sem fatura correspondente",
    "generic descriptor and no counterparty id": "descrição genérica e sem identificação do favorecido",
}
TYPES = {"TRANSFERENCIA_MESMA_INSTITUICAO": "Transferência no mesmo banco", "CARTAO": "Cartão", "OUTROS": "Outros",
         "FOLHA_PAGAMENTO": "Folha de pagamento", "OPERACAO_CREDITO": "Operação de crédito", "BOLETO": "Boleto",
         "PORTABILIDADE_SALARIO": "Portabilidade de salário", "DEPOSITO": "Depósito", "SAQUE": "Saque",
         "RENDIMENTO_APLIC_FINANCEIRA": "Rendimento", "RESGATE_APLIC_FINANCEIRA": "Resgate", "PIX": "PIX",
         "TARIFA_SERVICOS_AVULSOS": "Tarifa", "CONVENIO_ARRECADACAO": "Convênio", "TED": "TED", "DOC": "DOC",
         "ENCARGOS_JUROS_CHEQUE_ESPECIAL": "Juros do cheque especial", "PACOTE_TARIFA_SERVICOS": "Tarifa"}
CAUSES = {"row seen later": "com registro tardio", "became mirror_bill_payment": "de pagamento de fatura, já contado nas compras",
          "became mirror_card_payment": "de crédito de fatura, já contado nas compras"}
PREFIX = re.compile(r"^(pagamento de boleto( outros bancos)?|pagamento de pix qr code|pix (enviado|recebido)|transferencia "
                    r"(enviada|recebida)|ted (enviada|recebida)) (?=\S)", re.I)
WINDOW = 12      # months in the per-category averages
ONE_OFF = 0.05   # a one-off payment is at least this share of the average month's spending


class Refused(Exception):
    """An answer that was not stored; the message is for the person."""


# ------------------------------------------------------------------------------------------ text helpers
def brl_pt(c):
    s = "{:,.2f}".format(Decimal(abs(c)) / 100).replace(",", "x").replace(".", ",").replace("x", ".")
    return "%sR$\u00a0%s" % ("−" if c < 0 else "", s)


def pct_pt(x):
    return ("%.1f%%" % (100 * x)).replace(".", ",").replace("-", "−")


def month_pt(m):
    return "%s de %s" % (MONTHS[int(m[5:7]) - 1], m[:4])


def plural(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def ref(key):
    """Opaque id for the page: letters only, so it can never look like a document number."""
    return "".join(chr(97 + int(c, 16)) for c in pv.short_hash("ui|" + key))


def name_pt(name, dkey=""):
    if name.startswith("Person "):
        return "Pessoa " + name[7:]
    if name.endswith("(name withheld)"):
        return "Empresa %s (nome omitido)" % name.split()[1]
    s = {"Currency exchange": "Câmbio", "Loan payment": "Parcela de empréstimo", "no description": "Sem descrição"}.get(name)
    if not s:
        rest = PREFIX.sub("", name)
        name = rest if any(t not in pv.VOCAB for t in pv.tokens(rest)) else name  # the type column already says PIX or boleto
        s = " ".join(ACCENTS.get(w.lower(), w) for w in name.split())
        s = s[:1].upper() + s[1:]
    if dkey.startswith("label:"):  # a kind of card purchase, not one payee
        mcc = dkey.split("|")[1]
        s += " (vários estabelecimentos%s)" % ("" if mcc == "-" else ", MCC " + mcc)
    return s


def masked(name):
    return name.startswith("Person ") or name.endswith("(name withheld)")


def scrub(text):
    """The person's own words, or a stored reason, as the page may show them: no document number, no holder name."""
    return pv.CPF_LIKE.sub("[número omitido]", pv.mask_holder(text or "")).replace("Holder", "Titular")


# ------------------------------------------------------------------------------------------ one cut
def cuts_of(conn):
    return [r[0] for r in conn.execute("SELECT DISTINCT cut FROM sync_log ORDER BY cut")]


def as_of(conn, cut):
    """In-memory copy holding only what existed at the cut. The store itself is not touched."""
    mem = sqlite3.connect(":memory:", check_same_thread=False)  # the server answers each request on its own thread
    conn.backup(mem)
    for (t,) in mem.execute("SELECT name FROM sqlite_master WHERE type='trigger' AND name LIKE '%no_delete'").fetchall():
        mem.execute("DROP TRIGGER %s" % t)
    for t in ("raw_responses", "sync_log", "llm_calls", "decisions", "corrections"):
        mem.execute("DELETE FROM %s WHERE cut>?" % t, (cut,))
    mem.commit()
    return mem


class View:
    """One user at one cut: ledger, analysis, and every row placed in its month(s). late_names: {decision key: name} at
    the newest cut; a name masked there is masked here too, even if this cut did not yet know it was a person."""

    def __init__(self, store, user, cut, late_names=None):
        self.user, self.cut, self.cm = user, cut, cut[:7]
        self.cuts = cuts_of(store)
        self.conn = as_of(store, cut)
        self.led, self.rows, self.an = report._at(self.conn, cut, user)
        for e in self.rows:
            late = (late_names or {}).get(e["dkey"], "")
            if masked(late) and not masked(e["name"]):
                e["name"] = late
        self.later = store.execute("SELECT COUNT(*) FROM corrections WHERE cut>?", (cut,)).fetchone()[0]
        self.texts = dict(self.conn.execute("SELECT id, text FROM corrections"))
        self.cors = dec.corrections(self.conn, cut)
        self.by_ref = {ref(e["key"]): e for e in self.rows}
        gone = {r["row"] for r in self.an["rows"] if r["cancelled_by"]}
        spreads = [c for c in self.cors if c["kind"] == "spread"]
        self.live = [e for e in self.rows if e["key"] not in gone]
        # (row, month, cents) as analyse() counts them; only money that is not a move between own accounts
        self.parts = [(e, m, c) for e in self.live if e["label"] not in jd.INTERNAL
                      for m, c in placed(e, spreads)[0] if m <= self.cm]
        self._months()
        self._buckets()
        for d, name in (("in", "inflow"), ("out", "outflow")):
            want = int(Decimal(self.an["totals"][name + "_without_internal_moves"]) * 100)
            if sum(c for e, _, c in self.parts if e["direction"] == d) != want:
                raise AssertionError("page totals do not reconcile with the analysis")

    def _months(self):
        dates = [e["date"] for e in self.rows] or [self.cut]
        first, self.last_day = min(dates), max(dates)
        self.months = [first[:7]]
        while self.months[-1] < self.cm:
            self.months.append(_add_months(self.months[-1], 1))
        self.partial = {}
        if first[8:] != "01":
            self.partial[first[:7]] = "dados só a partir de %s/%s" % (first[8:], first[5:7])
        if self.last_day < month_end(parse_day(self.cm + "-01")).isoformat():
            self.partial[self.cm] = "dados só até %s/%s" % (self.last_day[8:], self.last_day[5:7])
        self.complete = [m for m in self.months if m not in self.partial]
        self.ref_month = self.complete[-1] if self.complete else self.months[-1]
        self.earlier = [m for m in self.complete if m < self.ref_month]
        self.window = self.complete[-WINDOW:] or self.months[-1:]

    def _buckets(self):
        """fixed, one-off or variable for every outflow row (the rules are shown on the page, see RULES)."""
        self.recs, self.plans = report.commitments(self.conn, self.live, self.cm)
        self.inst = report._instalments(self.conn, self.live)
        keys, paid = {r[-1] for r in self.recs}, {}
        for e, m, _ in self.parts:
            paid.setdefault(e["dkey"], set()).add(e["month"])
        self.threshold = int(ONE_OFF * self.avg(self.series("out"), self.window))
        self.bucket = {}
        for e in self.live:
            if e["direction"] != "out":
                continue
            once = e["dkey"].startswith(("row:", "label:")) or len(paid.get(e["dkey"], ())) == 1
            self.bucket[e["key"]] = (
                "fix" if e["key"] in self.inst or e["label"] == "loan_payment" or e["dkey"] in keys
                else "one" if once and self.threshold and e["cents"] >= self.threshold else "var")

    # -------------------------------------------------------------------------------- scopes: which rows a figure adds
    def scope(self, s):
        """-> (title, sign by direction, does the row belong). Raises KeyError on anything not known."""
        one = {"in": 1, "out": 1}
        fixed = {
            "in": ("Receita", one, lambda e: e["direction"] == "in"),
            "out": ("Despesa", one, lambda e: e["direction"] == "out"),
            "net": ("Saldo", {"in": 1, "out": -1}, lambda e: True),
            "fix": ("Despesas fixas", one, lambda e: self.bucket.get(e["key"]) == "fix"),
            "var": ("Despesas variáveis", one, lambda e: self.bucket.get(e["key"]) == "var"),
            "one": ("Despesas pontuais", one, lambda e: self.bucket.get(e["key"]) == "one"),
            "open": ("Dinheiro sem explicação", one, lambda e: e["label"] in OPEN),
            "open_in": ("Receita sem explicação", one, lambda e: e["label"] in OPEN and e["direction"] == "in"),
            "open_out": ("Despesa sem explicação", one, lambda e: e["label"] in OPEN and e["direction"] == "out"),
        }
        if s in fixed:
            return fixed[s]
        if s == "plans":
            keys = {p[2]["key"] for p in self.plans}
            return "Última parcela lançada de cada compra parcelada", one, lambda e: e["key"] in keys
        kind, _, rest = s.partition(":")
        if kind == "label":
            d, _, lab = rest.partition(":")
            if d in one and any(e["label"] == lab and e["direction"] == d for e in self.rows):
                return self.label(lab), one, lambda e: e["label"] == lab and e["direction"] == d
        if kind == "key":
            g = [e for e in self.rows if ref(e["dkey"]) == rest]
            if g:
                k = g[0]["dkey"]
                return name_pt(g[0]["name"], k), one, lambda e: e["dkey"] == k
        raise KeyError(s)

    def series(self, s):
        _, sign, pick = self.scope(s)
        out = dict.fromkeys(self.months, 0)
        for e, m, c in self.parts:
            if pick(e):
                out[m] += sign[e["direction"]] * c
        return out

    @staticmethod
    def avg(series, months):
        return int(round(Decimal(sum(series[m] for m in months)) / len(months))) if months else 0

    def label(self, lab):
        if lab in LABELS:
            return LABELS[lab]
        for c in self.cors:  # a category the person created keeps the words they typed
            if c["kind"] == "reclassify" and c["params"]["label"] == lab and self.texts.get(c["id"]):
                t = scrub(self.texts[c["id"]])
                return t[:1].upper() + t[1:]
        return lab.replace("_", " ").capitalize()


def who(source):
    return {"rule": "regra", "user": "você", "none": "ninguém"}.get(source, "modelo")


def row_json(v, e, cents):
    n = v.inst.get(e["key"])
    kind = "Cartão" if e["kind"] == "card" else TYPES.get(e["tx_type"] or "", (e["tx_type"] or "").replace("_", " ").capitalize())
    return {"ref": ref(e["key"]), "date": e["date"], "name": name_pt(e["name"]), "dir": e["direction"], "cents": cents,
            "row_cents": e["cents"], "type": kind + (" · parcela %d de %d" % n[:2] if n else ""),
            "label": v.label(e["label"]), "by": who(e["source"])}


# ------------------------------------------------------------------------------------------ detail and trace
def detail(v, s, month=None):
    """The figure behind a scope: its months, average, and the rows of one month. KeyError if the scope is unknown."""
    title, sign, pick = v.scope(s)
    if month not in v.months:
        month = v.ref_month
    ser = v.series(s)
    hit = [(e, c) for e, m, c in v.parts if m == month and pick(e)]
    dirs = {e["direction"] for e in v.live if pick(e)}
    base = "in" if dirs == {"in"} else "out" if dirs == {"out"} else None
    total = v.series(base)[month] if base else 0
    prev = _add_months(month, -1)
    other = None
    if s.startswith("label:"):
        _, d, lab = s.split(":")
        o = "label:%s:%s" % ("in" if d == "out" else "out", lab)
        try:
            v.scope(o)
            other = o
        except KeyError:
            pass
    avg = v.avg(ser, v.window)
    return {"scope": s, "title": title, "month": month, "months": [
                {"m": m, "cents": ser[m], "partial": v.partial.get(m)} for m in v.months],
            "avg": avg, "avg_months": len(v.window), "cents": ser[month], "base": base, "other": other,
            "share": ser[month] / total if base and total > 0 else None,
            "vs_avg": ser[month] - avg if len(v.window) > 1 else None,
            "vs_prev": ser[month] - ser[prev] if prev in ser else None, "prev_cents": ser.get(prev),
            "prev_partial": prev in v.partial,
            "rows": [dict(row_json(v, e, c), cents=sign[e["direction"]] * c) for e, c in
                     sorted(hit, key=lambda x: (-x[1], x[0]["date"], x[0]["key"]))]}


def trace(v, r):
    """One row: the decisions behind its label and the bank response it came from."""
    e = v.by_ref[r]
    steps = []
    for k in (e["dkey"], "tx:" + e["key"]):
        for d in dec.chain(v.conn, k):
            t = {"by": who(d["source"]), "label": v.label(d["label"]), "cut": d["cut"], "confidence": {
                "high": "alta", "medium": "média", "low": "baixa"}[d["confidence"]], "id": d["id"]}
            if d["source"] == "user":
                t.update(text=scrub(v.texts.get(d["correction"]) or ""),
                         cut=[c["cut"] for c in v.cors if c["id"] == d["correction"]][0])
            elif d["source"] == "rule":
                mcc = re.match(r"^MCC (\d{3,4})$", d["reason"])
                typ = re.match(r"^transaction type (\w+)$", d["reason"])
                t["why"] = ("código de atividade do estabelecimento (MCC) %s" % mcc.group(1) if mcc else
                            "tipo da transação: %s" % TYPES.get(typ.group(1), typ.group(1)) if typ else
                            REASONS.get(d["reason"], d["reason"]))
            else:
                t.update(why=scrub(d["reason"]), model=d["source"], call=d["llm_call"])
            steps.append(t)
    rid = raw_id(v.conn, e, v.cut)
    raw = v.conn.execute("SELECT endpoint, cut, sha256 FROM raw_responses WHERE id=?", (rid,)).fetchone()
    return dict(row_json(v, e, e["cents"]), decisions=steps, raw={
        "id": rid, "endpoint": raw[0], "cut": raw[1],
        "sha": " ".join(raw[2][i:i + 4] for i in range(0, 16, 4))} if raw else None)


# ------------------------------------------------------------------------------------------ the views
def unexplained(v):
    """As in the report: every counted row, internal moves left out, over the whole period."""
    ext = sum(e["cents"] for e in v.rows if e["label"] not in jd.INTERNAL)
    unk, ppl = (sum(e["cents"] for e in v.rows if e["label"] == k) for k in OPEN)
    inn, out, oin, oout = (v.series(k)[v.ref_month] for k in ("in", "out", "open_in", "open_out"))
    return {"unknown": unk / (ext or 1), "people": ppl / (ext or 1), "both": (unk + ppl) / (ext or 1),
            "cents": unk + ppl, "total": ext, "month": (oin + oout) / ((inn + out) or 1), "month_in": oin, "month_out": oout}


def cards(v):
    inn, out, net = v.series("in"), v.series("out"), v.series("net")
    rate = {m: net[m] / inn[m] if inn[m] > 0 else None for m in v.months}
    r, prev = v.ref_month, v.earlier
    si, so = sum(inn[m] for m in prev), sum(out[m] for m in prev)
    avg_rate = (si - so) / si if si > 0 else None

    def card(title, s, ser):
        return {"title": title, "scope": s, "value": ser[r], "avg": v.avg(ser, prev) if prev else None,
                "delta": ser[r] - v.avg(ser, prev) if prev else None, "series": [ser[m] for m in v.months]}
    return [card("Receita", "in", inn), card("Despesa", "out", out), card("Saldo", "net", net),
            {"title": "Taxa de poupança", "scope": "net", "rate": True, "value": rate[r], "avg": avg_rate,
             "delta": rate[r] - avg_rate if rate[r] is not None and avg_rate is not None else None,
             "series": [rate[m] for m in v.months]}]


def lead(v):
    inn, out = v.series("in"), v.series("out")
    r, net = v.ref_month, inn[v.ref_month] - out[v.ref_month]
    t = "Em %s, %s, entraram %s e saíram %s: %s %s." % (
        month_pt(r), "último mês completo" if r in v.complete else "mês ainda incompleto", brl_pt(inn[r]), brl_pt(out[r]),
        "sobraram" if net >= 0 else "faltaram", brl_pt(abs(net)))
    if v.earlier:
        t += " Nos %s, a média mensal foi de %s de entrada e %s de saída." % (
            plural(len(v.earlier), "mês completo anterior", "meses completos anteriores"),
            brl_pt(v.avg(inn, v.earlier)), brl_pt(v.avg(out, v.earlier)))
        t = t.replace("Nos 1 mês completo anterior", "No mês completo anterior")
    return t + " Movimentos entre contas próprias, aplicações e câmbio ficam de fora."


def monthly(v):
    ser = {k: v.series(k) for k in ("in", "out", "fix", "var", "one")}
    return {"months": [dict({k: s[m] for k, s in ser.items()}, m=m, partial=v.partial.get(m)) for m in v.months],
            "avg_in": v.avg(ser["in"], v.complete) if v.complete else None,
            "avg_out": v.avg(ser["out"], v.complete) if v.complete else None, "n_avg": len(v.complete),
            "threshold": v.threshold}


def subscriptions(v):
    """The report's fixed debits, plus regular spending labelled leisure/streaming/software whose amount varies."""
    items, keys = [], set()
    for kind, name, lab, n, med, _, _, _, k in v.recs:
        keys.add(k)
        if kind != "loan or financing" and lab != "transfer_person":
            items.append({"name": name_pt(name, k), "label": v.label(lab), "cents": med, "months": n, "fixed": True,
                          "scope": "key:" + ref(k)})
    last6 = [_add_months(v.cm, -i) for i in range(6)]
    by = {}
    for e in v.live:
        if (e["direction"] == "out" and e["label"] == "leisure_subscriptions" and e["dkey"] not in keys
                and e["key"] not in v.inst and e["month"] in last6 and not e["dkey"].startswith("row:")):
            g = by.setdefault(e["dkey"], ({}, e))[0]
            g[e["month"]] = g.get(e["month"], 0) + e["cents"]
    for k, (g, e) in sorted(by.items()):
        if len(g) >= 3 and {last6[0], last6[1]} & set(g) and statistics.median(g.values()) > 0:
            items.append({"name": name_pt(e["name"], k), "label": v.label(e["label"]), "months": len(g), "fixed": False,
                          "cents": int(statistics.median(g.values())), "scope": "key:" + ref(k)})
    items.sort(key=lambda i: (-i["cents"], i["name"]))
    return {"items": items, "total": sum(i["cents"] for i in items), "fixed": sum(i["cents"] for i in items if i["fixed"])}


def recurring(v):
    """Average outflow per month and category over the last complete months (at most 12)."""
    by = {}
    for e, m, c in v.parts:
        if e["direction"] == "out" and m in v.window:
            by[e["label"]] = by.get(e["label"], 0) + c
    n = len(v.window)
    items = [{"name": v.label(k), "scope": "label:out:" + k, "cents": int(round(Decimal(c) / n)), "open": k in OPEN}
             for k, c in sorted(by.items(), key=lambda x: (-x[1], x[0])) if c]
    return {"items": items, "total": v.avg(v.series("out"), v.window), "n": n, "one": v.avg(v.series("one"), v.window),
            "from": v.window[0], "to": v.window[-1]}


def groups(v, rows):
    by = {}
    for e in rows:
        by.setdefault(e["dkey"], []).append(e)
    return by


def questions(v):
    """Open questions (the unknowns worth most, then the largest transfers with a person) and the answers in force."""
    unk_v = sum(e["cents"] for e in v.rows if e["label"] == "unknown") or 1
    ppl_v = sum(e["cents"] for e in v.rows if e["label"] == "transfer_person") or 1
    picked = [g for _, g, _ in report.top_unknown(v.rows)]
    ppl = groups(v, [e for e in v.rows if e["label"] == "transfer_person"])
    picked += sorted(ppl.values(), key=lambda g: (-sum(e["cents"] for e in g), g[0]["dkey"]))[:5]
    out = []
    for g in picked:
        e, total = g[0], sum(x["cents"] for x in g)
        person, generic = e["label"] == "transfer_person", e["dkey"].startswith(("label:", "row:"))
        months = len({x["month"] for x in g})
        name = name_pt(e["name"], e["dkey"])
        vague = not masked(e["name"]) and all(t in pv.VOCAB for t in pv.tokens(e["name"]))
        verb = "em" if vague else "recebidos de" if e["direction"] == "in" else "enviados para" if e["kind"] != "card" else "gastos em"
        if person:
            why = "O banco informa a pessoa, mas não o motivo. Vale %s do dinheiro trocado com pessoas." % pct_pt(total / ppl_v)
        elif masked(e["name"]):
            why = ("O nome pode ser de uma pessoa, por isso não foi enviado ao modelo, e os outros campos não bastaram. "
                   "Vale %s do que está sem categoria." % pct_pt(total / unk_v))
        elif vague:
            why = "A descrição é genérica e não diz quem recebeu. Vale %s do que está sem categoria." % pct_pt(total / unk_v)
        else:
            why = ("A descrição mostra quem é, mas não para que serviu. Vale %s do que está sem categoria."
                   % pct_pt(total / unk_v))
        out.append({"ref": ref(e["dkey"]), "title": "%s %s %s" % (brl_pt(total), verb, "“%s”" % name if vague else name), "why": why, "dir": e["direction"],
                    "facts": "%s%s em %s" % (row_json(v, e, 0)["type"].split(" ·")[0] + " · ", plural(len(g), "transação", "transações"), plural(months, "mês", "meses")),
                    "cents": total, "rows": len(g), "generic": generic, "person": person, "scope": "key:" + ref(e["dkey"])})
    answered, seen = [], set()
    for c in reversed(v.cors):
        if c["kind"] != "reclassify":
            continue
        g = [e for e in v.rows if jd.matches(c["params"], e)]
        mine = [e for e in g if e["key"] not in seen]
        seen |= {e["key"] for e in g}
        if mine:
            e = mine[0]
            answered.append({"id": c["id"], "ref": ref(e["dkey"]), "name": name_pt(e["name"], e["dkey"]), "dir": e["direction"],
                             "label": v.label(c["params"]["label"]), "text": scrub(v.texts.get(c["id"]) or ""), "cut": c["cut"],
                             "rows": len(mine), "cents": sum(x["cents"] for x in mine), "scope": "key:" + ref(e["dkey"]),
                             "only_rows": "tx" in c["params"],
                             "internal": c["params"]["label"] in jd.INTERNAL})
    return {"open": out, "answered": answered, "later": v.later,
            "options": {d: sorted([LABELS[k] for k, (_, ok) in jd.CATEGORIES.items() if d in ok.split() and k not in OPEN]
                                  + sorted({v.label(c["params"]["label"]) for c in v.cors if c["kind"] == "reclassify"
                                            and c["params"]["label"] not in jd.CATEGORIES})) for d in ("in", "out")}}


def insights(v):
    out, u = [], unexplained(v)
    inn, exp = v.series("in"), v.series("out")
    period = "nos últimos %s completos" % plural(len(v.window), "mês", "meses") if v.complete else "até aqui"
    if u["cents"]:
        top = report.top_unknown(v.rows, 1)
        span = "Entre %s e %s" % (month_pt(v.months[0]), month_pt(v.months[-1])) if len(v.months) > 1 else \
            "Em " + month_pt(v.months[0])
        t = "%s, %s está sem categoria e %s foi ou veio de pessoas sem motivo informado, sem contar movimentos " \
            "entre contas próprias." % (span, pct_pt(u["unknown"]), pct_pt(u["people"]))
        if top:
            total = sum(e["cents"] for e in v.rows if e["label"] == "unknown")
            t += " Uma única resposta, sobre %s, explicaria %s da parte sem categoria." % (
                name_pt(top[0][0]), pct_pt(sum(e["cents"] for e in top[0][1]) / total))
        out.append({"title": "%s do dinheiro ainda não tem explicação" % pct_pt(u["both"]), "text": t, "scope": "open"})
    total = sum(exp[m] for m in v.window)
    cats = {}
    for e, m, c in v.parts:
        if e["direction"] == "out" and e["label"] not in OPEN and m in v.window:
            cats.setdefault(e["label"], []).append((e, c))
    if cats and total > 0:
        k = min(cats, key=lambda x: (-sum(c for _, c in cats[x]), x))
        val, pay = sum(c for _, c in cats[k]), {}
        for e, c in cats[k]:
            if not e["dkey"].startswith(("row:", "label:")):
                pay[e["dkey"]] = (pay.get(e["dkey"], (0, ""))[0] + c, e["name"])
        t = "Foram %s %s, ou %s da despesa do período." % (brl_pt(val), period, pct_pt(val / total))
        if pay:
            c, nm = max(pay.values())
            if c >= 0.3 * val:
                t += " Um só favorecido, %s, responde por %s dessa categoria." % (name_pt(nm), pct_pt(c / val))
        out.append({"title": "%s é a maior despesa com categoria conhecida" % v.label(k), "text": t, "scope": "label:out:" + k})
    if len(v.earlier) >= 3:
        best = None
        for k in sorted({e["label"] for e, _, _ in v.parts if e["direction"] == "out" and e["label"] not in OPEN}):
            s = v.series("label:out:" + k)
            a = v.avg(s, v.earlier)
            if best is None or abs(s[v.ref_month] - a) > abs(best[1] - best[2]):
                best = (k, s[v.ref_month], a)
        if best and best[1] != best[2]:
            k, now, a = best
            out.append({"title": "%s: %s da média em %s" % (v.label(k), "acima" if now > a else "abaixo", month_pt(v.ref_month)),
                        "text": "Foram %s no mês, contra uma média de %s nos %d meses completos anteriores: diferença de %s. É a "
                                "maior mudança entre as categorias conhecidas de despesa." % (
                                    brl_pt(now), brl_pt(a), len(v.earlier), brl_pt(now - a)), "scope": "label:out:" + k,
                        "month": v.ref_month})
    si, so = sum(inn[m] for m in v.window), sum(exp[m] for m in v.window)
    if v.complete and si > 0:
        neg = [m for m in v.window if exp[m] > inn[m]]
        out.append({"title": "Taxa de poupança de %s %s" % (pct_pt((si - so) / si), period),
                    "text": "Entraram %s e saíram %s. Em %s a despesa passou da receita. A conta inclui o dinheiro sem "
                            "explicação, então pode mudar com as suas respostas." % (
                                brl_pt(si), brl_pt(so), "%d de %s" % (len(neg), plural(len(v.window), "mês", "meses"))),
                    "scope": "net"})
    if v.plans:
        left = sum((t - i) * e["cents"] for i, t, e in v.plans)
        out.append({"title": "Ainda faltam %s em parcelas do cartão" % brl_pt(left),
                    "text": "%s em aberto, somando %s por mês enquanto durarem." % (
                        plural(len(v.plans), "compra parcelada", "compras parceladas"), brl_pt(sum(p[2]["cents"] for p in v.plans))),
                    "scope": "plans", "month": max(p[2]["month"] for p in v.plans)})
    rest = v.led["restated_closed_months"]
    if rest:
        causes = {}
        for r in rest:
            for k, n in r["causes"].items():
                causes[k] = causes.get(k, 0) + n
        cents = lambda s: int(Decimal(s) * 100)  # noqa: E731
        out.append({"title": "Os totais de %s mudaram neste corte" % plural(
                        len(rest), "mês já fechado", "meses já fechados"),
                    "text": " ".join("%s: receita %s, despesa %s." % (
                        month_pt(r["month"]).capitalize(), *[
                            "sem mudança" if not cents(r[k]) else "%s%s" % ("+" if cents(r[k]) > 0 else "", brl_pt(cents(r[k])))
                            for k in ("inflow_change", "outflow_change")]) for r in rest)
                    + " Motivo: %s. Valores do extrato, com movimentos entre contas próprias." % "; ".join(
                        "%s %s" % (plural(n, "transação", "transações"), CAUSES.get(k, k)) for k, n in sorted(causes.items())),
                    "scope": None})
    return out


def page(v):
    tot = {k: sum(v.series(k).values()) for k in ("in", "out")}
    return {"user": v.user, "cut": v.cut, "cuts": v.cuts, "ref_month": v.ref_month, "ref_complete": v.ref_month in v.complete,
            "earlier": len(v.earlier), "months": v.months, "partial": v.partial, "last_day": v.last_day,
            "lead": lead(v), "cards": cards(v), "unexplained": unexplained(v), "monthly": monthly(v),
            "subscriptions": subscriptions(v), "insights": insights(v), "questions": questions(v), "recurring": recurring(v),
            "people": {d: any(e["label"] == "transfer_person" and e["direction"] == d for e in v.live) for d in ("in", "out")},
            "totals": dict(tot, rows=len(v.rows), first=v.months[0])}


# ------------------------------------------------------------------------------------------ answers
def pick_label(v, text, direction):
    """The person's words -> a label: an existing category if the words name one, else a new one made from them."""
    f = " ".join(pv.tokens(text))
    known = {" ".join(pv.tokens(n)): k for k, n in LABELS.items()}
    known.update({k.replace("_", " "): k for k in jd.CATEGORIES})
    for c in v.cors:
        if c["kind"] == "reclassify" and c["params"]["label"] not in jd.CATEGORIES:
            known[" ".join(pv.tokens(v.label(c["params"]["label"])))] = c["params"]["label"]
    lab = known.get(f, f.replace(" ", "_"))
    if lab in OPEN:
        raise Refused("“%s” não diz para que serviu o dinheiro. Escreva o motivo, por exemplo: aluguel." % LABELS[lab])
    if lab in jd.CATEGORIES and direction not in jd.CATEGORIES[lab][1].split():
        raise Refused("“%s” não combina com dinheiro que %s." % (LABELS[lab], "entrou" if direction == "in" else "saiu"))
    if not re.match(r"^[a-z][a-z_]{1,30}$", lab):
        raise Refused("Use um nome curto de categoria, só com letras e até 30 caracteres. Por exemplo: aluguel.")
    return lab


def answer(store, v, r, text):
    """Store the person's answer as a typed `reclassify` given at the view's cut. -> (label, is it a new category)."""
    text = " ".join(str(text or "").split())
    if not text:
        raise Refused("Escreva ou escolha uma categoria.")
    if len(text) > 200 or pv.CPF_LIKE.search(text):
        raise Refused("A resposta é longa demais ou contém um número de documento.")
    g = [e for e in v.rows if ref(e["dkey"]) == r]
    if not g:
        raise Refused("Esta pergunta não existe neste mês.")
    lab = pick_label(v, text, g[0]["direction"])
    target = {"key": g[0]["dkey"]}
    if g[0]["dkey"].startswith(("label:", "row:")):  # not a payee: the answer covers these rows only
        rows = [e for e in g if e["label"] in OPEN] or [e for e in g if e["source"] == "user"]
        target = {"tx": sorted(e["key"] for e in rows)}
    # validated and built by the same code as the command line, on the copy that stops at this cut (the code refuses a
    # correction older than the store it is given to), then appended to the UI's own store
    try:
        corrections.correct(v.conn, corrections._ns(v.cut, text, correct="reclassify", label=lab, **target))
    except corrections.CorrectionError as e:
        raise Refused("A correção foi recusada: %s" % e)
    c = dec.corrections(v.conn, v.cut)[-1]
    dec.add_correction(store, c["cut"], c["kind"], c["params"], text)
    return lab, lab not in jd.CATEGORIES

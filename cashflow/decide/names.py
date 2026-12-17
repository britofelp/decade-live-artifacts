"""Names in a plain-language request, resolved on this machine before any prompt is built.

The person writes "o PIX mensal pra Maria é meu aluguel". Each run of name words is a mention. It is
matched, accents and case ignored, against the raw descriptors of the payees whose name we withhold;
a payee matches if one of its rows holds every word of the mention. One match: the mention becomes
its pseudonym ("Person A"). Several: the caller asks which one. None: the request stops. Nothing
here calls a model, and a result never carries a name the person did not type.

What counts as a name word: a listed first name or surname, a word of a person row (deny words), a
word of any withheld payee, or a word of the account holder's name. A word we cannot place is also
treated as a name if it is capitalised, or if it follows "pix para" and the like, unless a visible
merchant has it. COMMON holds ordinary request words: they are name words only next to another name
word, or capitalised mid-sentence when a withheld payee has them. So are the words of a withheld
payee that are no one's name, a GENERIC word of shop and place names ("mercadinho", "parque") or a
plural or diminutive of a COMMON or GENERIC word ("lojinhas"), except after "pix para" and the like;
a listed name, a word on a person row or the holder's stays a name word. Two hints narrow several
matches,
because the ledger can check both: "pix para X" / "pix from X" (the payee has rows in that
direction) and an exact amount (the payee has a row of that amount). Both on one row is tried first,
then each alone; hints that leave nobody are ignored. Not caught: a lower-case name that is in no
list, on no row, and not after a transfer word."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Mapping, Sequence, Set

from cashflow.decide import judgment as jd
from cashflow.decide import privacy as pv
from cashflow.decide.judgment import Row
from cashflow.util import Json, brl, cents

COMMON = set(
    """
mim comigo
eu ele ela eles elas meu minha meus minhas seu sua seus suas nosso nossa dele dela esse essa esses
essas este esta estes estas isso isto aquele aquela aqueles aquelas aquilo um uma uns umas os as ao
aos nos nas num numa pelo pela pelos pelas pro pra pras pros
que quem qual quais quando quanto quanta quantos quantas onde como porque pois mas ou se sao foi era
eram ser sera seria fica ficar tem ter tinha esta estao estava nao sim ja so tambem mais menos muito
muita muitos muitas pouco todo toda todos todas cada algum alguma alguns algumas nenhum outro outra
outras mesmos mesmas ate desde sobre sem entao agora hoje ontem sempre nunca depois antes
monday mondays tuesday tuesdays wednesday wednesdays thursday thursdays friday fridays saturday
saturdays sunday sundays
mes meses mensal mensais mensalmente ano anos anual anuais semana semanas semanal dia dias diario
vez vezes ultimo ultima ultimos ultimas proximo proxima proximos proximas primeiro primeira segundo
segunda passado passada janeiro fevereiro marco abril maio junho julho agosto setembro outubro
novembro dezembro
quero queria gostaria preciso pode poderia favor ver veja mostre mostra mostrar listar liste lista
some somar soma total totais media medio medias conte contar contagem quantidade numero compare
comparar crie criar cria faca fazer comece comecar acompanhe acompanhar acompanhando monitore
monitorar rastrear marque marcar considere considerar trate tratar classifique classificar coloque
colocar mude mudar troque trocar divida dividir distribua distribuir espalhe espalhar dilua diluir
rateie ratear anule anular anulam cancele cancelar cancelam compensam compensar ignore ignorar
separe separar agrupe agrupar agrupado agrupada
gasto gastos gasta gastei gastar gastamos paguei pago paga pagar recebi recebo receber recebimentos
ganho ganhei mandei mando enviei envio depositei transferi transferencias pagamentos compras custo
custos despesa despesas receita receitas entradas saidas renda dinheiro valor valores montante
percentual porcentagem porcento parte proporcao fatia acima abaixo maior maiores menor menores igual
iguais exatamente
transacao transacoes lancamento lancamentos movimentacao movimentacoes categoria categorias tipo
tipos pessoa pessoas pessoal pessoais empresa empresas estabelecimento estabelecimentos favorecido
titulo boletos contas faturas cartoes impostos taxas tarifas parcelas
cachorro cachorros cachorra gato gatos bicho bichos animal animais estimacao racao filho filha
filhos filhas mae pai irmao irma esposa marido namorada namorado amigo amiga familia faxineira
diarista baba personal terapia psicologa dentista aulas aula presente presentes comida delivery
almoco jantar mercados feira carros moto gasolina alugueis moradia apartamento predio luz celular
streaming doacao doacoes mesada ajuda reembolsos estornos emprestei emprestimos divida dividas
bairro cidade brasil centro loja
maneira maneiras jeito jeitos forma formas modo modos alternativa alternativas dica dicas sugestao
sugestoes conselho conselhos ideia ideias cortar corto corte cortes reduzir reduzo reducao diminuir
diminuo economizar economizo economia economias poupar enxugar baixar controlar evitar melhorar caro
cara investir acoes devo deveria ali existe alguem opcao opcoes possivel ajudar ajude consigo saber
entender detalhe detalhes
saldo saldos pontual pontuais vale free
i me my mine you your he she his her it its we our they them their this that these those the an of
to from in on at by for with and or not no is are was were be been has have had do does did will
would can could should please want need show list see give make create start
stop tracking track count how much many what which who when where why all every each any some other
others another same total sum average mean number share percent percentage above below over under
more less than between since until before after month months monthly year years yearly annual
annually week weeks weekly day days daily last next first january february march april may june july
august september
october november december spend spent spending pay paid pays payment payments sent send received
receive income expense expenses money amount amounts value transaction transactions transfer
transfers category categories type types person people merchant merchants business businesses
rent bill bills tax taxes fee fees spread split across cancel cancels out each one two three twelve
mark treat classify label group grouped dog dogs cat cats pet pets vet food groceries grocery
restaurants subscription subscriptions card cards account accounts cleaner landlord friend wife
husband mother father son daughter brother sister loan gift gifts salary refund refunds
dois duas tres quatro cinco seis sete oito nove dez onze doze
""".split()
)
# words of shop and place names that name no one by themselves
GENERIC = set(
    """
mercadinho minimercado emporio armazem quitanda conveniencia atacado atacadao varejo comercial
parque praca rua avenida shopping galeria
unica unico central popular
""".split()
)  # none is a common first name or surname: those stay name words
# ordinary words that collide with the public name list, or with words of person rows: said another
# way before the gate
REWORD = {
    "marco": "march",
    "luz": "energia",
    "dias": "dia",
    "valores": "valor",
    "envio": "enviado",
    "pets": "pet",
    "out": "",
    "saldo": "balance",
    "saldos": "balances",
    "pontual": "one-off",
    "pontuais": "one-off",
    "vale": "worth",
    "free": "release",
}
TRANSFER = set(
    "pix ted doc transferencia transferencias transfer transfers pagamento pagamentos payment "
    "payments mandei mando enviei transferi paguei pago paga recebi recebo sent send paid pay "
    "received depositei enviado recebido".split()
)
PREPS_OUT, PREPS_IN = set("para pra pro a ao to".split()), set("de da do from".split())
# a word after one of these may be a payee's name
LINKS = PREPS_OUT | PREPS_IN | TRANSFER | {"com", "with"}
ARTICLES = set("a o as os the minha meu my".split())
NOBODY = "(unknown name)"  # stands for a name that matches nobody in the data
JOIN = {"de", "da", "do", "das", "dos"}
COMPARE = set(
    "acima abaixo maior maiores menor menores mais menos ate over above below under than more less "
    "between entre".split()
)
AMOUNT = re.compile(r"(?:r\$\s*)(\d[\d.,]*)|\b(\d[\d.]*,\d{2}|\d[\d,]*\.\d{2})\b", re.I)


def _money(s: str) -> int:
    s = s.strip(".,")
    if re.search(r",\d{2}$", s):
        s = s.replace(".", "").replace(",", ".")
    elif not re.search(r"\.\d{2}$", s):
        s = re.sub(r"[.,]", "", s)
    else:
        s = s.replace(",", "")
    return cents(s)


def _exact_amounts(text: str) -> set[int]:
    out = set()
    for m in AMOUNT.finditer(text):
        if not COMPARE & set(pv.tokens(text[: m.start()])[-3:]):
            out.add(_money(m.group(1) or m.group(2)))
    return out


def payees(
    conn: sqlite3.Connection, rows: Sequence[Row], deny: Set[str], cut: str
) -> tuple[dict[str, Json], set[str]]:
    """-> ({pseudonym: {sets: [raw words of each row], rows, keys}} of the withheld payees, words of
    the visible ones)."""
    raw = dict(conn.execute("SELECT key, descriptor FROM ledger_entries WHERE counted=1"))
    own = jd.holder_ids(conn) | pv.HOLDER["ids"]
    hidden: dict[str, Json] = {}
    visible: set[str] = set()
    for e in rows:
        name = jd.display(conn, e, deny, cut)
        if pv.classify(e["kind"], e["descriptor"], e["cp_id"], e["cp_person"], deny)[0] in (
            "person",
            "withheld",
        ) and e["kind"] not in ("fx_op", "loan_release"):
            if pv.digits(e["cp_id"]) in own:
                continue
            h = hidden.setdefault(name.split(" (")[0], {"sets": [], "rows": [], "keys": set()})
            h["sets"].append(set(pv.tokens(raw[e["key"]])))
            h["rows"].append(e)
            h["keys"].add(e["dkey"])
        else:
            visible.update(pv.tokens(name))
    return hidden, visible


def candidate(name: str, h: Json) -> Json:
    """One masked answer to "which one?"."""
    by = {d: sum(e["cents"] for e in h["rows"] if e["direction"] == d) for d in ("in", "out")}
    dirs = [d for d in ("in", "out") if any(e["direction"] == d for e in h["rows"])]
    return {
        "choice": name,
        "name": name,
        "total": brl(sum(by.values())),
        "total_in": brl(by["in"]),
        "total_out": brl(by["out"]),
        "rows": len(h["rows"]),
        "last_date": max(e["date"] for e in h["rows"]),
        "direction": dirs[0] if len(dirs) == 1 else "both",
    }


def holds_name(
    conn: sqlite3.Connection, rows: Sequence[Row], deny: Set[str], cut: str, text: str
) -> bool:
    """Would this text be read as naming someone? Used on the name of a new category."""
    return bool(mentions(text, *payees(conn, rows, deny, cut), deny))


def _plain(t: str) -> bool:
    return t in pv.SAFE or (
        t.endswith("s") and (t[:-1] in pv.SAFE or t[:-2] in pv.SAFE) and t not in pv.NAMES
    )


def _variant(t: str) -> bool:
    """A plural or a diminutive of a COMMON or GENERIC word: "lojas", "lojinhas"."""
    known = COMMON | GENERIC
    if t.endswith("s") and t[:-1] in known:
        return True
    for end in ("zinhos", "zinhas", "zinho", "zinha", "inhos", "inhas", "inho", "inha"):
        stem = t[: len(t) - len(end)] if t.endswith(end) and len(t) - len(end) > 2 else None
        if stem and {stem, stem + "o", stem + "a"} & known:
            return True
    return False


def _ordinary(hidden: Mapping[str, Json], deny: Set[str]) -> set[str]:
    """Words of withheld payees that name no one by themselves; see the module docstring."""
    return {
        t
        for h in hidden.values()
        for s in h["sets"]
        for t in s
        if not (t in pv.NAMES or t in deny or pv._holder_word(t) or pv.looks_like_name(t, deny))
        and (t in GENERIC or _variant(t))
    }


def mentions(
    text: str, hidden: Mapping[str, Json], visible: Set[str], deny: Set[str]
) -> list[tuple[int, int, set[str], str | None]]:
    """-> [(start, end, words, direction hint or None)] for each run of name words in the
    request."""
    hid = {
        t for h in hidden.values() for s in h["sets"] for t in s if len(t) > 1 and t not in pv.SAFE
    }
    extra = _ordinary(hidden, deny)
    ordinary = COMMON | extra
    shout = not re.search(r"[a-zà-ÿ]", text)
    ws = [(m.start(), m.end(), pv.fold(m.group())) for m in re.finditer(r"[^\W\d_]+", text)]
    kind, hints = [], []
    for n, (s, _, t) in enumerate(ws):
        before = [w[2] for w in ws[max(0, n - 4) : n]]
        while (
            before
            and before[-1] in ARTICLES
            and len(before) > 1
            and before[-2] in PREPS_OUT | PREPS_IN
        ):
            before.pop()
        prep = (
            before[-1]
            if len(before) > 1 and TRANSFER & set(before[:-1]) and before[-1] in LINKS
            else None
        )
        hint = "out" if prep in PREPS_OUT else "in" if prep in PREPS_IN else None
        first = n == 0 or text[:s].rstrip()[-1:] in (".", "!", "?", ":", "\n")
        capital = text[s].isupper() and not shout
        month = t == "marco" and "ç" in text[s : ws[n][1]].lower()
        k = None
        # "pix para Fulano são aluguel"; the place is São Paulo, replaced before
        verb = t == "sao" and not capital
        if len(t) < 2 or month or verb or t in JOIN:
            pass
        elif t in ordinary:
            if t in hid or t in pv.NAMES or t in deny:
                # after "pix para" a shop word of a withheld payee is taken for its name
                named = capital and not first or prep and t in extra
                k = "strong" if named and t in hid else "weak"
        elif (
            t not in pv.SAFE
            and (t in pv.NAMES or t in deny or t in hid or pv._holder_word(t))
            or not _plain(t)
            and t not in visible
            and (capital and not first or prep)
        ):
            k = "strong"
        elif capital and not _plain(t) and t not in visible:
            k = "first"  # phones capitalise the first word, so alone it is no sign of a name
        kind.append(k)
        hints.append(hint)
    for n, k in enumerate(kind):
        # "Zumbrela Quaxley recebeu": with another unknown capitalised word right after it, it is
        if k == "first":
            joined = (
                n + 1 < len(ws)
                and kind[n + 1] == "strong"
                and ws[n + 1][2] not in hid
                and not text[ws[n][1] : ws[n + 1][0]].strip()
            )
            kind[n] = "strong" if joined else None
    out, n = [], 0
    while n < len(ws):
        if not kind[n]:
            n += 1
            continue
        end, names = n, [n]
        while True:
            nxt = end + 1
            if nxt + 1 < len(ws) and ws[nxt][2] in JOIN and kind[nxt + 1] == "strong":
                nxt += 1
            if (
                nxt < len(ws)
                and kind[nxt]
                and not re.search(r"[^\s\w.\-'*]", text[ws[end][1] : ws[nxt][0]])
            ):
                names.append(nxt)
                end = nxt
            else:
                break
        if any(kind[i] == "strong" for i in names):
            out.append((ws[n][0], ws[end][1], {ws[i][2] for i in names}, hints[n]))
        n = end + 1
    return out


def resolve(
    conn: sqlite3.Connection,
    rows: Sequence[Row],
    deny: Set[str],
    cut: str,
    text: str,
    choices: Sequence[str] = (),
) -> Json:
    """Replace every mention by its pseudonym.
    -> {"text", "keys", "allowed": the keys of everyone it names, or None if it names nobody,
        "unknown": [(words, whether the request turns on them)] that look like a name and match
        nobody: masked too} | {"which": mention, "nth", "candidates"}.
    choices answers the questions in the order they were asked; the same name typed again reuses its
    answer."""
    text = re.sub(r"\bs[aã]o paulo\b", "SP", text, flags=re.I)
    hidden, visible = payees(conn, rows, deny, cut)
    amounts, at = _exact_amounts(text), 0
    keys: set[str] = set()
    allowed: set[str] | None = None
    out: list[str] = []
    answers = list(choices)
    given: dict[tuple[frozenset[str], tuple[str, ...]], str] = {}
    unknown: list[tuple[str, bool]] = []
    for nth, (start, end, words, hint) in enumerate(mentions(text, hidden, visible, deny), 1):
        found = {n: h for n, h in hidden.items() if any(words <= s for s in h["sets"])}
        holder = all(pv._holder_word(w) for w in words)
        for by_way, by_amount in ((True, True), (True, False), (False, True)):
            if by_way and not hint or by_amount and not amounts:
                continue
            near = {
                n: h
                for n, h in found.items()
                if any(
                    (not by_way or e["direction"] == hint)
                    and (not by_amount or e["cents"] in amounts)
                    for e in h["rows"]
                )
            }
            if near:
                found = near
                break
        options = sorted(found) + (["Holder"] if holder else [])
        if not options:
            words_before = re.findall(r"[a-z]+", pv.fold(text[:start]))[-1:]
            unknown.append(
                (
                    text[start:end],
                    bool(
                        set(words_before)
                        & (LINKS | ARTICLES | {"no", "na", "em", "at", "on", "in"})
                    ),
                )
            )
            out += [text[at:start], NOBODY]
            at = end
            continue
        asked = (frozenset(words), tuple(options))
        if len(options) == 1:
            name = options[0]
        elif asked in given:
            name = given[asked]
        elif answers and answers[0] in options:
            name = given[asked] = answers.pop(0)
        else:
            cands = sorted(
                (candidate(n, h) for n, h in found.items()),
                key=lambda c: (-float(c["total"]), c["name"]),
            )
            return {
                "which": text[start:end],
                "nth": nth,
                "candidates": cands
                + (
                    [
                        {
                            "choice": "Holder",
                            "name": "Holder",
                            "total": None,
                            "total_in": None,
                            "total_out": None,
                            "rows": None,
                            "last_date": None,
                            "direction": None,
                        }
                    ]
                    if holder
                    else []
                ),
            }
        keys |= hidden[name]["keys"] if name in hidden else set()
        mine = jd.holder_ids(conn) | pv.HOLDER["ids"] if name == "Holder" else ()
        allowed = (
            (allowed or set())
            | keys
            | {
                e["dkey"]
                for e in rows
                if pv.digits(e["cp_id"]) in mine or name == "Holder" and "Holder" in e["name"]
            }
        )
        out += [text[at:start], name]
        at = end
    text = "".join(out + [text[at:]])
    # some person is called so: the verb would not pass the gate
    if "sao" in deny or "sao" in pv.NAMES:
        text = re.sub(r"\bs[ãa]o\b", "é", text)
    text = re.sub(r"[^\W\d_]+", lambda m: REWORD.get(pv.fold(m.group()), m.group()), text)
    return {"text": pv.mask_holder(text), "keys": keys, "allowed": allowed, "unknown": unknown}

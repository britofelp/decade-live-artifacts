"""What may leave the machine, and how people are named in outputs (D-006, D-008). Follows D-001
(accepted 2026-12-14).

Policy: a word leaves only if it is known to be safe. Tokens with digits are always dropped
(CPF-like numbers, dates, document ids). Descriptor classes:
  person    11-digit counterparty id or PESSOA_NATURAL, or an account row whose descriptor holds
  words we cannot vouch
            for and that has no company id. Name never sent.
  withheld  company id (14 digits) or a card merchant, but the words may be a person's name (sole
  traders). Name never
            sent; only safe vocabulary words, type, MCC and pattern features are.
  business  company marker (LTDA, S.A., ...) and no word that looks like a person's name: descriptor
  sent.
  generic   only banking / category vocabulary: descriptor sent.
A card descriptor with a single unknown word is treated as a brand and sent unless it looks like a
name. "Looks like a name" = the public first-name/surname list below, or a word seen on a person row
of this store (deny words, computed at run time, never written to code).
Holder: customer_data.json is read at run time into memory only (load_holder); it is never stored,
served or sent. Its name-like fields and ids become a denylist, and any match in a descriptor is
replaced by "Holder" (mask_holder) before a decision key, a prompt, HTML or an analysis is built
from it.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import unicodedata
from collections.abc import Collection, Iterable
from typing import TypedDict

VOCAB = set(
    """
pix ted doc tev transferencia transf transferida recebida recebido enviada enviado entrada saida
debito credito deb cred pagamento pagto pgto pag boleto outros bancos compra cartao fatura de da do
das dos para por em no na e a o c p com via qr code conta corrente poupanca mesma mesmo titular
titularidade dif entre contas agencia banco valor automatico autom tit rendimento rendimentos rend
aplicacao aplicacoes aplic resgate resg cdb rdb lci lca cri cra fundo fundos renda fixa juros
dividendos dividendo jcp capital proprio remuner remuneracao basica aniv cor corretora btc operacoes
b3 tesouro direto investimento investimentos caixinha invest int iof tarifa anuidade encargos multa
cheque especial limite ir irrf imposto taxa cobranca saque deposito dinheiro cashback estorno
devolucao reembolso seguro seguros parcela financiamento financ imobiliario emprestimo salario folha
portabilidade internacional international exterior cambio master visa elo mastercard venc global
cash transporte comercio geral mercado software eletronicos eletronico loja lojas roupas servicos
servico pessoais viagem viagens hotel hoteis saude restaurante restaurantes educacao lazer farmacia
supermercado padaria posto combustivel combustiveis estacionamento entretenimento casa construcao
vestuario assinatura assinaturas telefonia internet energia agua gas aluguel condominio escola
colegio faculdade universidade curso academia clinica hospital laboratorio medico odonto pet
veterinaria livraria papelaria bar cafe lanchonete pizzaria hamburgueria sorveteria mercearia
hortifruti acougue drogaria otica joalheria brinquedos moveis decoracao moda calcados esporte
esportes beleza salao barbearia cosmeticos perfumaria lavanderia oficina auto pecas veiculos carro
locadora turismo aereas companhia linhas pousada cinema teatro show shows ingressos eventos clube
associacao jogos games store shop market food foods restaurant coffee bakery taxi parking travel
airlines air rail train bus pharmacy health fitness gym school books music tickets museum digital
tecnologia informatica online digitais publicidade marketing correios cartorio prefeitura rende
facil account inv giftcard internaltransfer internal transfer remunerada adesao previdencia
certificado utilities aquisicao cotas fic rf fidc estruturado transferido mens mensalidade
brasilprev recompra sobras dist prog eletropaulo pm sp receita federal estadual municipal detran
ipva iptu inss fgts das darf dare gps tributos condominial associados holder
""".split()
)
# words that only describe a payment; the sole words kept from a person row
PAYMENT_WORDS = set(
    """
pix ted doc transferencia transf transferida recebida recebido enviada enviado entrada saida
pagamento pagto pag boleto outros bancos compra debito credito automatico valor de da do por para em
com via qr code cash cartao conta corrente
""".split()
)
BUSINESS = set(
    """
ltda sa eireli epp ltd inc gmbh llc cia pagamentos instituicao bank financeira administradora
distribuidora industria participacoes holding imoveis imobiliaria empreendimentos consultoria
engenharia solucoes sistemas transportes alimentos logistica telecomunicacoes telecom energia
saneamento
""".split()
)
BRANDS = set(
    """
uber ifood rappi netflix spotify amazon google apple microsoft openai mercadolivre mercadopago
magalu shopee aliexpress airbnb booking decolar latam gol azul carrefour pao acucar extra assai
atacadao drogasil droga raia zara renner riachuelo decathlon ikea starbucks mcdonalds burger king
subway netshoes nubank itau bradesco santander inter xp picpay stone cielo pagseguro paypal claro
vivo tim oi sky enel sabesp comgas youtube disney hbo hbomax steam playstation xbox adobe github
shell ipiranga petrobras cobasi petz petlove smartfit gympass wellhub totalpass localiza movida
unidas sem parar conectcar veloe
""".split()
)
NAMES = set(
    """
adriana adriano alberto alessandra alessandro alex alexandre alice aline amanda ana andre andrea
andreia angela antonia antonio arthur artur augusto barbara beatriz benedito bernardo bianca bruna
bruno caio camila carla carlos carolina caroline catarina cecilia celia cesar clara claudia claudio
cristiane cristina cristiano daniel daniela danilo davi david debora denise diego diogo douglas
edson eduarda eduardo elaine elena eliane elias elisa emanuel emerson enzo erica erick ester eva
evandro fabiana fabiano fabio fabricio felipe fernanda fernando flavia flavio francisca francisco
gabriel gabriela geraldo gilberto giovana giovanna gisele giulia glauco guilherme gustavo helena
heitor henrique hugo igor ines ingrid isabel isabela isabella isadora ivan jaqueline jean jessica
joana joao joaquim jonas jorge jose josefa juliana juliano julia julio karen karina katia lara
larissa laura leandro leonardo leticia lucas lucia luciana luciano luis luiz luiza manoel manuel
marcela marcelo marcia marcio marco marcos maria mariana marina mario marta mateus matheus mauricio
mauro melissa michele miguel milena monica murilo natalia nathalia nicolas nicole olivia otavio
patricia paula paulo pedro priscila rafael rafaela raimundo raquel raul rebeca regina renan renata
renato ricardo rita roberta roberto rodrigo rogerio ronaldo rosana rosangela ruth sabrina samuel
sandra sara sebastiao sergio silvana silvia simone sofia sonia sophia stella suzana tais tania
tatiana teresa thais thiago tiago valentina valeria vanessa vera veronica vicente victor vinicius
vitor vitoria viviane wagner walter wellington wesley william yasmin yuri silva santos oliveira
souza sousa rodrigues ferreira alves pereira lima gomes costa ribeiro martins carvalho almeida lopes
soares fernandes vieira barbosa rocha dias nascimento andrade moreira nunes marques machado mendes
freitas cardoso ramos goncalves santana teixeira araujo cavalcanti moura correia correa cunha pinto
reis castro campos duarte monteiro farias luz batista barros borges azevedo macedo miranda medeiros
brito melo mello nogueira tavares siqueira peixoto guimaraes coelho
""".split()
)
SAFE = (VOCAB | BUSINESS | BRANDS) - NAMES
_LONG_NAMES = tuple(sorted(n for n in NAMES if len(n) >= 5))
_SHORT_NAMES = tuple(sorted(n for n in NAMES if len(n) == 4))
FACILITATORS = {
    "pag",
    "mp",
    "pagseguro",
    "mercadopago",
    "picpay",
    "paypal",
    "sumup",
    "ton",
    "stone",
    "cielo",
    "infinitepay",
}
CPF_LIKE = re.compile(r"\d{3}\.?\d{3}\.?\d{3}-?\d{2}|\d{9,}")


class Holder(TypedDict):
    """Words of the holder's names, and the holder's ids. In memory only."""

    tokens: set[str]
    ids: set[str]


HOLDER: Holder = {"tokens": set(), "ids": set()}
_HOLDER_NAME_FIELDS = {"civilName", "socialName", "brandName", "name", "employerName"}
_HOLDER_ID_FIELDS = {
    "cpfNumber",
    "companiesCnpj",
    "companyCnpj",
    "cnpjCpf",
    "employerCnpjCpf",
    "number",
}


def load_holder(path: str | None) -> Holder:
    """Build the holder denylist from customer_data.json, in memory only. A missing file leaves it
    empty."""
    HOLDER["tokens"], HOLDER["ids"] = set(), set()
    if not path or not os.path.exists(path):
        return HOLDER
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    def walk(x: object, field: str | None = None) -> None:
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, field)
        elif isinstance(x, str) and field in _HOLDER_NAME_FIELDS:
            HOLDER["tokens"].update(t for t in tokens(x) if len(t) > 2 and t not in SAFE)
        elif isinstance(x, str) and field in _HOLDER_ID_FIELDS and len(digits(x)) in (11, 14):
            HOLDER["ids"].add(digits(x))

    walk(data)
    return HOLDER


def _holder_word(w: str) -> bool:
    if HOLDER["ids"] and any(i in digits(w) for i in HOLDER["ids"]):
        return True
    return any(
        t == p or (len(t) >= 4 and len(p) > len(t) and (p.startswith(t) or p.endswith(t)))
        for p in re.findall(r"[a-z]+", fold(w))
        for t in HOLDER["tokens"]
    )


def mask_holder(descriptor: str | None) -> str | None:
    """Replace every holder name token or id in a descriptor by "Holder" (consecutive ones
    collapse)."""
    if descriptor is None or not (HOLDER["tokens"] or HOLDER["ids"]):
        return descriptor
    out: list[str] = []
    for w in str(descriptor).split():
        w = "Holder" if _holder_word(w) else w
        if not (w == "Holder" and out and out[-1] == "Holder"):
            out.append(w)
    return " ".join(out)


def fold(s: str | None) -> str:
    s = (
        unicodedata.normalize("NFKD", str(s or ""))
        .encode("ascii", "ignore")
        .decode("ascii")
        .casefold()
    )
    return re.sub(r"\bs\s*[./]?\s*a\b\.?", "sa", s)


def tokens(descriptor: str | None) -> list[str]:
    """Accent-free lower-case words; any chunk holding a digit is dropped whole."""
    s = re.sub(r"\S*\d\S*", " ", fold(descriptor))
    return re.findall(r"[a-z]+", s)


def digits(s: str | None) -> str:
    return re.sub(r"\D", "", str(s or ""))


def short_hash(s: str) -> str:
    return hashlib.sha256(("decade|" + s).encode("utf-8")).hexdigest()[:12]


def unknown_words(toks: Iterable[str]) -> list[str]:
    return [t for t in toks if t not in SAFE and len(t) > 1]


def is_person_row(kind: str, cp_id: str | None, cp_person: str | None) -> bool:
    return kind == "account" and (len(digits(cp_id)) == 11 or cp_person == "PESSOA_NATURAL")


def deny_words(conn: sqlite3.Connection) -> set[str]:
    """Words seen on person rows of this store: runtime only, so no name ever sits in code."""
    out: set[str] = set()
    for d, i, p in conn.execute(
        "SELECT descriptor, cp_id, cp_person FROM ledger_entries WHERE kind='account'"
    ):
        if is_person_row("account", i, p):
            out.update(t for t in unknown_words(tokens(d)) if len(t) > 2)
    return out | HOLDER["tokens"]


def looks_like_name(tok: str, deny: Collection[str]) -> bool:
    """Also catches glued names: a listed name at either end of a longer word (4-letter names only
    at the start)."""
    return (
        tok in NAMES
        or tok in deny
        or tok.startswith(_LONG_NAMES)
        or tok.endswith(_LONG_NAMES)
        or (len(tok) >= 7 and tok.startswith(_SHORT_NAMES))
    )


def classify(
    kind: str,
    descriptor: str | None,
    cp_id: str | None,
    cp_person: str | None,
    deny: Collection[str],
) -> tuple[str, str]:
    """-> (class, descriptor safe to send). See the module docstring."""
    toks = tokens(descriptor)
    unknown = unknown_words(toks)
    safe_only = " ".join(t for t in toks if t in SAFE)
    pay_only = " ".join(t for t in toks if t in PAYMENT_WORDS)
    if is_person_row(kind, cp_id, cp_person):
        return "person", pay_only
    if not unknown:
        return "generic", safe_only
    # "PAG*SOMEONE": behind a payment facilitator the seller is often a person
    named = any(looks_like_name(t, deny) for t in unknown) or (
        kind == "card" and any(t in FACILITATORS for t in toks)
    )
    if not named and (
        any(t in BUSINESS or t in BRANDS for t in toks) or (kind == "card" and len(unknown) == 1)
    ):
        return "business", " ".join(toks)
    if kind == "account" and len(digits(cp_id)) != 14:
        return "person", pay_only
    return "withheld", safe_only


class PrivacyError(Exception):
    pass


def assert_clean(text: str, deny: Collection[str], values: str | None = None) -> None:
    """Last gate before a prompt is sent: no CPF-like number anywhere, no denied or listed name in
    the data values (values; the whole text if not given: JSON keys and enums like "out" may collide
    with a deny word). Raises."""
    if CPF_LIKE.search(text):
        raise PrivacyError("CPF-like number in prompt")
    if any(
        t not in SAFE and (t in NAMES or t in deny)
        for t in re.findall(r"[a-z]+", fold(text if values is None else values))
    ):
        raise PrivacyError("person name in prompt")

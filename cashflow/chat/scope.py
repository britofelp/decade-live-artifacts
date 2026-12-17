"""What a text says its figures cover or leave out, against what the facts say they do.

"This total does not include your investments" is about the figure. "The data does not include your
investments" is about the data, and wording.false_lack reads it."""

from __future__ import annotations

import re
from collections.abc import Sequence
from decimal import Decimal
from typing import Any, NamedTuple

from cashflow.chat import dates, intent
from cashflow.decide import judgment as jd
from cashflow.web import texts

WEEK = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
# every pattern here is read on folded text: lower case, no accents
DATA = re.compile(r"\b(dados|data|statements?|extratos?|informac\w+|information|records?)\b")
MEAN = re.compile(r"\b(averages?|medias?)\b")
FIGURE = (
    r"(?:figures?|totals?|sums?|amounts?|values?|numbers?|averages?|results?|counts?|calculations?"
    r"|somas?|valor(?:es)?|tota(?:l|is)|numeros?|medias?|resultados?|montantes?|quantias?|contagem"
    r"|calculos?)"
)
ADVERB = r"(?:(?:also|all|both|yet|even|here|tambem|ainda|aqui) )?"
PASSIVE_OUT = (
    r"(?:(?:is|are|was|were|be|been|being) )?%s(?:not|(?:is|are|was|were)n't) %s"
    r"(?:included|counted|covered|considered|part of|in (?=(?:this|that|the) %s))"
    r"|(?:(?:is|are|was|were|be|been|being|stay|stays) )?%s(?:left out|kept out|excluded"
    r"|left aside)"
    r"|nao esta(?:o)? (?:nel[ea]s?|ai|aqui)|(?:is|are) not in it|(?:is|are)n't in it"
    r"|(?:nao|nem) (?:(?:esta|estao|sao|foi|foram|e|ficam?|ta) )?%s(?:incluid[oa]s?|inclus[oa]s?"
    r"|contad[oa]s?|contabilizad[oa]s?|cobert[oa]s?|considerad[oa]s?|somad[oa]s?"
    r"|entr(?:a|am|ou|aram)|faz(?:em)? parte)"
    r"|(?:(?:esta|estao|sao|foi|foram|ficam?|ficou|ficaram) )?%s(?:deixad[oa]s? de (?:fora|lado)"
    r"|excluid[oa]s?|desconsiderad[oa]s?|(?<!deixa )(?<!deixam )(?<!deixando )(?<!deixou )de fora)"
) % (ADVERB, ADVERB, FIGURE, ADVERB, ADVERB, ADVERB)
ACTIVE_OUT = (
    r"(?:(?:does|do|did) not|(?:does|do|did)n't) %s(?:include|count|cover|consider|contain|reflect)"
    r"|not (?:counting|including|covering|considering)|without (?:counting|including)"
    r"|(?:leaves?|leaving|keeps?|keeping) out|excludes?|excluding|omits?|omitting"
    r"|(?:nao|nem|sem) %s(?:inclu(?:i|em|ir|indo|imos)|cont(?:a|am|ar|ando|em|abiliza\w*)"
    r"|cobr(?:e|em|ir|indo)|consider(?:a|am|ar|ando)|abrange[m]?|som(?:a|am|ar|ando))"
    r"|deix(?:a|am|ando|ou|ei) de (?:fora|lado)|exclu(?:i|em|indo)|desconsider(?:a|am|ando)"
) % (ADVERB, ADVERB)
# these say that something is left out only beside a word for what the figure covers
BESIDE = (
    r"except(?: for)?|apart from|aside from|other than|exceto|tirando|fora|menos"
    r"|com excecao d[eao]s?"
)
OUT = re.compile(
    r"\b(?:(?P<passive>%s)|(?P<active>%s)|(?P<beside>%s))\b" % (PASSIVE_OUT, ACTIVE_OUT, BESIDE)
)
APART_VERB = re.compile(
    r"\b(?:leav(?:es?|ing)|keep(?:s|ing)?|deix(?:a|am|ando)) ([^.]+?) (?:out|de fora)\b"
)
COVERS = (
    r"(?:covers?|covering|counts?(?! (?:as|for))|counting|includes?|including|considers?"
    r"|considering|refers? to|(?:is|are) (?:for|of|from)"
    r"|inclu(?:i|em|indo)|cobr(?:e|em|indo)|abrange[m]?|consider(?:a|am|ando)|contando"
    r"|contabiliza[m]?|refere(?:m)?-se a[os]?|se refere(?:m)? a[os]?|cont(?:a|am|ei))"
)
IN = re.compile(
    r"\b(?:(?P<passive>(?:is|are|was|were|sao|estao|esta|foram|foi) %s(?:included|counted"
    r"|incluid[oa]s?|contad[oa]s?|considerad[oa]s?)|(?:is|are) part of|faz(?:em)? parte d\w+"
    r"|entr(?:a|am) n\w+)|%s)\b" % (ADVERB, COVERS)
)
ONLY = {
    "en": re.compile(r"\b(?:only|just|solely|exclusively|alone)\b"),
    "pt": re.compile(r"\b(?:so|somente|apenas|exclusivamente|unicamente)\b"),
}
DENIED = re.compile(r"\b(nao|nem|not|never|\w+n't|rather than|instead of|em vez de)\b[^.,;]{0,25}$")
NOT_ONLY = re.compile(r"\b(not|nao|\w+n't)( \w+)?( (only|just|so|somente|apenas))?\b[^.,;]{0,25}$")
BOUND = re.compile(
    r"\d+\.\d\d\b|[:]|, (?:with|com)\b|\b(?:which|who|while|whereas|but|because|since"
    r"|que(?! voce (?:mov|transf))|enquanto|porque|pois|mas"
    r"|spent|spend|gastou|came|veio|vieram|not|nao|rather than|instead of|em vez de|only|just"
    r"|somente|apenas|(?:is|e|esta) (?:an? |um )?(?:mes )?(?:in)?complet[eo]|%s)\b" % COVERS
)
# what no total of money in or out holds, by the category that keeps it
MOVES = {
    "own_transfer": r"(?:(?:moves?|movements?|transfers?|money moved|movimentos?"
    r"|movimentac(?:ao|oes)|transferencias?|dinheiro) )?"
    r"(?:feitas? )?(?:(?:que |that )?(?:voce|you) (?:mov\w+|transf\w+) )?(?:between|entre)"
    r" (?:(?:the|as|your|their|suas|own"
    r"|proprias|minhas|my) )*(?:accounts|contas)(?: (?:proprias|of your own|suas))?"
    r"|own[- ]account (?:moves?|movements?|transfers?)",
    "card_bill": r"(?:(?:payments?|pagamentos?) (?:of|to|for|d[aeo]s?) )?(?:(?:the|your|a|as"
    r"|suas?) )?"
    r"(?:(?:credit )?card bills?(?: payments?)?|faturas?(?: d[eo]s? (?:cartao|cartoes)"
    r"(?: de credito)?)?)",
    "fx_remittance": r"(?:(?:operac(?:ao|oes)|operations?|compras?) (?:de |of )?)?"
    r"(?:(?:currency|foreign) exchanges?(?: operations?| moves?)?|cambio)",
    "investment_move": r"(?:(?:moves?|movements?|transfers?|movimentac(?:ao|oes)|money put|"
    r"dinheiro|transferencias?) (?:in|into|to|of|de|em|para|com|and|e|out) )?(?:(?:your|seus|suas"
    r"|the|os|as) )?(?:investments?(?! (?:income|yield))(?: moves?| transfers?)?|investimentos?"
    r"|aplicac(?:ao|oes)(?: e resgates?)?|resgates?)",
}
SPENT = (
    r"(?:spending|expenses?|purchases?|payments?|money out|gastos?|despesas?|compras?"
    r"|pagamentos?|saidas?)"
)
EARNED = r"(?:income|earnings|money in|receitas?|rendas?|entradas?|salaries|what came in)"
YOURS = r"(?:(?:the|your|of|os|as|o|a|d[aeo]s?|seus|suas|seu|sua|any|no|nenhuma?|all|tod[ao]s?) )*"
MADE = r"(?:(?:made|done|feit[ao]s?) )?"
AT = r"(?:on|at|in|from|with|to|of|for|com|em|n[ao]s?|d[aeo]s?|para|as|aos?)"
OTHERS = r"(?:other|outr[ao]s?|demais|different)"
REST = r"(?:(?:the |o )?(?:rest|remainder|resto|restante) (?:of|d[aeo]s?))"
PEOPLE = (
    r"(?:payees?|people|shops?|stores?|merchants?|places|companies|favorecid[ao]s?|pessoas"
    r"|lojas|estabelecimentos|empresas|lugares)"
)
DAYS = r"(?:days?(?: of the (?:week|month))?|dias?(?: d[ao] (?:semana|mes))?|dates|datas)"
CATS = r"(?:categor(?:y|ies|ias?)|groups?|grupos?|kinds? of spending|tipos? de gastos?)"
# words of a category's name that are said of other things as well
_COMMON = """
account accounts bancos between bill card cartao casa cash categoria category compra compras
confirmada confirmadas confirmado confirmed conta contas dinheiro entre especie fatura goods
income interest likely money moves movimentacoes other outras outros payment payments people
person pessoais pessoas proprias proprio proprios provaveis purchase purchases software transfer
transferencia transferencias transfers unknown with
"""
COMMON = set(_COMMON.split())
_CARRIERS = """
any aqui calculation calculo categoria categorias categories category compra compras day days
despesa despesas dia dias done either expense expenses feita feitas feito feitos gasto gastos
made mes meses month months movements moves movimentacoes movimentos operacoes operations own
pagamento pagamentos part parte payment payments period periodo proprias purchase purchases
spending transacao transacoes transaction transactions transferencias transfers what yet
"""
CARRIERS = set(_CARRIERS.split())


class Thing(NamedTuple):
    kind: str
    said: str
    out: bool  # whether the figures leave it out


class Figures:
    """What the figures of the facts cover."""

    def __init__(self, known: dict[str, Any], names: Sequence[str] = ()) -> None:
        self.names = {k[4:]: t for k, t in texts.TEXTS[texts.now()].items() if k.startswith("cat.")}
        of = [x["category"] for x in known.get("figures_are_only_of_categories") or ()]
        self.of = of
        self.some = known.get("figures_are_only_of_categories") is not None
        self.labels = {k for k, t in self.names.items() if t in of}
        self.whole_too = "share" in known or bool(set(known) & {"overview", "costs", "cash_flow"})
        self.payees = [intent.fold(x) for x in known.get("payees_asked") or ()]
        self.others = [x for x in map(intent.fold, names) if x not in self.payees and len(x) > 2]
        self.limited = bool(known.get("limited_to"))
        week = known.get("days_counted")
        self.week = [WEEK.index(x) for x in week["days"]] if week else []
        p = known.get("period") or {}
        self.days = "first_day" in p
        self.ends = (str(p.get("from", ""))[:7], str(p.get("to", ""))[:7])
        self.short = [
            str(p[k])[:7]
            for k, e in (("from", "first"), ("to", "last"))
            if p.get(e + "_month_complete") is False
        ]
        flow = set(known) & {"overview", "cash_flow", "money_in"}
        way = None if flow else known.get("direction")
        self.way = way if way in ("money in", "money out") else None
        self.narrow = bool(of or self.payees or self.limited)

    def category(self, lab: str) -> bool:
        """Whether the figures leave a category out."""
        if self.of:
            return lab not in self.labels
        ways = jd.CATEGORIES[lab][1].split() if lab in jd.CATEGORIES else ["in", "out"]
        return lab in jd.INTERNAL or bool(self.way) and str(self.way).split()[1] not in ways

    def things(self, t: str, mean: bool) -> tuple[list[Thing], str]:
        """(what a piece of a text names, the words left over)."""
        found: list[Thing] = []

        def take(kind: str, form: str, out: bool | None) -> None:
            nonlocal t
            for m in re.finditer(r"\b(?:%s)\b" % form, t):
                if out is not None:
                    found.append(Thing(kind, m.group().strip(), out))
            t = re.sub(r"\b(?:%s)\b" % form, " # ", t)

        for name in self.payees:
            take("payee", re.escape(name), False)
        for lab, form in MOVES.items():
            take("move", form, self.category(lab))
        for x in sorted(self.others, key=len, reverse=True):
            take("payee", re.escape(x), bool(self.payees))
        apart_days = bool(self.week or self.days)
        take("other", r"%s%s? ?(?:%s )?%s" % (YOURS, OTHERS, OTHERS, PEOPLE) if self.payees
             else r"%s%s %s" % (YOURS, OTHERS, PEOPLE), bool(self.payees))  # fmt: skip
        take(
            "other",
            r"(?:%s%s )?(?:%s%s(?: \w+)? %s|%s(?:the )?(?:week|month|semana|mes))"
            % (YOURS, AT, YOURS, OTHERS, DAYS, REST + r" "),
            apart_days,
        )
        take("other", r"%s%s %s" % (YOURS, OTHERS, CATS), self.narrow)
        take("other", r"(?:%s%s (?:months|meses))" % (YOURS, OTHERS), True)
        take(
            "other",
            r"%s%s (?:%s|money|dinheiro)|%s %s(?:%s|money|dinheiro|it)"
            r"|(?:everything|anything|all) else|todo o resto|(?:o )?resto"
            % (YOURS, OTHERS, SPENT, REST, YOURS, SPENT),
            self.narrow or apart_days,
        )
        this = r"(?:(?:this|that|the same|ess[ae]|est[ae]|a mesma) %s)" % CATS
        take("this", this, False if self.some else None)
        sets = dates.day_sets(t)
        for _, days in sets:
            found.append(
                Thing(
                    "days", ",".join(map(str, days)), bool(self.week) and not {*days} & {*self.week}
                )
            )
        if sets:
            t = re.sub(dates.DAY_WORD.pattern, " # ", t)
        every = (
            r"(?:all|every|tod[ao]s?)(?: of)?(?: (?:the|your|os|as|o|a|seus|suas|seu|sua))*"
            r" (?:%s|%s)(?! (?:on|at|in|with|com|em|n[ao]s?|d[aeo]s?|from|as|aos?)\b)"
            % (SPENT, CATS)
        )
        take("all", every, self.narrow)
        carried = r"(?! (?:%s)?(?:%s) )" % (MADE, AT)
        take("in", r"%s(?:%s)%s" % (YOURS, EARNED, carried), self.way == "money out")
        spent = r"(?:spending|expenses|money out|gastos|despesas|saidas)"
        take("out", YOURS + spent + carried, self.way == "money in")
        for lab, name in self.names.items():
            if lab not in jd.INTERNAL and intent.fold(name) not in COMMON:
                take("category " + lab, re.escape(intent.fold(name)), self.category(lab))
        for w in re.findall(r"[a-z]{4,}", t):
            if w in COMMON:
                continue
            for lab in intent.categories(w, [[w]], self.names):
                take("category " + lab, w, self.category(lab))
        for m in re.findall(r"\b\d{4}-\d\d\b(?!-)", t):
            inside = self.ends[0] <= m <= self.ends[1]
            found.append(Thing("month", m, not inside or mean and m in self.short))
        take("part", r"(?:%s)?incomplete months?|mes(?:es)? incompletos?" % YOURS, mean or None)
        return found, t


Claims = tuple[str, "str | None"]


def leftover(t: str, filler: set[str]) -> list[str]:
    words = re.findall(r"[a-z]+", re.sub(FIGURE + r"\b", " ", t))
    return [w for w in words if len(w) > 1 and w not in filler and w not in CARRIERS]


def near(t: str, start: int, end: int) -> tuple[str, int, str, int]:
    """The words before and after a verb that can be its object: (before, where, after, where)."""
    a, b = 0, len(t)
    for m in BOUND.finditer(t):
        if m.end() <= start:
            a = m.end()
        elif m.start() >= end:
            b = m.start()
            break
    other = b
    for m in OUT.finditer(t, end):  # "Fridays only, and investments are left out": not of "only"
        comma = t.rfind(", ", end, m.start()) if m["passive"] else -1
        other = comma if comma >= 0 else m.start()
        break
    for m in OUT.finditer(t, 0, start):
        a = max(a, m.end())
    lead = re.match(r"\W*(?:on|in|for|em|n[ao]s?|as|aos)\b[^,#]*,", t[a:start])
    a += lead.end() if lead else 0
    return t[a:start], a, t[end : min(b, other)], end


def month_names(t: str, f: Figures) -> str:
    """The text with the year added to a month of the period said without one."""
    every = texts.TEXTS[texts.now()]["format.months"].lower().split()
    for m in {*f.short, *f.ends} - {""}:
        t = re.sub(r"\b%s\b" % intent.fold(every[int(m[5:]) - 1]), m, t)
    return t


def read(t: str, known: dict[str, Any], names: Sequence[str], filler: set[str]) -> Claims:
    """(a folded text without the true statements of what its figures leave out, what is wrong with
    the others or None). t: amounts with a point and months as YYYY-MM."""
    f, wrong, out = Figures(known, names), "", []
    for s in re.split(r"(?<=[.;!?]) ", t):
        if OF_DATA.search(s):  # about the data, and not about a figure
            out.append(s)
            continue
        s = month_names(s, f)
        mean, cut = bool(MEAN.search(s)), []
        s = APART_VERB.sub(lambda m: "leaves out " + m.group(1) + " ", s)
        covers = bool(IN.search(s) or re.search(r"\b%s\b" % FIGURE, s))
        for m in OUT.finditer(s):
            before, a, after, b = near(s, m.start(), m.end())
            sides = [(before, a), (after, b)]
            if m["beside"] and not covers:
                continue
            for part, at in sides if m["passive"] else sides[::-1]:
                found, rest = f.things(part, mean)
                if not found:
                    continue
                false = [x for x in found if not x.out]
                if false:
                    wrong = wrong or "the figures do include: " + false[0].said
                first = rest.find("#")
                rest = rest[max(rest.rfind(", ", 0, first), 0) if first > 0 else 0 :]
                if not false and not leftover(rest, filler):
                    cut.append((min(at, m.start()), max(at + len(part), m.end())))
                break
        for m in IN.finditer(s):
            if DENIED.search(s[: m.start()]) or any(a <= m.start() < b for a, b in cut):
                continue
            before, _, after, _ = near(s, m.start(), m.end())
            if NOT_INCLUDED.match(s[m.end() :]):
                continue
            found, _ = f.things(before if m["passive"] else after, mean)
            false = [x for x in found if x.out and x.kind != "month"]
            if false:
                wrong = wrong or "the figures do not include: " + false[0].said
        wrong = wrong or only(s, f, mean) or ""
        for a, b in sorted(cut, reverse=True):
            s = s[:a] + " " + s[b:]
        out.append(s)
    return " ".join(out), wrong or None


# The data itself is what the sentence speaks of: "the data does not include", "is not in the data".
# "Based on your records, this total covers only" speaks of a figure.
OF_DATA = re.compile(
    r"(?:^|[,;:] |\b(?:and|but|because|e|mas|porque|que|that) )\W*(?:(?:the|your|this|bank"
    r"|available|os|seus|as|suas|esses|o|seu) )*%(d)s"
    r"(?: (?:here|available|disponive(?:l|is)|itself|do banco))*"
    r"(?! (?:show|say|indicat|tell|mostra|indica|diz)\w*)"
    r"(?= \w)(?! (?:this|that|the|ess|est|o |a )\w*)"
    r"|\bno (?=data|stat|inf|rec)%(d)s"
    r"|\b(?:sem|nenhum(?:a)?|there (?:is|are)|ha) (?:\w+ )?%(d)s"
    r"|(?:\b(?:not|nao|nem|never)|n't)(?: \w+){0,2} (?:in|n[oa]s?|from|part of|d[oa]s?)"
    r"(?: \w+){0,2} %(d)s" % {"d": DATA.pattern}
)
NOT_INCLUDED = re.compile(r" ?(?:not|nao|only|just|so|somente|apenas)\b")


def only(s: str, f: Figures, mean: bool) -> str | None:
    """What is wrong with a text that says its figures are only of something, or None."""
    for m in ONLY[texts.now()].finditer(s):
        before, _, after, _ = near(s, m.start(), m.end())
        told = s[max(0, m.start() - 60) : m.start()]
        scoped = bool(
            IN.search(s[max(0, m.start() - 60) : m.end() + 14])
            or re.search(r"\b%s\b" % FIGURE, told)
            or re.search(r"\d\.\d\d\b", told)
            and re.match(r" ?%s " % AT, after)
        )
        if not scoped:
            continue
        found, _ = f.things(after, mean)
        found = found or f.things(before, mean)[0]
        cats = {x.kind[9:] for x in found if x.kind.startswith("category ")}
        cats |= {
            k
            for x in found
            if x.kind == "move"
            for k, form in MOVES.items()
            if re.fullmatch(form, x.said)
        }
        days = [x.said for x in found if x.kind == "days"]
        months = [x.said for x in found if x.kind == "month"]
        if NOT_ONLY.search(told):
            if cats and cats == f.labels and not f.whole_too:
                return "the figures are only of the category asked about"
            continue
        if cats and cats != f.labels:
            return "the figures are not only of: " + ", ".join(sorted(cats))
        if days and sorted({int(d) for x in days for d in x.split(",")}) != f.week:
            return "the figures are not only of those days of the week"
        if any(x.kind == "payee" and x.out or x.kind == "payee" and not f.payees for x in found):
            return "the figures are not only of that payee"
        if not f.some and re.search(r"\b(?:this|that|ess[ae]|est[ae]) %s\b" % CATS, after):
            return "the figures are of no category"
        if any(x.kind in ("in", "out") and x.out for x in found):
            return "the figures are of the other side of the money"
        other = months and not (cats or days or mean) and (min(months), max(months)) != f.ends
        if other and f.ends[0] and not re.search(r"\b(ate|up to|until|through)\b", after):
            return "the figures are not only of those months"
    return None


def of_days(t: str, known: dict[str, Any], names: Sequence[str]) -> str | None:
    """A day of the week said of figures that are of every day, or None."""
    if (
        "days_counted" in known
        or "first_day" in (known.get("period") or {})
        or not known.get("period")
    ):
        return None
    for n in sorted(map(intent.fold, names), key=len, reverse=True):
        t = t.replace(n, " ")
    return "no figure is of days of the week" if dates.day_sets(t) else None


def fits_days(text: str, asked: list[int]) -> bool:
    """Whether every day of the week a text names is of those asked about: all of them, or one by
    one ("weekends: a Saturday or a Sunday") with no figure between."""
    part: set[int] = set()
    last = 0
    for start, days in dates.day_sets(text):
        t = intent.fold(text)
        if part and re.search(r"\d[.,]\d\d\b", t[last:start]):
            return False
        last = start
        part = set() if days == asked or part | {*days} == {*asked} else part | {*days}
        if not {*days} <= {*asked}:
            return False
    return not part


# ---------------------------------------------------------------- what was left, and what was short

OVER = (
    r"(?:left over|leftover|(?<!money )\bleft\b(?! (?:out|your|the|for|to|aside))|leaving|leaves"
    r"|surplus|lucr(?:o|os|ou|aram)\b|profit(?:s|ed)?\b|gain(?:s|ed)?\b|ganho\b"
    r"|(?:balance|saldo) (?:\w+ )?(?:grew|rose|increased|went up|cresceu|aumentou|subiu)"
    r"|saved|savings of|positive|in the black|sobr(?:ou|aram|a|am|ando)|economizou|poupou|guardou"
    r"|superavit|positiv[oa]|no azul|(?:less|menos) (?:than|d?o? ?que) (?:you |voce )?(?:came in"
    r"|earned"
    r"|received|your income|entrou|recebeu|ganhou))"
)
SHORT = (
    r"(?:prejuizos?\b|loss(?:es)?\b|lost\b|perdas?\b|perdeu|(?:balance|saldo) (?:\w+ )?"
    r"(?:fell|shrank|dropped|decreased|went down|caiu|diminuiu|encolheu)"
    r"|(?<!in )short(?:fall)?\b(?! list)"
    r"|falt(?:ou|aram|ando)|faltam?|deficit|negativ[eao]"
    r"|in the red|no vermelho|overspent|(?:more|mais) (?:than|d?o? ?que) (?:you |voce )?(?:came in"
    r"|earned|received|your income|entrou|recebeu|ganhou))"
)
SIGN = re.compile(r"\b(?:(?P<over>%s)|(?P<short>%s))" % (OVER, SHORT))
NONE = re.compile(r"\b(nothing|no|not|nao|nada|nem|sem|without|neither|\w+n't)( \w+){0,2} $")


def signs(facts: Any) -> tuple[set[Decimal], set[Decimal]]:
    """(the differences left over, those that were short) among the facts."""
    over: set[Decimal] = set()
    short: set[Decimal] = set()
    for x in (
        facts.values() if isinstance(facts, dict) else facts if isinstance(facts, list) else ()
    ):
        a, b = signs(x)
        over, short = over | a, short | b
    if isinstance(facts, dict) and facts.get("is") in ("left over", "short") and "value" in facts:
        (over if facts["is"] == "left over" else short).add(Decimal(facts["value"]))
    return over, short


def wrong_sign(t: str, known: dict[str, Any]) -> str | None:
    """A difference said to be left over where it was short, or the other way, or None. t: as in
    `read`."""
    over, short = signs(known)
    if not over | short:
        return None
    for s in re.split(r"(?<=[.;!?]) ", t):
        said = [
            (m.start(), m.end(), bool(m["over"]) != bool(NONE.search(s[: m.start()])))
            for m in SIGN.finditer(s)
        ]
        hits = list(re.finditer(r"(?<![\d.-])\d+\.\d\d\b", s))
        for n, m in enumerate(hits):
            x = Decimal(m.group())
            if x not in over ^ short:
                continue
            since = hits[n - 1].end() if n else 0
            until = hits[n + 1].start() if n + 1 < len(hits) else len(s)
            after = [w for a, _, w in said if m.end() <= a < until and "," not in s[m.end() : a]]
            # "R$ 5.00 short, and R$ 3.00": what stands right after the figure before is of that one
            mine = since + 2 if n and "," in s[since : m.start()] else since - 1
            before = [w for a, _, w in said if mine < a < m.start()]
            close = [w for a, _, w in said if m.end() <= a <= m.end() + 2]
            word = (close or before[-1:] or after[:1] or [x in over])[0]
            if word != (x in over):
                return "%s was %s" % (
                    m.group(),
                    "left over" if x in over else "short, not left over",
                )
        if not hits and not (over and short) and any(w != bool(over) for _, _, w in said):
            return "the money was %s" % ("left over" if over else "short, not left over")
    return None

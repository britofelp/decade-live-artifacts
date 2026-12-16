"""What this chat can do, said from the definitions the requests are checked against, so that it
promises nothing a request would be refused for. The examples are built from the person's data."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from cashflow.chat import intent
from cashflow.decide import corrections, names
from cashflow.decide import judgment as jd
from cashflow.web import texts
from cashflow.web.texts import say

if TYPE_CHECKING:
    from cashflow.web import ui_data as ud

ABOUT = ("views", "changes", "questions", "data", "figures", "general", "advice")
SMALL = ("hello", "thanks")
TOPICS = ABOUT + SMALL
CHANGES = [op for op in corrections.OP_FIELDS if op not in ("view", "ask")]
# the words for each field of a filter: two ends of one thing are said once
FILTER = {
    "direction": "direction",
    "labels": "category",
    "refs": "payee",
    "words": "words",
    "mcc": "mcc",
    "type": "type",
    "min_amount": "amount",
    "max_amount": "amount",
    "from": "months",
    "to": "months",
    "first_day": "days",
    "last_day": "days",
    "one_off": "one_off",
}
# what is asked for and not done: the reasons a reply may give, and how a request for it reads
CANNOT = {
    "weekend": r"\b(fi(m|ns) de semana|dias? (uteis|util)|weekends?|weekdays?|sabados?)\b",
    "one_income": r"\b(% ?|por cento |parte |percent )(of|do|da|de) (my |meu |minha )?(salar\w+)",
    "one_payment": None,
    "refund": r"\b(reembolsos?|estornos?|refunds?)\b.*\b(compras?|purchases?|com o|with the)\b",
    "exclusion": r"\b(sem contar|tirando|exceto|menos (o|a|os|as)|fora (o|a|os|as)|excluding"
    r"|except|without counting|leave out|deixa(r|ndo)? de fora)\b",
    "advice": None,
}
_TELL = """
- {"op": "help", "topic": "TOPICS"}: the request is about this chat and not about the person's money: what it can do, which views, changes or questions there are, where the numbers come from, what happens to the data, a greeting or thanks. advice: it asks whether this chat can give advice. Never refuse such a message.
If a change or a view needs something that does not exist here, reply {"op": "refuse", "why": "REASONS"}: weekend, days of the week; one_income, the share of one single income; one_payment, one payment picked by its amount or date; refund, matching a refund to its purchase; exclusion, leaving something out of a sum; other, anything else."""  # noqa: E501
REASONS = [x for x in CANNOT if x != "advice"] + ["other"]
PROMPT = _TELL.replace("TOPICS", "|".join(TOPICS)).replace("REASONS", "|".join(REASONS))

_YOU = r"(?:voces?|vcs?|ce|tu|you|this(?: chat| page| app)?|isso|is[st]o aqui|esse chat|este chat)"
_CAN = (
    r"(?:pode|podem|consegue|sabe|faz|fazem|can|could|do|does|are able to|poderia|e capaz de"
    r"|oferece|ajuda|tem)"
)
_DO = r"(?:fazer|faz|responder|montar|criar|ajudar|mostrar|do|make|build|create|answer|show|help)"
_FOR = r"(?: (?:pra|para|por|for|com|with|me|mim|eu|aqui|here|nos|us|meus?|minhas?|my|dados|data))*"
_WHAT = r"(?:o que|oq|oque|que|q|quais|qual|como|what|which|how|no que|em que|que tipos? de)"
_THING = {
    "views": r"(?:visao|visoes|tabelas?|graficos?|views?|tables?|charts?)",
    "changes": r"(?:mudancas?|correcoes|correcao|alteracoes|changes?|corrections?)",
    "questions": r"(?:perguntas?|duvidas|questions?)",
}
_MAIN = r"(?:mais )?%s(?: (?:de |of )?%s)?(?: (?:que|that))?(?: %s)? %s(?: %s)?(?: %s)?%s"
WORDS: list[tuple[str, str]] = [
    (
        "hello",
        r"(?:(?:oi+|ola|opa|hey+|hi+|hello|e ai|eai|eae|iae|fala|bom dia|boa tarde|boa noite|salve"
        r"|good (?:morning|afternoon|evening)|tudo (?:bem|bom|certo)|blz|beleza|how are you"
        r"|como vai|claude|there|ai)\s*)+",
    ),
    (
        "thanks",
        r"(?:(?:muito|mt|mto|ok|entao|ta|very|so|many|much)\s+)*(?:obrigad[oa]|obg|brigad[oa]"
        r"|brigadao|vlw|valeu|thanks|thank you|thx|ty|agradecid[oa]|grat[oa])(?:\s+(?:muito|mesmo"
        r"|pela ajuda|demais|a lot|so much|very much|for the help|claude|viu))*",
    ),
    (
        "advice",
        r"(?:%s )?%s (?:you )?(?:me )?(?:dar?|give|offer|oferece\w*|recomenda\w*)?(?: me)?"
        r" ?(?:um |uns |alguma? |algum |some |any )?(?:\w+ )?(?:conselhos?|dicas?|recomendac\w+"
        r"|advice|tips)(?: (?:de|sobre|about|on|financeir[oa]s?|para|pra|for) ?\w*| \w+)?"
        % (_YOU, _CAN),
    ),
    (
        "figures",
        r"(?:e )?(?:(?:de )?onde (?:%(v)s )?%(n)s(?: %(v)s)?|como (?:%(you)s )?%(how)s %(n)s"
        r"(?: %(how)s)?|como %(n)s %(how)s|where (?:do|are) (?:you get )?%(n)s(?: (?:come|coming"
        r"|taken) from| from)?|how (?:do|did|are|were) (?:you )?(?:%(how)s )?%(n)s(?: %(how)s)?)"
        r"(?: (?:aqui|here))?"
        % {
            "v": r"(?:vem|vieram|saem|sairam|(?:voce|vc) tir(?:a|ou)|sao tirados)",
            "n": r"(?:(?:todos|all|esses|estes|essas|estas|os|as|these|those|the|your|seus)\s+)+"
            r"(?:numeros|valores|dados|calculos|contas|totais|numbers|figures|values|totals)",
            "you": _YOU,
            "how": r"(?:calcul\w+|faz|fez|chega a|chegou a|soma|(?:sao|foram) \w+|get|got|work out"
            r"|worked out|calculated|made|make)",
        },
    ),
    (
        "data",
        r".{0,40}\b(?:privacidade|privacy|meus dados|my data)\b.{0,50}",
    ),
    (
        "general",
        r"(?:(?:o que|oq|q|que|what|quem|who) (?:e|is|s|are) (?:isso|is[st]o|isto|this|voce|vc|you"
        r"|esse chat|este chat|esta pagina|essa pagina)(?: (?:aqui|here|chat|page|app))?|help"
        r"|ajuda|socorro|me ajuda|help me|como (?:isso |is[st]o )?funciona(?: isso| is[st]o)?"
        r"|how does (?:this|it) work|(?:eu )?(?:nao|n) entendi(?: nada| isso)?"
        r"|i (?:don t|dont|do not)"
        r" (?:understand|get it)(?: this| that)?|como (?:eu )?(?:uso|usar)(?: is[st]o| isso)?)",
    ),
]
_TIDY = re.compile(r"[^\w% ]+")


def topic_of(text: str) -> str | None:
    """The topic, if the whole message is about the chat and nothing in it is about the money."""
    t = " ".join(_TIDY.sub(" ", intent.fold(text.replace("'s ", " s "))).split())
    for topic, form in WORDS:
        if re.fullmatch(form, t):
            return topic if topic != "data" or re.search(_ASKS_DATA, t) else None
    for topic, thing in _THING.items():
        if re.fullmatch(_MAIN % (_WHAT, thing, _YOU, _CAN, _YOU, _DO, _FOR), t):
            return topic if re.search(thing, t) else "general"
    return None


_ASKS_DATA = (
    r"\b(segur\w+|safe|privac\w+|privat\w+|privad\w+|vao|vai|enviad\w+|sent|ve|veem|sees?|stored"
    r"|guardad\w+|ficam|fica|go|goes|usad\w+|used)\b"
)


def tongue(text: str) -> str | None:
    """The language of a greeting or thanks, which are too short for texts.language_of."""
    if topic_of(text) not in (*SMALL, "general"):
        return None
    english = r"\b(hi+|hey+|hello|good|thanks?|thx|ty|you|help|this|it|understand)\b"
    portuguese = (
        r"\b(oi+|ola|opa|e?ai|eae|iae|fala|bo[am]|tudo|ajuda|entendi|vlw|valeu|obg|\w*brigad\w+)\b"
    )
    t = intent.fold(text)
    return "en" if re.search(english, t) else "pt" if re.search(portuguese, t) else None


def listed(codes: Iterable[str], prefix: str, last: str = "word.and") -> str:
    return str(texts.join(list(dict.fromkeys(say(prefix + c) for c in codes)), last))


def filters() -> str:
    return listed([FILTER[f] for f in corrections.VIEW_FILTER], "help.filter.", "word.or")


def text(topic: str) -> tuple[str, list[str]]:
    """The first sentence of the reply, and the others."""
    groups, measures = list(corrections.GROUPS), list(corrections.MEASURES)
    more = {
        "views": [
            say(
                "help.views.how",
                groups=listed(groups, "help.group.", "word.or"),
                measures=listed(measures, "help.measure.", "word.or"),
            ),
            say("help.views.filters", filters=filters()),
        ],
        "changes": [cap(say("help.op." + op)) + "." for op in CHANGES],
        "questions": [
            say("help.questions.facts", facts=listed(list(corrections.FACTS), "help.fact.")),
            say("help.questions.filters", filters=filters()),
        ],
        "data": [say("help.data.sent"), say("help.data.lack")],
        "figures": [say("help.figures.check"), say("help.figures.rows")],
        "general": [
            say("help.general.questions"),
            say("help.general.views"),
            say("help.general.changes", ops="; ".join(say("help.op." + op) for op in CHANGES)),
        ],
    }.get(topic, [])
    if topic in ("views", "changes", "questions", "general"):
        more.append(say("help.cannot", what=listed(list(CANNOT), "help.cannot.")))
    return say("help." + topic), more


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


Example = dict[str, Any]


def _payee(v: ud.View, want: Any) -> tuple[str, Any] | None:
    """The largest payee with a name that may be shown and that the chat understands as written."""
    from cashflow.web import ui_data as ud

    by: dict[str, list[Any]] = {}
    for e in v.live:
        if e["direction"] == "out" and e["label"] not in jd.INTERNAL:
            by.setdefault(jd.party_key(e["dkey"]), []).append(e)
    for key, es in sorted(by.items(), key=lambda x: (-sum(e["cents"] for e in x[1]), x[0])):
        name = ud.name_pt(es[0]["name"], key)
        if key.startswith(("label:", "row:")) or "(" in name or ud.masked(name) or not want(es):
            continue
        if len(name) < 4 or len(name) > 40 or re.search(r"\d", name) or name.count(" ") > 4:
            continue
        asks = say("help.example.payee", payee=name)
        got = names.resolve(v.conn, v.rows, v.deny, v.cut, asks)  # type: ignore[no-untyped-call]
        if "which" not in got and not got["unknown"] and not got["allowed"]:
            return name, es[0]
    return None


def every_example(v: ud.View) -> dict[str, Example]:
    """The requests that this person's data can answer, each with the operation it stands for.
    A ref is written "@" and the payee's masked name: refs exist only inside one call."""
    from cashflow.web import ui_data as ud

    out: dict[str, Example] = {}
    spend: dict[str, int] = {}
    for e, m, c in v.parts:
        if e["direction"] == "out" and m in v.window and e["label"] in jd.CATEGORIES:
            spend[e["label"]] = spend.get(e["label"], 0) + c
    top = sorted((x for x in spend if x not in jd.OPEN), key=lambda x: (-spend[x], x))
    f: dict[str, Any]
    view = {"op": "view", "group_by": "month", "measure": "sum"}

    def add(key: str, op: dict[str, Any], **values: str) -> None:
        out[key] = {"text": say("help.example." + key, **values), "op": op}

    if top:
        name = v.label(top[0]).lower()
        f = {"direction": "out", "labels": [top[0]]}
        add("category_view", dict(view, title="x", filter=f), category=name)
        ask = {"op": "ask", "filter": f, "facts": ["total", "average", "by_month"]}
        add("category", ask, category=name)
    regular = _payee(v, lambda es: len({e["month"] for e in es}) >= 3)
    if regular:
        f = {"direction": "out", "refs": ["@" + regular[1]["name"]]}
        add("payee", {"op": "ask", "filter": f, "facts": ["by_month"]}, payee=regular[0])
        add("payee_view", dict(view, title="x", filter=f), payee=regular[0])
    if v.once:
        f = {"direction": "out", "one_off": True}
        add("one_off_view", dict(view, title="x", filter=f, group_by="payee"))
        add("one_offs", {"op": "ask", "filter": {"direction": "out"}, "facts": ["one_offs"]})
    a, b = v.ref_month + "-10", v.ref_month + "-20"
    if any(e["direction"] == "out" and a <= e["day"] <= b for e in v.live):
        ask = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total", "categories"]}
        add("days", ask, a=ud.day_long(a), b=ud.day_long(b))
    if v.plans:
        add("instalments", {"op": "ask", "filter": {}, "facts": ["instalments"]})
    facts = ["overview"]
    add("overview", {"op": "ask", "filter": {"direction": "both"}, "facts": facts})
    single = _payee(v, lambda es: len(es) == 1 and es[0]["key"] not in v.inst)
    if single:
        op = {"op": "spread", "ref": "@" + single[1]["name"], "months": 12}
        add("spread", op, payee=single[0])
    if regular and top:
        lab = next((x for x in top if x != regular[1]["label"]), top[0])
        op = {"op": "reclassify", "ref": "@" + regular[1]["name"], "label": lab}
        add("reclassify", op, payee=regular[0], category=v.label(lab).lower())
        op = {"op": "track", "theme": "theme", "ref": "@" + regular[1]["name"]}
        add("track", op, payee=regular[0])
    return out


ORDER = {
    "views": ("category_view", "payee_view", "one_off_view", "days"),
    "changes": ("spread", "reclassify", "track"),
    "questions": ("category", "payee", "one_offs", "days", "instalments"),
}
ANY = ("category", "payee", "one_off_view", "days", "overview")


def examples(v: ud.View, topic: str) -> list[Example]:
    """Three to five requests for a topic, filled up with general ones."""
    have = every_example(v)
    first = [k for k in ORDER.get(topic, ANY) if k in have]
    rest = [k for k in (*ANY, "instalments", "category_view") if k in have and k not in first]
    return [have[k] for k in (first + rest[: max(0, 3 - len(first))])[:5]]


def chips(v: ud.View, topic: str = "general") -> list[str]:
    return [x["text"] for x in examples(v, topic)]


def reply(v: ud.View, topic: str, pid: int | None = None) -> dict[str, Any]:
    first, more = text(topic if topic in TOPICS else "general")
    out = {"status": "help", "topic": topic, "text": first, "more": more}
    out["examples"] = chips(v, topic)
    return dict(out, id=pid) if pid else out


def why_not(words: str, why: Any = None) -> str:
    """Why a request was not done, in plain words, with what can be asked instead."""
    t = intent.fold(words)
    if why not in CANNOT:
        why = next((k for k, form in CANNOT.items() if form and re.search(form, t)), None)
    return say("refuse." + why) if why else say("refuse.other")


NEXT = ("no_match", "days", "budget", "no_model", "privacy", "text")


def after_refusal(v: ud.View, r: dict[str, Any]) -> dict[str, Any]:
    """A reply that did nothing also says what can be done next."""
    if r["status"] not in ("refused", "no_answer") or "examples" in r or r.get("code") == "busy":
        return r
    code = r.get("code")
    r = dict(r, next=say("next." + (code if code in NEXT else "other")))
    return r if code in ("budget", "no_model", "text") else dict(r, examples=chips(v))

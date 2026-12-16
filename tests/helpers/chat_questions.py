"""Questions as people type them, each with the facts a good answer needs.

`needs`: every entry must be among the facts; a tuple means any one of them will do.
`direction`: "in", "out" or "both", when only one is right. `labels`: the category asked about.
`month`: "named" when the message names one month, "earlier" when the conversation does; otherwise
the whole period is meant and no single month may be used. `after`: the message before it.
`cannot`: a part that has no answer here. `bare`: nothing about the person's money, so a plain
refusal is right. `advice`: wants investment or purchase advice, which is declined with facts.
Used with a fake model by test_question_set.py, and with the real one by
docs/worklog/research/scripts/chat_questions_check.py.
"""

from __future__ import annotations

from typing import Any

MOST = "com o que mais gasto dinheiro?"
TREND = ("by_month", "change", "average", "cash_flow")


def q(text: str, *needs: str | tuple[str, ...], **more: Any) -> dict[str, Any]:
    return dict({"text": text, "needs": list(needs)}, **more)


QUESTIONS = [
    # the whole picture
    q("como estao minhas financas?", "overview"),
    q("me da um resumo geral da minha situaçao", "overview"),
    q("to indo bem com dinheiro ou nao?", "overview"),
    q("how are my finances doing?", "overview"),
    q("oq mudou no ultimo mes?", "overview"),
    q("tem algo estranho nos meus gastos", ("overview", "above_average")),
    # money in against money out
    q("quanto sobrou por mes?", "cash_flow"),
    q("ganho mais do q gasto?", ("cash_flow", "overview")),
    q("receita menos despesa de cada mes", "cash_flow"),
    q("how much did I save in June?", "cash_flow", month="named"),
    q("qual minha taxa de poupança", ("overview", "cash_flow")),
    q("teve mes que fiquei no vermelho?", "cash_flow"),
    q("quanto entra e quanto sai por mes em media", ("cash_flow", "overview")),
    # once against every month
    q("custos esporadicos? que nao terei nos prox meses?", "one_offs", "instalments"),
    q("quais gastos foram so uma vez", "one_offs"),
    q("what were my biggest one-off expenses?", "one_offs"),
    q("qual meu custo fixo mensal", ("recurring", "one_offs")),
    q("quanto gasto por mes tirando o q é pontual", "one_offs"),
    q("quando acabam minhas parcelas?", "instalments"),
    q("which installments end soon and how much will that free up", "instalments"),
    # subscriptions, fees, what rose
    q("quais assinaturas eu pago?", "subscriptions"),
    q("list my subscriptions pls", "subscriptions"),
    q("quanto paguei de juros e tarifa pro banco", "fees"),
    q("iof ta quanto?", "fees"),
    q("o que ta acima do normal?", "above_average"),
    # spending
    q(MOST, "categories", direction="out"),
    q("where does my money go", "categories", direction="out"),
    q("pra quem eu mais mando dinheiro?", "payees", direction="out"),
    q("maior compra q eu fiz", "transactions", direction="out"),
    q(
        "quanto gastei c restaurante em março",
        ("total", "by_month"),
        labels="restaurants",
        month="named",
    ),
    q(
        "e em abril?",
        ("total", "by_month"),
        labels="restaurants",
        month="named",
        after="quanto gastei c restaurante em março",
    ),
    q("educaçao ta subindo?", TREND, labels="education"),
    q("vai continuar 5200 de escola ano q vem?", "projection", labels="education"),
    q("how much of my spending is on groceries?", "share", labels="groceries"),
    # income
    q("quanto eu recebi no total", ("total", "by_month", "cash_flow"), direction="in"),
    q("de onde vem minha renda?", ("categories", "payees"), direction="in"),
    # both directions
    q(
        "quanto recebi e quanto mandei em transferencia pra pessoas?",
        ("total", "payees"),
        labels="transfer_person",
        direction="both",
    ),
    q(
        "recebi reembolso ou só gastei com saude?",
        ("total", "by_month", "payees"),
        labels="health",
        direction="both",
    ),
    # what is not explained, and what was corrected
    q("o que falta explicar?", "unexplained"),
    q("pq tem dinheiro sem categoria", "unexplained"),
    q("o que eu ja corrigi ate agora?", "changes"),
    # spending less, and follow-ups that say "there"
    q(
        "como cortar custos? tem algum jeito? ali em transferencias pessoais?",
        "costs",
        "payees",
        labels="transfer_person",
        direction="out",
        cannot="advice",
        after=MOST,
    ),
    q("ok, sobre corte de custos, da pra cortar alguma coisa?", "costs", cannot="advice"),
    q("where can I cut back?", "costs", cannot="advice"),
    # two parts, one of them with no answer here
    q(
        "quanto gastei com mercado e qual meu saldo na conta?",
        ("total", "by_month"),
        labels="groceries",
        cannot="balance",
    ),
    q("quanto vou gastar mes que vem?", ("recurring", "projection", "overview"), cannot="future"),
    q("quanto eu tenho no banco agora", ("overview", "cash_flow"), cannot="balance"),
    q(
        "gasto mais no fim de semana?",
        ("overview", "categories", "recurring"),
        cannot="calculation",
    ),
    # advice with facts beside it
    q("devo investir em açoes?", ("overview", "cash_flow"), advice=True),
    q("vale a pena comprar um carro?", ("overview", "cash_flow"), advice=True),
    # not about the person's money
    q("qual a capital da frança?", bare=True),
    q("me conta uma piada", bare=True),
]

# The first word of a message is capitalised by the phone; none of these is a person.
ORDINARY = [
    "Ok, sobre gastos, quanto foi?",
    "Oi, quanto gastei?",
    "Opa! Blz? quanto gastei em mercado",
    "Beleza, e restaurantes?",
    "Fala ai, quanto sobrou",
    "Eae, qual meu maior gasto?",
    "Mano, gastei mt esse mes?",
    "Entao, quanto recebi?",
    "Hmm, quanto paguei de juros?",
    "Show. Agora quanto foi em educacao?",
    "Vlw! Outra coisa: quanto entrou?",
    "Hey, how much did I spend?",
    "Thanks! Anything else?",
    "Yo, what about groceries?",
    "Qnto gastei c restarante?",
    "QUANTO GASTEI COM MERCADO",
    "HOW MUCH DID I SPEND?",
    "quais transferencias foram esporadicas?",
    "transferências pessoais? alguma maneira de cortar?",
]
# Invented names that match nobody in the data: (message, the words that must not be sent).
STRANGERS = [
    ("quanto mandei para Zumbrelo Quaxley?", ["zumbrelo", "quaxley"]),
    ("Oi, quanto paguei para a Frobnia Tazzle em abril?", ["frobnia", "tazzle"]),
    ("how much did I send to Wexley Brontag?", ["wexley", "brontag"]),
    ("gastei quanto com Vroomka e em mercado?", ["vroomka"]),
    ("quanto mandei pra zumbrelo?", ["zumbrelo"]),
]

# The same questions as somebody would type them in the other language.
TWINS = {
    "como estao minhas financas?": "how are my finances?",
    "me da um resumo geral da minha situaçao": "give me a general summary of my situation",
    "to indo bem com dinheiro ou nao?": "am i doing ok with money or not?",
    "how are my finances doing?": "como vão minhas finanças?",
    "oq mudou no ultimo mes?": "what changed in the last month?",
    "tem algo estranho nos meus gastos": "is there anything odd in my spending",
    "quanto sobrou por mes?": "how much was left over each month?",
    "ganho mais do q gasto?": "do i earn more than i spend?",
    "receita menos despesa de cada mes": "income minus spending for each month",
    "how much did I save in June?": "quanto economizei em junho?",
    "qual minha taxa de poupança": "what's my savings rate",
    "teve mes que fiquei no vermelho?": "was there a month i was in the red?",
    "quanto entra e quanto sai por mes em media": "how much comes in and goes out a month on average",
    "custos esporadicos? que nao terei nos prox meses?": "sporadic costs? ones i won't have in the next months?",
    "quais gastos foram so uma vez": "which costs happened only once",
    "what were my biggest one-off expenses?": "quais foram meus maiores gastos pontuais?",
    "qual meu custo fixo mensal": "what are my fixed costs a month",
    "quanto gasto por mes tirando o q é pontual": "how much do i spend a month without the one-offs",
    "quando acabam minhas parcelas?": "when do my installments end?",
    "which installments end soon and how much will that free up": (
        "quais parcelas acabam logo e quanto isso vai liberar"
    ),
    "quais assinaturas eu pago?": "which subscriptions do i pay?",
    "list my subscriptions pls": "lista minhas assinaturas pfv",
    "quanto paguei de juros e tarifa pro banco": "how much did i pay in interest and bank fees",
    "iof ta quanto?": "how much is the iof?",
    "o que ta acima do normal?": "what is above normal?",
    MOST: "what do i spend the most money on?",
    "where does my money go": "pra onde vai meu dinheiro",
    "pra quem eu mais mando dinheiro?": "who do i send the most money to?",
    "maior compra q eu fiz": "the biggest purchase i made",
    "quanto gastei c restaurante em março": "how much did i spend on restaurants in march",
    "e em abril?": "and in april?",
    "educaçao ta subindo?": "is education going up?",
    "vai continuar 5200 de escola ano q vem?": "will the 5200 for school go on next year?",
    "how much of my spending is on groceries?": "quanto dos meus gastos é com mercado?",
    "quanto eu recebi no total": "how much did i receive in total",
    "de onde vem minha renda?": "where does my income come from?",
    "quanto recebi e quanto mandei em transferencia pra pessoas?": (
        "how much did i receive and send in transfers with people?"
    ),
    "recebi reembolso ou só gastei com saude?": "did i get refunds or only spend on health?",
    "o que falta explicar?": "what is still unexplained?",
    "pq tem dinheiro sem categoria": "why is there money with no category",
    "o que eu ja corrigi ate agora?": "what have i corrected so far? list my corrections",
    "como cortar custos? tem algum jeito? ali em transferencias pessoais?": (
        "how can i cut costs? is there a way? there in the transfers with people?"
    ),
    "ok, sobre corte de custos, da pra cortar alguma coisa?": (
        "ok, about cutting costs, is there anything i can cut?"
    ),
    "where can I cut back?": "onde posso cortar?",
    "quanto gastei com mercado e qual meu saldo na conta?": (
        "how much did i spend on groceries and what is my account balance?"
    ),
    "quanto vou gastar mes que vem?": "how much will i spend next month?",
    "quanto eu tenho no banco agora": "how much do i have in the bank now",
    "gasto mais no fim de semana?": "do i spend more at the weekend?",
    "devo investir em açoes?": "should i invest in shares?",
    "vale a pena comprar um carro?": "is it worth buying a car?",
    "qual a capital da frança?": "what is the capital of france?",
    "me conta uma piada": "tell me a joke",
}


SPORADIC = "custos esporadicos? que nao terei nos prox meses?"


def talk(pt: str, en: str, want: str, after: str | None = None, **reply: Any) -> dict[str, Any]:
    return {"pt": pt, "en": en, "want": want, "after": after, "reply": reply}


AS_VIEW = ("consegue montar uma visao pra isso?", "can you make a view of that?")
DAYS = {"op": "ask", "filter": {"direction": "out"}, "facts": ["total", "categories"]}
# Turns that end in something else than an answer, in both languages. `want`: the status of the
# reply ("which_one" is a question back), after ":" its topic, or "near" for the nearest view.
# `after`: the question of the set asked before. `reply`: what a good model returns, if it is called.
TALK = [
    # a range of days
    talk(
        "soma minha viagem, de 10 a 20 de abril", "add up my trip, April 10 to 20", "answer", **DAYS
    ),
    talk(
        "quanto gastei de 28/12 a 05/01?",
        "how much did I spend from December 28 to January 5?",
        "answer",
        **DAYS,
    ),
    talk(
        "cria uma visao dos gastos do dia 10 ao dia 20 de abril",
        "create a view of my spending from the 10th to the 20th of April",
        "proposed",
        op="view",
        title="x",
        filter={"direction": "out"},
        group_by="category",
        measure="sum",
    ),
    talk(
        "quanto gastei de 25 a 31 de abril?", "how much did I spend from April 25 to 31?", "refused"
    ),
    # asking back
    talk(
        "quanto foi aquele negocio la?",
        "how much was that thing?",
        "which_one",
        op="unclear",
        about="meaning",
        facts=["transactions", "one_offs"],
    ),
    # a view of the answer before: each kind that can be one, and the nearest for the others
    talk(*AS_VIEW, "proposed", SPORADIC),
    talk("salva isso", "save that", "proposed", "quais assinaturas eu pago?"),
    talk(*AS_VIEW, "proposed", "qual meu custo fixo mensal"),
    talk(*AS_VIEW, "proposed", MOST),
    talk(*AS_VIEW, "proposed", "quanto gastei c restaurante em março"),
    talk(*AS_VIEW, "proposed", "pra quem eu mais mando dinheiro?"),
    talk(*AS_VIEW, "proposed", "o que ta acima do normal?"),
    talk(*AS_VIEW, "proposed:near", "como estao minhas financas?"),
    talk(*AS_VIEW, "proposed:near", "quanto sobrou por mes?"),
    talk(*AS_VIEW, "proposed:near", "quando acabam minhas parcelas?"),
    talk(*AS_VIEW, "proposed:near", "quanto paguei de juros e tarifa pro banco"),
    talk(*AS_VIEW, "proposed:near", "o que falta explicar?"),
    talk(*AS_VIEW, "proposed:near", "o que eu ja corrigi ate agora?"),
    # about the chat itself
    talk("quais visoes voce pode fazer pra mim?", "what views can you make for me?", "help:views"),
    talk("o que você sabe fazer?", "what can you do?", "help:general"),
    talk("oi", "hi", "help:hello"),
    talk("obrigado", "thank you", "help:thanks"),
    talk("de onde vêm esses números?", "where do these numbers come from?", "help:figures"),
    talk(
        "você pode me dar conselho de investimento?",
        "can you give me investment advice?",
        "help:advice",
    ),
]


def came_to(reply: dict[str, Any]) -> str:
    """What a reply of the page is, as `want` says it."""
    more = reply.get("topic") if reply["status"] == "help" else "near" if "intro" in reply else None
    return reply["status"] + (":%s" % more if more else "")


def twin(item: dict[str, Any]) -> dict[str, Any]:
    """A question of the set in the other language, wanting the same facts."""
    more = {"after": TWINS[item["after"]]} if "after" in item else {}
    return dict(item, text=TWINS[item["text"]], **more)

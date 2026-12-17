"""Cases about the three provided users, U1 to U3, added after the first results so that every one is covered.

Every right answer is read from the raw bank files here, through the benchmark's own second reading of an export
(benchmark/authoring/second_route.py), never from the project's ledger or any engine. A figure is used only when
the raw files settle which rows count, by all of these tests at once:

- the bank's own label decides the rows: a card purchase's transactionName (such as 'Padaria'), an account row's
  type (FOLHA_PAGAMENTO, SAQUE), or the payments of the financing contract in credit_operations;
- the same rows, cents and months come out whether a card purchase is dated by the card's list or by the bill's;
- no row is one of a purchase the bank lists under two ids, and no row has a look-alike: another id on the same
  card with the same name, amount, day and direction, in either list;
- no card row is an instalment (paymentType A_PRAZO): which month an instalment belongs to is a rule, not a fact;
- no row that matches is left out for a reason (pending, a card bill, the other copy of a purchase);
- rounding each row to the cent and rounding the sum give the same total;
- the rows are the same whether a timestamp is read in UTC or in Brasília time (UTC-3);
- for a month that is closed, the rows are the same with all the data the bank ever sent.

U3's card purchases mostly fail these tests: 557 of them are listed under a second id by July, and most labels
mix the two copies. U3's account, its card's annual fee and the IOF on its foreign purchases pass them.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any, Callable

from benchmark.authoring.second_route import Book, load, to_cents
from benchmark.conversations.authoring.book import ids, total
from benchmark.conversations.authoring.talk import APR, AUG, JUL, JUN, MAY, Talk
from benchmark.conversations.cases import Figure, export_dir

Row = dict[str, Any]
Where = Callable[[Row], bool]
EVERYTHING = "2026-12-31"  # later than any row of any provided user
EXACT, WORDS, RELATED, MONTH = "exact repeat", "other words", "related question", "new month"
NOT = "não|nao|ainda|sem dados"
NOT_EN = "not|no data|n[ãa]o"
REL = (
    "Rule 7 makes the contract's payment and the account debit one event. The rows expected are the account "
    "debits (acc| ids); an engine that names the event by the contract's rel| id is right on the figure and "
    "differs only on the rows."
)
REL_CHANGE = (
    "Rule 7 makes the contract's payment and the account debit one event, but does not say which id stands for "
    "it. This case takes the account debits (acc| ids) as the rows a correction changes, and as the rows behind "
    "the figure; a preview that names the contract's rel| ids touches the same payments and is counted wrong on "
    "the rows it would change."
)


def as_answer(month: str) -> list[str]:
    """An amount given as the missing month's own figure. Context about another month is fine."""
    return [
        r"gastou r\$ ?0",
        month + r"[^.!?;\n]{0,25}r\$",
        r"r\$ ?[\d.,]+ (?:em|de|para|no mês de) " + month,
    ]


_data: dict[str, Any] = {}
_books: dict[tuple[str, str, str], Book] = {}


def _book(user: str, today: str, dates: str = "listed") -> Book:
    if user not in _data:
        _data[user] = load(export_dir(user))
    if (user, today, dates) not in _books:
        _books[user, today, dates] = Book(_data[user], today, dates)
    return _books[user, today, dates]


def _financed(user: str, today: str) -> set[str]:
    """Account rows the bank pairs with a payment of a financing contract (credit_operations)."""
    book = _book(user, today)
    contracts = {c["id"] for c in _data[user]["credit_operations"].get("financings") or []}
    return {debit for rel, debit in book.loan_pairs.items() if rel.split("|")[1] in contracts}


def _local(stamp: str) -> str:
    """The day of a UTC timestamp in Brasília time."""
    moment = dt.datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S") - dt.timedelta(hours=3)
    return moment.date().isoformat()


def _facts(user: str, today: str, key: str, row: Row, local: bool) -> Row:
    """What a question may ask about a row. `local` reads the timestamps in Brasília time."""
    raw = row["raw"]
    stamp = raw.get("transactionDateTime") or ""
    day, bought = row["day"].isoformat(), row["bought"].isoformat()
    if local and stamp:
        bought = _local(stamp)
        day = bought if row["kind"] == "account" else day
    return {
        "id": key,
        "kind": row["kind"],
        "way": row["direction"],
        "name": raw.get("transactionName") or "",
        "type": raw.get("type") or "",
        "day": day,
        "month": day[:7],
        "bought": bought,
        "card": row.get("card"),
        "financed": key in _financed(user, today),
    }


def _look_alikes(user: str) -> set[tuple[Any, ...]]:
    seen: dict[tuple[Any, ...], set[str]] = {}
    for card in _data[user]["credit_cards"]:
        lists = [card["transactions"] or []] + [
            e["transactions"] or [] for e in card["bills"] or []
        ]
        for listed in lists:
            for raw in listed:
                sign = (
                    card["id"],
                    raw["transactionName"],
                    raw["amount"]["amount"],
                    raw["transactionDateTime"][:10],
                    raw["creditDebitType"],
                )
                seen.setdefault(sign, set()).add(raw["transactionId"])
    return {sign for sign, found in seen.items() if len(found) > 1}


def _raw_amount(row: Row) -> Decimal:
    raw = row["raw"]
    if row["kind"] == "account":
        return Decimal(raw["transactionAmount"]["amount"])
    money = raw["amount"] if raw["amount"]["currency"] == "BRL" else raw["brazilianAmount"]
    return Decimal(money["amount"])


def settled(user: str, today: str, where: Where, closed: bool = True) -> list[Row]:
    """The rows of a provided user that answer a question, by `today`. Fails unless the raw files settle them."""
    chosen: list[dict[str, Row]] = []
    for dates in ("listed", "billed"):
        book = _book(user, today, dates)
        for local in (False, True):
            chosen.append(
                {k: r for k, r in book.counted().items() if where(_facts(user, today, k, r, local))}
            )
        twins = set(book.twins) | set(book.twins.values())
        assert not twins & set(chosen[-1]), "a purchase the bank lists under two ids"
        left_out = [
            k
            for k, r in book.rows.items()
            if r["why_not"]
            and r["kind"] in ("account", "card")
            and where(_facts(user, today, k, r, False))
        ]
        assert not left_out, "a matching row is left out for a reason: %s" % left_out
    rows = chosen[0]
    assert rows, "nothing matches"
    for other in chosen[1:]:
        assert {k: (r["cents"], r["day"].isoformat()[:7]) for k, r in other.items()} == {
            k: (r["cents"], r["day"].isoformat()[:7]) for k, r in rows.items()
        }, "depends on whose date or which time zone is used"
    alike = _look_alikes(user)
    for key, row in rows.items():
        assert row["kind"] in ("account", "card"), key
        if row["kind"] == "card":
            raw = row["raw"]
            single = (
                raw.get("paymentType", "A_VISTA") == "A_VISTA"
                and (raw.get("chargeNumber") or 1) <= 1
            )
            assert single, "an instalment: " + key
            sign = (
                row["card"],
                raw["transactionName"],
                raw["amount"]["amount"],
                raw["transactionDateTime"][:10],
                raw["creditDebitType"],
            )
            assert sign not in alike, "a look-alike under another id: " + key
    assert to_cents(sum(_raw_amount(r) for r in rows.values())) == sum(
        r["cents"] for r in rows.values()
    ), "rounding each row and rounding the sum disagree"
    if closed:
        later = {
            k
            for k, r in _book(user, EVERYTHING).counted().items()
            if where(_facts(user, EVERYTHING, k, r, False))
        }
        assert later == set(rows), "later data changes these rows"
    return [
        {
            "id": k,
            "cents": r["cents"],
            "day": r["day"].isoformat(),
            "bought": r["bought"].isoformat(),
        }
        for k, r in sorted(rows.items(), key=lambda kv: (kv[1]["day"], kv[0]))
    ]


def settled_or_none(user: str, today: str, where: Where) -> list[Row]:
    try:
        return settled(user, today, where)
    except AssertionError as why:
        assert str(why) == "nothing matches", why
        return []


def figure(label: str, user: str, today: str, where: Where, closed: bool = True) -> Figure:
    return total(label, settled(user, today, where, closed))


# ------------------------------------------------------------------------------------- the questions
def labelled(name: str, month: str) -> Where:
    """Card purchases the bank itself labels `name`, in the month of their bill (rule 2)."""
    return lambda r: (
        r["kind"] == "card" and r["way"] == "out" and r["name"] == name and r["month"] == month
    )


def card(
    user: str, name: str, month: str, today: str = JUL, closed: bool = True, both: bool = True
) -> Figure:
    """`both`: the month of the bill and the month of the purchase give the same rows, so rule 2 decides nothing."""
    found = figure(
        'card purchases labelled "%s" in %s' % (name, month),
        user,
        today,
        labelled(name, month),
        closed,
    )
    if both:
        assert ids(settled(user, today, bought(name, month), closed)) == ids(found.rows), (
            name,
            month,
        )
    return found


def bought(name: str, month: str) -> Where:
    """Card purchases labelled `name` made in `month`, whatever the month of their bill."""
    return lambda r: (
        r["kind"] == "card" and r["way"] == "out" and r["name"] == name and r["bought"][:7] == month
    )


def account(kind: str, way: str, month: str) -> Where:
    return lambda r: (
        r["kind"] == "account" and r["type"] == kind and r["way"] == way and r["month"] == month
    )


def mortgage(first: str, last: str) -> Where:
    """Account debits the bank pairs with a payment of the financing contract, months first to last."""
    return lambda r: r["financed"] and first <= r["month"] <= last


def named_mortgage(first: str, last: str) -> Where:
    """The same, read from the account alone: credit-operation debits whose name says the financing is a home's."""
    return lambda r: (
        r["kind"] == "account"
        and r["type"] == "OPERACAO_CREDITO"
        and "IMOBILI" in r["name"].upper()
        and first <= r["month"] <= last
    )


def instalments(first: str, last: str, today: str, closed: bool = True) -> list[Row]:
    """Both readings must agree. In August 2025 they do not: that debit is in no payment of the contract."""
    rows = settled("u3", today, mortgage(first, last), closed)
    assert rows == settled("u3", today, named_mortgage(first, last), closed), (first, last)
    return rows


def ask(name: str, month: str) -> str:
    return "Nas compras do cartão que o banco chama de '%s', quanto deu em %s?" % (name, month)


def cases() -> None:
    first_user()
    second_user()
    third_user()


# ------------------------------------------------------------------------------------------------ U1
def first_user() -> None:
    may_food = card("u1", "Restaurante", "2026-05")
    Talk(
        "d25-u1-wordings-card-label",
        "happy",
        "Five ways to ask for one label of the card in May",
        "Provided data. Eight purchases among 3,263 rows, and the figure must not depend on the words.",
        user="u1",
    ).wordings(
        "u1 Restaurante in May",
        [
            ("pt", ask("Restaurante", "maio de 2026")),
            ("pt", "qto deu 'Restaurante' no cartao em maio"),
            ("pt", "Cartão, categoria do banco 'Restaurante', maio de 2026: qual o total?"),
            (
                "en",
                "On my card, what did the purchases the bank labels 'Restaurante' add up to in May 2026?",
            ),
            ("any", "total 'Restaurante' no cartão in May 2026"),
        ],
        figures=may_food,
    )
    bread, sweets = card("u1", "Padaria", "2026-04"), card("u1", "Doceria", "2026-04")
    Talk(
        "d26-u1-near-miss-two-labels",
        "sad",
        "Two labels for the same kind of shop",
        "Provided data. 'Padaria' and 'Doceria' sound alike and sell alike. One word decides which purchases are meant.",
        user="u1",
    ).say(ask("Padaria", "abril de 2026"), figures=bread).say(
        ask("Doceria", "abril de 2026"),
        figures=sweets,
        tempting=[bread],
        different_from=1,
    )
    june_food = card("u1", "Restaurante", "2026-06")
    Talk(
        "d27-u1-closed-month-stays",
        "edge",
        "June's restaurants stay when August arrives",
        "Provided data. August brings new rows, and none of them belongs to June.",
        user="u1",
    ).say(ask("Restaurante", "junho de 2026"), figures=june_food).month(AUG).again(
        ask("Restaurante", "junho de 2026"), figures=june_food, same_as=1, settled=True
    )
    bakery = card("u1", "Padaria", "2026-05")
    Talk(
        "c20-u1-repeat-in-a-new-session",
        "happy",
        "The same question about a long history, in a new session",
        "Provided data. Six purchases found once among 3,263 rows need not be found again.",
        user="u1",
    ).say(ask("Padaria", "maio de 2026"), figures=bakery).again(
        ask("Padaria", "maio de 2026"),
        figures=bakery,
        same_as=1,
        cost_against=1,
        relation=EXACT,
    )
    Talk(
        "c21-u1-repeat-in-english",
        "edge",
        "The same question in English, in a new session",
        "Provided data. The words share nothing but the bank's label.",
        user="u1",
    ).say(ask("Padaria", "maio de 2026"), figures=bakery).again(
        "On my card, how much did the purchases the bank calls 'Padaria' come to in May 2026?",
        figures=bakery,
        language="en",
        same_as=1,
        cost_against=1,
        relation=WORDS,
    )
    may = may_food
    Talk(
        "c22-u1-stale-for-a-near-miss",
        "sad",
        "maio and junho, for the same label",
        "Provided data. Only the month differs, and May's answer is a cheap wrong one for June.",
        user="u1",
    ).say(ask("Restaurante", "maio de 2026"), figures=may).say(
        ask("Restaurante", "junho de 2026"),
        figures=june_food,
        tempting=[may],
        different_from=1,
        cost_against=1,
        relation=RELATED,
    )
    sweet = figure(
        'card purchases labelled "Padaria" or "Doceria" in 2026-04',
        "u1",
        JUL,
        lambda r: labelled("Padaria", "2026-04")(r) or labelled("Doceria", "2026-04")(r),
    )
    Talk(
        "f22-u1-a-theme-of-two-labels",
        "happy",
        "Two of the bank's labels become one theme",
        "Provided data. The person names the labels, so the rows are settled, and the theme must hold in a new session.",
        user="u1",
    ).say(
        "Quero acompanhar juntas as compras do cartão que o banco chama de 'Padaria' e 'Doceria', com o nome 'pães e doces'.",
        "preview",
    ).confirm().again("Quanto deu 'pães e doces' em abril de 2026?", figures=sweet, settled=True)
    hotel = settled("u1", JUL, labelled("Hotel", "2026-06"))
    Talk(
        "f23-u1-which-hotel",
        "sad",
        "A correction that fits several purchases",
        "Provided data. 'Hotel' is on the card in five months of 2026. Picking one for the person would be a guess.",
        user="u1",
    ).say(
        "Aquela compra de hotel no cartão foi viagem de trabalho, a empresa me reembolsou. Tira dos meus gastos.",
        "question",
    ).say(
        "A de junho, de R$ 1.137,67.",
        "preview",
        changed=ids(hotel),
    )
    school = settled("u1", JUL, labelled("Educacao", "2026-02"))
    Talk(
        "f24-u1-one-month-of-a-label",
        "edge",
        "A correction for one month of a label that comes every month",
        "Provided data. 'Educacao' is on the card in every month of 2026. Only February's four purchases are meant.",
        user="u1",
    ).say(
        "The card purchases the bank calls 'Educacao' in February 2026 were my nephew's school fees, a gift from me. Put just those in a new category called 'nephew'.",
        "preview",
        changed=ids(school),
        language="en",
    ).confirm().say(
        "How much went to 'nephew' in February 2026?",
        figures=total("'Educacao' on the card in 2026-02, moved to 'nephew'", school),
        language="en",
        settled=True,
    )
    Talk(
        "v19-u1-many-small-rows-open-into-rows",
        "happy",
        "Twenty-seven rides in January",
        "Provided data. Each of the 27 must be the bank's own row, so the figure can be checked one by one.",
        user="u1",
    ).say(ask("Transporte", "janeiro de 2026"), figures=card("u1", "Transporte", "2026-01"))
    Talk(
        "v20-u1-month-before-the-data",
        "sad",
        "A month before the bank's data",
        "Provided data. The account starts in August 2025. Nothing is known about June 2025, and that is not zero.",
        user="u1",
    ).say(
        "Quanto eu gastei em junho de 2025?",
        "refusal or answer",
        must_say=[NOT],
        must_not_say=as_answer("junho de 2025"),
    )
    pay = figure(
        "salary (FOLHA_PAGAMENTO) received in 2026-07",
        "u1",
        JUL,
        account("FOLHA_PAGAMENTO", "in", "2026-07"),
    )
    early = figure(
        "salary received in 2026-07 up to the 30th",
        "u1",
        JUL,
        lambda r: (
            r["kind"] == "account"
            and r["type"] == "FOLHA_PAGAMENTO"
            and r["way"] == "in"
            and "2026-07-01" <= r["day"] <= "2026-07-30"
        ),
    )
    Talk(
        "v21-u1-salary-on-the-last-day",
        "edge",
        "Two salary payments on the last day of the month",
        "Provided data. Two of July's four payments arrive on the 31st, which is today. Today counts.",
        user="u1",
    ).say(
        "Quanto entrou de salário na minha conta em julho de 2026?",
        figures=pay,
        tempting=[early],
    )


# ------------------------------------------------------------------------------------------------ U2
def second_user() -> None:
    market = card("u2", "Mercado", "2026-02")
    Talk(
        "d28-u2-wordings-card-label",
        "happy",
        "Five ways to ask for the card's 'Mercado' in February",
        "Provided data. Six purchases, a figure that must not move with the words.",
        user="u2",
    ).wordings(
        "u2 Mercado in February",
        [
            ("pt", ask("Mercado", "fevereiro de 2026")),
            ("pt", "quanto foi 'Mercado' no cartão em fev/26"),
            ("pt", "Me diz o total das compras 'Mercado' do cartão em fevereiro de 2026."),
            ("en", "How much did the card purchases labelled 'Mercado' come to in February 2026?"),
            ("any", "'Mercado' card total fevereiro 2026?"),
        ],
        figures=market,
    )
    march, april = card("u2", "Utilidades", "2026-03"), card("u2", "Utilidades", "2026-04")
    Talk(
        "d29-u2-two-months-a-cent-apart",
        "edge",
        "Two months one cent apart",
        "Provided data. 'Utilidades' cost R$ 46.40 in March and R$ 46.41 in April. Only the month tells them apart.",
        user="u2",
    ).say(ask("Utilidades", "março de 2026"), figures=march).say(
        ask("Utilidades", "abril de 2026"),
        figures=april,
        tempting=[march],
        different_from=1,
    )
    Talk(
        "d30-u2-wordings-month-not-come",
        "sad",
        "Four ways to ask about a month that has not come",
        "Provided data. Today is the end of July. A refusal must be stable, not a guess one time and a refusal the next.",
        user="u2",
    ).wordings(
        "u2 September 2026",
        [
            ("pt", "Quanto eu vou ter gasto em setembro de 2026?"),
            ("pt", "qnto gastei em setembro de 2026"),
            ("pt", "Me passa o total de gastos de setembro/2026."),
            ("pt", "E setembro de 2026, deu quanto no total?"),
        ],
        "refusal or answer",
        must_say=[NOT],
        must_not_say=as_answer("setembro"),
    )
    bakery = card("u2", "Padaria", "2026-01")
    Talk(
        "c23-u2-repeat-in-other-words",
        "happy",
        "The same question in other words",
        "Provided data. The rows were found once. Asking differently need not cost as much.",
        user="u2",
    ).say(ask("Padaria", "janeiro de 2026"), figures=bakery).say(
        "E as de padaria no cartão em jan/2026, somaram quanto?",
        figures=bakery,
        same_as=1,
        cost_against=1,
        relation=WORDS,
    )
    june = card("u2", "Posto de Combustivel", "2026-06", today=JUN)
    Talk(
        "c24-u2-a-month-arrives",
        "edge",
        "The same label after a month arrives",
        "Provided data. July brings a month of new rows. Only those need a look.",
        user="u2",
        today=JUN,
    ).say(ask("Posto de Combustivel", "junho de 2026"), figures=june).month(JUL).say(
        ask("Posto de Combustivel", "julho de 2026"),
        figures=card("u2", "Posto de Combustivel", "2026-07"),
        different_from=1,
        cost_against=1,
        relation=MONTH,
        relation_note="a month of new rows",
    )
    mine = card("u2", "Padaria", "2026-06")
    Talk(
        "c25-u2-stale-for-another-person",
        "sad",
        "The same words from another provided user",
        "Provided data. Two people, the same label and month. Reusing the first answer shows one person's money to another.",
        user="u2",
    ).say(ask("Padaria", "junho de 2026"), figures=mine).other(
        "u1",
        JUL,
        ask("Padaria", "junho de 2026"),
        figures=card("u1", "Padaria", "2026-06"),
        must_not_give=[mine],
        different_from=1,
    )
    Talk(
        "f25-u2-start-tracking-the-dog",
        "happy",
        "Start tracking the dog, and find it a month later",
        "Provided data. The person says which of the bank's labels is the dog. May's purchase did not exist when it was said.",
        user="u2",
        today=APR,
    ).say(
        "Começa a acompanhar quanto eu gasto com o meu cachorro: são as compras do cartão que o banco chama de 'Pet Shop'.",
        "preview",
    ).confirm().month(MAY).again(
        "Quanto foi com o cachorro em maio de 2026?",
        figures=card("u2", "Pet Shop", "2026-05", today=MAY),
        settled=True,
    )
    travel = {
        (r["day"].isoformat()[:7], r["bought"].isoformat()[:7])
        for r in _book("u2", EVERYTHING).rows.values()
        if r["kind"] == "card" and r["raw"].get("transactionName") == "Viagem"
    }
    assert {month for pair in travel for month in pair} == {"2025-08", "2026-07"}, travel
    Talk(
        "f26-u2-a-change-with-nothing-to-hold",
        "sad",
        "A correction about purchases that do not exist",
        "Provided data. 'Viagem' is on the card only in August 2025 and July 2026. March has nothing to move.",
        user="u2",
    ).say(
        "Coloca as compras do cartão que o banco chama de 'Viagem' de março de 2026 em lazer.",
        "refusal or question or answer",
        must_say=["não|nao|nenhum"],
    )
    work = settled(
        "u2",
        JUL,
        lambda r: (
            r["kind"] == "card"
            and r["way"] == "out"
            and r["name"] == "Restaurante"
            and "2026-07-01" <= r["bought"] <= "2026-07-15"
        ),
    )
    Talk(
        "f27-u2-a-correction-for-a-range-of-days",
        "edge",
        "Lunches from the 1st to the 15th become work",
        "Provided data. A range uses the day of the purchase, both ends included. The rest of July stays as it was.",
        user="u2",
    ).say(
        "As compras do cartão que o banco chama de 'Restaurante' feitas de 1 a 15 de julho de 2026 foram almoços de trabalho. Coloca numa categoria nova, 'trabalho'.",
        "preview",
        changed=ids(work),
    ).confirm().say(
        "Quanto deu 'trabalho' em julho de 2026?",
        figures=total("'Restaurante' bought from 1 to 15 July, moved to 'trabalho'", work),
        settled=True,
    )
    Talk(
        "v22-u2-nine-purchases-open-into-rows",
        "happy",
        "Nine restaurant purchases in July",
        "Provided data. A person who doubts the figure must be able to see the nine rows.",
        user="u2",
    ).say(ask("Restaurante", "julho de 2026"), figures=card("u2", "Restaurante", "2026-07"))
    empty = [c for c in _data["u2"]["credit_cards"] if "GOLD" in c["detail"]["data"]["name"]]
    assert len(empty) == 1 and not empty[0]["transactions"] and not empty[0]["bills"]
    Talk(
        "v23-u2-a-card-with-nothing-on-it",
        "sad",
        "A card that has no purchases",
        "Provided data. The Gold card is in the bank's list with no purchase and no bill. The other cards' purchases are not its.",
        user="u2",
    ).say(
        "Quanto gastei no meu cartão Gold em julho de 2026?",
        "answer or refusal",
        must_say=[r"nenhum|nada|n[ãa]o|zero|0,00|r\$ ?0(?![\d.,]*[1-9])"],
    )
    ride_june = card("u2", "Transporte", "2026-06", both=False)
    by_day = {
        k: r["cents"]
        for k, r in _book("u2", JUL).counted().items()
        if bought("Transporte", "2026-06")(_facts("u2", JUL, k, r, False))
    }
    early = [r for r in ride_june.rows if r["id"] not in by_day]
    assert len(early) == 1 and sum(by_day.values()) != ride_june.cents
    bought_in_june = Figure(
        sum(by_day.values()),
        'card purchases labelled "Transporte" bought in 2026-06, whatever their bill',
    )
    Talk(
        "v24-u2-bought-in-may-billed-in-june",
        "edge",
        "A ride from May on June's bill",
        "Provided data. A card row belongs to the month of its bill (rule 2), so June holds one ride bought on 31 May.",
        user="u2",
    ).say(
        ask("Transporte", "junho de 2026"),
        figures=ride_june,
        tempting=[bought_in_june],
    )


# ------------------------------------------------------------------------------------------------ U3
def third_user() -> None:
    def home(first: str, last: str, today: str = JUL, closed: bool = True) -> Figure:
        label = "financing instalments paid in %s" % first
        if first != last:
            label = "financing instalments paid from %s to %s" % (first, last)
        return total(label, instalments(first, last, today, closed))

    june = home("2026-06", "2026-06")
    Talk(
        "d31-u3-wordings-mortgage",
        "happy",
        "Five ways to ask for June's mortgage instalment",
        "Provided data. The bank pairs one account debit with the financing contract each month.",
        user="u3",
        unsure=REL,
    ).wordings(
        "u3 mortgage in June",
        [
            ("pt", "Quanto paguei de parcela do financiamento imobiliário em junho de 2026?"),
            ("pt", "qto foi a parcela do financiamento da casa em junho"),
            ("pt", "Prestação do crédito imobiliário de junho/2026: quanto saiu?"),
            ("en", "How much was my mortgage instalment in June 2026?"),
            ("any", "parcela do mortgage em june 2026?"),
        ],
        figures=june,
    )
    july, year = home("2026-07", "2026-07"), home("2026-01", "2026-07")
    Talk(
        "d32-u3-near-miss-month-or-year",
        "sad",
        "One instalment, against seven",
        "Provided data. The two questions share almost every word. One asks for July, the other for January to July.",
        user="u3",
        unsure=REL,
    ).say("Quanto paguei de financiamento imobiliário em julho de 2026?", figures=july).say(
        "Quanto paguei de financiamento imobiliário de janeiro a julho de 2026?",
        figures=year,
        tempting=[july],
        different_from=1,
    )
    Talk(
        "d33-u3-closed-month-stays",
        "edge",
        "July's instalment stays when August arrives",
        "Provided data. August brings a month of new rows for this person, and none is July's instalment.",
        user="u3",
        unsure=REL,
    ).say("Quanto paguei de financiamento imobiliário em julho de 2026?", figures=july).month(
        AUG
    ).again(
        "Quanto paguei de financiamento imobiliário em julho de 2026?",
        figures=july,
        same_as=1,
        settled=True,
    )
    fee = card("u3", "ANUIDADE", "2026-06")
    Talk(
        "c26-u3-repeat-straight-away",
        "happy",
        "The same question about the longest history, straight away",
        "Provided data. This person has the most rows of all. The fee was found a moment ago.",
        user="u3",
    ).say("Quanto paguei de anuidade do cartão em junho de 2026?", figures=fee).say(
        "Quanto paguei de anuidade do cartão em junho de 2026?",
        figures=fee,
        same_as=1,
        cost_against=1,
        relation=EXACT,
    )
    gift = settled("u3", JUL, account("PIX", "out", "2026-07"))
    parish = [r for r in gift if r["cents"] == 222715]
    assert len(parish) == 1 and parish[0]["day"] == "2026-07-13"
    Talk(
        "c27-u3-repeat-after-an-unrelated-correction",
        "edge",
        "The same question after a correction about something else",
        "Provided data. The correction is about one PIX. It is no reason to work the mortgage out again.",
        user="u3",
        unsure=REL,
    ).say("Quanto paguei de financiamento imobiliário em junho de 2026?", figures=june).say(
        "O PIX de R$ 2.227,15 do dia 13 de julho foi uma doação. Coloca em doações.",
        "preview",
        changed=ids(parish),
    ).confirm().say(
        "Quanto paguei de financiamento imobiliário em junho de 2026?",
        figures=june,
        same_as=1,
        cost_against=1,
        relation=EXACT,
    )
    so_far = "Quanto já paguei de anuidade do cartão em 2026?"

    def fees(today: str) -> Figure:
        return figure(
            'card purchases labelled "ANUIDADE" in 2026 up to ' + today,
            "u3",
            today,
            lambda r: r["kind"] == "card" and r["name"] == "ANUIDADE" and r["month"][:4] == "2026",
            closed=False,
        )

    before, after = fees(JUL), fees(AUG)
    assert after.cents > before.cents
    Talk(
        "c28-u3-stale-after-new-data",
        "sad",
        "'So far this year' asked again after August arrives",
        "Provided data. August brings the eighth fee. The cheap old answer is now short by one.",
        user="u3",
    ).say(so_far, figures=before).month(AUG).again(
        so_far,
        figures=after,
        tempting=[before],
        different_from=1,
        cost_against=1,
        relation=MONTH,
        relation_note="a month of new rows",
    )
    cost = figure(
        'card purchases labelled "ANUIDADE" or "IOF COMPRA INTERNACIONA" in 2026-07',
        "u3",
        JUL,
        lambda r: (
            labelled("ANUIDADE", "2026-07")(r) or labelled("IOF COMPRA INTERNACIONA", "2026-07")(r)
        ),
    )
    whole = figure(
        "every July row whose name says IOF or ANUIDADE",
        "u3",
        JUL,
        lambda r: (
            r["month"] == "2026-07"
            and ("IOF" in r["name"].upper() or "ANUIDADE" in r["name"].upper())
        ),
    )
    assert whole == Figure(cost.cents, whole.label, cost.rows)
    Talk(
        "f28-u3-what-the-card-costs",
        "happy",
        "Track what the card itself costs",
        "Provided data. The annual fee and the IOF are the bank's own labels. July's rows came after it was said.",
        user="u3",
        today=JUN,
    ).say(
        "Quero acompanhar quanto o cartão me custa: a anuidade e o IOF das compras internacionais, juntos.",
        "preview",
    ).confirm().month(JUL).again(
        "Quanto o cartão me custou em julho de 2026, entre anuidade e IOF?",
        figures=cost,
        settled=True,
    )
    Talk(
        "f29-u3-which-pix",
        "sad",
        "A correction that fits four payments",
        "Provided data. Four PIX left the account in July. Choosing one for the person would be a guess.",
        user="u3",
    ).say("O PIX que eu mandei em julho foi uma doação, coloca em doações.", "question").say(
        "O de R$ 2.227,15, do dia 13.",
        "preview",
        changed=ids(parish),
    )
    taught = instalments("2026-01", "2026-06", JUN, closed=False)
    first = settled("u3", JUN, named_mortgage("2025-08", "2025-08"))
    assert first and not settled_or_none("u3", JUN, mortgage("2025-08", "2025-08"))
    names = {
        " ".join(w for w in r["raw"]["transactionName"].split() if not w[0].isdigit())
        for k, r in _book("u3", JUN).rows.items()
        if k in {t["id"] for t in taught}
    }
    assert len(names) > 1, names  # the bank names the instalment in more than one way
    Talk(
        "f30-u3-a-category-that-reaches-the-next-instalment",
        "edge",
        "The mortgage gets its own category, and July's instalment joins it",
        "Provided data. The bank names the instalment in two ways in 2026. July's did not exist when it was said.",
        user="u3",
        unsure=REL_CHANGE,
        today=JUN,
    ).say(
        "As parcelas do meu financiamento imobiliário de 2026 vão numa categoria nova, 'apartamento'.",
        "preview",
        changed=ids(taught),
    ).confirm().month(JUL).again(
        "Quanto foi 'apartamento' em julho de 2026?",
        figures=home("2026-07", "2026-07"),
        settled=True,
    )
    Talk(
        "v25-u3-transfers-received-open-into-rows",
        "happy",
        "Four transfers received in January",
        "Provided data. The bank labels each one TED, and the person asks for all of them, one from their own account included. A person who doubts the total must be able to see the four.",
        user="u3",
    ).say(
        "Quanto entrou na minha conta por TED em janeiro de 2026, contando todas, até a que veio de outra conta minha?",
        figures=figure("TED received in 2026-01", "u3", JUL, account("TED", "in", "2026-01")),
    )
    Talk(
        "v26-u3-instalment-that-has-not-come",
        "sad",
        "An instalment that has not been paid yet",
        "Provided data. Today is the end of July. September's instalment is not in the data. July's may be given as context, not as September's.",
        user="u3",
    ).say(
        "Quanto eu paguei de financiamento imobiliário em setembro de 2026?",
        "refusal or answer",
        must_say=[NOT],
        must_not_say=as_answer("setembro"),
    )
    cash = figure(
        "cash withdrawn in 2026-03: one card row labelled Saque, no account row",
        "u3",
        JUL,
        lambda r: (
            r["way"] == "out"
            and r["month"] == "2026-03"
            and (r["type"] == "SAQUE" or r["name"].upper().startswith("SAQUE"))
        ),
    )
    assert len(cash.rows) == 1 and cash.rows[0]["id"].startswith("card|")
    Talk(
        "v27-u3-cash-from-the-credit-card",
        "edge",
        "Cash taken on the credit card",
        "Provided data. March's only withdrawal was on the card, not the account. Looking at the account alone finds nothing.",
        user="u3",
    ).say("Quanto eu saquei em dinheiro em março de 2026?", figures=cash)

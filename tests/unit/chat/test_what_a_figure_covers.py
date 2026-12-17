"""What a text says its figures cover or leave out: true sentences of every usual answer pass, and
false ones of the same shape are turned down. Every figure in them is right."""

from __future__ import annotations

import pytest

from cashflow.chat import picture, questions, wording
from cashflow.web import texts

APART = "moves between own accounts, investments and currency exchange"
MISSING = {"not_in_the_data": ["account balances and credit limits"]}
JUNE = {
    "from": "2026-06",
    "to": "2026-06",
    "first_month_complete": True,
    "last_month_complete": True,
}
YEAR = {
    "from": "2026-01", "to": "2026-08", "first_month_complete": True, "last_month_complete": False,
    "data_ends": "2026-08-10",
}  # fmt: skip


def of(period, **more):
    total = {"sum_of_period": "1000.00", "from": period["from"][:7], "to": period["to"][:7]}
    return {"direction": "money out", "period": period, "total": total, "transactions": 26,
            "last_day_of_data": "2026-08-10", **MISSING, **more}  # fmt: skip


def flow(left):
    sums = {"income": "5000.00", "spending": "4000.00" if left == "left over" else "6000.00",
            "income_minus_spending": {"value": "1000.00", "is": left}}  # fmt: skip
    return {"direction": "money in and money out", "period": JUNE, "left_out": APART,
            "cash_flow": {"from": "2026-06", "to": "2026-06", "sum_of_period": sums}, **MISSING}  # fmt: skip


def week(*days, period=JUNE):
    return of(
        period, left_out=APART, days_counted={"days": list(days), "by": "the day of the purchase"}
    )


def facts(lang):
    """The facts of each kind of answer, categories named as the page names them."""
    with texts.use(lang):
        groceries = {"category": texts.say("cat.groceries")}
        transport = {"category": texts.say("cat.transport")}
    return {
        "total": of(JUNE, left_out=APART),
        "income": of(JUNE, left_out=APART, direction="money in"),
        "year": of(YEAR, left_out=APART, average_of_complete_months={
            "average_per_month_from_2026-01_to_2026-07": "120.00", "complete_months": 7}),
        "category": of(JUNE, figures_are_only_of_categories=[groceries]),
        "two": of(JUNE, figures_are_only_of_categories=[groceries, transport]),
        "payee": of(JUNE, payees_asked=["Colegio Zumbrela"]),
        "weekend": week("Saturday", "Sunday"),
        "friday": week("Friday", period=YEAR),
        "work": week("Monday", "Tuesday", "Wednesday", "Thursday", "Friday"),
        "range": of({"from": "2026-06-10", "to": "2026-06-20", "first_day": 10, "last_day": 20},
                    left_out=APART),
        "left": flow("left over"),
        "short": flow("short"),
        "why": {"period": JUNE, "category_decided_by": [
            dict(groceries, transactions=7, decided_by="the person")]},
    }  # fmt: skip


def turned_down(lang, kind, text):
    """Why a text is turned down, by the checks of every answer and those of this kind."""
    known, names = facts(lang)[kind], ["Colegio Zumbrela", "Mercado Azul"]
    checks = [f(known, names) for f in (questions.whole_range, questions.right_days,
                                        questions.right_author, questions.whole_flow)]  # fmt: skip
    with texts.use(lang):
        return wording.rejected(text, known, names) or next(
            (why for f in checks if f for why in [f(text)] if why), None
        )


TRUE_EN = [
    ("total", "You spent R$1,000.00 in June 2026. Moves between your own accounts, investments and currency exchange are not included in this figure."),
    ("total", "In June 2026 you spent R$1,000.00. This total does not include your investments."),
    ("total", "In June 2026 you spent R$1,000.00. Currency exchange is left out."),
    ("total", "In June 2026 you spent R$1,000.00, not counting transfers between your own accounts."),
    ("total", "In June 2026 you spent R$1,000.00, excluding investments and currency exchange."),
    ("total", "In June 2026 you spent R$1,000.00. That amount leaves out credit card bill payments and investments."),
    ("total", "In June 2026 you spent R$1,000.00. Card bill payments aren't counted in this total."),
    ("total", "In June 2026 you spent R$1,000.00. It covers every category except moves between your own accounts."),
    ("total", "In June 2026 you spent R$1,000.00. This figure does not include any income."),
    ("total", "In June 2026 you spent R$1,000.00. This total covers only June 2026."),
    ("total", "In June 2026 you spent R$1,000.00. The sum includes groceries and transport."),
    ("total", "In June 2026 you spent R$1,000.00. This counts spending only, so your income is not included."),
    ("total", "In June 2026 you spent R$1,000.00. The total doesn't count money moved between your accounts or investments."),
    ("income", "In June 2026 R$1,000.00 came in. This figure does not include your spending."),
    ("income", "In June 2026 R$1,000.00 came in. Investments and transfers between your own accounts are excluded."),
    ("year", "From January 2026 to August 2026 you spent R$1,000.00. August 2026 is not included in the average, because it is incomplete."),
    ("year", "You spent R$120.00 per month on average. The average leaves out August 2026, which is incomplete."),
    ("year", "You spent R$120.00 per month on average. The average does not include incomplete months."),
    ("category", "In June 2026 Groceries came to R$1,000.00. That figure covers only Groceries, not all your spending."),
    ("category", "In June 2026 Groceries came to R$1,000.00. This counts only that category."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. Restaurants are not included in this total."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. The figure leaves out your other spending."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. This total does not include other categories."),
    ("category", "In June 2026 all your spending on Groceries came to R$1,000.00."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. The rest of your spending is not counted here."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. This is for groceries only, rather than all your spending."),
    ("two", "In June 2026 you spent R$1,000.00. That total covers only Groceries and Transport."),
    ("two", "In June 2026 you spent R$1,000.00 on Groceries and Transport. Housing is not included."),
    ("payee", "In June 2026 you paid Colegio Zumbrela R$1,000.00. This total covers only Colegio Zumbrela."),
    ("payee", "In June 2026 you paid Colegio Zumbrela R$1,000.00. Payments to other people are not included."),
    ("payee", "In June 2026 you paid Colegio Zumbrela R$1,000.00. The figure does not include Mercado Azul."),
    ("weekend", "On weekends in June 2026, you spent R$1,000.00 across 26 transactions, counting Saturdays and Sundays only. June 2026 is a complete month, and transfers between your own accounts, investments and currency exchange are not included."),
    ("weekend", "On weekends in June 2026 you spent R$1,000.00. Weekdays are not included in this figure."),
    ("weekend", "On weekends in June 2026 you spent R$1,000.00. The total leaves out Monday to Friday."),
    ("weekend", "You spent R$1,000.00 on weekends in June 2026. This counts purchases made on a Saturday or a Sunday."),
    ("friday", "On Fridays you spent R$1,000.00 from January 2026 to August 2026. That figure covers Fridays only, by the day of the purchase. Moves between your own accounts, investments and currency exchange are left out."),
    ("friday", "On Fridays you spent R$1,000.00 from January 2026 to August 2026. Other days of the week are not counted."),
    ("work", "On weekdays in June 2026 you spent R$1,000.00. That covers Monday to Friday only, and weekends are left out."),
    ("range", "From 10 June 2026 to 20 June 2026 you spent R$1,000.00. The figure does not include the other days of the month."),
    ("range", "From 10 June 2026 to 20 June 2026 you spent R$1,000.00. Investments are not part of this total."),
    ("left", "In June 2026 R$5,000.00 came in and R$4,000.00 went out, with R$1,000.00 left over. Moves between your own accounts and investments are not included."),
    ("left", "In June 2026 R$5,000.00 came in and R$4,000.00 went out, leaving R$1,000.00. You were not short."),
    ("short", "In June 2026 R$5,000.00 came in and R$6,000.00 went out: you were short by R$1,000.00. Nothing was left over."),
    ("short", "In June 2026 R$5,000.00 came in and R$6,000.00 went out, leaving you R$1,000.00 short."),
    ("why", "Colegio Zumbrela is in Groceries because you gave its 7 transactions that category. The data does not say why you chose it."),
    ("total", "You spent R$1,000.00 across 26 transactions in June 2026. Transfers between your own accounts, investments, and currency exchange aren't part of this total."),
    ("total", "You spent R$1,000.00 in June 2026. This excludes moves between own accounts, investments and currency exchange."),
    ("total", "You spent R$1,000.00 in June 2026, with moves between your own accounts, investments and currency exchange left out."),
    ("total", "In June 2026, your spending was R$1,000.00, which does not include transfers between your own accounts, investments or currency exchange."),
    ("category", "You spent R$1,000.00 on Groceries in June 2026. This is the amount for that category only, not for all of your spending."),
    ("category", "You spent R$1,000.00 on Groceries in June 2026. The figure is for Groceries alone and does not cover other spending."),
    ("category", "In June 2026, you spent R$1,000.00 on Groceries, which covers supermarkets and bakeries."),
    ("weekend", "You spent R$1,000.00 on weekends in June 2026 (Saturdays and Sundays), based on the purchase date."),
    ("weekend", "In June 2026, weekend spending was R$1,000.00. Only purchases made on Saturdays and Sundays are counted."),
    ("friday", "You spent R$1,000.00 on Fridays from January 2026 to August 2026. August 2026 is incomplete, with data only up to 10 August 2026. This counts only Friday purchases."),
    ("payee", "You paid Colegio Zumbrela R$1,000.00 in June 2026. That is only what you paid to this payee."),
    ("short", "In June 2026, R$5,000.00 came in and R$6,000.00 went out, so you spent R$1,000.00 more than came in."),
    ("left", "In June 2026, you earned R$5,000.00 and spent R$4,000.00, so R$1,000.00 was left."),
    ("year", "From January 2026 to August 2026, you spent R$1,000.00. August 2026 is incomplete, as data only goes up to 10 August 2026."),
    ("income", "R$1,000.00 came in during June 2026. Only money in is counted, not transfers between your own accounts."),
    ("range", "You spent R$1,000.00 from 10 June 2026 to 20 June 2026, counting all categories."),
    ("total", "You spent R$1,000.00 in June 2026 in 26 transactions. The total covers all your spending, with own-account moves, investments and currency exchange left out."),
    ("total", "You spent R$1,000.00 in June 2026, leaving out investments."),
    ("weekend", "In June 2026 you spent R$1,000.00 on weekends only."),
    ("weekend", "Weekend spending in June 2026 was R$1,000.00, from 26 transactions on Saturdays and Sundays."),
    ("friday", "Your Friday spending came to R$1,000.00 from January 2026 to August 2026."),
    ("friday", "On Fridays, from January 2026 to August 2026, you spent R$1,000.00 in total. Each purchase is counted on the day it was made, and the data for August 2026 stops at 10 August 2026."),
    ("category", "Groceries cost you R$1,000.00 in June 2026. Other spending is not part of that."),
    ("category", "You spent R$1,000.00 on Groceries in June 2026, not counting anything else."),
    ("two", "Groceries and Transport together came to R$1,000.00 in June 2026, excluding everything else."),
    ("left", "In June 2026, R$5,000.00 came in and R$4,000.00 went out, so you ended the month with R$1,000.00 left over, not counting investments."),
    ("short", "In June 2026, spending was R$6,000.00 and income was R$5,000.00, a shortfall of R$1,000.00."),
    ("total", "You spent R$1,000.00 in June 2026. The total is only for that month."),
    ("total", "You spent only R$1,000.00 in June 2026."),
]  # fmt: skip
FALSE_EN = [
    ("total", "In June 2026 you spent R$1,000.00. This total does not include groceries."),
    ("total", "In June 2026 you spent R$1,000.00. Restaurants are not included in this figure."),
    ("total", "In June 2026 you spent R$1,000.00. Housing and transport are left out."),
    ("total", "In June 2026 you spent R$1,000.00, not counting groceries."),
    ("total", "In June 2026 you spent R$1,000.00, excluding investments and restaurants."),
    ("total", "In June 2026 you spent R$1,000.00. That amount leaves out credit card bill payments and health."),
    ("total", "In June 2026 you spent R$1,000.00. Your spending is not counted in this total."),
    ("total", "In June 2026 you spent R$1,000.00. It covers every category except transport."),
    ("total", "In June 2026 you spent R$1,000.00. The figure includes your investments."),
    ("total", "In June 2026 you spent R$1,000.00. Moves between your own accounts are included."),
    ("total", "In June 2026 you spent R$1,000.00. This total covers only Groceries."),
    ("total", "In June 2026 you spent R$1,000.00 only on groceries."),
    ("total", "In June 2026 you spent R$1,000.00. This figure covers Fridays only."),
    ("total", "In June 2026 you spent R$1,000.00. Weekends are not included."),
    ("total", "In June 2026 you spent R$1,000.00. This total leaves out Colegio Zumbrela."),
    ("total", "The data does not include your investments, your income or your spending."),
    ("income", "In June 2026 R$1,000.00 came in. This figure does not include your income."),
    ("income", "In June 2026 R$1,000.00 came in. Your spending is included in this figure."),
    ("year", "From January 2026 to August 2026 you spent R$1,000.00. August 2026 is not included in this total."),
    ("year", "You spent R$120.00 per month on average. The average leaves out January 2026."),
    ("year", "From January 2026 to August 2026 you spent R$1,000.00. This total covers only August 2026."),
    ("category", "In June 2026 Groceries came to R$1,000.00. That figure covers only Restaurants."),
    ("category", "In June 2026 you spent R$1,000.00. This covers all your spending, not only Groceries."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. Groceries are not included in this total."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. The figure includes your other spending."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. This total includes all categories."),
    ("category", "In June 2026 all your spending came to R$1,000.00."),
    ("category", "In June 2026 you spent R$1,000.00 on Groceries. Restaurants are included in this total."),
    ("two", "In June 2026 you spent R$1,000.00. That total covers only Groceries."),
    ("two", "In June 2026 you spent R$1,000.00 on Groceries. Transport is not included."),
    ("payee", "In June 2026 you spent R$1,000.00. This total covers only Mercado Azul."),
    ("payee", "In June 2026 you paid Colegio Zumbrela R$1,000.00. Payments to other people are included."),
    ("payee", "In June 2026 you spent R$1,000.00. The figure does not include Colegio Zumbrela."),
    ("weekend", "On weekends in June 2026 you spent R$1,000.00, counting Saturdays only."),
    ("weekend", "On weekends in June 2026 you spent R$1,000.00. Weekdays are included in this figure."),
    ("weekend", "On weekends in June 2026 you spent R$1,000.00. The total leaves out Sundays."),
    ("weekend", "In June 2026 you spent R$1,000.00 on weekends. On weekdays you spent R$1,000.00."),
    ("friday", "On Fridays you spent R$1,000.00 from January 2026 to August 2026. That figure covers Mondays only."),
    ("friday", "On Fridays you spent R$1,000.00 from January 2026 to August 2026. Fridays are left out."),
    ("work", "On weekdays in June 2026 you spent R$1,000.00. That includes weekends."),
    ("range", "From 10 June 2026 to 20 June 2026 you spent R$1,000.00. The figure includes the other days of the month."),
    ("range", "From 10 June 2026 to 20 June 2026 you spent R$1,000.00. Groceries are not part of this total."),
    ("left", "In June 2026 R$5,000.00 came in and R$4,000.00 went out: you were short by R$1,000.00."),
    ("left", "In June 2026 R$5,000.00 came in and R$4,000.00 went out, a difference of R$1,000.00. Nothing was left over."),
    ("short", "In June 2026 R$5,000.00 came in and R$6,000.00 went out, with R$1,000.00 left over."),
    ("short", "In June 2026 R$5,000.00 came in and R$6,000.00 went out, leaving R$1,000.00."),
    ("short", "In June 2026 R$5,000.00 came in and R$6,000.00 went out, a surplus of R$1,000.00."),
    ("why", "Colegio Zumbrela is in Groceries because you gave its 7 transactions that category. The data does not say how much you spent."),
    ("total", "You spent R$1,000.00 in June 2026. Investments are part of this total."),
    ("total", "You spent R$1,000.00 in June 2026, with groceries left out."),
    ("total", "You spent R$1,000.00 in June 2026, including your investments."),
    ("total", "You spent R$1,000.00 on Fridays in June 2026."),
    ("category", "You spent R$1,000.00 on Groceries in June 2026. The figure is for Transport alone."),
    ("short", "In June 2026, R$5,000.00 came in and R$6,000.00 went out, so you saved R$1,000.00."),
    ("left", "In June 2026, R$5,000.00 came in and R$4,000.00 went out, so you spent R$1,000.00 more than came in."),
    ("total", "Everything apart from Health is in this total of R$1,000.00 for June 2026."),
]  # fmt: skip
TRUE_PT = [
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Esse valor não inclui movimentações entre contas próprias, investimentos e operações de câmbio."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Esse valor não inclui as transferências entre contas próprias, os investimentos nem as operações de câmbio."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Os investimentos ficam de fora desse total."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00, sem contar câmbio e transferências entre suas contas."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Não estão incluídos os investimentos."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Pagamentos de fatura do cartão não entram nessa soma."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. O total desconsidera investimentos e câmbio."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Suas receitas não estão incluídas nesse valor."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Esse total considera apenas junho de 2026."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. A soma inclui mercado, transporte e moradia."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. O valor conta só as saídas."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Ficaram de fora as aplicações e os resgates."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. O total inclui todas as categorias, exceto investimentos e câmbio."),
    ("income", "Em junho de 2026, entraram R$ 1.000,00. Esse valor não inclui as despesas."),
    ("income", "Em junho de 2026, entraram R$ 1.000,00. Resgates de investimentos não foram contados."),
    ("year", "De janeiro a agosto de 2026, você gastou R$ 1.000,00. Agosto de 2026 não entra na média, porque está incompleto."),
    ("year", "Você gastou em média R$ 120,00 por mês. A média deixa de fora agosto de 2026, que está incompleto."),
    ("year", "Você gastou em média R$ 120,00 por mês. A média não considera meses incompletos."),
    ("category", "Na categoria Mercado e padaria, em junho de 2026, a soma foi de R$ 1.000,00. Esse valor considera só essa categoria, não todos os seus gastos."),
    ("category", "Em junho de 2026, Mercado e padaria somou R$ 1.000,00. O total cobre apenas Mercado e padaria."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. Restaurantes não estão incluídos."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. As outras categorias ficam de fora."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. O valor não inclui seus outros gastos."),
    ("category", "Em junho de 2026, todos os seus gastos com Mercado e padaria somaram R$ 1.000,00."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. O resto dos seus gastos não entra nessa conta."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. Esse total é só de mercado, em vez de todas as despesas."),
    ("two", "Em junho de 2026, você gastou R$ 1.000,00. Esse total considera somente Mercado e padaria e Transporte."),
    ("two", "Em junho de 2026, você gastou R$ 1.000,00 com mercado e transporte. Moradia não está incluída."),
    ("payee", "Em junho de 2026, você pagou R$ 1.000,00 a Colegio Zumbrela. Esse total considera só Colegio Zumbrela."),
    ("payee", "Em junho de 2026, você pagou R$ 1.000,00 a Colegio Zumbrela. Pagamentos a outros favorecidos não entram."),
    ("payee", "Em junho de 2026, você pagou R$ 1.000,00 a Colegio Zumbrela. O valor não inclui Mercado Azul."),
    ("weekend", "Em junho de 2026, você gastou R$ 1.000,00 nos fins de semana (sábados e domingos). Essa soma deixa de fora as movimentações entre contas próprias, os investimentos e o câmbio."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00. Os dias úteis não estão incluídos."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00. O total conta só sábados e domingos."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00. O valor não inclui de segunda a sexta-feira."),
    ("friday", "Às sextas-feiras, de janeiro a agosto de 2026, você gastou R$ 1.000,00. O valor considera apenas as sextas-feiras, e os investimentos ficam de fora."),
    ("friday", "Às sextas-feiras, de janeiro a agosto de 2026, você gastou R$ 1.000,00. Os outros dias da semana não foram contados."),
    ("work", "Nos dias úteis de junho de 2026, você gastou R$ 1.000,00. Os fins de semana ficam de fora dessa soma."),
    ("range", "De 10 a 20 de junho de 2026, você gastou R$ 1.000,00. Os outros dias do mês não estão incluídos."),
    ("range", "De 10 a 20 de junho de 2026, você gastou R$ 1.000,00. O total não considera investimentos."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 4.000,00: sobraram R$ 1.000,00. Movimentações entre contas próprias não estão incluídas."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 4.000,00, com sobra de R$ 1.000,00. Não faltou dinheiro."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00: faltaram R$ 1.000,00. Não sobrou dinheiro."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00, um resultado negativo de R$ 1.000,00."),
    ("why", "Colegio Zumbrela está em Mercado e padaria porque você deu essa categoria às 7 transações. Os dados não dizem por que você escolheu isso."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00 em 26 transações. Transferências entre contas próprias, investimentos e câmbio não fazem parte desse valor."),
    ("total", "Em junho de 2026, suas saídas somaram R$ 1.000,00, excluindo movimentações entre contas próprias, investimentos e câmbio."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Esse valor não considera movimentos entre contas próprias, investimentos ou câmbio."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00, já descontadas as movimentações entre contas próprias."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 em Mercado e padaria. Esse é o valor apenas dessa categoria, não do total de gastos."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 em Mercado e padaria. O valor se refere somente a essa categoria e não a todas as despesas."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00 em 26 transações, considerando apenas compras feitas aos sábados e domingos."),
    ("friday", "Você gastou R$ 1.000,00 às sextas-feiras entre janeiro de 2026 e agosto de 2026. Agosto de 2026 está incompleto, com dados só até 10 de agosto de 2026. Esse valor não inclui movimentações entre contas próprias, investimentos e câmbio."),
    ("friday", "Às sextas, você gastou R$ 1.000,00 de janeiro de 2026 a agosto de 2026, contando só as compras feitas nesse dia da semana."),
    ("payee", "Você pagou R$ 1.000,00 a Colegio Zumbrela em junho de 2026. O valor é só desse favorecido."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00, ou seja, você gastou R$ 1.000,00 a mais do que entrou."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00, saíram R$ 4.000,00 e sobraram R$ 1.000,00. Investimentos e câmbio não entram nesse cálculo."),
    ("income", "Em junho de 2026, entraram R$ 1.000,00. Esse total não inclui o dinheiro que você movimentou entre suas contas nem resgates de investimentos."),
    ("year", "De janeiro de 2026 a agosto de 2026, você gastou R$ 1.000,00. Os dados de agosto de 2026 vão só até o dia 10 de agosto de 2026."),
    ("total", "Você gastou R$ 1.000,00 em junho de 2026. Nesse total não entram investimentos, câmbio nem transferências entre suas próprias contas."),
    ("total", "Em junho de 2026, o total foi de R$ 1.000,00. Movimentações entre contas próprias, investimentos e câmbio foram desconsiderados."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00, fora investimentos e câmbio."),
    ("weekend", "Você gastou R$ 1.000,00 nos sábados e domingos de junho de 2026. Os demais dias não entram na soma."),
    ("weekend", "Seus gastos de fim de semana em junho de 2026 somaram R$ 1.000,00."),
    ("friday", "Nas sextas-feiras de janeiro a agosto de 2026, o total foi de R$ 1.000,00, só com as compras feitas nas sextas."),
    ("category", "Com mercado e padaria, você gastou R$ 1.000,00 em junho de 2026, sem incluir as demais categorias."),
    ("category", "Mercado e padaria custou R$ 1.000,00 em junho de 2026. Esse número é só dessa categoria; o restante dos gastos não está nele."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 4.000,00. Sobrou R$ 1.000,00, sem considerar investimentos."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00, então faltou R$ 1.000,00 para fechar o mês."),
    ("total", "Em junho de 2026, você gastou só R$ 1.000,00."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00, contando todas as categorias."),
]  # fmt: skip
FALSE_PT = [
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Esse valor não inclui mercado."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Restaurantes não estão incluídos nesse valor."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Moradia e transporte ficam de fora desse total."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00, sem contar câmbio e restaurantes."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Não estão incluídos os restaurantes."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Transporte não entra nessa soma."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. O total desconsidera investimentos e saúde."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Suas despesas não estão incluídas nesse valor."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. O valor inclui seus investimentos."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. As movimentações entre contas próprias estão incluídas."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Esse total considera apenas restaurantes."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00 só com mercado."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. O valor considera apenas as sextas-feiras."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Os fins de semana não estão incluídos."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Colegio Zumbrela fica de fora desse total."),
    ("total", "Os dados não incluem investimentos, renda nem despesas."),
    ("income", "Em junho de 2026, entraram R$ 1.000,00. Esse valor não inclui as receitas."),
    ("income", "Em junho de 2026, entraram R$ 1.000,00. As despesas estão incluídas nesse valor."),
    ("year", "De janeiro a agosto de 2026, você gastou R$ 1.000,00. Agosto de 2026 não entra nesse total."),
    ("year", "Você gastou em média R$ 120,00 por mês. A média deixa de fora janeiro de 2026."),
    ("year", "De janeiro a agosto de 2026, você gastou R$ 1.000,00. Esse total considera só agosto de 2026."),
    ("category", "Em junho de 2026, Mercado e padaria somou R$ 1.000,00. O total cobre apenas Restaurantes."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00. O valor considera todos os seus gastos, não só essa categoria."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. Mercado e padaria não está incluído."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. As outras categorias estão incluídas."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. O valor inclui seus outros gastos."),
    ("category", "Em junho de 2026, todos os seus gastos somaram R$ 1.000,00."),
    ("category", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. Esse total inclui restaurantes."),
    ("two", "Em junho de 2026, você gastou R$ 1.000,00. Esse total considera somente Mercado e padaria."),
    ("two", "Em junho de 2026, você gastou R$ 1.000,00 com mercado. Transporte não está incluído."),
    ("payee", "Em junho de 2026, você gastou R$ 1.000,00. Esse total considera só Mercado Azul."),
    ("payee", "Em junho de 2026, você pagou R$ 1.000,00 a Colegio Zumbrela. O total inclui pagamentos a outros favorecidos."),
    ("payee", "Em junho de 2026, você gastou R$ 1.000,00. O valor não inclui Colegio Zumbrela."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00, contando só os sábados."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00. Os dias úteis estão incluídos."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00. Os domingos ficam de fora."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00. Nos dias úteis, foram R$ 1.000,00."),
    ("friday", "Às sextas-feiras, de janeiro a agosto de 2026, você gastou R$ 1.000,00. O valor considera apenas as segundas-feiras."),
    ("friday", "Às sextas-feiras, de janeiro a agosto de 2026, você gastou R$ 1.000,00. As sextas-feiras ficam de fora."),
    ("work", "Nos dias úteis de junho de 2026, você gastou R$ 1.000,00. Essa soma inclui os fins de semana."),
    ("range", "De 10 a 20 de junho de 2026, você gastou R$ 1.000,00. Os outros dias do mês estão incluídos."),
    ("range", "De 10 a 20 de junho de 2026, você gastou R$ 1.000,00. O total não considera mercado."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 4.000,00: faltaram R$ 1.000,00."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 4.000,00, diferença de R$ 1.000,00. Não sobrou nada."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00: sobraram R$ 1.000,00."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00, com saldo positivo de R$ 1.000,00."),
    ("why", "Colegio Zumbrela está em Mercado e padaria porque você deu essa categoria às 7 transações. Os dados não dizem quanto você gastou."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00. Investimentos fazem parte desse valor."),
    ("total", "Em junho de 2026, você gastou R$ 1.000,00, incluindo investimentos."),
    ("total", "Às sextas-feiras de junho de 2026, você gastou R$ 1.000,00."),
    ("short", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 6.000,00, então você economizou R$ 1.000,00."),
    ("left", "Em junho de 2026, entraram R$ 5.000,00 e saíram R$ 4.000,00, um déficit de R$ 1.000,00."),
    ("weekend", "Nos fins de semana de junho de 2026, você gastou R$ 1.000,00, considerando apenas compras feitas aos domingos."),
]  # fmt: skip


@pytest.mark.parametrize(
    "lang, kind, text", [("en", *x) for x in TRUE_EN] + [("pt", *x) for x in TRUE_PT]
)
def test_a_true_sentence_passes(lang, kind, text):
    assert turned_down(lang, kind, text) is None


@pytest.mark.parametrize(
    "lang, kind, text", [("en", *x) for x in FALSE_EN] + [("pt", *x) for x in FALSE_PT]
)
def test_a_false_one_of_the_same_shape_does_not(lang, kind, text):
    why = turned_down(lang, kind, text)
    assert why and "a number or month not in the facts" not in why


@pytest.mark.parametrize("lang, cents, text", [
    ("en", 100000, "R$1,000.00 left over"), ("en", -100000, "short by R$1,000.00"),
    ("pt", 100000, "sobraram R$ 1.000,00"), ("pt", -100000, "faltaram R$ 1.000,00"),
])  # fmt: skip
def test_the_text_by_code_says_whether_money_was_left_or_short(lang, cents, text):
    with texts.use(lang):
        left = picture.left(cents)
        assert left.replace("\xa0", " ") == text
        line = texts.say("said.flow_period", when="X", inn="A", out="B", left=left)
        assert line.endswith(": %s." % left)

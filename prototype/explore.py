"""The exploration page's data: saved results, the benchmark if it has run, and one small live test.

Nothing here opens a person's copy of the store. Every figure is read from a saved file:
  engine_results.json       the five engines on the owner's data (engines.load)
  engine_first_prompt.json  the first wording of the "AI redoes everything" prompt
                            (written by docs/research/scripts/inc7_first_prompt.py)
  benchmark/results         cases with known answers; absent until the benchmark has run
A figure that is missing stays missing: status "not run" and the reason, never a zero.

route() sends a message typed on the opening page to the product or to a section here. It looks
for words; no model.
LiveTest runs one invented case at a time. It takes a case id, an engine id and the token of an
estimate already shown: no text and no code from the browser.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import secrets
import threading
import unicodedata
from typing import Any, Callable, Protocol

import engines

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST_PROMPT = os.path.join(HERE, "engine_first_prompt.json")
OURS = "ours"

Json = dict[str, Any]
_saved: Callable[[str], Json] = engines.load  # typed here: engines.py has no annotations


class Refused(Exception):
    """Not done; the text says why, for the person."""


# -------------------------------------------------- saved results
# id, path inside an entry, True when a lower figure is better. "absorbed" is counted from the
# requests.
MEASURES: list[tuple[str, str, bool]] = [
    ("cost", "cost/cost_usd", True),
    ("calls", "cost/calls", True),
    ("unknown", "unknown/value_share", True),
    ("sums", "ledger/category_months_against_own_labels/totals_differing", True),
    ("repeat", "same_input_twice/totals_differing", True),
    ("closed", "settled_months/closed_months_changed", True),
    ("absorbed", "corrections/requests", False),
]


def at(entry: Any, path: str) -> Any:
    """The value at a path, or None when that part was not measured."""
    for part in path.split("/"):
        if not isinstance(entry, dict) or part not in entry:
            return None
        entry = entry[part]
    return entry


def figure(entry: Json, measure: str, path: str) -> float | None:
    value = at(entry, path)
    if measure != "absorbed":
        return None if value is None else float(value)
    if at(entry, "corrections/status") != "measured":
        return None
    return float(sum(1 for r in value if r["outcome"] == "absorbed"))


def against_ours(data: Json) -> Json:
    """{user: {cut: [{measure, better, worse, same}]}}: the engines this project's engine beats,
    trails and equals on each figure. Only engines measured on it are listed, so one that never ran
    is neither beaten nor ahead."""
    out: Json = {}
    for user, cuts in data["engines"][OURS].items():
        for cut, mine in cuts.items():
            lines = []
            for measure, path, lower in MEASURES:
                ours = figure(mine, measure, path)
                line: Json = {"measure": measure, "better": [], "worse": [], "same": []}
                for engine in engines.ENGINES:
                    theirs = figure(data["engines"][engine][user][cut], measure, path)
                    if engine == OURS or ours is None or theirs is None:
                        continue
                    ahead = ours < theirs if lower else ours > theirs
                    line["same" if ours == theirs else "better" if ahead else "worse"].append(
                        engine
                    )
                lines.append(line)
            out.setdefault(user, {})[cut] = lines
    return out


def page(results: str = engines.RESULTS, first_prompt: str = FIRST_PROMPT) -> Json:
    data = _saved(results)
    first = None
    if os.path.exists(first_prompt):
        with open(first_prompt, encoding="utf-8") as f:
            first = json.load(f)
    return {
        "results": data,
        "first": first,
        "prompt": engines.REGENERATE,
        "against": against_ours(data),
        "cuts": engines.CUTS,
        "benchmark": None,
    }


# -------------------------------------------------- where a typed message goes
# Matched from the start of a word, without accents: "gast" finds gastei, gasto and gastos.
MONEY = (
    r"gast|despes|receit|salari|aluguel|poupanc|poupei|economiz|cartao|fatura|"
    r"parcela|assinatura|mercado|supermercado|dinheiro|contas?\b|pix\b|transfer|saldo|"
    r"receb|paguei|pago|pagament|compr|restaurante|viage|imposto|taxas|boleto|"
    r"emprestim|investiment|rend\b|educac|escola|saude|farmacia|moradia|transporte|"
    r"uber|ifood|streaming|entrou|sairam|saiu\b|entraram|categoria|favorecid|"
    r"orcamento|divida|juros|spend|spent|income|expens|salary|rent\b|savings|"
    r"groceries|meu\b|minha|meus\b|minhas|my\b"
)
TOPICS: list[tuple[str, str]] = [  # section, words; the first section that matches wins
    ("live-test", "ao vivo|testar|live test|rodar um teste|try it"),
    ("limits", "limitac|limites?|limitations?|limits"),
    ("benchmark", "benchmark|gabarito|casos? de teste|test cases?|edge case|happy path"),
    ("requests", "pedidos? (?:ao longo|depois|mant)|mantem|absor[bv]|flexib|requests?"),
    ("breaks", "quebra|falha|onde erra|perdem?|breaks?|fails?|failures?"),
    ("side-by-side", "lado a lado|side by side"),
    (
        "scorecard",
        r"custos?\b|custam? (?:rodar|cada motor|a ia)|precos?|tokens?|chamadas?|costs?|estabil|"
        "estavel|determinis|repetib|stab|reproduz|verificab|verificav|rastrea|rapid|latenc|placar|scorecard",
    ),
    (
        "engines",
        "motor(?:es)?|engines?|regras?|rules?|prompts?|modelos?|models?|ia|ai|claude|haiku|sonnet|abordagens?|"
        r"approach(?:es)?|trade-?offs?|arquitetura|compar\w*",
    ),
]
EXPLORE = r"explor\w*|comparacao|entre regras e ia"
USE = (
    r"(?:quero |vou )?(?:usar|ver|abrir|entrar n)\w*(?: a| o| na| no)? (?:analise|produto|pagina)"
    r"(?: como usuario| d[oae])?"
)
HELLO = r"oi|ola|bom dia|boa tarde|boa noite|hi|hello|hey|ajuda|help"


def fold(text: str) -> str:
    plain = unicodedata.normalize("NFD", text.lower())
    return " ".join("".join(c for c in plain if not unicodedata.combining(c)).split())


def section(text: str) -> str | None:
    """The section a folded text asks for. A pattern matches from the start of a word."""
    for name, words in TOPICS:
        if re.search(r"\b(?:%s)" % words if name != "engines" else r"\b(?:%s)\b" % words, text):
            return name
    return None


def route(text: str) -> Json:
    """Where a message goes: {"to": "app" | "explore" | "which", "section", "user", "ask"}.
    ask: the text is itself a question for the product, to be asked there once a user is known."""
    t = fold(text)
    if not t or len(text) > 1000:
        raise Refused("Escreva uma mensagem de até 1000 caracteres.")
    who = re.search(r"\b(?:u|usuari[oa]s? |user )(\d{1,4})\b", t) or re.fullmatch(r"(\d{1,4})", t)
    user = int(who.group(1)) if who else None
    bare = re.sub(
        r"[^\w ]", "", re.sub(r"\b(?:u|usuari[oa]s? |user )?\d{1,4}\b", "", t) if who else t
    ).strip()
    money = re.search(r"\b(?:%s)" % MONEY, t)
    topic = section(t)
    out: Json = {"to": "which", "section": None, "user": user, "ask": False}
    if (
        user
        and not bare
        or re.fullmatch(USE, bare)
        or bare in ("usuario", "usar", "analise", "user")
    ):
        return dict(out, to="app")
    if money and not topic:
        return dict(out, to="app", ask=True)
    if topic and not money:
        return dict(out, to="explore", section=topic, user=None)
    if re.search(r"\b(?:%s)\b" % EXPLORE, t) and not money:
        return dict(out, to="explore", user=None)
    return dict(out, ask=not re.fullmatch(HELLO, bare))


# -------------------------------------------------- one small live test
class Cases(Protocol):
    """What the live test needs from the benchmark. Cases are invented: nobody's data, and the
    answer is known."""

    def listing(self) -> list[Json]:
        """[{"id", "title"}] of the cases small enough to run while someone waits."""

    def estimate(self, case: str, engine: str) -> Json:
        """{"calls", "cost_usd"}: the most this run can use, retries included."""

    def run(self, case: str, engine: str, client: Any) -> Json:
        """Runs it and scores it. Code written by a model runs only through sandbox.run."""


MISSING = [
    "the benchmark's invented cases, with their expected answers",
    "an adapter that runs one engine on one case",
    "a function that scores one case",
    "calls and cost measured on those cases, for the estimate shown before running",
]


class LiveTest:
    """One run at a time, after its estimate was shown. Kept in its own folder, apart from the
    official results."""

    def __init__(
        self, client: Any, model: str, busy: threading.Lock, out: str, cases: Cases | None = None
    ) -> None:
        self.client, self.model, self.busy, self.out, self.cases = client, model, busy, out, cases
        self.offered: dict[str, tuple[str, str]] = {}  # token -> what its estimate was about

    def left(self) -> Json | None:
        """What the shared limit still allows, or None when there is no limit (the fake client)."""
        if not hasattr(self.client, "max_calls"):
            return None
        used = self.client._spent()
        return {
            "calls": self.client.max_calls - used["calls"],
            "cost_usd": round(self.client.max_cost - used["cost_usd"], 4),
        }

    def status(self) -> Json:
        base: Json = {
            "on": False,
            "missing": [],
            "cases": [],
            "engines": list(engines.ENGINES),
            "left": self.left(),
        }
        if self.cases is None:
            why = "The invented cases it needs are not ready, so it is switched off."
            return dict(base, why=why, missing=MISSING)
        if self.client is None:
            why = "The page was started without a model. Start it with --model claude to run one."
            return dict(base, why=why)
        return dict(base, on=True, why=None, cases=self.cases.listing())

    def _check(self) -> Cases:
        state = self.status()
        if not state["on"] or self.cases is None:
            raise Refused(state["why"])
        return self.cases

    def estimate(self, case: str, engine: str) -> Json:
        cases = self._check()
        if case not in {c["id"] for c in cases.listing()} or engine not in engines.ENGINES:
            raise Refused("Pick a case and an engine from the lists.")
        cost, left = cases.estimate(case, engine), self.left()
        if left and (cost["calls"] > left["calls"] or cost["cost_usd"] > left["cost_usd"]):
            raise Refused("This would pass the shared limit of model calls, so it cannot run.")
        token = secrets.token_urlsafe(16)
        self.offered = {token: (case, engine)}  # only the newest estimate can be confirmed
        return {"token": token, "case": case, "engine": engine, "estimate": cost, "left": left}

    def run(self, token: str) -> Json:
        cases = self._check()
        if not self.busy.acquire(
            blocking=False
        ):  # shared with the product's chat: one use of the model at a time
            raise Refused("Another request is using the model. Wait for it to finish.")
        try:
            if token not in self.offered:
                raise Refused("See the estimate first, then confirm it.")
            case, engine = self.offered.pop(token)
            made = cases.run(case, engine, self.client)
            record: Json = {
                "case": case,
                "engine": engine,
                "model": self.model,
                "result": made,
                "official": False,
            }
            record["date"] = datetime.datetime.now().isoformat(timespec="seconds")
            os.makedirs(self.out, exist_ok=True)
            path = os.path.join(
                self.out, "%s-%s.json" % (record["date"].replace(":", ""), secrets.token_hex(3))
            )
            with open(path, "w", encoding="utf-8") as f:
                json.dump(record, f, ensure_ascii=False, indent=1)
            return record
        finally:
            self.busy.release()

"""The exploration page's data: saved results, the benchmark if it has run, and one small live test.

Nothing here opens a person's copy of the store. Every figure is read from a saved file:
  engine_results.json       the five engines on the owner's data (engines.load)
  engine_first_prompt.json  the first wording of the "AI redoes everything" prompt
                            (written by docs/research/scripts/inc7_first_prompt.py)
  benchmark/cases           cases with known answers, and runs/benchmark for what each engine did on
                            them (format: benchmark/contract.py, benchmark/run.py)
A figure that is missing stays missing: status "not run" and the reason, never a zero.

route() sends a message typed on the opening page to the product or to a section here. It looks
for words; no model.
LiveTest runs one invented case at a time. It takes a case id, an engine id and the token of an
estimate already shown: no text and no code from the browser.
"""

from __future__ import annotations

import datetime
import glob
import importlib.util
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
BENCH = os.path.join(os.path.dirname(HERE), "benchmark")
BENCH_RUNS = os.path.join(os.path.dirname(HERE), "runs", "benchmark")
# results kept beside the main ones, one folder each: the AI engines' request cases before the
# adapter's wording was corrected, and our two engines' with the corrected name lookup
BESIDE = {"before_wording_fix": "benchmark-replaced", "after_names_fix": "benchmark-second"}
OURS = "ours"

Json = dict[str, Any]
_saved: Callable[[str], Json] = engines.load  # typed here: engines.py has no annotations


class Refused(Exception):
    """Not done. str() is the key of the sentence that says why, in texts/."""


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


# -------------------------------------------------- the benchmark
def read(path: str) -> Any:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def opening_name(bench: str) -> Callable[[Json, int, bool], str] | None:
    """benchmark/run.py's name for the folder of a step. Results do not say which step was which."""
    spec = importlib.util.spec_from_file_location("benchmark_run", os.path.join(bench, "run.py"))
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except (OSError, ImportError):
        return None
    name: Callable[[Json, int, bool], str] = module.opening
    return name


def shown_case(case: Json) -> Json:
    """The case without row ids: lists of rows become how many there are."""
    checks = []
    for e in case["expect"]:
        line = {k: e[k] for k in ("check", "at", "versus", "outcomes") if k in e}
        line.update({k: len(e[k]) for k in ("rows", "labels", "groups", "allowed") if k in e})
        if e["check"] == "totals":
            line["cells"] = e["cells"]
        if "labels" in e:
            line["accept"] = sorted({c for one in e["labels"] for c in one["accept"]})
        if "groups" in e:
            line["what"] = sorted({g["what"] for g in e["groups"]})
        if "effects" in e:
            line["kinds"] = sorted({x["kind"] for step in e["effects"].values() for x in step})
            line["views"] = {
                step: x["values"]
                for step, made in e["effects"].items()
                for x in made
                if x["kind"] == "view"
            }
        checks.append(line)
    keep = ("id", "title", "part", "bucket", "user", "why", "unsure", "steps")
    return dict({k: case[k] for k in keep if k in case}, expect=checks)


def answers(case: Json, base: str, name: Callable[[Json, int, bool], str]) -> Json:
    """{step: {opening, totals, outcome, views}}: what an engine answered where the case has totals
    or a request. No row and no message from the engine: those may name people."""
    out: Json = {}
    asked = {e["at"] for e in case["expect"] if e["check"] in ("totals", "request")}
    views = {s for e in case["expect"] for s in e.get("effects", {})}
    for n, step in enumerate(case["steps"]):
        folder = name(case, n, False)
        path = os.path.join(base, "steps", folder, "step.json")
        if step["id"] not in asked | views or not os.path.exists(path):
            continue
        made = read(path)
        if made["status"] != "ok":
            continue
        o = made["output"]
        out[step["id"]] = {
            "opening": folder,
            "totals": {"%s|%s" % (x["month"], x["direction"]): x["cents"] for x in o["totals"]},
            "outcome": (o.get("request") or {}).get("outcome"),
            "views": {x["request_id"]: x["values"] for x in o.get("views") or []},
        }
    return out


def pooled(results: list[Json]) -> Json:
    """{bucket: {"status", "measures": {measure: {counter: sum}}, "usage"}} over every case and run.
    Cases that open alike share their first steps, so each step's use counts once."""
    out: Json = {}
    seen = set()
    for r in results:
        for bucket in (r["bucket"], "all"):
            line = out.setdefault(bucket, {"status": {}, "measures": {}})
            line["status"][r["status"]] = line["status"].get(r["status"], 0) + 1
            for step, made in r["steps"].items():
                if (bucket, r["run"], step) in seen:
                    continue
                seen.add((bucket, r["run"], step))
                for k in ("calls", "cost_usd"):
                    value = made["usage"].get(k)
                    key = k if value is not None else k + "_not_reported"
                    use = line.setdefault("usage", {})
                    use[key] = round(use.get(key, 0) + (1 if value is None else value), 6)
            for measure, counts in r["measures"].items():
                sums = line["measures"].setdefault(measure, {})
                for k, v in counts.items():
                    sums[k] = sums.get(k, 0) + v
    return out


def engine_results(
    folder: str, model: str, by_id: Json, name: Callable[[Json, int, bool], str] | None
) -> Json | None:
    """One engine on one model: its runs, pooled counts and case results, or None."""
    found: Json = {}
    for path in sorted(glob.glob(os.path.join(folder, model, "run-*", "results", "*.json"))):
        result, base = read(path), os.path.dirname(os.path.dirname(path))
        if result["case"] not in by_id:
            continue
        one = {k: result[k] for k in ("status", "why", "measures", "bucket", "steps")}
        one["run"] = str(result["run"])
        case = by_id[result["case"]]
        one["answers"] = answers(case, base, name) if name else {}
        found.setdefault(result["case"], {})[one["run"]] = one
    if not found:
        return None
    every = [r for runs_ in found.values() for r in runs_.values()]
    numbers = sorted({r["run"] for r in every}, key=int)
    return {
        "model": model,
        "runs": numbers,
        "pooled": pooled(every),
        "by_run": {n: pooled([r for r in every if r["run"] == n]) for n in numbers},
        "cases": found,
    }


def benchmark(bench: str = BENCH, runs: str = BENCH_RUNS) -> Json:
    """The cases, and for each engine that ran: its model, runs, pooled counts and case results.
    Only this project's engines count: the benchmark also has fakes that test its own scoring.
    "beside": {engine: {"sonnet" | a key of BESIDE: the same}}, results the page must not mix in."""
    cases = [read(p) for p in sorted(glob.glob(os.path.join(bench, "cases", "*.json")))]
    out: Json = {"cases": [shown_case(c) for c in cases], "engines": {}, "other": [], "beside": {}}
    by_id = {c["id"]: c for c in cases}
    name = opening_name(bench) if cases else None
    for folder in sorted(glob.glob(os.path.join(runs, "*", ""))):
        engine = os.path.basename(os.path.dirname(folder))
        model = next((m for m in ("claude", "none") if os.path.isdir(folder + m)), None)
        if engine not in engines.ENGINES or model is None:
            out["other"].append(engine)
            continue
        made = engine_results(folder, model, by_id, name)
        if made:
            out["engines"][engine] = made
        beside = {"sonnet": engine_results(folder, "claude-sonnet", by_id, name)}
        for key, other in BESIDE.items():
            there = os.path.join(os.path.dirname(os.path.abspath(runs)), other, engine, "")
            beside[key] = engine_results(there, model, by_id, name)
        beside = {key: value for key, value in beside.items() if value}
        if beside:
            out["beside"][engine] = beside
    return out


def page(results: str = engines.RESULTS, first_prompt: str = FIRST_PROMPT) -> Json:
    data = _saved(results)
    first = None
    if os.path.exists(first_prompt):
        first = read(first_prompt)
    return {
        "results": data,
        "first": first,
        "prompt": engines.REGENERATE,
        "against": against_ours(data),
        "cuts": engines.CUTS,
        "benchmark": benchmark(),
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
    r"groceries|meu\b|minha|meus\b|minhas|my\b|i (?:earn|receive|pay)|earn(?:ed|ings)?\b|"
    r"pay\b|paid|payments?\b|bills?\b|cards?\b|subscription|money|balance|budget|debts?\b|"
    r"loans?\b|tax(?:es)?\b|"
    r"mortgage|bought|purchase|receiv|accounts?\b|invest(?:ed|ments?)|health|travel"
)
TOPICS: list[tuple[str, str]] = [  # section, words; the first section that matches wins
    ("live-test", "ao vivo|testar|live test|rodar um teste|try it|run a test"),
    ("limits", "limitac|limites?|limitations?|limits"),
    ("benchmark", "benchmark|gabarito|casos? de teste|test cases?|edge case|happy path"),
    ("requests", "pedidos?|mantem|absor[bv]|atendid|flexib|requests?"),
    ("breaks", "quebra|falha|onde erra|perdem?|breaks?|fails?|failures?|loses?|weakness"),
    ("side-by-side", "lado a lado|side[ -]by[ -]side"),
    (
        "scorecard",
        r"custos?\b|custam? (?:rodar|cada motor|a ia)|precos?|tokens?|chamadas?|costs?|estabil|"
        "estavel|determinis|repetib|stab|reproduz|verificab|verificav|rastrea|rapid|latenc|placar|"
        r"scorecard|prices?\b|cheap|barat|expensive|verifiab|traceab|fast",
    ),
    (
        "engines",
        "motor(?:es)?|engines?|regras?|rules?|prompts?|modelos?|models?|ia|ai|claude|haiku|sonnet|abordagens?|"
        r"approach(?:es)?|trade-?offs?|arquitetura|compar\w*",
    ),
]
EXPLORE = r"explor\w*|comparacao|entre regras e ia|between rules and ai"
USE = (
    r"(?:quero |vou )?(?:usar|ver|abrir|entrar n)\w*(?: a| o| na| no)? (?:analise|produto|pagina)"
    r"(?: como usuario| d[oae])?|"
    r"(?:i want to |id like to |let me )?(?:use|see|open|try)(?: the| an?)? "
    r"(?:analysis|product|page)"
    r"(?: as an?| as| of| for)?(?: user)?"
)
HELLO = (
    r"oi|ola|bom dia|boa tarde|boa noite|ajuda|"
    r"hi|hello|hey|good morning|good afternoon|good evening|help"
)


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
        raise Refused("route.length")
    who = re.search(r"\b(?:u|usuari[oa]s? |user )(\d{1,4})\b", t) or re.fullmatch(r"(\d{1,4})", t)
    user = int(who.group(1)) if who else None
    bare = re.sub(
        r"[^\w ]", "", re.sub(r"\b(?:u|usuari[oa]s? |user )?\d{1,4}\b", "", t) if who else t
    ).strip()
    money = re.search(r"\b(?:%s)" % MONEY, t)
    # "How much did the rent cost" is about the rent, unlike "how much does each engine cost".
    topic = section(re.sub(r"\bcosts?\b", "", t) if re.search(r"\bdid\b", t) else t)
    out: Json = {"to": "which", "section": None, "user": user, "ask": False}
    if (
        user
        and not bare
        or re.fullmatch(USE, bare)
        or bare
        in ("usuario", "usar", "analise", "user", "use", "analysis", "as a user", "como usuario")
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


MISSING = [  # keys in texts/, like every sentence below
    "live.missing.adapters",
    "live.missing.estimate",
    "live.missing.code",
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
            why = "live.off.cases"
            first = ["live.missing.branch"]
            return dict(base, why=why, missing=MISSING if os.path.isdir(BENCH) else first + MISSING)
        if self.client is None:
            why = "live.off.model"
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
            raise Refused("live.error.lists")
        cost, left = cases.estimate(case, engine), self.left()
        if left and (cost["calls"] > left["calls"] or cost["cost_usd"] > left["cost_usd"]):
            raise Refused("live.error.limit")
        token = secrets.token_urlsafe(16)
        self.offered = {token: (case, engine)}  # only the newest estimate can be confirmed
        return {"token": token, "case": case, "engine": engine, "estimate": cost, "left": left}

    def run(self, token: str) -> Json:
        cases = self._check()
        if not self.busy.acquire(
            blocking=False
        ):  # shared with the product's chat: one use of the model at a time
            raise Refused("live.error.busy")
        try:
            if token not in self.offered:
                raise Refused("live.error.estimate")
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

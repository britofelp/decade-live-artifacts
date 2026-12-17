"""The exploration page's data: saved results, the benchmark if it has run, and one small live test.

Nothing here opens a person's copy of the store. Every figure is read from a saved file:
  engine_results.json       the five engines on the provided people (compare.load)
  engine_first_prompt.json  the first wording of the "AI redoes everything" prompt
                            (written by docs/worklog/research/scripts/inc7_first_prompt.py)
  benchmark/cases           cases with known answers, and benchmark/results for what each
                            engine did on them (format: benchmark/contract.py, benchmark/run.py)
  benchmark/results/conversations  the conversation benchmark's replies, scored again here by
                            its own scoring (packed by research/scripts/inc11_talk_results.py)
A figure that is missing stays missing: status "not run" and the reason, never a zero.

route() sends a message typed on the opening page to the product or to a section here. It looks
for words; no model.
LiveTest runs one invented case at a time. It takes a case id, an engine id and the token of an
estimate already shown: no text and no code from the browser.
"""

from __future__ import annotations

import datetime
import functools
import glob
import json
import os
import re
import secrets
import threading
import unicodedata
from typing import Any, Callable, Protocol

from benchmark.conversations import cases as talk
from benchmark.conversations import scoring
from benchmark.talk import pages
from cashflow import paths
from cashflow.engines import compare

FIRST_PROMPT = os.path.join(os.path.dirname(compare.RESULTS), "engine_first_prompt.json")
BENCH = os.path.join(paths.ROOT, "benchmark")
# packed from outputs/ by docs/worklog/research/scripts/inc9_commit_results.py: <set>/<engine>.jsonl
BENCH_RESULTS = os.path.join(BENCH, "results")
# results kept beside the main ones, one folder each: the AI engines on a larger model, their
# request cases before the adapter's wording was corrected, and our two engines' with the corrected
# name lookup
BESIDE = {"sonnet": "sonnet", "before_wording_fix": "replaced", "after_names_fix": "second"}
OURS = "ours"
CONVERSATIONS = os.path.join(BENCH_RESULTS, "conversations")
# the engines of the conversation benchmark, and ours before its two fixes (first 82 cases only)
TALKERS = ("ours", "regenerate", "ai_code")
TALK_PROPERTIES = ("determinism", "cheap_reruns", "flexibility", "verifiability")

Json = dict[str, Any]
_saved: Callable[[str], Json] = compare.load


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
                for engine in compare.ENGINES:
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


def new_month(results: list[Json]) -> Json:
    """{"steps", "cost_usd"}: the average cost of adding a month, each shared step once. Without
    the cost if a step did not report it."""
    steps = {(r["run"], n): s for r in results for n, s in r["steps"].items()}
    costs = [s["usage"].get("cost_usd") for s in steps.values() if s["do"] == "new_month"]
    if not costs or None in costs:
        return {"steps": len(costs)}
    return {"steps": len(costs), "cost_usd": sum(costs) / len(costs)}


def engine_results(path: str, by_id: Json) -> Json | None:
    """One packed file: its model, runs, pooled counts and case results, or None."""
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        about, *lines = map(json.loads, f)
    found: Json = {}
    keep = ("status", "why", "measures", "bucket", "steps", "answers")
    for result in lines:
        if result["case"] in by_id:
            one = {k: result[k] for k in keep}
            one["run"] = str(result["run"])
            found.setdefault(result["case"], {})[one["run"]] = one
    if not found:
        return None
    every = [r for runs_ in found.values() for r in runs_.values()]
    numbers = sorted({r["run"] for r in every}, key=int)
    return {
        "model": about["model"],
        "runs": numbers,
        "pooled": pooled(every),
        "new_month": new_month(every),
        "by_run": {n: pooled([r for r in every if r["run"] == n]) for n in numbers},
        "cases": found,
    }


def benchmark(bench: str = BENCH, results: str = BENCH_RESULTS) -> Json:
    """The cases, and for each engine that ran: its model, runs, pooled counts and case results.
    Only this project's engines count: the benchmark also has fakes that test its own scoring.
    "beside": {engine: {a key of BESIDE: the same}}, results the page must not mix in."""
    cases = [read(p) for p in sorted(glob.glob(os.path.join(bench, "cases", "*.json")))]
    out: Json = {"cases": [shown_case(c) for c in cases], "engines": {}, "other": [], "beside": {}}
    by_id = {c["id"]: c for c in cases}
    for path in sorted(glob.glob(os.path.join(results, "main", "*.jsonl"))):
        file = os.path.basename(path)
        engine, made = file[: -len(".jsonl")], engine_results(path, by_id)
        if engine not in compare.ENGINES or (made and made["model"] not in ("claude", "none")):
            out["other"].append(engine)
            continue
        if made:
            out["engines"][engine] = made
        beside = {
            k: engine_results(os.path.join(results, d, file), by_id) for k, d in BESIDE.items()
        }
        beside = {key: value for key, value in beside.items() if value}
        if beside:
            out["beside"][engine] = beside
    return out


# -------------------------------------------------- the conversation benchmark
# Results are read once per process: restart the page after a new run.
@functools.lru_cache(maxsize=4)
def conversations(folder: str = CONVERSATIONS) -> Json | None:
    """Whole replies right of the messages scored, per engine: by property over every case and run,
    and for the first 82 cases (run 1, also ours before its two fixes), the 36 added about the
    provided users and each of them (every run). The verdicts are the benchmark's own
    (benchmark/conversations/scoring.py), counted as inc11_talk_results.py check counts them: a
    message with no usable reply is wrong. "same": determinism messages with the same answer in
    every run. "cost": US$ of every case, per run. None when nothing was saved."""
    by_id = {c.id: c for c in talk.load_all()}
    later = pages.added()
    played: dict[str, dict[tuple[str, int], Any]] = {}
    for engine in (*TALKERS, "ours_before"):
        path = os.path.join(folder, engine + ".jsonl")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                rows = [json.loads(line) for line in f if line.strip()]
            played[engine] = {(r["case"], r["run"]): r["replies"] for r in rows}
    if not played:
        return None
    Takes = Callable[[Any, int], bool]  # case, run

    def of_user(u: str) -> Takes:
        return lambda c, run: c.id in later and c.user == u

    def of_property(p: str) -> Takes:
        return lambda c, run: c.property == p

    groups: dict[str, Takes] = {
        "original": lambda c, run: c.id not in later and run == 1,
        "added": lambda c, run: c.id in later,
        **{u: of_user(u) for u in ("u1", "u2", "u3")},
    }
    out: Json = {"properties": {p: {} for p in TALK_PROPERTIES}, "same": {}, "cost": {}}
    out["groups"] = {g: {} for g in groups}
    out["original"], out["added"] = len(by_id) - len(later), len(later)
    out["cases"], out["runs"] = len(by_id), max(run for _, run in played[TALKERS[0]])

    def right(engine: str, takes: Takes) -> Json:
        found = [
            d["correct"] is True
            for (case, run), replies in played[engine].items()
            if takes(by_id[case], run)
            for d in scoring.detail(by_id[case], replies)
            if d is not None
        ]
        return {"right": sum(found), "of": len(found)}

    for engine, some in played.items():
        for g, takes in groups.items():
            if engine in TALKERS or g == "original":
                out["groups"][g][engine] = right(engine, takes)
        if engine not in TALKERS:
            continue
        for p in TALK_PROPERTIES:
            out["properties"][p][engine] = right(engine, of_property(p))
        ran = [by_id[case] for case in {case for case, _ in some}]
        agree = scoring.score(ran, some)["determinism"]["measures"]["runs_agree"]
        out["same"][engine] = {"right": agree.right, "of": agree.of}
        runs = sorted({run for _, run in some})
        out["cost"][engine] = [
            round(
                sum(r["usage"]["cost_usd"] for (_, n), rs in some.items() if n == run for r in rs),
                4,
            )
            for run in runs
        ]
    return out


def page(results: str = compare.RESULTS, first_prompt: str = FIRST_PROMPT) -> Json:
    data = _saved(results)
    first = None
    if os.path.exists(first_prompt):
        first = read(first_prompt)
    try:
        talked = conversations()
    except (
        Exception
    ) as e:  # a bad results file shows "not run"; log the type only, never the content
        print("conversations unreadable:", type(e).__name__)
        talked = None
    return {
        "results": data,
        "first": first,
        "prompt": compare.REGENERATE,
        "against": against_ours(data),
        "cuts": compare.CUTS,
        "benchmark": benchmark(),
        "conversations": talked,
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
        "found",
        r"custos?\b|custam? (?:rodar|cada motor|a ia)|precos?|tokens?|chamadas?|costs?|rapid|"
        r"latenc|prices?\b|cheap|barat|expensive|fast|placar|scorecard|resultados?\b|results?\b|findings?",
    ),
    (
        "measures",
        "estabil|estavel|determinis|repetib|stab|reproduz|verificab|verificav|rastrea|"
        "verifiab|traceab",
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


class LiveTest:
    """One run at a time, after its estimate was shown. Kept in its own folder, apart from the
    official results."""

    def __init__(
        self, client: Any, model: str, busy: threading.Lock, out: str, cases: Cases
    ) -> None:
        self.client, self.model, self.busy, self.out, self.cases = client, model, busy, out, cases
        self.offered: dict[str, tuple[str, str]] = {}  # token -> what its estimate was about

    def left(self) -> Json | None:
        """What the shared limit still allows, or None when there is no limit (the fake client)."""
        if not hasattr(self.client, "max_calls"):
            return None
        with self.client._shared() as spent:  # the same file and lock the calls use
            used = dict(spent)
        return {
            "calls": self.client.max_calls - used["calls"],
            "cost_usd": round(self.client.max_cost - used["cost_usd"], 4),
        }

    def status(self) -> Json:
        base: Json = {
            "on": False,
            "cases": [],
            "engines": list(compare.ENGINES),
            "left": self.left(),
            "model": self.model,
        }
        if self.client is None:
            why = "live.off.model"
            return dict(base, why=why)
        return dict(base, on=True, why=None, cases=self.cases.listing())

    def _check(self) -> Cases:
        state = self.status()
        if not state["on"]:
            raise Refused(state["why"])
        return self.cases

    def estimate(self, case: str, engine: str) -> Json:
        cases = self._check()
        if case not in {c["id"] for c in cases.listing()} or engine not in compare.ENGINES:
            raise Refused("live.error.lists")
        try:
            cost, left = cases.estimate(case, engine), self.left()
        except FileNotFoundError:
            raise Refused("live.error.estimates") from None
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
            cost, left = cases.estimate(case, engine), self.left()
            if left and (cost["calls"] > left["calls"] or cost["cost_usd"] > left["cost_usd"]):
                raise Refused("live.error.limit")  # spent elsewhere since the estimate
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

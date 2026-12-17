"""What the five adapters share: the rows, the model client, and the translation to the contract.

Every engine reads the same rows, from the project's count-once ledger, which follows
contract.RULES. The store in `workdir` holds only what the mock bank served and, for the engines
that keep them, decisions and corrections.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from cashflow import llm, paths
from cashflow.analyse.analysis import placed
from cashflow.cli import set_as_of
from cashflow.decide import decisions, judgment, privacy
from cashflow.engines import compare
from cashflow.ingest import ledger
from cashflow.ingest.ofb_mock.server import Transmitter, start
from cashflow.ingest.sync import open_store, sync_cut

from benchmark.adapters._fake_model import FakeModel
from benchmark.contract import CATEGORIES, Output, Step
from benchmark.paid import PaidCalls, folder_of

Json = dict[str, Any]
# the project's shared budget file, when it is not under this checkout's storage/
BUDGET = "BENCHMARK_BUDGET"
TIMEOUT_S = 900


def client(model: str) -> Any:
    """The transport behind --model. Its own limits (llm.py: calls and US$ for the whole
    project) stay in force."""
    if model == "none":
        return None
    if model.startswith("fake:"):
        return FakeModel(model[5:])
    budget = os.environ.get(BUDGET) or paths.HERE.budget
    if not os.path.exists(budget):  # an absent file would read as "nothing spent yet"
        raise SystemExit(
            "no shared budget file at %s: set %s to the project's model_budget.json"
            % (budget, BUDGET)
        )
    return llm.ClaudeCodeClient(budget, timeout=TIMEOUT_S)


class Adapter:
    """One step: bring the store to today, let the engine answer, translate."""

    name = ""
    uses_model = True
    reserve = 0.0  # US$ one call may cost: it starts only if that much is left

    def __init__(self) -> None:
        self.inner: Any = None
        self.model: str | None = None

    def step(self, step: Step) -> Output:
        started = time.monotonic()
        if self.model != step.model:
            self.inner, self.model = client(step.model), step.model
        calls = PaidCalls(
            folder_of(step.workdir), self.inner, step.calls_left, step.cost_left, self.reserve
        )
        privacy.load_holder(
            os.path.join(step.export_dir, "customer_data.json")
        )  # in memory, to mask the holder
        conn = open_store(os.path.join(step.workdir, "store.sqlite"))
        try:
            decisions.init(conn)
            synced(conn, step)
            output = self.answer(step, conn, ledger.build(conn, step.cut), calls)
            conn.commit()
        finally:
            conn.close()
        output["usage"] = calls.usage(time.monotonic() - started)
        output["ledger"] = compare.LEDGER
        output["model_ids"] = sorted({c["model_id"] for c in calls.used})
        return output

    def answer(self, step: Step, conn: Any, led: Json, calls: PaidCalls) -> Output:
        raise NotImplementedError


def synced(conn: Any, step: Step) -> None:
    """A request arrives on a day already synced; every other step asks the bank again."""
    last = conn.execute("SELECT MAX(cut) FROM sync_log").fetchone()[0]
    if step.do == "request" and last == step.cut:
        return
    server, base = start(Transmitter(step.export_dir))
    try:
        set_as_of(base, step.cut)
        summary = sync_cut(conn, base, step.cut)
        if summary["errors"]:
            raise RuntimeError("the mock bank refused %d requests" % summary["errors"])
    finally:
        server.shutdown()
        server.server_close()


def counted(conn: Any, cut: str) -> tuple[list[Json], set[str]]:
    """The rows an AI engine may read, with masked names and no label of ours -> (rows, words
    never to send)."""
    deny = privacy.deny_words(conn)
    rows = judgment.counted_rows(conn)
    for row in rows:
        row["name"] = judgment.display(conn, row, deny, cut)
    return rows, deny


# ------------------------------------------------------------------------------------- translation
def row_id(key: str) -> str:
    """Ledger key -> contract id. Only a loan payment differs:
    rel|<kind>|<contract>|<payment>|<instalment>|<date>|<amount>."""
    part = key.split("|")
    return "rel|%s|%s" % (part[2], part[5]) if part[0] == "rel" else key


def category(label: str, notes: list[str]) -> str:
    """The contract has no place for a category a person or a model made up: it is said to be
    unknown, and noted."""
    if label in CATEGORIES:
        return label
    note = (
        "category outside the list, reported as unknown: "
        + re.sub(r"[^a-z_ ()]", "?", label.lower())[:40]
    )
    if note not in notes:
        notes.append(note)
    return "unknown"


def line(row: Json, month: str, cents: int, label: str) -> Json:
    return {
        "id": row_id(row["key"]),
        "month": month,
        "direction": row["direction"],
        "cents": cents,
        "category": label,
    }


def wanted(shape: Json) -> list[str] | None:
    """The keys an answer needs, as the step spells them. None: one per month."""
    return (
        None
        if shape["keys"].startswith("one per month")
        else [k.strip() for k in shape["keys"].split(",")]
    )


def view(request: Json, cells: Json) -> Json | None:
    """The engine's own cells under the keys asked for. A key the engine did not answer stays
    out."""
    keys = wanted(request["shape"])
    values = {
        k: v
        for k, v in cells.items()
        if (re.fullmatch(r"\d{4}-\d{2}", k) if keys is None else k in keys)
    }
    return {"request_id": request["id"], "values": values} if values else None


def totals_of(rows: list[Json]) -> list[Json]:
    cells: dict[tuple[str, str], int] = {}
    for row in rows:
        cell = row["month"], row["direction"]
        cells[cell] = cells.get(cell, 0) + row["cents"]
    return [{"month": m, "direction": d, "cents": c} for (m, d), c in sorted(cells.items())]


# ----------------------------------------------------------- the three engines on stored decisions
def from_decisions(
    conn: Any, rows: list[Json], an: Json, requests: list[Json], notes: list[str]
) -> Output:
    """Rows, totals, trace and views as the project's own code shows them (analysis.py)."""
    made = decisions.corrections(conn, an["cut"])
    spreads = [c for c in made if c["kind"] == "spread"]
    gone = {k for c in made if c["kind"] == "cancel" for k in c["params"]["tx"]}
    out = [
        line(e, month, cents, category(e["label"], notes))
        for e in rows
        if e["key"] not in gone
        for month, cents in placed(e, spreads)[0]
        if month <= an["cut"][:7]
    ]
    trace: dict[str, list[Json]] = {}
    for r in out:
        trace.setdefault(r["month"] + "|" + r["direction"], []).append(
            {"id": r["id"], "cents": r["cents"]}
        )
    views = [
        v
        for r in requests
        if r.get("shape") and r.get("correction")
        for v in [our_view(r, an)]
        if v
    ]
    return {
        "totals": totals_of(out),
        "rows": out,
        "category_months": None,
        "trace": trace,
        "views": views,
        "request": None,
    }


def our_view(request: Json, an: Json) -> Json | None:
    ratio = request["shape"]["unit"].startswith("ratio")
    for theme in an["themes"]:
        if (
            theme["correction"] == request["correction"] and not ratio
        ):  # a month it does not list has no such row
            cells = {m: cents(theme["months"].get(m, "0.00")) for m in an["months"]}
            return view(request, {**cells, "total": cents(theme["total"])})
    for v in an.get("views", ()):
        if v["correction"] != request["correction"] or (v["measure"] == "count" and not ratio):
            continue
        pairs = [(g["group"], g["value"], g.get("share")) for g in v["groups"]] + [
            ("total", v["total"], v.get("total_share"))
        ]
        got = {
            k: (round(share / 100, 6) if ratio else cents(value))
            for k, value, share in pairs
            if (share if ratio else value) is not None
        }
        return view(request, got)
    return None


def cents(amount: str) -> int:
    return int(amount.replace(".", ""))


# ------------------------------------------------------------------------- the engines' own memory
def remember(workdir: str, name: str, value: Any) -> None:
    with open(os.path.join(workdir, name + ".json"), "w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=1, sort_keys=True)


def recall(workdir: str, name: str, empty: Any) -> Any:
    path = os.path.join(workdir, name + ".json")
    if not os.path.exists(path):
        return empty
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)

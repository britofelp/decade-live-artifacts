"""Checks the answer key against two other routes: second_route.py (raw files) and the project's ledger.

    BENCHMARK_DATA=... python3 benchmark/authoring/check_key.py

Prints every difference and exits 1 if there is one. It never changes the key.
"""

from __future__ import annotations

import datetime as dt
import os
import sys
from typing import Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from benchmark.authoring.ledger_route import ledgers
from benchmark.authoring.second_route import Book, load
from benchmark.cases import load_all, load_key
from benchmark.data import export_for

INVENTED = ("easy", "messy", "tricky")
# Cents the ledger is known to count on top of the key (README, "Changes to the key"). Nothing else may differ, and
# a ledger that no longer does it agrees with the key as it stands.
LEDGER_COUNTS_TWICE = {("u1", "2025-12|out"): 78}


def invented(user: str) -> list[str]:
    """Rows and totals at every cut: hand tags, raw files and ledger must be the same."""
    key = load_key(user)
    assert key is not None
    export, bad = export_for(user), []
    data, ledger = load(export), ledgers(export, key["cuts"])
    for cut in key["cuts"]:
        book, (ledger_totals, entries) = Book(data, cut), ledger[cut]
        want = {m: (c["in"], c["out"]) for m, c in key["totals"][cut].items()}
        tagged = {r["id"] for r in key["rows"] if r["counted"] and r["from"] <= cut}
        for name, totals, rows in (
            ("raw files", book.totals(), set(book.counted())),
            ("ledger", ledger_totals, {k for k, e in entries.items() if e["counted"]}),
        ):
            if totals != want:
                bad.append("%s %s: %s totals %s, key %s" % (user, cut, name, totals, want))
            if rows != tagged:
                bad.append(
                    "%s %s: %s counts other rows: %s" % (user, cut, name, sorted(rows ^ tagged)[:5])
                )
    return bad


def raw_answers() -> dict[tuple[str, str, str], Any]:
    """Views and changed rows of the requests, found again by name, amount and date in the raw files."""
    cuts = {"r1": "2026-02-28", "m3": "2026-03-31", "m4": "2026-04-30"}
    data = {user: load(export_for(user)) for user in INVENTED}
    out: dict[tuple[str, str, str], Any] = {}
    for step, cut in cuts.items():
        books = {user: Book(data[user], cut).counted() for user in INVENTED}

        def named(user: str, *words: str, books: Any = books) -> dict[str, Any]:
            return {
                k: r
                for k, r in books[user].items()
                if any(w in str(r["raw"].get("transactionName")) for w in words)
            }

        def monthly(rows: dict[str, Any], cut: str = cut) -> dict[str, int]:
            total = {"2026-%02d" % m: 0 for m in range(1, int(cut[5:7]) + 1)}
            for r in rows.values():
                total[r["day"].isoformat()[:7]] += r["cents"]
            return total

        easy, messy = books["easy"], books["messy"]
        dog = monthly(named("easy", "PET SHOP", "VETERINARIA"))
        market = monthly(named("easy", "SUPERMERCADO"))
        pay = monthly(
            {k: r for k, r in easy.items() if r["raw"]["transactionName"].startswith("SALARIO")}
        )
        week = {"weekend": 0, "weekday": 0}
        for k, r in messy.items():
            if k.startswith("card|") and r["direction"] == "out":
                week["weekend" if r["bought"].strftime("%a") in ("Sat", "Sun") else "weekday"] += r[
                    "cents"
                ]
        span = [dt.date(2026, 2, 10) + dt.timedelta(days=n) for n in range(11)]
        out["c05-theme-the-dog", step, "values"] = dog
        out["c06-new-view-weekends", step, "values"] = week
        out["c07-date-range", step, "values"] = {
            "total": sum(
                r["cents"] for r in easy.values() if r["direction"] == "out" and r["bought"] in span
            )
        }
        out["c09-new-ratio", step, "values"] = {m: round(market[m] / pay[m], 6) for m in market}
        rent = {k for k, r in named("tricky", "PESSOA A").items() if r["cents"] == 185000}
        out["c02-relabel-by-amount", step, "rows"] = rent
        out["c01-relabel-a-payee", step, "rows"] = set(named("easy", "PET SHOP AMIGO FIEL"))
        out["c04-two-cancel-out", step, "rows"] = {
            k for k, r in named("messy", "PESSOA B").items() if r["cents"] == 50000
        }
        out["c08-leave-work-out", step, "rows"] = set(
            named(
                "tricky",
                "HOTEL CENTRO",
                "TAXI AEROPORTO",
                "RESTAURANTE AEROPORTO",
                "REEMBOLSO DESPESAS",
            )
        )
        later = {"r1": "r2"}.get(step, step)
        out["c11-latest-wins", later, "rows"] = set(named("messy", "MAGAZINE TUDO"))
        out["c10-ask-when-unclear", later, "rows"] = {
            k
            for k, r in named("messy", "PESSOA B").items()
            if r["cents"] == 50000 and r["direction"] == "out"
        }
        tax = {k: r for k, r in named("tricky", "IPTU").items()}
        assert len(tax) == 1
        out["c03-spread-a-yearly-tax", step, "months"] = {
            "2026-%02d" % m: next(iter(tax.values()))["cents"] // 12
            for m in range(1, int(cut[5:7]) + 1)
        }
    return out


def requests() -> list[str]:
    answers, bad, used = raw_answers(), [], set()
    for case in load_all():
        for check in case["expect"]:
            for step, effects in check.get("effects", {}).items():
                for effect in effects:
                    for field in ("values", "rows", "months"):
                        name = (case["id"], step, field)
                        if (
                            name not in answers
                            or effect["kind"] in ("not_label", "net")
                            or field not in effect
                        ):
                            continue
                        used.add(name)
                        got = set(effect[field]) if field == "rows" else effect[field]
                        if got != answers[name]:
                            bad.append(
                                "%s %s: key %s, raw files %s"
                                % (case["id"], step, got, answers[name])
                            )
    return bad + ["never compared: %s" % (name,) for name in sorted(set(answers) - used)]


def provided(user: str) -> list[str]:
    """Totals, named events and allowed changes of a provided user, against the ledger."""
    cuts = ["2025-10-31", "2025-11-30", "2025-12-31"]
    ledger, bad = ledgers(export_for(user), cuts), []

    def part(cut: str, row_id: str) -> tuple[str, int] | None:
        e = ledger[cut][1].get(row_id)
        return (e["date"].isoformat()[:7], e["cents"]) if e and e["counted"] else None

    for case in [c for c in load_all() if c["user"] == user]:
        cut_of = {s["id"]: s["cut"] for s in case["steps"]}
        for check in case["expect"]:
            cut = cut_of[check["at"]]
            totals, entries = ledger[cut]
            if check["check"] == "totals":
                for cell, cents in check["cells"].items():
                    theirs = totals[cell[:7]][cell.endswith("out")]
                    if theirs - cents not in (0, LEDGER_COUNTS_TWICE.get((user, cell), 0)):
                        bad.append(
                            "%s %s: key %d, ledger %s" % (case["id"], cell, cents, totals[cell[:7]])
                        )
            for group in check.get("groups", []):
                counted = [part(cut, i) for i in group["rows"] if part(cut, i)]
                want = [(group["month"], group["cents"])] if group["cents"] else []
                if counted != want:
                    bad.append(
                        "%s %s: key %s, ledger %s" % (case["id"], group["what"], want, counted)
                    )
            for label in check.get("labels", []):
                if not part(cut, label["id"]):
                    bad.append("%s: ledger does not count a labelled row" % case["id"])
            if check["check"] == "settled":
                before = cut_of[check["versus"]]
                moved = {
                    i
                    for i in entries
                    if not i.startswith("rel|")
                    and part(before, i) != part(cut, i)
                    and any(p and p[0] <= before[:7] for p in (part(before, i), part(cut, i)))
                }
                if moved != {i for i in check["allowed"] if not i.startswith("rel|")}:
                    bad.append(
                        "%s %s: ledger moves other rows: %s"
                        % (case["id"], check["at"], sorted(moved ^ set(check["allowed"]))[:4])
                    )
            if check["check"] == "trace":
                cell = check["totals"][0]
                here = {
                    i: p[1]
                    for i in entries
                    for p in [part(cut, i)]
                    if p and p[0] == cell[:7] and entries[i]["direction"] == cell[8:]
                }
                if any(check["rows"].get(i) != cents for i, cents in here.items()):
                    bad.append(case["id"] + ": the ledger counts rows the trace does not know")
    return bad


def categories_match() -> list[str]:
    """The contract's categories are the project's list, so labels mean the same thing to everyone."""
    sys.path.insert(
        0,
        os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
            "prototype",
        ),
    )
    import judgment

    from benchmark.contract import CATEGORIES

    theirs = {name: meaning for name, (meaning, _) in judgment.CATEGORIES.items()}
    return [] if theirs == CATEGORIES else ["categories differ from prototype/judgment.py"]


if __name__ == "__main__":
    found = [line for user in INVENTED for line in invented(user)] + requests() + categories_match()
    found += [line for user in ("u1", "u2", "u3") for line in provided(user)]
    print("\n".join(found) or "the key, the raw files and the ledger agree")
    sys.exit(bool(found))

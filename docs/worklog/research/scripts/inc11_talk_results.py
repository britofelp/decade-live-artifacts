"""Packs the conversation benchmark's replies into benchmark/results/conversations/, and checks them.

    python3 docs/worklog/research/scripts/inc11_talk_results.py pack <set>=<campaign folder>:<runs> ...
    python3 docs/worklog/research/scripts/inc11_talk_results.py check

`pack` reads run folders of benchmark.talk.run (git-ignored, under outputs/benchmark-conversations/)
and writes one file per engine, one line per run and case. Replies about the two invented people are
kept as the engine gave them. Of a reply about a provided person only the amounts in its text are
kept, with its outcome and cost, and a word the case requires if it is said (see amounts_only): no
other words, rows, ids or code, since those may name somebody.
<runs> says which run of the campaign is which here: 1>1,2>2 or 1>3. <set> "now" keeps the engine's
name; any other set is added to it, so before=... writes ours_before.jsonl. `pages/` is written from
the "now" files by the benchmark's own scoring. `check` scores the files again, compares the pages and prints
the totals that deliverables/4-evaluation.md and docs/evaluation.md cite, then those of every other
set. It calls no model.

The results of 2026-12-17 were packed with (the campaign folders are combined views, see
docs/evaluation.md):

    python3 docs/worklog/research/scripts/inc11_talk_results.py pack \
        now=outputs/benchmark-conversations/combo-after:1>1,2>2,3>3 \
        before=outputs/benchmark-conversations/combo-before:1>1,2>2,3>3
"""

import glob
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4))
sys.path.insert(0, ROOT)
from benchmark.conversations import cases, scoring
from benchmark.talk import pages

OUT = os.path.join(ROOT, "benchmark", "results", "conversations")
INVENTED = ("casa", "lia")
KEPT = ("outcome", "language", "timeouts", "usage", "reused", "rows_changed", "rows_unknown")
PROPERTIES = ("determinism", "cheap_reruns", "flexibility", "verifiability")


def amounts_only(reply, turn):
    """A reply about a provided person, down to what the scoring needs: its amounts, and the one
    word of each phrase the case requires that the reply says (such as "não"), so that a reply that
    rightly says a month is not there is still right. That word comes from the case, not the person.
    The verdicts on the kept replies are those on the full ones (checked on 2026-12-17)."""
    cents = scoring.amounts(reply["text"])
    text = reply["text"].lower()
    found = [re.search(p, text) for p in turn.must_say]
    words = [m.group(0) for m in found if m and re.fullmatch(r"[^\W\d_]+", m.group(0))]
    if any(re.search(p, text) for p in turn.must_not_say):
        words = []  # it is wrong for what it says, and stays wrong without the words
    out = {k: reply[k] for k in KEPT if k in reply}
    out["text"] = " ".join([pages.money(c) for c in cents] + words)
    out["figures"] = [{"cents": f["cents"], "rows": []} for f in reply["figures"]]
    return out


def pack(specs):
    turns = {c.id: c.turns for c in cases.load_all()}
    lines = {}
    for spec in specs:
        name, rest = spec.split("=", 1)
        folder, runs = rest.rsplit(":", 1)
        tag = "" if name == "now" else "_" + name
        for there, here in (pair.split(">") for pair in runs.split(",")):
            for path in glob.glob(os.path.join(folder, "run-" + there, "*", "*", "replies.json")):
                engine, case = path.split(os.sep)[-3:-1]
                with open(path, encoding="utf-8") as f:
                    replies = [
                        r if t.user in INVENTED else amounts_only(r, t)
                        for t, r in zip(turns[case], json.load(f))
                    ]
                row = {"run": int(here), "case": case, "replies": replies}
                lines.setdefault(engine + tag, {})[int(here), case] = row
    os.makedirs(OUT, exist_ok=True)
    for engine, rows in lines.items():
        with open(os.path.join(OUT, engine + ".jsonl"), "w", encoding="utf-8") as f:
            for key in sorted(rows):
                f.write(json.dumps(rows[key], ensure_ascii=False, separators=(",", ":")) + "\n")


def unpack(folder, name="now"):
    """The files of one set back as run folders, the form the benchmark's scoring reads."""
    tag = "" if name == "now" else "_" + name
    for path in glob.glob(os.path.join(OUT, "*.jsonl")):
        engine = os.path.basename(path)[: -len(".jsonl")]
        if engine not in [e + tag for e in pages.ENGINES]:
            continue
        engine = engine[: len(engine) - len(tag)]
        with open(path, encoding="utf-8") as f:
            for row in map(json.loads, f):
                to = os.path.join(folder, "run-%d" % row["run"], engine, row["case"])
                os.makedirs(to)
                with open(os.path.join(to, "replies.json"), "w", encoding="utf-8") as g:
                    json.dump(row["replies"], g)
    pages.write_all(folder, cases.load_all())


def totals(folder):
    c = pages.Campaign(folder, cases.load_all())
    later = pages.added()
    groups = {
        "all": lambda case: True,
        "first 82": lambda case: case.id not in later,
        "added 36": lambda case: case.id in later,
        **{
            "added " + u.upper(): (lambda case, u=u: case.id in later and case.user == u)
            for u in ("u1", "u2", "u3")
        },
    }
    for group, takes in groups.items():
        for prop in PROPERTIES:
            for engine, played in c.played.items():
                for run in (1, 2, 3):
                    found = [
                        d["correct"] is True
                        for (case, n) in played
                        if n == run and c.cases[case].property == prop and takes(c.cases[case])
                        for d in c.found[engine][case, n]
                        if d is not None
                    ]
                    if found:
                        print(
                            "%-9s %-14s %-11s run %d: right %d of %d"
                            % (group, prop, engine, run, sum(found), len(found))
                        )
    for engine, played in c.played.items():
        asked, calls, dollars = [], 0, 0.0
        for (case, run), replies in played.items():
            for turn, r in zip(c.cases[case].turns, replies) if run == 1 else ():
                calls += r["usage"]["calls"]
                dollars += r["usage"]["cost_usd"]
                asked += [r["usage"]["seconds"]] * (turn.do == "say")
        if asked:
            asked.sort()
            print(
                "%-11s run 1: %d messages, %d calls, US$%.2f, median wait %.1f s, nine in ten under %.1f s"
                % (
                    engine,
                    len(asked),
                    calls,
                    dollars,
                    asked[len(asked) // 2],
                    asked[int(0.9 * len(asked))],
                )
            )


def main(do, *specs):
    if do == "pack":
        pack(specs)
    with tempfile.TemporaryDirectory() as folder:
        unpack(folder)
        fresh, kept = os.path.join(folder, "pages"), os.path.join(OUT, "pages")
        if do == "pack":
            shutil.copytree(fresh, kept, dirs_exist_ok=True)
        for name in sorted(os.listdir(fresh)):
            with (
                open(os.path.join(fresh, name), "rb") as a,
                open(os.path.join(kept, name), "rb") as b,
            ):
                if a.read() != b.read():
                    raise SystemExit("%s no longer follows from the replies" % name)
        totals(folder)
    print("every page follows from the saved replies")
    for name in sets() - {"now"}:
        print("\nset %s:" % name)
        with tempfile.TemporaryDirectory() as folder:
            unpack(folder, name)
            totals(folder)


def sets():
    """now, and the name of every other set packed."""
    out = {"now"}
    for path in glob.glob(os.path.join(OUT, "*.jsonl")):
        stem = os.path.basename(path)[: -len(".jsonl")]
        out |= {stem[len(e) + 1 :] for e in pages.ENGINES if stem.startswith(e + "_")}
    return out


if __name__ == "__main__":
    main(*sys.argv[1:])

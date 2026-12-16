"""One-off, approved by the owner 2026-12-15: blank the prompt/reply text of U1 llm_calls rows that hold a value from
U1's customer_data.json (three distinct prompts sent before the holder mask, with their copies in the check stores). The rows, their
ids, token counts and costs stay. The append-only triggers are dropped and restored in the same transaction.
A store counts as U1's if its absolute path has a folder named u1, so an extra folder may itself be a u1 folder.
Dry run unless --apply. Prints counts and row ids only, and how many stores were scanned.
Usage: python3 docs/worklog/research/scripts/purge_holder_prompts.py [--apply] [extra folder ...]"""
import glob
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from cashflow.decide import privacy as pv
from cashflow import cli as run

MARK = "[purged 2026-12-15: held the account holder's name]"
h = pv.load_holder(os.path.join(run.find_export(os.path.join(ROOT, "data", "openfinance"), 1), "customer_data.json"))


def hit(text):
    text = text or ""
    return any(w in h["tokens"] for w in re.findall(r"[a-z]+", pv.fold(text))) or any(i in pv.digits(text) for i in h["ids"])


apply = "--apply" in sys.argv
bases = [paths.HERE.storage, paths.HERE.outputs] + [a for a in sys.argv[1:] if a != "--apply"]
scanned = hits = 0
for base in bases:
    for db in sorted(glob.glob(os.path.join(base, "**", "*.sqlite"), recursive=True)):
        if "u1" not in os.path.abspath(db).split(os.sep):
            continue
        c = sqlite3.connect(db, isolation_level=None)
        if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='llm_calls'").fetchone():
            c.close()
            continue
        rows = c.execute("SELECT id, prompt, reply FROM llm_calls").fetchall()
        bad = [(i, hit(p), hit(r)) for i, p, r in rows if hit(p) or hit(r)]
        scanned += 1
        hits += len(bad)
        if bad:
            print(os.path.relpath(db, base), "rows", len(rows), "hits (id, prompt, reply)", bad)
        if bad and apply:
            trig = c.execute("SELECT name, sql FROM sqlite_master WHERE type='trigger' AND tbl_name='llm_calls'").fetchall()
            c.execute("PRAGMA secure_delete=ON")
            c.execute("BEGIN IMMEDIATE")
            for name, _ in trig:
                c.execute('DROP TRIGGER "%s"' % name)
            for i, p, r in bad:
                if p:
                    c.execute("UPDATE llm_calls SET prompt=? WHERE id=?", (MARK, i))
                if r:
                    c.execute("UPDATE llm_calls SET reply=? WHERE id=?", (MARK, i))
            for _, sql in trig:
                c.execute(sql)
            c.execute("COMMIT")
            c.execute("VACUUM")
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            left = sum(hit(p) or hit(r) for p, r in c.execute("SELECT prompt, reply FROM llm_calls"))
            n = c.execute("SELECT count(*) FROM sqlite_master WHERE type='trigger' AND tbl_name='llm_calls'").fetchone()[0]
            print("  blanked", len(bad), "left", left, "triggers", n, "of", len(trig))
        c.close()
print("U1 stores scanned: %d; rows with a holder value: %d%s" % (scanned, hits, "" if apply else " (dry run)"))

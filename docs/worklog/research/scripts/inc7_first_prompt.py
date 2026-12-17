"""What the first wording of the "AI redoes everything" prompt gave, as aggregates in cashflow/engines/engine_first_prompt.json.

  python3 docs/worklog/research/scripts/inc7_first_prompt.py            # no model call: only replays stored replies

The wording is read from the commit that used it. Its replies were set aside in runs/engines as "superseded" files when the
prompt changed. Each is replayed only if its stored hash matches that wording and the rows sent, so a reply to anything
else cannot pass as one of these. The measuring code is today's, unchanged: engines.entry().
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, ROOT)

from cashflow import paths  # noqa: E402
from cashflow.engines import compare

COMMIT = "3c6a6de"  # the last commit with the first wording
OUT = os.path.join(ROOT, "cashflow", "engines", "engine_first_prompt.json")


def first_wording() -> str:
    source = subprocess.run(
        ["git", "-C", ROOT, "show", COMMIT + ":prototype/engines.py"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "REGENERATE":
            text = ast.get_source_segment(source, node.value)
            assert text is not None
            return str(eval(text, {"MEANING": compare.MEANING}))  # noqa: S307  our own commit: strings added together
    raise SystemExit("the commit has no such prompt")


def replies(source: str, out: str) -> int:
    """Copies the replies set aside back under the name each had. The original folder is only read."""
    n = 0
    os.makedirs(os.path.join(out, "u1", "regenerate"))
    for name in sorted(os.listdir(os.path.join(source, "u1", "regenerate"))):
        if ".superseded-" in name:
            was = re.sub(r"\.superseded-[0-9a-f]+", "", name)
            shutil.copy(
                os.path.join(source, "u1", "regenerate", name),
                os.path.join(out, "u1", "regenerate", was),
            )
            n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--engine-runs", default=os.path.join(paths.HERE.outputs, "engines"))
    ap.add_argument("--data-root", default=os.path.join(ROOT, "data", "openfinance"))
    ap.add_argument("--write", default=OUT)
    a = ap.parse_args()
    compare.REGENERATE = first_wording()
    cuts: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as tmp:
        found = replies(a.engine_runs, os.path.join(tmp, "out"))
        stores = shutil.copytree(os.path.join(a.engine_runs, "stores"), os.path.join(tmp, "stores"))
        ctx = compare.context(
            argparse.Namespace(
                export_dir=None,
                data_root=a.data_root,
                store=None,
                stores=stores,
                out=os.path.join(tmp, "out"),
                tier=None,
                first=compare.FIRST,
            ),
            1,
        )
        for cut in compare.CUTS:
            cuts[cut], _ = compare.entry(ctx, "regenerate", cut, None)
            if cuts[cut].get("reason", "").startswith("no complete analysis"):
                cuts[cut]["status"] = "no complete analysis"  # asked and paid for, unlike "not run"
    data = {
        "about": {
            "command": "python3 docs/worklog/research/scripts/inc7_first_prompt.py",
            "commit": COMMIT,
            "user": "U1",
            "stored_replies": found,
            "ground_truth": "none: no figure here is an accuracy",
        },
        "prompt": compare.REGENERATE,
        "cuts": cuts,
    }
    with open(a.write, "w", encoding="utf-8") as f:
        for cut in data["cuts"].values():
            cut.pop("shown", None)  # the page compares the two wordings on counts, not on the sentences
        f.write(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    for cut, e in cuts.items():
        print(
            cut,
            e["status"],
            e.get("reason") or e["ledger"]["category_months_equal_to_their_rows"],
            [r["outcome"] for r in e.get("corrections", {}).get("requests", [])],
        )


if __name__ == "__main__":
    main()

"""Shared by the test files: where the synthetic export lives, and how to run the command line quietly."""

import contextlib
import hashlib
import io
import os

from cashflow import cli as run

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # the repository
FIX = os.path.join(ROOT, "tests", "fixtures")


def quiet_main(argv):
    """run.main with its printout captured: (exit code, text)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = run.main(argv)
    return rc, out.getvalue()


def files(root):
    out = {}
    for d, _, names in os.walk(root):
        for n in names:
            with open(os.path.join(d, n), "rb") as f:
                out[os.path.relpath(os.path.join(d, n), root)] = hashlib.sha256(
                    f.read()
                ).hexdigest()
    return out

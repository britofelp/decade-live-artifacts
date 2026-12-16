"""Shared by the test files: where the synthetic export lives, and how to run the command line quietly."""
import contextlib
import io
import os

from cashflow import cli as run

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def quiet_main(argv):
    """run.main with its printout captured: (exit code, text)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        rc = run.main(argv)
    return rc, out.getvalue()

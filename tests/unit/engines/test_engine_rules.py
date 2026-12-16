"""The engines' rules: what is withheld, what the sandbox refuses, and the committed results."""

from __future__ import annotations

import pytest

from cashflow.engines import engines as en
from cashflow.engines import sandbox


def test_a_sentence_with_a_possible_name_is_withheld():
    assert "withheld" in en.sentence("uma finalidade clara", set())
    assert en.sentence("os gastos subiram", set()) == "os gastos subiram"


def refused(body, head=""):
    with pytest.raises(sandbox.Refused):
        sandbox.run("%s\ndef analyse(rows):\n    %s\n" % (head, body), [])


@pytest.mark.parametrize(
    "head",
    [
        "import os",
        "import sys",
        "import subprocess",
        "from os import path",
        "import socket",
        "import builtins",
        "from re import sre_compile",
        "import collections.abc",
        "from . import x",
        "from re import *",
    ],
)
def test_imports(head):
    refused("return 1", head)


@pytest.mark.parametrize(
    "body",
    [
        "return ().__class__",
        "return rows.__class__.__mro__",
        "return re.enum.sys",
        "return '{0.__class__}'.format(rows)",
        "return __builtins__",
        "return __import__('os')",
        "return (x for x in rows).gi_frame",
        "return analyse.__globals__",
        "return f'{rows.__class__}'",
        "rows.append = 1",
        "global x",
    ],
)
def test_attributes_dunders_and_formats(body):
    refused(body, "import re")


@pytest.mark.parametrize("head", ["class A: pass", "@__import__\ndef f(): pass"])
def test_classes_and_decorators(head):
    refused("return 1", head)


@pytest.mark.parametrize("cut", en.CUTS)
@pytest.mark.parametrize("user", ["U1", "U2", "U3"])
@pytest.mark.parametrize("engine", en.ENGINES)
def test_schema(engine, user, cut):
    """As the page will read it."""
    e = en.load()["engines"][engine][user][cut]
    assert e["status"] in ("measured", "not run", "no complete analysis")
    if e["status"] != "measured":
        assert e["reason"]
        return
    for k in ("shown", "unknown", "ledger", "cost", "same_input_twice", "corrections"):
        assert k in e
    assert cut[:7] in set(e["shown"]["monthly"])
    for r in e["corrections"]["requests"]:
        assert r["outcome"] in ("absorbed", "partly", "refused", "accepted but wrong", "not run")


def test_results_of_another_ledger_are_named_and_not_replaced_by_accident():
    assert "before the overdraft fix" in en.load()["about"]["ledger"]
    with pytest.raises(SystemExit, match="another ledger"):
        en.main(["--collect"])

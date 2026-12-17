"""Every module is loaded under one name. privacy.HOLDER, the holder's names, lives in its module: a second copy would be
empty, and names would go out unmasked."""

import pkgutil
import subprocess
import sys

import cashflow
from tests.helpers.builders import ROOT


def modules():
    return [
        m.name
        for m in pkgutil.walk_packages(cashflow.__path__, "cashflow.")
        if not m.name.endswith("__main__")
    ]


def test_no_module_is_loaded_under_two_names():
    names = modules()
    assert "cashflow.decide.privacy" in names and len(names) > 35
    bare = sorted(
        {n.rsplit(".", 1)[1] for n in names} - {"chat", "engines"}
    )  # chat and engines are packages too
    script = (
        "import importlib, sys\nfor n in %r: importlib.import_module(n)\nprint([b for b in %r if b in sys.modules])"
        % (names, bare)
    )
    run = subprocess.run(  # noqa: S603 - our own modules
        [sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True, timeout=60
    )
    assert (run.returncode, run.stdout.strip()) == (0, "[]"), run.stderr


def test_each_module_can_be_the_first_one_loaded():
    """Some import each other, so the order matters."""
    for name in modules():
        run = subprocess.run(  # noqa: S603 - our own modules
            [sys.executable, "-c", "import " + name],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert run.returncode == 0, name + "\n" + run.stderr

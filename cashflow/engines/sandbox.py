"""Runs one Python function written by a model, isolated (engine `ai_code`). Stdlib only.

Four layers, each enough for the common escapes:
1. check(): an allowlist over the syntax tree. Only listed node types, imports and attribute names
   pass; no name starting with "__". An unlisted attribute is refused wherever it stands, so there
   is no path from a value to its class.
2. The child has no real builtins or modules: a fixed dict of builtins, and an __import__ that hands
   out copies holding only the listed functions. No open, eval, getattr, type, clock or random.
3. A separate `python3 -I` process, empty environment, empty working directory, data on stdin, CPU
and file-size limits. 4. The parent kills it on wall time or resident memory. macOS does not enforce
   an address-space limit, so memory is polled: a burst can pass the limit for some tens of
   milliseconds before the kill.
Not a kernel sandbox: a bug in CPython itself is outside what this stops.
"""

from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence

from cashflow.util import Json

_MODULES = {
    "re": "compile match search fullmatch sub split findall finditer I IGNORECASE",
    "datetime": "date datetime timedelta",
    "collections": "defaultdict Counter OrderedDict",
    "math": "floor ceil fabs sqrt",
    "statistics": "mean median",
    "calendar": "monthrange",
}
MODULES = {k: v.split() for k, v in _MODULES.items()}
BUILTINS = (
    "abs all any bool dict divmod enumerate filter float frozenset int isinstance iter len list "
    "map max min next range repr reversed round set sorted str sum tuple zip Exception ValueError "
    "KeyError TypeError IndexError "
    "ZeroDivisionError AttributeError StopIteration True False None"
).split()
ATTRS = set(
    """
lower upper strip lstrip rstrip split rsplit splitlines partition rpartition startswith endswith
replace join find rfind count index isdigit isalpha isalnum isnumeric isspace casefold title
capitalize zfill ljust rjust center get items keys values setdefault update pop popitem append
extend insert sort reverse remove clear copy add discard union intersection difference
symmetric_difference issubset issuperset isdisjoint most_common elements group groups groupdict
start end span year month day weekday isoweekday isoformat fromisoformat strftime strptime date days
total_seconds
""".split()
) | {a for names in MODULES.values() for a in names}
NODES = set(
    """
Module FunctionDef arguments arg Return Delete Assign AugAssign AnnAssign For While If Raise Try
ExceptHandler Assert Import ImportFrom alias Expr Pass Break Continue Nonlocal BoolOp NamedExpr
BinOp UnaryOp Lambda IfExp Dict Set ListComp SetComp DictComp GeneratorExp comprehension Yield
Compare Call keyword FormattedValue JoinedStr Constant Attribute Subscript Starred Name List Tuple
Slice Index ExtSlice Load Store Del And Or Add Sub Mult Div Mod Pow FloorDiv LShift RShift BitOr
BitXor BitAnd Invert Not UAdd USub Eq NotEq Lt LtE Gt GtE Is IsNot In NotIn
""".split()
)
MAX_CODE, MAX_OUT = 60000, 8 * 1024 * 1024

CHILD = r"""
import json, sys, types, builtins, importlib
try:
    import resource
    cpu, mem, size = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    for lim, val in ((resource.RLIMIT_CPU, cpu), (resource.RLIMIT_FSIZE, size),
                     (resource.RLIMIT_CORE, 0), (resource.RLIMIT_AS, mem * 2)):
        try:
            resource.setrlimit(lim, (val, val))
        except (ValueError, OSError):
            pass
except ImportError:
    pass
job = json.load(sys.stdin)
mods = {m: types.SimpleNamespace(**{n: getattr(importlib.import_module(m), n) for n in names})
        for m, names in job["modules"].items()}
def imp(name, g=None, l=None, fromlist=(), level=0):
    return mods[name]
env = {"__builtins__": dict({n: getattr(builtins, n) for n in job["builtins"]},
                            print=lambda *a, **k: None, __import__=imp)}
try:
    exec(compile(job["code"], "generated", "exec"), env)
    out = {"ok": True, "result": env[job["entry"]](job["data"])}
    text = json.dumps(out, sort_keys=True)
except MemoryError:
    text = json.dumps({"ok": False, "error": "memory"})
except BaseException as e:
    line, tb = None, e.__traceback__
    while tb:
        line = tb.tb_lineno if tb.tb_frame.f_code.co_filename == "generated" else line
        tb = tb.tb_next
    text = json.dumps({"ok": False, "error": "%s at line %s" % (type(e).__name__, line)})
sys.stdout.write(text)
"""


class Refused(Exception):
    """The code did not pass the allowlist; it was never run."""


def check(code: str, entry: str = "analyse") -> None:
    """Raise Refused unless every node, import, name and attribute of the code is on the lists
    above."""
    if len(code) > MAX_CODE:
        raise Refused("code longer than %d characters" % MAX_CODE)
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        raise Refused(
            "does not parse: %s at line %s" % (type(e).__name__, getattr(e, "lineno", None))
        ) from e
    for n in ast.walk(tree):
        where = "line %s" % getattr(n, "lineno", "?")
        kind = type(n).__name__
        if kind not in NODES:
            raise Refused("%s is not allowed (%s)" % (kind, where))
        if isinstance(n, ast.Import):
            bad = [a.name for a in n.names if a.name not in MODULES]
        elif isinstance(n, ast.ImportFrom):
            known = MODULES.get(n.module or "", ())
            bad = [a.name for a in n.names if n.level or a.name not in known]
        else:
            bad = []
        if bad:
            raise Refused("import of %s is not allowed (%s)" % (", ".join(bad)[:80], where))
        if isinstance(n, ast.Attribute) and (
            n.attr not in ATTRS or not isinstance(n.ctx, ast.Load)
        ):
            raise Refused("attribute .%s is not allowed (%s)" % (n.attr[:40], where))
        names = [getattr(n, f, None) for f in ("id", "name", "asname", "arg")]
        if any(isinstance(x, str) and x.startswith("__") for x in names):
            raise Refused("names starting with __ are not allowed (%s)" % where)
    if not any(isinstance(n, ast.FunctionDef) and n.name == entry for n in tree.body):
        raise Refused("no function %s(rows) at the top level" % entry)


def _rss_mb(pid: int) -> int:
    try:
        out = subprocess.run(  # noqa: S603 - fixed command and a process id, no shell
            ["ps", "-o", "rss=", "-p", str(pid)],  # noqa: S607 - ps from the person's own path
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ).stdout
        return int(out.strip() or 0) // 1024
    except (OSError, ValueError):
        return 0


def run(
    code: str, data: Sequence[Json], entry: str = "analyse", seconds: int = 20, memory_mb: int = 512
) -> tuple[Json | list[bool | int] | None, str | None]:
    """check(), then entry(data) in the child. -> (result, None) or (None, reason). Refused is
    raised, not returned."""
    check(code, entry)
    with tempfile.TemporaryDirectory(prefix="decade-code-") as d:
        fin, fout = os.path.join(d, "in"), os.path.join(d, "out")
        with open(fin, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "code": code,
                    "data": data,
                    "entry": entry,
                    "modules": MODULES,
                    "builtins": BUILTINS,
                },
                f,
            )
        with open(fin, encoding="utf-8") as i, open(fout, "wb") as o:
            # already open: the child reads it from stdin and finds an empty directory
            os.remove(fin)
            p = subprocess.Popen(  # noqa: S603 - this Python, on code that passed check()
                [
                    sys.executable,
                    "-I",
                    "-c",
                    CHILD,
                    str(seconds),
                    str(memory_mb * 1024 * 1024),
                    str(MAX_OUT),
                ],
                stdin=i,
                stdout=o,
                stderr=subprocess.DEVNULL,
                cwd=d,
                env={},
            )
        end, why = time.monotonic() + seconds, None
        while p.poll() is None and not why:
            time.sleep(0.02)
            why = (
                "time limit of %d s" % seconds
                if time.monotonic() > end
                else "memory limit of %d MB" % memory_mb
                if _rss_mb(p.pid) > memory_mb
                else None
            )
        if why:
            p.kill()
            p.wait()
            return None, why
        with open(fout, encoding="utf-8") as f:
            text = f.read()
    try:
        out = json.loads(text)
    except ValueError:
        return None, "killed or no output (exit code %s)" % p.returncode
    return (out["result"], None) if out.get("ok") else (None, out.get("error", "failed"))

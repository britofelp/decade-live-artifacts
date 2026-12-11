"""Q-008 helpers: loading, integer-cents parsing, dates, tolerance, one-to-one matching, formatting.

Stdlib only (Python 3.9). Imported by q008_measures.py via its file path (the runner uses `python3 -I`,
which keeps the script directory off sys.path). Never opens customer_data.json.
"""
import datetime
import itertools
import json
import os
from bisect import bisect_left, bisect_right
from decimal import Decimal, ROUND_HALF_UP

FILES = ("accounts", "credit_cards", "credit_operations", "exchanges")  # customer_data is never read


# ---------------------------------------------------------------- loading
def find_users(root):
    """Return [(label, dir)] for openfinance-1/2/3 -> U1/U2/U3. Walks with os.listdir (paths hold ':')."""
    out = []
    for i in (1, 2, 3):
        d = os.path.join(root, "openfinance-%d" % i, "connection_raw_snapshot")
        cur = d
        for _ in range(3):  # connection type dir / uuid / uuid
            subs = sorted(x for x in os.listdir(cur) if os.path.isdir(os.path.join(cur, x)))
            if len(subs) != 1:
                raise SystemExit("expected exactly one subdirectory under a user export")
            cur = os.path.join(cur, subs[0])
        out.append(("U%d" % i, cur))
    return out


def load(base, name):
    if name not in FILES:
        raise ValueError("refusing to load %s" % name)
    with open(os.path.join(base, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- parsing
def cents(s):
    """Decimal string -> (int cents rounded half away from zero, exact flag). None -> (None, True)."""
    if s is None:
        return None, True
    d = Decimal(str(s).strip())
    q = (d * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)  # ROUND_HALF_UP is away from zero
    return int(q), (q == d * 100)


def amt(obj):
    """{'amount': str, 'currency': str} -> (cents, currency); missing -> (None, None)."""
    if not obj or obj.get("amount") is None:
        return None, None
    return cents(obj["amount"])[0], obj.get("currency")


def day(s):
    """Calendar date ordinal (int) from an ISO string; 0001-01-01 and None -> None."""
    if not s:
        return None
    d = datetime.date.fromisoformat(s[:10])
    if d.year == 1:
        return None
    return d.toordinal()


def iso(o):
    return "-" if o is None else datetime.date.fromordinal(o).isoformat()


def month(o):
    d = datetime.date.fromordinal(o)
    return d.year * 12 + d.month


# ---------------------------------------------------------------- tolerance
TOLS = ("exact", "1c", "1pct", "R1")


def tol_ok(x, y, tol):
    d = abs(x - y)
    if tol == "exact":
        return d == 0
    if tol == "1c":
        return d <= 1
    if tol == "R1":
        return d <= 100
    m = max(abs(x), abs(y))
    if tol == "1pct":
        return d * 100 <= m
    if tol == "5pct":
        return d * 20 <= m
    raise ValueError(tol)


# ---------------------------------------------------------------- candidate search
class DayIndex:
    """Nodes sorted by day ordinal for range lookups. nodes: list of dicts with 'day' and 'key'."""

    def __init__(self, nodes, shift=0):
        ns = sorted((n for n in nodes if n["day"] is not None), key=lambda n: (n["day"], n["key"]))
        self.nodes = ns
        self.shift = shift
        self.days = [n["day"] + shift for n in ns]

    def range(self, lo, hi):
        return self.nodes[bisect_left(self.days, lo):bisect_right(self.days, hi)], self.shift


def edges_by_window(targets, index, lo_off, hi_off, tol, tday="day", cval="c", same=None):
    """Edges (score, src_key, tgt_key) for each target t and indexed node s with
    day(s)+shift in [t[tday]+lo_off, t[tday]+hi_off], tol_ok(s.c, t.c). score = (|dc|, |dd|, s.key, t.key)."""
    out = []
    for t in targets:
        td = t.get(tday)
        if td is None or t.get(cval) is None:
            continue
        cand, sh = index.range(td + lo_off, td + hi_off)
        for s in cand:
            if same is not None and not same(s, t):
                continue
            if tol_ok(s["c"], t[cval], tol):
                out.append(((abs(s["c"] - t[cval]), abs(s["day"] + sh - td), s["key"], t["key"]), s["key"], t["key"]))
    return out


# ---------------------------------------------------------------- matching
def one_to_one(edges):
    """Iterated mutual-best matching. With a strict total order on edge scores this equals greedy-by-score,
    which is how it is computed. Returns dict with pairs, degree maps and ambiguity counts."""
    deg_l, deg_r = {}, {}
    for _, l, r in edges:
        deg_l[l] = deg_l.get(l, 0) + 1
        deg_r[r] = deg_r.get(r, 0) + 1
    used_l, used_r, pairs = set(), set(), []
    for sc, l, r in sorted(edges):
        if l in used_l or r in used_r:
            continue
        used_l.add(l)
        used_r.add(r)
        pairs.append((l, r, sc))
    return {"pairs": pairs, "deg_l": deg_l, "deg_r": deg_r, "used_l": used_l, "used_r": used_r}


def ambiguity(m):
    """Per side: ambiguous_initial (deg>1), resolved (ambiguous and matched), contested (deg>=1, unmatched),
    degree histogram 1,2,3,4+."""
    out = {}
    for side, deg, used in (("L", m["deg_l"], m["used_l"]), ("R", m["deg_r"], m["used_r"])):
        h = {"1": 0, "2": 0, "3": 0, "4+": 0}
        amb = res = con = 0
        for k, d in deg.items():
            h["4+" if d >= 4 else str(d)] += 1
            if d > 1:
                amb += 1
                if k in used:
                    res += 1
            if k not in used:
                con += 1
        out[side] = {"amb": amb, "resolved": res, "contested": con, "hist": h}
    return out


def many_to_one(singles, pool, window_ok, tol, kmax=3):
    """Greedy subset-sum on leftovers: each single (sorted by key) takes the first combination of 2..kmax
    unused pool nodes (sorted by key) within its window whose cents sum is within tol. Not exhaustive."""
    used = set()
    res = []
    for s in sorted(singles, key=lambda n: n["key"]):
        cand = [p for p in sorted(pool, key=lambda n: n["key"]) if p["key"] not in used and window_ok(s, p)]
        if len(cand) > 60:  # bound the search; recorded as a limit in the header
            cand = sorted(cand, key=lambda p: (abs(p["day"] - s["day"]) if p["day"] is not None else 10 ** 6, p["key"]))[:60]
            cand.sort(key=lambda n: n["key"])
        done = False
        for k in range(2, kmax + 1):
            for combo in itertools.combinations(cand, k):
                if tol_ok(sum(p["c"] for p in combo), s["c"], tol):
                    for p in combo:
                        used.add(p["key"])
                    res.append((s, combo))
                    done = True
                    break
            if done:
                break
    return res


class UF:
    def __init__(self):
        self.p = {}

    def add(self, x):
        self.p.setdefault(x, x)

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.add(a)
        self.add(b)
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if rb < ra:
                ra, rb = rb, ra
            self.p[rb] = ra


# ---------------------------------------------------------------- formatting
def pct(n, d):
    if not d:
        return "n/a"
    neg = (n < 0) != (d < 0)
    n, d = abs(n), abs(d)
    q = (n * 20000 + d) // (2 * d)  # basis points, half up
    return "%s%d.%02d%%" % ("-" if neg and q else "", q // 100, q % 100)


def brl(c):
    if c is None:
        return "-"
    s = "-" if c < 0 else ""
    c = abs(c)
    return "%s%d.%02d" % (s, c // 100, c % 100)


def median(vals):
    v = sorted(vals)
    return v[(len(v) - 1) // 2] if v else None


def table(header, rows):
    out = ["| " + " | ".join(str(h) for h in header) + " |", "|" + "---|" * len(header)]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return out


def hist_str(d):
    return ", ".join("%s:%s" % (k, d[k]) for k in sorted(d, key=str))

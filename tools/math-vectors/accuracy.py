"""Independent accuracy check of the fdlibm 5.3 reference (CharacterScript.md §11.4: "accuracy better than one ulp").

Every result is compared with the exact value computed with Python's `decimal` module at 90 significant digits (sin, cos and atan by
their Taylor series after exact argument reduction with a 110-digit pi; log, exp and pow with decimal's correctly rounded ln/exp).
The error is reported in units in the last place of the exact value (ulp: 2^(floor(log2|v|) - 52), at least 2^-1074).

Usage (Python 3.8+, no packages):
    python -I tools/math-vectors/accuracy.py vectors/MathVectors.json            every vector of the file
    python -I tools/math-vectors/accuracy.py --near-multiples --cache DIR         the nearest doubles to all k*pi/2 <= 500,000
                                                                                   (evaluated by the generate.py harness)
"""
import argparse, json, math, os, struct, sys
from decimal import Decimal as D, getcontext, localcontext

getcontext().prec = 90
getcontext().Emin, getcontext().Emax = -999999, 999999

def compute_pi(prec):
    with localcontext() as ctx:
        ctx.prec = prec + 5
        lasts, t, s, n, na, d, da = 0, D(3), 3, 1, 0, 0, 24
        while s != lasts:
            lasts = s; n, na = n + na, na + 8; d, da = d + da, da + 32; t = (t * n) / d; s += t
    return +s
PI = compute_pi(110)
PIO2 = PI / 2

def flt(b): return struct.unpack("<d", struct.pack("<Q", b))[0]

def sin_cos_small(r):
    """(sin r, cos r) for |r| <= pi/4 by Taylor series."""
    r2, term, s, i = r * r, r, r, 1
    while True:
        term = -term * r2 / ((i + 1) * (i + 2)); i += 2
        if term == 0 or abs(term) < abs(s) * D(10) ** -95: break
        s += term
    term, c, i = D(1), D(1), 0
    while True:
        term = -term * r2 / ((i + 1) * (i + 2)); i += 2
        if abs(term) < D(10) ** -95: break
        c += term
    return s, c

def sin_cos(x):
    x = D(x)
    with localcontext() as ctx:
        ctx.prec = 110
        k = int((x / PIO2).to_integral_value())
        r = x - k * PIO2
    s, c = sin_cos_small(r)
    return [(s, c), (c, -s), (-s, -c), (-c, s)][k % 4]

def atan(x):
    x = D(x)
    if x == 0: return x
    if abs(x) > 1: return (PIO2 if x > 0 else -PIO2) - atan(1 / x)
    for _ in range(3): x = x / (1 + (1 + x * x).sqrt())        # atan(x) = 2 atan(x / (1 + sqrt(1 + x^2)))
    x2, term, s, n = x * x, x, x, 1
    while True:
        term = -term * x2; n += 2
        t = term / n
        if abs(t) < D(10) ** -95: break
        s += t
    return 8 * s

def big_exp(t):
    """e^t; arguments far outside the binary64 range give a value beyond the overflow limit or 0 (the exact value rounds to 0)."""
    if t > 720: return LIMIT * 2
    if t < -760: return D(0)
    return t.exp()

def exact(fn, x, y=None):
    if fn == "sin": return sin_cos(x)[0]
    if fn == "cos": return sin_cos(x)[1]
    if fn == "tan":
        s, c = sin_cos(x); return s / c
    if fn == "atan": return atan(x)
    if fn == "log": return D(x).ln()
    if fn == "exp": return big_exp(D(x))
    if fn == "pow":
        if y == 0: return D(1)
        if x == 0: return None
        sign = 1
        if x < 0:
            if y != int(y): return None
            sign = -1 if int(y) % 2 else 1
        with localcontext() as ctx:
            ctx.prec = 120
            return sign * big_exp(D(y) * D(abs(x)).ln())
    raise ValueError(fn)

LIMIT = D(2) ** 1024 - D(2) ** 970     # values from here on round to infinity
def ulp_error(r, v):
    """Error of the double r against the exact v in ulps of v (inf when r is infinite but v is not beyond the overflow limit)."""
    if math.isinf(r): return 0.0 if abs(v) >= LIMIT and (r > 0) == (v > 0) else float("inf")
    if v == 0: return 0.0 if r == 0 else float("inf")
    av = abs(v)
    e = math.frexp(float(av))[1] - 1 if av > D(2) ** -1022 else -1022
    while D(2) ** e > av: e -= 1
    while D(2) ** (e + 1) <= av: e += 1
    ulp = D(2) ** max(e - 52, -1074)
    return float(abs(D(r) - v) / ulp)

class Stats:
    def __init__(self): self.n, self.max, self.arg, self.over_half, self.over_one = 0, 0.0, None, 0, 0
    def add(self, err, arg):
        self.n += 1
        if err > self.max: self.max, self.arg = err, arg
        if err > 0.5: self.over_half += 1
        if err >= 1.0: self.over_one += 1
    def line(self, fn):
        return "%-5s %8d results: max error %.4f ulp at %s; %d not correctly rounded; %d with error >= 1 ulp" % (
            fn, self.n, self.max, self.arg, self.over_half, self.over_one)

def check_file(path):
    with open(path, encoding="utf-8") as f: v = json.load(f)
    worst = 0.0
    for fn, vs in v["functions"].items():
        st = Stats()
        for s in vs:
            p = [flt(int(h, 16)) for h in s.split()]
            x, y, r = (p[0], p[1], p[2]) if fn == "pow" else (p[0], None, p[1])
            ex = exact(fn, x, y)
            if ex is None: continue
            st.add(ulp_error(r, ex), s)
        print(st.line(fn)); worst = max(worst, st.max)
    return worst

def check_near_multiples(cache):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import generate as g
    exe = g.build(cache)
    mult = g.multiples_of_pio2(318309)
    xs = [x for _, x, _ in mult]
    res = {fn: g.evaluate(exe, [(fn, x) for x in xs]) for fn in ("sin", "cos", "tan")}
    worst = 0.0
    st = {fn: Stats() for fn in res}
    for i, x in enumerate(xs):
        s, c = sin_cos(x)
        for fn, v in (("sin", s), ("cos", c), ("tan", s / c)):
            st[fn].add(ulp_error(res[fn][i], v), "%r" % x)
    for fn in st: print(st[fn].line(fn)); worst = max(worst, st[fn].max)
    return worst

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("vectors", nargs="?")
    ap.add_argument("--near-multiples", action="store_true")
    ap.add_argument("--cache")
    a = ap.parse_args()
    worst = check_near_multiples(a.cache) if a.near_multiples else check_file(a.vectors)
    print("worst error %.4f ulp: %s" % (worst, "below 1 ulp" if worst < 1 else "NOT below 1 ulp"))
    sys.exit(0 if worst < 1 else 1)

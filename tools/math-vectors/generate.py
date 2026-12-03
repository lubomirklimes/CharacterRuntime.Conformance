"""Reference generator for vectors/MathVectors.json (CharacterScript.md §11.4, decision D-14: fdlibm 5.3, bit for bit).

The vectors are produced by the ORIGINAL fdlibm 5.3 C sources from netlib, pinned by SHA-256 below, downloaded into a cache
directory (never committed) and compiled with the host C compiler without contraction or fast-math into harness.c. Inputs are
deterministic (fixed lists plus a SplitMix64 stream), so re-running gives byte-identical output.

Usage (Python 3.8+, a C compiler `cc` on a little-endian host; no packages):
    python -I tools/math-vectors/generate.py --cache DIR                       print the vectors (JSON) to stdout
    python -I tools/math-vectors/generate.py --cache DIR --check vectors/MathVectors.json
    python -I tools/math-vectors/generate.py --cache DIR --claims             verify the numerical claims of CharacterScript.md §6.4/§11.4
"""
import argparse, decimal, fractions, hashlib, json, os, struct, subprocess, sys, urllib.request

BASE_URL = "https://netlib.org/fdlibm/"
# fdlibm 5.3 (netlib "readme": "Announcing FDLIBM Version 5.3"). k_rem_pio2.c is intentionally absent: harness.c aborts if the
# large-argument reduction is ever reached.
FILES = {
    "readme": "c6f96d4eea94d45a47d5852ac96d3ec55fc1a04cff25d909c4264c7a8c5c11b9",
    "fdlibm.h": "64113c472c2676499288bc35a821b0867916552930bc52c7445d2c50dddf0e71",
    "s_sin.c": "4d5edb75368e4f8e0ac18682d3ae4b6944ba06801637cf0df6f378d6211f4c81",
    "s_cos.c": "bdcbea3c83b2d4aa521b9a5341f3e58b8cb9c8d326fcc4abb715f3704cf17799",
    "s_tan.c": "f86caed50cf19150e0be229469785ce937d8d9b37046541408bce146180ba685",
    "k_sin.c": "75d391f3c124806ce14893cd038ae5dd10663e40430ffa174d5fddcb33012167",
    "k_cos.c": "841086c75288f3f9fef03bae2a9dc24e99c3cdb2035e170c69452013a7b5befc",
    "k_tan.c": "9dfd4c84f7930da3184a6c425ce7901979c84088cf231c33a7edefc3e0f487c0",
    "e_rem_pio2.c": "3a08dd4a38f9f9fc9478a33ca05cb81a6566f1010ab14412e97cae091bede16b",
    "s_atan.c": "8583c253aed6318dee2a48135e3f3b1328d838a390372a69414ac41eb5ce5ce1",
    "e_log.c": "a2b1bd1b367026a35f36da53425cd618386c3bf69d23ac224a40791aa9855ac9",
    "e_exp.c": "04c96195b7ced914d659b5fd204724c182f091af8631fe42016ad6e27cb302ef",
    "e_pow.c": "763b86baa63eb3518b43f7f3e44e5ed10992b62650f4a45c3a2ea6015e6d5122",
    "e_sqrt.c": "2a6e784d1089eb6351df7e59037de4240d11a5c61967611732f81ad96fe869ce",
    "s_scalbn.c": "9ad1bb374fc2951ec086474c82373b45bccfdecd34d631974dccf8633f40d99e",
    "s_copysign.c": "459c18858c944a4e7062d38ab4dfb596edbe76706d24029c2dac766dcd2be3fd",
    "s_fabs.c": "c6389f3e0472ec0157d648b3e4e80b405038acfaf3e85b961363ea483e3259f1",
}
CFLAGS = ["-O0", "-ffp-contract=off", "-fno-fast-math", "-fno-builtin", "-fno-strict-aliasing", "-w", "-D__LITTLE_ENDIAN",
          "-D_IEEE_LIBM", "-Dsin=fdlibm_sin", "-Dcos=fdlibm_cos", "-Dtan=fdlibm_tan", "-Datan=fdlibm_atan", "-Dfabs=fdlibm_fabs",
          "-Dsqrt=fdlibm_sqrt", "-Dscalbn=fdlibm_scalbn", "-Dcopysign=fdlibm_copysign"]
HERE = os.path.dirname(os.path.abspath(__file__))
TRIG_LIMIT = 500000.0

# ── bit helpers ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
def bits(x): return struct.unpack("<Q", struct.pack("<d", x))[0]
def flt(b): return struct.unpack("<d", struct.pack("<Q", b & 0xFFFFFFFFFFFFFFFF))[0]
def hx(x): return "%016x" % bits(x)
def next_up(x): b = bits(x); return flt(b + 1) if x >= 0 and b != 0x8000000000000000 else (flt(1) if b == 0x8000000000000000 else flt(b - 1))
def next_down(x): return -next_up(-x)
def neighbours(x, n=1):
    out, lo, hi = [x], x, x
    for _ in range(n): lo, hi = next_down(lo), next_up(hi); out += [lo, hi]
    return out
def hiword(h): return flt(h << 32)
# Inputs never depend on the host's libm (Python's math.log and float ** call it): these two are correctly rounded by construction.
def pow10(k): return float(fractions.Fraction(10) ** k)
def ln(x):
    with decimal.localcontext() as ctx: ctx.prec = 60; return float(decimal.Decimal(x).ln())

class SplitMix64:
    def __init__(self, seed): self.s = seed & 0xFFFFFFFFFFFFFFFF
    def next(self):
        self.s = (self.s + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
        return z ^ (z >> 31)
    def unit(self): return (self.next() >> 11) / 9007199254740992.0
    def uniform(self, a, b): return a + (b - a) * self.unit()
    def log_uniform(self, lo, hi):
        """A double with uniformly random bits between the bit patterns of lo and hi (both positive)."""
        return flt(bits(lo) + self.next() % (bits(hi) - bits(lo)))

# ── fdlibm build ────────────────────────────────────────────────────────────────────────────────────────────────────────────
def fetch(cache):
    os.makedirs(cache, exist_ok=True)
    for name, digest in FILES.items():
        path = os.path.join(cache, name)
        if not os.path.exists(path):
            with urllib.request.urlopen(BASE_URL + name) as r, open(path, "wb") as f: f.write(r.read())
        with open(path, "rb") as f: actual = hashlib.sha256(f.read()).hexdigest()
        if actual != digest: sys.exit("%s: SHA-256 %s, expected %s (not the pinned fdlibm 5.3 file)" % (name, actual, digest))
    with open(os.path.join(cache, "readme"), encoding="latin-1") as f:
        if "FDLIBM Version 5.3" not in f.read(): sys.exit("readme does not announce FDLIBM 5.3")

def build(cache):
    if sys.byteorder != "little": sys.exit("the harness is configured for a little-endian host")
    fetch(cache)
    exe = os.path.join(cache, "harness")
    sources = [os.path.join(cache, n) for n in FILES if n.endswith(".c")]
    subprocess.run(["cc"] + CFLAGS + ["-I", cache, "-o", exe, os.path.join(HERE, "harness.c")] + sources, check=True)
    return exe

def evaluate(exe, items):
    """items: list of (fn, x) or (fn, x, y). Returns result doubles."""
    text = "".join(" ".join([it[0]] + [hx(v) for v in it[1:]]) + "\n" for it in items)
    out = subprocess.run([exe, "eval"], input=text.encode(), stdout=subprocess.PIPE, check=True).stdout.decode().split()
    assert len(out) == len(items)
    return [flt(int(h, 16)) for h in out]

# ── π/2 multiples (exact integer arithmetic) ────────────────────────────────────────────────────────────────────────────────
PI_BITS = 400
def pi_fixed(bits_=PI_BITS):
    """floor(pi * 2^bits) (Machin's formula with integer arithmetic and guard bits)."""
    g = bits_ + 32
    def arctan_inv(n):
        total, term, k, n2 = 0, (1 << g) // n, 1, n * n
        while term:
            total += term // k if (k // 2) % 2 == 0 else -(term // k)
            term //= n2; k += 2
        return total
    return (16 * arctan_inv(5) - 4 * arctan_inv(239)) >> 32
PIO2 = pi_fixed() >> 1   # pi/2 * 2^PI_BITS

def nearest_double_to_fixed(v):
    """The double nearest to v * 2^-PI_BITS (v > 0, value in [1, 2^30))."""
    e = v.bit_length() - 1 - PI_BITS          # value in [2^e, 2^(e+1))
    shift = PI_BITS - (52 - e)                # value / ulp = v >> shift
    q, r = divmod(v, 1 << shift)
    if 2 * r > (1 << shift) or (2 * r == (1 << shift) and q & 1): q += 1
    return q * 2.0 ** (e - 52) if q < (1 << 53) else float(q) * 2.0 ** (e - 52)

def multiples_of_pio2(kmax):
    """For k = 1..kmax: (k, nearest double to k*pi/2, |x - k*pi/2| as a float)."""
    out = []
    for k in range(1, kmax + 1):
        v = k * PIO2
        x = nearest_double_to_fixed(v)
        num, den = x.as_integer_ratio()
        dist = abs(num * (1 << PI_BITS) - v * den) / den / 2.0 ** PI_BITS
        out.append((k, x, dist))
    return out

# ── input sets ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def signed(xs): return [s * x for x in xs for s in (1.0, -1.0)]

def trig_inputs():
    rng = SplitMix64(0x5EED_0001)
    xs = [0.0, -0.0, flt(1), flt(0x000FFFFFFFFFFFFF), flt(0x0010000000000000), 1e-300, 2.0 ** -1022]
    for h in (0x3e300000, 0x3e400000, 0x3FD33333, 0x3fe59428, 0x3fe90000, 0x3fe921fb, 0x3fe921fc, 0x4002d97c, 0x4012d97c, 0x401921fb):
        xs += signed(neighbours(hiword(h)))
    xs += signed(neighbours(0.7853981633974483, 2))                     # pi/4
    xs += signed([0.5235987755982988, 1.0471975511965976, 1.0, 2.0, 3.0, 10.0, 100.0, 1000.0, 12345.678, 0.1, 0.3, 0.78125])
    xs += signed(neighbours(TRIG_LIMIT, 2)[0:1] + [next_down(TRIG_LIMIT), next_down(next_down(TRIG_LIMIT))])
    mult = multiples_of_pio2(int(TRIG_LIMIT / (3.141592653589793 / 2)))
    chosen = [m for m in mult if m[0] <= 40]                            # every k <= 40 (n < 32 table path and beyond)
    worst = sorted(mult, key=lambda m: m[2])[:24]                 # the closest approaches to multiples of pi/2
    step = [mult[int(rng.next() % len(mult))] for _ in range(40)]
    for k, x, _ in chosen + worst + step:
        xs += signed(neighbours(x))
    for _ in range(160): xs.append(rng.log_uniform(2.0 ** -30, TRIG_LIMIT) * (1 if rng.next() & 1 else -1))
    for _ in range(80): xs.append(rng.uniform(-TRIG_LIMIT, TRIG_LIMIT))
    for _ in range(80): xs.append(rng.uniform(-8.0, 8.0))
    return dedupe(xs)

def atan_inputs():
    rng = SplitMix64(0x5EED_0002)
    xs = [0.0, -0.0, flt(1), flt(0x000FFFFFFFFFFFFF), 2.0 ** -1022, 1.7976931348623157e308, -1.7976931348623157e308, 1.0, -1.0]
    for h in (0x3e200000, 0x3fdc0000, 0x3fe60000, 0x3ff30000, 0x40038000, 0x44100000):
        xs += signed(neighbours(hiword(h)))
    xs += signed([0.5, 1.5, 2.0, 3.0, 10.0, 1e10, 1e20, 1e300, 0.1, 0.57735026918962573, 1.7320508075688772])
    for _ in range(220): xs.append(rng.log_uniform(2.0 ** -40, 2.0 ** 70) * (1 if rng.next() & 1 else -1))
    for _ in range(80): xs.append(rng.uniform(-4.0, 4.0))
    return dedupe(xs)

def log_inputs():
    rng = SplitMix64(0x5EED_0003)
    xs = [flt(1), flt(2), flt(0x000FFFFFFFFFFFFF), flt(0x0008000000000000), 2.0 ** -1022, 1.7976931348623157e308, 1e-300, 1e300]
    xs += neighbours(1.0, 8)
    xs += [1.0 + k * 2.0 ** -21 for k in range(-4, 5)] + [1.0 - 2.0 ** -20, 1.0 + 2.0 ** -20, next_up(1.0 + 2.0 ** -20)]
    xs += [2.0 ** k for k in range(-1074, 1024, 37)] + [pow10(k) for k in range(-300, 301, 25)]
    xs += neighbours(0.7071067811865476) + neighbours(1.4142135623730951) + neighbours(2.718281828459045) + [10.0, 0.5, 3.0]
    for m in (0x6147a, 0x6b851, 0x95f64):                                # interval switches of the polynomial
        for d in (-1, 0, 1): xs.append(flt(((0x3ff00000 | ((m + d) & 0xfffff)) << 32)))
    for _ in range(200): xs.append(rng.log_uniform(flt(1), 1.7976931348623157e308))
    for _ in range(80): xs.append(rng.uniform(0.5, 2.0))
    for _ in range(40): xs.append(1.0 + rng.uniform(-2.0 ** -18, 2.0 ** -18))
    return dedupe([x for x in xs if x > 0])

def exp_inputs():
    rng = SplitMix64(0x5EED_0004)
    o_thr, u_thr = 7.09782712893383973096e+02, -7.45133219101941108420e+02
    xs = [0.0, -0.0, flt(1), -flt(1), 1.0, -1.0, 0.5, 2.0, 10.0, -10.0, 100.0, -100.0, 700.0, -700.0, 1000.0, -1000.0,
          1.7976931348623157e308, -1.7976931348623157e308, 0.6931471805599453, 2.302585092994046]
    xs += neighbours(o_thr, 3) + neighbours(u_thr, 3)
    for h in (0x3e300000, 0x3fd62e42, 0x3FF0A2B2, 0x40862E42):
        xs += signed(neighbours(hiword(h)))
    xs += [-708.3964185322641 + d for d in (-0.5, -0.01, 0.0, 0.01, 0.5)] + [-708.0, -709.0, -720.0, -740.0, -744.0, -745.0, -745.1]
    for _ in range(160): xs.append(rng.uniform(-750.0, 712.0))
    for _ in range(80): xs.append(rng.uniform(-2.0, 2.0))
    for _ in range(60): xs.append(rng.log_uniform(2.0 ** -40, 1.0) * (1 if rng.next() & 1 else -1))
    return dedupe(xs)

def pow_inputs():
    rng = SplitMix64(0x5EED_0005)
    p = []
    for x in (2.0, -2.0, 0.5, 3.0, -3.0, 10.0, 1e-300, 1e300, 0.0, -0.0, 1.0, -1.0, flt(1)):
        for y in (0.0, -0.0, 1.0, -1.0, 2.0, 0.5, 3.0, -3.0): p.append((x, y))
    p += [(2.0, 10.0), (10.0, 15.0), (3.0, 33.0), (7.0, 18.0), (-3.0, 33.0), (-7.0, 17.0), (5.0, 22.0), (2.0, 52.0), (2.0, 53.0)]
    p += [(10.0, float(k)) for k in range(-25, 26)] + [(2.0, float(k)) for k in (-1074, -1075, -1073, 1023, 1024, -1022, -1023)]
    p += [(-2.0, float(k)) for k in (-1074, -1075, 1023, 1024, 1025)] + [(2.0, -1074.5), (2.0, 1023.99), (2.0, 1023.9999999999999)]
    p += [(float(n ** 3), 1.0 / 3.0) for n in range(1, 30)] + [(float(n * n), 0.5) for n in range(1, 20)]
    p += [(1.1, 2.0), (0.1, 2.0), (1.1, 3.0), (0.1, 3.0), (1.5, 20.0), (-1.5, 21.0), (2.5, -3.0), (-2.5, -3.0)]
    p += [(-1.0000000000000002, 4.5035996273704970e+15), (-0.99999999999999978, 4.5035996273704970e+15)]   # fdlibm 5.3 fixes
    for x in (next_up(1.0), next_down(1.0), 1.0 + 2.0 ** -21, 1.0 - 2.0 ** -21, 1.0 + 2.0 ** -40):
        for y in (2.0 ** 31 + 1, -(2.0 ** 31 + 1), 2.0 ** 40, -(2.0 ** 40), 2.0 ** 63, 2.0 ** 65, -(2.0 ** 65), 1e10, 1e15):
            p.append((x, y))
    for x in (0.5, 2.0, 1.5, 0.9, 1.0000001):
        for y in (2.0 ** 31 + 1, 2.0 ** 65, -(2.0 ** 65), 3e9): p.append((x, y))
    for x in (1e308, 1.7976931348623157e308, 1e-308, flt(1), flt(0x000FFFFFFFFFFFFF), 2.0 ** -1022):
        for y in (0.5, 1.5, 2.0, -0.5, -1.0, 1.0000001, 0.9999999, 1e-5): p.append((x, y))
    for x in (10.0, 2.0, 1.5, 0.5, 0.1, 7.0):                            # results next to the overflow and underflow edges
        for target in (1023.9999, 1024.0, 1024.0001, -1074.0, -1074.9, -1075.0, -1075.1, -1022.0):
            y = target * ln(2.0) / ln(x)
            p += [(x, y), (x, next_up(y)), (x, next_down(y))]
    for b in range(-12, 13): p += [(-3.0, float(b)), (-1.5, float(b)), (-0.1, float(b)), (-123.456, float(b))]
    # negative bases with |y| >= 2^53 (even by the exponent test) or an odd |y| > 2^31, and |y| in (2^31, 2^64] with x < 1, y < 0
    for x in (-2.0, -0.5, -3.0, -1.0000000000000002, -0.9999999999999999):
        for y in (2.0 ** 53, -(2.0 ** 53), 2.0 ** 60, -(2.0 ** 60), 2.0 ** 70): p.append((x, y))
    for x in (-0.5, -1.5, -(1.0 + 2.0 ** -40), -(1.0 - 2.0 ** -40)):
        for y in (2.0 ** 31 + 1, -(2.0 ** 31 + 1), 2.0 ** 40 + 1, -(2.0 ** 40 + 1)): p.append((x, y))
    p += [(0.5, -3e9), (0.9, -(2.0 ** 31 + 1)), (1.5, -3e9), (2.0, -(2.0 ** 31 + 1))]
    for _ in range(330): p.append((rng.log_uniform(2.0 ** -20, 2.0 ** 20), rng.uniform(-50.0, 50.0)))
    for _ in range(200): p.append((rng.uniform(0.0, 10.0), rng.uniform(-10.0, 10.0)))
    for _ in range(120): p.append((-rng.uniform(0.0, 100.0), float(int(rng.uniform(-60.0, 60.0)))))
    for _ in range(80): p.append((rng.log_uniform(flt(1), 1.7976931348623157e308), rng.uniform(-2.0, 2.0)))
    seen, out = set(), []
    for x, y in p:
        if x != x or y != y: continue
        key = (bits(x), bits(y))
        if key not in seen: seen.add(key); out.append((x, y))
    return out

def dedupe(xs):
    seen, out = set(), []
    for x in xs:
        if bits(x) not in seen: seen.add(bits(x)); out.append(x)
    return out

# ── vectors ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def vectors(exe):
    sets = {"sin": trig_inputs(), "cos": trig_inputs(), "tan": trig_inputs(), "atan": atan_inputs(), "log": log_inputs(),
            "exp": exp_inputs()}
    fns = {}
    for fn, xs in sets.items():
        res = evaluate(exe, [(fn, x) for x in xs])
        fns[fn] = ["%s %s" % (hx(x), hx(r)) for x, r in zip(xs, res) if r == r]
    pairs = pow_inputs()
    res = evaluate(exe, [("pow", x, y) for x, y in pairs])
    fns["pow"] = ["%s %s %s" % (hx(x), hx(y), hx(r)) for (x, y), r in zip(pairs, res) if r == r]
    return {
        "format": "characterscript-math-vectors/1",
        "algorithm": "fdlibm 5.3 (netlib) sin, cos, tan (medium-range __ieee754_rem_pio2 only), atan, __ieee754_log, __ieee754_exp, "
                     "__ieee754_pow; binary64, round to nearest, no fused multiply-add (CharacterScript.md §11.4, decision D-14)",
        "encoding": "each vector is a string of 16-digit lowercase hexadecimal binary64 bit patterns: \"x result\" (pow: \"x y result\"); "
                    "results may be infinite (overflow) where the language raises an error",
        "sources": {name: FILES[name] for name in FILES},
        "functions": fns,
    }

def dump(v):
    lines = ["{"]
    keys = [k for k in v if k != "functions"]
    for k in keys: lines.append(" %s: %s," % (json.dumps(k), json.dumps(v[k], sort_keys=True)))
    lines.append(' "functions": {')
    fnames = list(v["functions"])
    for i, fn in enumerate(fnames):
        lines.append("  %s: [" % json.dumps(fn))
        vs = v["functions"][fn]
        lines += ["   %s%s" % (json.dumps(s), "," if j + 1 < len(vs) else "") for j, s in enumerate(vs)]
        lines.append("  ]%s" % ("," if i + 1 < len(fnames) else ""))
    lines += [" }", "}"]
    return "\n".join(lines) + "\n"

# ── claims ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────
def claims(exe):
    ok = True
    print("(a) integral powers with a representable exact result are exact:")
    r = subprocess.run([exe, "pow-claims"], stdout=subprocess.PIPE).stdout.decode()
    print("    " + r.strip().replace("\n", "\n    "))
    ok &= "0 not exact" in r

    kmax = int(TRIG_LIMIT / (3.141592653589793 / 2)) + 1
    mult = [m for m in multiples_of_pio2(kmax) if m[1] <= TRIG_LIMIT]
    pts = []
    for _, x, _ in mult: pts += neighbours(x)
    pts += [TRIG_LIMIT, -TRIG_LIMIT]
    rt = evaluate(exe, [("tan", x) for x in pts] + [("tan", -x) for x in pts])
    finite = all(abs(t) < float("inf") for t in rt)
    k, x, d = min(mult, key=lambda m: m[2])
    big = max(abs(t) for t in rt)
    print("(b) Tan never overflows for |x| <= 500,000: %s (%d arguments: the nearest doubles to k*pi/2 for k = 1..%d and their "
          "neighbours, both signs); closest approach k = %d, x = %r, |x - k*pi/2| = %.3e; largest |Tan| = %.6e"
          % ("holds" if finite else "FAILS", len(rt), len(mult), k, x, d, big))
    ok &= finite
    rs = evaluate(exe, [("sin", x) for x in pts] + [("cos", x) for x in pts])
    print("(c) every argument |x| <= 500,000 near every multiple of pi/2 used the medium-range reduction (the large-argument "
          "reduction is not linked and aborts): %d sin/cos/tan evaluations completed" % (len(rt) + len(rs)))

    o_thr = 7.09782712893383973096e+02
    below = [o_thr]
    for _ in range(20000): below.append(next_down(below[-1]))
    ex = evaluate(exe, [("exp", x) for x in below] + [("exp", next_up(o_thr)), ("exp", 7.1e2)])
    fin = all(abs(v) < float("inf") for v in ex[:len(below)])
    over = ex[-2] == float("inf") and ex[-1] == float("inf")
    print("(d) Exp overflow threshold: Exp(x) finite for x <= %r (checked the 20,001 doubles up to it: %s); Exp(%r) = %r; "
          "infinite above: %s" % (o_thr, "finite" if fin else "NOT FINITE", o_thr, ex[0], over))
    ok &= fin and over
    return ok

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True, help="directory for the downloaded fdlibm files and the harness")
    ap.add_argument("--check", help="compare with an existing MathVectors.json")
    ap.add_argument("--claims", action="store_true")
    a = ap.parse_args()
    exe = build(a.cache)
    if a.claims: sys.exit(0 if claims(exe) else 1)
    text = dump(vectors(exe))
    if a.check:
        with open(a.check, encoding="utf-8") as f:
            if f.read() != text: print("MISMATCH"); sys.exit(1)
        print("math vectors identical"); sys.exit(0)
    sys.stdout.write(text)

if __name__ == "__main__":
    main()

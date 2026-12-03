/*
 * Reference harness for vectors/MathVectors.json (CharacterScript.md §11.4, decision D-14).
 *
 * Linked with the ORIGINAL fdlibm 5.3 C sources from netlib (downloaded and verified by SHA-256 by generate.py, never committed),
 * compiled with -O0 -ffp-contract=off -fno-fast-math -fno-builtin and the fdlibm entry points renamed fdlibm_* so the platform libm
 * is never used. __kernel_rem_pio2 (the large-argument reduction) is deliberately NOT linked: the stub below aborts, which proves
 * that every evaluated trigonometric argument took the medium-range path of __ieee754_rem_pio2.
 *
 * Modes
 *   harness eval          stdin: lines "<fn> <x hex16> [<y hex16>]" with fn in sin cos tan atan log exp pow;
 *                         stdout: one line "<result hex16>" per input line.
 *   harness pow-claims    exhaustive check of "integral powers whose exact result is representable are exact" (CharacterScript.md
 *                         §6.4); prints a summary and every counterexample (at most 50 of each kind).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

double fdlibm_sin(double), fdlibm_cos(double), fdlibm_tan(double), fdlibm_atan(double);
double __ieee754_log(double), __ieee754_exp(double), __ieee754_pow(double, double), __ieee754_sqrt(double);

/* fdlibm's sqrt wrapper (w_sqrt.c) in IEEE mode is __ieee754_sqrt, the correctly rounded square root. */
double fdlibm_sqrt(double x) { return __ieee754_sqrt(x); }

int __kernel_rem_pio2(double *x, double *y, int e0, int nx, int prec, const int *ipio2)
{
    (void)x; (void)y; (void)e0; (void)nx; (void)prec; (void)ipio2;
    fprintf(stderr, "large-argument reduction reached: outside the medium-range path\n");
    abort();
}

static double from_hex(const char *s) { uint64_t u = strtoull(s, NULL, 16); double d; memcpy(&d, &u, 8); return d; }
static uint64_t bits(double d) { uint64_t u; memcpy(&u, &d, 8); return u; }

static int eval_mode(void)
{
    char line[256], fn[16], a[32], b[32];
    while (fgets(line, sizeof line, stdin)) {
        int n = sscanf(line, "%15s %31s %31s", fn, a, b);
        if (n < 2) continue;
        double x = from_hex(a), r;
        if (!strcmp(fn, "sin")) r = fdlibm_sin(x);
        else if (!strcmp(fn, "cos")) r = fdlibm_cos(x);
        else if (!strcmp(fn, "tan")) r = fdlibm_tan(x);
        else if (!strcmp(fn, "atan")) r = fdlibm_atan(x);
        else if (!strcmp(fn, "log")) r = __ieee754_log(x);
        else if (!strcmp(fn, "exp")) r = __ieee754_exp(x);
        else if (!strcmp(fn, "pow") && n == 3) r = __ieee754_pow(x, from_hex(b));
        else { fprintf(stderr, "bad line: %s", line); return 2; }
        printf("%016llx\n", (unsigned long long)bits(r));
    }
    return 0;
}

/* Exact value of o^b (o odd, o >= 1) if it is below 2^53, else 0. */
static uint64_t odd_power(uint64_t o, int b)
{
    unsigned __int128 v = 1;
    for (int i = 0; i < b; i++) { v *= o; if (v >= ((unsigned __int128)1 << 53)) return 0; }
    return (uint64_t)v;
}

/* x * 2^e by repeated exact scaling; the callers only use it where every intermediate is exact (no overflow, and no bit is lost
   below the normal range: powers of two, or results that stay normal). */
static double times_pow2(double x, int e)
{
    for (; e > 0; e--) x *= 2.0;
    for (; e < 0; e++) x *= 0.5;
    return x;
}

static long checked, failed;
static void check(double a, double b, double exact, const char *kind)
{
    double r = __ieee754_pow(a, b);
    checked++;
    if (bits(r) != bits(exact)) {
        if (failed < 50) printf("  counterexample (%s): pow(%.17g, %.17g) = %.17g [%016llx], exact %.17g [%016llx]\n", kind, a, b, r,
            (unsigned long long)bits(r), exact, (unsigned long long)bits(exact));
        failed++;
    }
}

static int pow_claims(void)
{
    /* 1. Integer bases |a| <= 2^20, exponents 0..64: every case whose exact result is a finite double. */
    long before = checked;
    for (long a = -(1L << 20); a <= (1L << 20); a++) {
        if (a == 0) continue;
        uint64_t m = (uint64_t)(a < 0 ? -a : a); int t = 0;
        while ((m & 1) == 0) { m >>= 1; t++; }
        for (int b = 0; b <= 64; b++) {
            uint64_t o = odd_power(m, b);
            if (o == 0) break;
            long e = (long)t * b;
            int len = 0; for (uint64_t v = o; v; v >>= 1) len++;
            if (len + e > 1024) break;         /* o * 2^e >= 2^1024: not a finite double (and larger for every later b) */
            double exact = times_pow2((double)o, (int)e);
            if (a < 0 && (b & 1)) exact = -exact;
            check((double)a, (double)b, exact, "integer base");
        }
    }
    printf("integer bases |a| <= 2^20, b = 0..64, representable: %ld cases\n", checked - before);

    /* 2. Powers of two: (+-2^t)^b for every t and b whose exact result is a normal or subnormal double (negative b included). */
    before = checked;
    for (int t = -1074; t <= 1023; t++) {
        double a = times_pow2(1.0, t);
        for (int b = -2200; b <= 2200; b++) {
            long e = (long)t * b;
            if (e < -1074 || e > 1023) continue;
            double exact = times_pow2(1.0, (int)e);
            check(a, (double)b, exact, "power of two");
            check(-a, (double)b, (b & 1) ? -exact : exact, "power of two");
        }
    }
    printf("powers of two (+-2^t)^b with representable result: %ld cases\n", checked - before);

    /* 3. Powers of ten 10^0 .. 10^22 (exactly representable) and (-10)^b. */
    before = checked;
    { double p = 1.0; for (int b = 0; b <= 22; b++) { check(10.0, (double)b, p, "power of ten"); check(-10.0, (double)b, (b & 1) ? -p : p, "power of ten"); p *= 10.0; } }
    printf("powers of ten 10^0..10^22: %ld cases\n", checked - before);

    /* 4. Dyadic non-integer bases o * 2^s (o odd <= 2^12, s = -12..-1) with o^b < 2^53 and the result normal. */
    before = checked;
    for (uint64_t o = 3; o <= 4096; o += 2)
        for (int s = -12; s <= -1; s++)
            for (int b = 2; b <= 64; b++) {
                uint64_t ob = odd_power(o, b);
                if (ob == 0) break;
                double a = times_pow2((double)o, s);
                double exact = times_pow2((double)ob, s * b);
                check(a, (double)b, exact, "dyadic base");
                check(-a, (double)b, (b & 1) ? -exact : exact, "dyadic base");
            }
    printf("dyadic bases o*2^s (o odd <= 4096, s = -12..-1), representable: %ld cases\n", checked - before);

    printf("total %ld cases, %ld not exact\n", checked, failed);
    return failed == 0 ? 0 : 1;
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "eval")) return eval_mode();
    if (argc == 2 && !strcmp(argv[1], "pow-claims")) return pow_claims();
    fprintf(stderr, "usage: harness eval | harness pow-claims\n");
    return 2;
}

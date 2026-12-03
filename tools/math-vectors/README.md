# Mathematical function vectors (CharacterScript D-14)

`vectors/MathVectors.json` holds bit-exact vectors for the CharacterScript functions `Sin`, `Cos`, `Tan`, `Atn`, `Log`, `Exp` and the
general case of `^` (CharacterScript.md §6.4, §11.4): the results of **fdlibm 5.3** evaluated in IEEE binary64 with round to nearest
and no fused multiply-add. Every SDK's port must reproduce every vector bit for bit.

## Files

| File | Purpose |
|---|---|
| `generate.py` | downloads the pinned fdlibm 5.3 files from netlib into a cache directory (never committed), checks their SHA-256 and the version in `readme`, compiles them with `harness.c`, evaluates deterministic inputs and prints the vectors; `--check` compares with the committed file; `--claims` verifies the numerical claims of the specification |
| `harness.c` | the reference harness linked with the original C sources (`-O0 -ffp-contract=off -fno-fast-math -fno-builtin`, entry points renamed so the platform libm is never used). `__kernel_rem_pio2` is a stub that aborts: every trigonometric argument must take the medium-range reduction |
| `accuracy.py` | independent accuracy check with Python's `decimal` module (90 digits; sin, cos and atan by series after exact reduction) |

## Usage

```
python -I tools/math-vectors/generate.py --cache /tmp/fdlibm --check vectors/MathVectors.json
python -I tools/math-vectors/generate.py --cache /tmp/fdlibm --claims
python -I tools/math-vectors/accuracy.py vectors/MathVectors.json
python -I tools/math-vectors/accuracy.py --near-multiples --cache /tmp/fdlibm
```

Requirements: Python 3.8 or later (standard library only), a C compiler `cc` (clang or GCC) and a little-endian host.

## Format

```
{"format": "characterscript-math-vectors/1", "algorithm": …, "encoding": …, "sources": {file: sha256},
 "functions": {"sin": ["<x> <result>", …], "cos": …, "tan": …, "atan": …, "log": …, "exp": …, "pow": ["<x> <y> <result>", …]}}
```

Each value is the 16-digit lowercase hexadecimal bit pattern of a binary64. Inputs cover signed zeros, subnormals, the branch
thresholds of every fdlibm routine, the nearest doubles to k·π/2 (every k ≤ 40, the 24 closest approaches up to 500,000 and a
sample) with their neighbours, `exp` overflow and underflow thresholds, `log` of subnormals and values next to 1, `pow` with
negative bases and integral exponents, non-integral exponents, results next to the overflow and underflow limits, the two cases
fixed in fdlibm 5.3, and deterministic random samples (SplitMix64). Trigonometric arguments satisfy |x| ≤ 500,000; `log` arguments
are positive. Results are never NaN; infinite results (`exp` and `pow` overflow) are where the language raises error 6.

## Pinned sources (netlib `fdlibm`, version 5.3)

| File | SHA-256 |
|---|---|
| readme | c6f96d4eea94d45a47d5852ac96d3ec55fc1a04cff25d909c4264c7a8c5c11b9 |
| fdlibm.h | 64113c472c2676499288bc35a821b0867916552930bc52c7445d2c50dddf0e71 |
| s_sin.c | 4d5edb75368e4f8e0ac18682d3ae4b6944ba06801637cf0df6f378d6211f4c81 |
| s_cos.c | bdcbea3c83b2d4aa521b9a5341f3e58b8cb9c8d326fcc4abb715f3704cf17799 |
| s_tan.c | f86caed50cf19150e0be229469785ce937d8d9b37046541408bce146180ba685 |
| k_sin.c | 75d391f3c124806ce14893cd038ae5dd10663e40430ffa174d5fddcb33012167 |
| k_cos.c | 841086c75288f3f9fef03bae2a9dc24e99c3cdb2035e170c69452013a7b5befc |
| k_tan.c | 9dfd4c84f7930da3184a6c425ce7901979c84088cf231c33a7edefc3e0f487c0 |
| e_rem_pio2.c | 3a08dd4a38f9f9fc9478a33ca05cb81a6566f1010ab14412e97cae091bede16b |
| s_atan.c | 8583c253aed6318dee2a48135e3f3b1328d838a390372a69414ac41eb5ce5ce1 |
| e_log.c | a2b1bd1b367026a35f36da53425cd618386c3bf69d23ac224a40791aa9855ac9 |
| e_exp.c | 04c96195b7ced914d659b5fd204724c182f091af8631fe42016ad6e27cb302ef |
| e_pow.c | 763b86baa63eb3518b43f7f3e44e5ed10992b62650f4a45c3a2ea6015e6d5122 |
| e_sqrt.c | 2a6e784d1089eb6351df7e59037de4240d11a5c61967611732f81ad96fe869ce |
| s_scalbn.c | 9ad1bb374fc2951ec086474c82373b45bccfdecd34d631974dccf8633f40d99e |
| s_copysign.c | 459c18858c944a4e7062d38ab4dfb596edbe76706d24029c2dac766dcd2be3fd |
| s_fabs.c | c6389f3e0472ec0157d648b3e4e80b405038acfaf3e85b961363ea483e3259f1 |

fdlibm is © Sun Microsystems, Inc.: "Permission to use, copy, modify, and distribute this software is freely granted, provided that
this notice is preserved." The sources are not part of this repository; `generate.py` downloads them.

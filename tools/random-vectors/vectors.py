"""Independent reference implementation of the CharacterRuntime generator (xoshiro128** seeded by SplitMix64) and the timing vectors.

Written from the published algorithm descriptions (Vigna, prng.di.unimi.it; Steele/Lea/Flood 2014), not from the C# code.
Usage: python -I tools/random-vectors/vectors.py [--check vectors/RandomVectors.json]   (without --check: prints the vectors as JSON)
"""
import json, sys
M32, M64 = 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF
SEEDS = [0, 1, 7, 42, -1, 123456789, 9223372036854775807, -9223372036854775808]
BOUNDS = [1, 2, 3, 7, 10, 100, 1000, 2147483647]

def splitmix64(state):
    state = (state + 0x9E3779B97F4A7C15) & M64
    z = state
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
    return state, z ^ (z >> 31)

class Xoshiro128ss:
    def __init__(self, seed):
        st = seed & M64
        st, a = splitmix64(st); st, b = splitmix64(st)
        self.s = [a & M32, a >> 32, b & M32, b >> 32]
        if not any(self.s): self.s[0] = 1
    def next(self):
        s = self.s
        rotl = lambda x, k: ((x << k) | (x >> (32 - k))) & M32
        result = (rotl((s[1] * 5) & M32, 7) * 9) & M32
        t = (s[1] << 9) & M32
        s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 11)
        return result
    def next_int(self, bound):
        threshold = (1 << 32) % bound
        while True:
            r = self.next()
            if r >= threshold: return r % bound

def vectors():
    st, out = 0, []
    for _ in range(3): st, z = splitmix64(st); out.append(str(z))
    result = {"splitmix64FromZero": out, "seeds": []}
    for seed in SEEDS:
        g = Xoshiro128ss(seed); state = list(g.s)
        u32 = [g.next() for _ in range(8)]
        g = Xoshiro128ss(seed); pct = [g.next_int(100) for _ in range(16)]
        g = Xoshiro128ss(seed); ints = [[b, g.next_int(b)] for b in BOUNDS]
        result["seeds"].append({"seed": str(seed), "state": state, "nextUInt32": u32, "nextPercent": pct, "nextInt": ints})
    return result

if __name__ == "__main__":
    v = vectors()
    if len(sys.argv) == 3 and sys.argv[1] == "--check":
        with open(sys.argv[2], encoding="utf-8") as f: expected = json.load(f)
        if expected.get("random") != v: print("MISMATCH"); sys.exit(1)
        print("python: random vectors identical"); sys.exit(0)
    print(json.dumps(v, indent=1))

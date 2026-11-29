// Independent JavaScript implementation of the CharacterRuntime generator (xoshiro128** seeded by SplitMix64), as a future TypeScript
// runtime would write it: 32-bit Math.imul arithmetic for xoshiro, BigInt only for seeding. Not derived from the C# code.
// Usage: node tools/random-vectors/vectors.mjs vectors/RandomVectors.json
import { readFileSync } from "node:fs";
const M64 = (1n << 64n) - 1n;
function splitmix64(state) {
  state = (state + 0x9E3779B97F4A7C15n) & M64;
  let z = state;
  z = ((z ^ (z >> 30n)) * 0xBF58476D1CE4E5B9n) & M64;
  z = ((z ^ (z >> 27n)) * 0x94D049BB133111EBn) & M64;
  return [state, z ^ (z >> 31n)];
}
class Xoshiro128ss {
  constructor(seed) {
    let st = BigInt.asUintN(64, BigInt(seed)), a, b;
    [st, a] = splitmix64(st); [st, b] = splitmix64(st);
    this.s = new Uint32Array([Number(a & 0xFFFFFFFFn), Number(a >> 32n), Number(b & 0xFFFFFFFFn), Number(b >> 32n)]);
    if ((this.s[0] | this.s[1] | this.s[2] | this.s[3]) === 0) this.s[0] = 1;
  }
  nextUInt32() {
    const s = this.s, rotl = (x, k) => ((x << k) | (x >>> (32 - k))) >>> 0;
    const result = Math.imul(rotl(Math.imul(s[1], 5) >>> 0, 7), 9) >>> 0;
    const t = (s[1] << 9) >>> 0;
    s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rotl(s[3], 11);
    return result;
  }
  nextInt(bound) {
    const threshold = 4294967296 % bound;
    for (;;) { const r = this.nextUInt32(); if (r >= threshold) return r % bound; }
  }
}
const expected = JSON.parse(readFileSync(process.argv[2], "utf8")).random;
let failures = 0, st = 0n, z;
expected.splitmix64FromZero.forEach(v => { [st, z] = splitmix64(st); if (z.toString() !== v) failures++; });
for (const e of expected.seeds) {
  let g = new Xoshiro128ss(e.seed);
  if (Array.from(g.s).join() !== e.state.join()) failures++;
  if (e.nextUInt32.some(v => g.nextUInt32() !== v)) failures++;
  g = new Xoshiro128ss(e.seed); if (e.nextPercent.some(v => g.nextInt(100) !== v)) failures++;
  g = new Xoshiro128ss(e.seed); if (e.nextInt.some(([b, v]) => g.nextInt(b) !== v)) failures++;
}
console.log(failures === 0 ? "javascript: random vectors identical" : `javascript: ${failures} mismatches`);
process.exit(failures === 0 ? 0 : 1);

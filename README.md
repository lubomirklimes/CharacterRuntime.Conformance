# CharacterRuntime.Conformance

Language-independent specifications and conformance fixtures for CharacterRuntime, a runtime for animated characters in the
Microsoft Agent ACS format, and for its two optional formats: CharacterScript, a VB6-based language for scripting characters, and
CharacterPack, a container for distributing characters, scripts and resources. Every CharacterRuntime implementation is tested
against these suites.

## Specifications

- [specifications/ACS.md](specifications/ACS.md) — ACS 2.x binary format
- [specifications/ACS15.md](specifications/ACS15.md) — ACS 1.5 container and binary format
- [specifications/Runtime.md](specifications/Runtime.md) — normative runtime behavior, including the extensions R1–R3 (timed wait,
  `NextDueTime`, recorded speech from encoded audio)
- [specifications/CharacterScript.md](specifications/CharacterScript.md) — CharacterScript 1.0 language
- [specifications/CharacterPack.md](specifications/CharacterPack.md) — CharacterPack 1.0 package format
- [specifications/Conformance.md](specifications/Conformance.md) — test suites, fixture structure and canonical trace format

## Fixtures

`manifest.json` lists every runtime fixture and input with its SHA-256 and the suite digest `suiteSha256` (currently 430 fixtures
in groups C1–C17, digest `1ad305cb5a4676cfa3b58072afb8309862804fb7e0681cfb0e23b1b3816e8680`). The fixtures are in
`fixtures/C01` … `fixtures/C17` and their synthetic character inputs in `inputs/`. The baseline `runtime-1.0` (groups C1–C14,
371 fixtures, the suite before the extensions R1–R3) has the digest
`9c0f5d4dda9b8fb821fe5c079517816471fc1d15201810abf4230e733b6cb320` since the `exit-cycle` timing correction of Stage 14E.1 (before it: `05487d93fbadd80dbce423ee9569382a6daead572cd44b1813e1acf072231ccf`, and before the mouth-cue timing
correction of Stage 14F.1: `a4a3d5af393b5b75080afd2358dee28be5d812adb16122c7ada3376acd0e7510`; [Conformance.md §2.1](specifications/Conformance.md#21-baselines)).

The CharacterScript suite is in `script/` (`script/manifest.json`, groups S01–S17; currently 354 fixtures, digest `a19f5c23ab5c0b37e5a44a42d84011953084d51ef01ea2a76202eab50c9b32c8`) and the CharacterPack suite in `pack/`
(`pack/manifest.json`, groups P01–P06; currently 259 fixtures, digest `dd720b4b6e38f531e5e5e5098d75d337c0d7c3d2d91fe4c00488d70c8f30cfd9`; synthetic archives in `pack/inputs/`). Each has its own digest, so an implementation can conform
to the runtime without the optional modules ([Conformance.md §12](specifications/Conformance.md#12-the-characterscript-and-characterpack-suites)).
`vectors/MathVectors.json` (format `characterscript-math-vectors/1`) holds the bit-exact fdlibm 5.3 vectors of the CharacterScript
mathematical functions, with their reference generator in `tools/math-vectors/`
([Conformance.md §12.5](specifications/Conformance.md#125-mathematical-function-vectors)).

## Examples

[examples/](examples) holds human-readable examples, separate from the fixtures: eighteen CharacterScript programs in
[examples/script/](examples/script) and five CharacterPack manifests with their package layouts in [examples/pack/](examples/pack).
[examples/README.md](examples/README.md) says what each one shows and what it needs from a host.

## Usage

An implementation includes this repository (for example as a Git submodule), executes every fixture listed in a suite's manifest with
its own runner and compares the canonical results. It conforms to a suite when every fixture passes and its suite digest equals
`suiteSha256`
([Conformance.md §11](specifications/Conformance.md#11-implementing-and-running-a-runner)). The reference runner is part of
[CharacterRuntime.NET](https://github.com/lubomirklimes/CharacterRuntime.NET).

Verify the random-generator vectors (`vectors/RandomVectors.json`) with the independent implementations:

```
python -I tools/random-vectors/vectors.py --check vectors/RandomVectors.json
node tools/random-vectors/vectors.mjs vectors/RandomVectors.json
```

Verify the math vectors against the original fdlibm 5.3 sources (downloaded into a cache directory, never committed; needs a C
compiler) and check their accuracy independently:

```
python -I tools/math-vectors/generate.py --cache /tmp/fdlibm --check vectors/MathVectors.json
python -I tools/math-vectors/accuracy.py vectors/MathVectors.json
```

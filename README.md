# CharacterRuntime.Conformance

Language-independent specifications and conformance fixtures for CharacterRuntime, a runtime for animated characters in the
Microsoft Agent ACS format. Every CharacterRuntime implementation is tested against this suite.

## Specifications

- [specifications/ACS.md](specifications/ACS.md) — ACS 2.x binary format
- [specifications/ACS15.md](specifications/ACS15.md) — ACS 1.5 container and binary format
- [specifications/Runtime.md](specifications/Runtime.md) — normative runtime behavior
- [specifications/Conformance.md](specifications/Conformance.md) — test suite, fixture structure and canonical trace format

## Fixtures

`manifest.json` lists every fixture and input with its SHA-256 and the suite digest `suiteSha256`. The fixtures are in
`fixtures/C01` … `fixtures/C14`, their synthetic character inputs in `inputs/`, and the random-generator vectors in `vectors/`.

## Usage

An implementation includes this repository (for example as a Git submodule), executes every fixture listed in `manifest.json` with
its own runner and compares the canonical results. It conforms when every fixture passes and its suite digest equals `suiteSha256`
([Conformance.md §11](specifications/Conformance.md#11-implementing-and-running-a-runner)). The reference runner is part of
[CharacterRuntime.NET](https://github.com/lubomirklimes/CharacterRuntime.NET).

Verify the random-generator vectors with the independent implementations:

```
python -I tools/random-vectors/vectors.py --check vectors/RandomVectors.json
node tools/random-vectors/vectors.mjs vectors/RandomVectors.json
```

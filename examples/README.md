# Examples

Human-readable examples of [CharacterScript](../specifications/CharacterScript.md) and
[CharacterPack](../specifications/CharacterPack.md). They show how the formats are meant to be used; they are not conformance
fixtures and have no expected results. Implementations parse, validate and run them in their own tests (CharacterRuntime.NET and
CharacterRuntime.Swift read `script/` through their `conformance` submodule).

## `script/` — CharacterScript 1.0

Eighteen complete scripts. Each declares `Version 1.0` and has the entry point `Main`, except 13, whose entries are `Lesson` and
`Repeat`.

| Examples | Topic | Needs from the host |
|---|---|---|
| 01–07 | basics: variables, strings, `If`/`Select Case`, loops, procedures, functions, a dialogue | characters `robot` (01), `owl`, `fox`, `ada`, `bit` |
| 08 | `Parallel` and `Parallel Any` | characters `owl`, `fox` |
| 09, 11 | calling a host object, waiting for a host event | host character `guide`; host object `editor` of interface `CodeEditor` |
| 10 | character events (`Click`, `DoubleClick`) | character `owl` |
| 12 | cancellation, timeouts and error handling | character `owl`; host object `editor` |
| 13 | an educational assistant with recorded speech (CharacterPack example 04) | character `tutor`; host object `editor`; resources `intro-audio`, `step1-audio` … `step3-audio` |
| 14 | pack resources with language variants (CharacterPack example 05) | characters `owl`, `fox`, `bear`; resources `welcome-audio` (recorded speech), `welcome-text` (`text/plain`) |
| 15–17 | numeric types, `ByRef`/`ByVal`, multidimensional and dynamic arrays | character `owl` |
| 18 | a computed movement path, ended by a click | character `bee` |

`CodeEditor` is the example interface of [CharacterScript.md §10.2](../specifications/CharacterScript.md#102-host-objects); a host
supplies its description and binds an object as `"editor"`. `LoadCharacter` ids are resolved by the host's resolver or, inside a pack,
by the pack's characters. The characters must have the animations the scripts play (for example `Greet`, `Wave`, `Think`,
`Congratulate`, `Dance`); no ACS character is included here, so use your own or a synthetic one.

## `pack/` — CharacterPack 1.0

Five illustrative manifests (`characterpack.json` content) and [layouts.md](pack/layouts.md), which lists the archive layout of each
and explains what it shows. Scripts in the manifests are the CharacterScript examples above, with their real sizes and hashes;
characters, images, audio and text are placeholders, so these manifests describe packages rather than ship them.

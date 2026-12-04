# CharacterPack 1.0

Normative definition of CharacterPack 1.0, a distribution container for animated characters, CharacterScript documents
([CharacterScript.md](CharacterScript.md)) and the resources they use. It does not replace ACS: characters inside a package are
unchanged ACS files ([ACS.md](ACS.md), [ACS15.md](ACS15.md)), decoded by the existing ACS readers. Fixtures cite this document as
**CP §n**; the decisions it rests on are recorded in §17.

Markers: **Normative**, **Recommended**, **Deferred**, *Example*, *Note*. Unless marked otherwise, §3–§16 are normative text. **RT** =
[Runtime.md](Runtime.md), **CF** = [Conformance.md](Conformance.md), **CS** = [CharacterScript.md](CharacterScript.md), all in this
directory.

## 1. Scope and responsibilities

| | CharacterPack | CharacterLibrary |
|---|---|---|
| Purpose | distribute finished characters to applications | keep everything needed to produce and change characters |
| Content | compiled ACS files, scripts, preview images, recorded audio, documentation, declared application data | master illustrations, production assets, editable CharacterStudio projects, skills, prompts, reports, approved animation sources |
| Consumer | CharacterRuntime SDKs, players, applications | CharacterStudio, the Character Animation Skill, production automation |
| Mutability | immutable release artifact with a content version | working repository |

A package must not contain editable CharacterStudio projects, master or intermediate images, ImageGen prompts, production reports,
AI skills or development scripts. Image and sound data that an ACS file already contains is not duplicated.

## 2. Container

### 2.1 Evaluation

| Criterion | ZIP + manifest | Directory package | Custom binary |
|---|---|---|---|
| Portability | ● one file, universal tooling | ○ not a single file; breaks in downloads, browsers, attachments | ◐ one file, no tooling |
| Implementation complexity | ◐ a small reader (central directory, stored and deflate) | ● none | ○ new format, writer, reader, tools |
| Streaming access | ◐ central directory at the end | ● per file | ● if designed for it |
| Random access | ● central directory; `Blob.slice` in browsers | ● | ● |
| Compression | ● deflate per entry, stored for already compressed data | ○ none | ◐ must be specified |
| Integrity | ◐ CRC-32 per entry, SHA-256 in the manifest | ◐ manifest hashes | ◐ must be specified |
| Browser support | ● `Blob.slice` + `DecompressionStream("deflate-raw")` | ○ no directory handles without user interaction | ◐ |
| Native Apple support | ◐ no public ZIP API; the system zlib inflates raw DEFLATE (§2.3) | ● | ◐ |
| .NET support | ● `System.IO.Compression` | ● | ◐ |
| Inspection | ● any archive tool | ● | ○ |
| Creation | ● any archive tool (then validated) | ● | ○ |
| Security | ◐ well-known pitfalls, all addressed by §10 | ◐ symlinks, path handling on disk | ◐ unknown pitfalls |
| Extensibility | ● new entries and manifest properties | ● | ◐ |

### 2.2 Recommendation

**Approved:** a ZIP archive (PKWARE APPNOTE, restricted profile §10) with a versioned JSON manifest at a fixed name. A custom binary
container offers no concrete advantage over this. A directory with the same layout is not a runtime input. *Note:* the authoring tools
use such a directory as the source form of a package (for example the `characterstudio pack-create` command); tools are outside this
specification.

| Item | Value |
|---|---|
| File extension | `.charpack` |
| Media type (unregistered) | `application/vnd.characterpack+zip` |
| Manifest | `characterpack.json` at the archive root |
| Detection | a ZIP archive whose central directory contains `characterpack.json` with a `characterpack` member |

### 2.3 ZIP and DEFLATE on each platform

The restricted profile (§10) needs two parts: a **ZIP structure reader** (end record, central directory, local headers, the checks of
§10.1) and a **raw DEFLATE inflater** (RFC 1951) whose output can be bounded. General-purpose ZIP libraries are not used for the
structure: none of them exposes every check of §10.1 (overlap, contiguity, descriptor consistency), and the runtime packages have no
third-party dependencies. The structure reader is small (the profile excludes ZIP64, encryption, multi-disk and every method but 0 and 8)
and is written once per SDK, driven by shared fixtures. Inflation uses each platform's standard implementation:

| Platform | Inflater | Bounding the output | Notes |
|---|---|---|---|
| .NET | `System.IO.Compression.DeflateStream` (raw DEFLATE) | read in chunks; abort when the declared size would be exceeded; then require end of stream | `ZipArchive` is not used: it accepts archives the profile rejects and hides local headers |
| Browser / TypeScript | `DecompressionStream("deflate-raw")` | count output chunks; cancel the stream when the declared size would be exceeded | available in current Chromium, Firefox and Safari releases; Node.js has it as well |
| Apple (iOS, macOS) | the system zlib (`libz`, available on every Apple platform): `inflateInit2` with window bits −15 (raw DEFLATE) | push input with a fixed destination buffer; abort when the declared size would be exceeded | the `Compression` framework is not used: it accepts malformed streams (below) |

**Approved:** the system zlib on Apple platforms (owner decision of 2026-12-03, narrowing former O-7, which also allowed the `Compression` framework). There is no custom Swift DEFLATE decoder: Linux
is not a target of the Swift package, and if it ever becomes one the system zlib is available there too
(`linkerSettings: .linkedLibrary("z")`). Where an inflater does not report the end of the DEFLATE stream or the number of input bytes
it consumed, which the trailing-data and truncation checks of §10.2 need, the SDK detects both itself by the method of §10.2 step 1.
Verification item **V-5** (CS §20.2) is **resolved** that way: .NET `DeflateStream` ignores trailing data and often reports a truncated
stream as a short successful read, so implementations must not rely on a platform inflater to report trailing or truncated input. The
pack fixtures of group P02 (CF §15) test it.

Whatever inflater an SDK uses must also refuse every stream that §10.2 step 1 defines as malformed. *Verified (Stage 14D.1, macOS 27.2
SDK):* the system zlib (`inflateInit2` with window bits −15) refuses all of them; the `Compression` framework (`COMPRESSION_ZLIB`)
accepts a stored block whose NLEN is not the one's complement of LEN and incomplete literal/length and distance codes (it decodes them
as if they were valid), so with it the fixtures `P02-inflate-stored-block-length-check` and `P02-inflate-incomplete-*-code` fail. The
Apple SDK therefore inflates with the system zlib and does not use the `Compression` framework.

## 3. Package layout

```
characterpack.json              required: the manifest
characters/<id>.acs             ACS characters
scripts/[<language>/]<id>.charscript
images/<name>.png | .jpg        previews, icons
audio/[<language>/]<name>.wav | .mp3   recorded speech and sounds used by scripts
docs/[<language>/]<name>.md     documentation, license text
data/<name>.json | .txt         declared application data
signatures/                     reserved (§6.1, §11.3); not allowed in a 1.0 package
```

Only `characterpack.json` and its location are required; the directories are **recommended** conventions. Every other entry must be
declared in the manifest (§10.3), so the manifest is a complete description of the package. Directory entries (names ending in `/`)
are allowed and ignored.

## 4. Version concepts

| Concept | Where | Form | Meaning |
|---|---|---|---|
| CharacterPack format | manifest `characterpack` | `major.minor` | which version of this specification the manifest follows |
| Package content | manifest `version` | SemVer 2.0.0 | the release of this package's content; informational, never a compatibility check |
| CharacterScript format | each script's header; manifest `requires.characterScript` | `major.minor` | the script language level the package's scripts need |
| CharacterRuntime implementation | the SDK | its own release version | never referenced by a package |

In the `major.minor` forms (`characterpack`, `requires.characterScript`) each part is a decimal integer of 1–3 digits without leading
zeros (`0` itself is allowed): `"1.00"` and `"01.0"` are `manifest-invalid` (for `characterpack`, `unsupported-version`
when well-formed but not supported, §14).

## 5. Manifest

### 5.1 Encoding

The manifest is UTF-8 JSON (RFC 8259) without a byte-order mark, at most 1 MiB, nesting depth at most 16 (the top-level value counts
as depth 1). Readers must reject duplicate object keys, numbers with a fraction or exponent, and string escapes that form an unpaired
surrogate (`manifest-syntax`); all numbers in a manifest are integers. Maximum lengths of strings in §5–§6 count Unicode scalar values.
Localized-text keys are unique ignoring case (`manifest-invalid`), like the tags of every language list. **Localized text** is
either a string or an object mapping BCP 47 language tags to strings; such an object must contain the package's first language.

### 5.2 Package members

| Member | Required | Type | Meaning |
|---|---|---|---|
| `characterpack` | yes | `"1.0"` | format version |
| `id` | yes | package id (§6.2) | stable identity, for example `org.example.robot-tutor` (reverse domain names recommended) |
| `version` | yes | SemVer 2.0.0, ≤ 64 characters | content version |
| `name` | yes | localized text, ≤ 200 | display name |
| `description` | no | localized text, ≤ 4,000 | |
| `authors` | no | list of at most 32 `{name, url?, email?}`: `name` ≤ 200, `url` an `https://` URL ≤ 500, `email` ≤ 200 characters | metadata; URLs are never fetched |
| `copyright` | no | text ≤ 500 | |
| `license` | no | SPDX license expression, ≤ 200 characters | |
| `licenseText` | no | resource id (`text/plain` or `text/markdown`) | full license text |
| `languages` | no | list of 1–64 BCP 47 tags (§6.2; each ≤ 35 characters), distinct ignoring case | languages of the content, preferred first; default `["und"]` |
| `preview`, `icon` | no | resource ids (`image/png` or `image/jpeg`) | package presentation |
| `defaultCharacter` | no | character id | the character a player shows first |
| `defaultScript` | no | script id | the script a player offers first |
| `requires` | when `scripts` is present | `{characterScript: "major.minor"}` | the CharacterScript level the package's scripts need: every script's `Version` header must be at most this level, with the same major (`script-version`). Declared in the manifest so that a reader without the CharacterScript module, or with an older one, knows without parsing whether it can run the scripts (§14) |
| `characters` | yes | list (§5.3), may be empty | |
| `scripts` | no | list (§5.4) | |
| `resources` | no | list (§5.5) | |

A package with no characters is valid (for example a script collection for host-supplied characters), but a package must declare at
least one character or script (`empty-package`).

### 5.3 Character entries

| Member | Required | Meaning |
|---|---|---|
| `id` | yes | character id (§6.2), unique among characters |
| `path`, `size`, `sha256` | yes | entry path (§6.1), uncompressed size, SHA-256 of the uncompressed bytes (§11) |
| `name`, `description` | no | localized display text; when absent the host uses the ACS localized names (RT §16.2, ACS.md §3) |
| `languages` | no | at most 64 BCP 47 tags: languages the character is intended for (informational) |
| `preview`, `icon` | no | resource ids (images) |
| `guid` | no | the ACS character GUID in lowercase text form; a mismatch on load is `character-mismatch` |

**Relationship to ACS metadata.** The ACS file is authoritative for everything the runtime uses: animations, states, balloon, TTS
language and voice metadata, the GUID and the localized names. Manifest metadata is package presentation only: it never changes what
the runtime does and is never written into the ACS file. Tools that build packages copy names from the ACS when the author gives none.

### 5.4 Script entries

| Member | Required | Meaning |
|---|---|---|
| `id` | yes | script id |
| `language` | no | BCP 47 tag; absent = language-neutral |
| `path`, `size`, `sha256` | yes | the `.charscript` entry |
| `entries` | yes | the script's entry points: the names of its `Public Sub` procedures (CS §3.2), in their declared spelling; 1–256 identifiers (CS §4.2), distinct ignoring case; compared ignoring case and checked against the script (`script-entries`) |
| `title` | no | localized text, ≤ 200 |
| `hostCharacters` | no (absent = none) | at most 64 names of 1–64 characters, distinct by ordinal comparison: the `HostCharacter` names the script uses (CS §8.1); lets a player decide without parsing whether it can run the script |
| `hostObjects` | no (absent = none) | list of at most 64 `{name, interface}` with distinct names of at most 64 characters and an identifier as `interface`: the `HostObject` bindings and their interface names (CS §10.2) |

The host requirements are a **complete** declaration: the set of `HostCharacter` names and the set of `HostObject` names with their
interfaces must equal what the script uses (`script-requirements`, checked at the `deep` level, §12.1). Interface names are compared
ignoring ASCII case, `HostCharacter` and `HostObject` names exactly. A player that cannot supply a declared binding does not offer the
script; `createInstance` would refuse it anyway (CS §10.1).

**Language variants.** `(id, language)` is unique, and at most one variant of an id is language-neutral. All variants of one script id
must declare the same `entries` (compared ignoring case) and the same host requirements (`manifest-invalid`), because a host chooses
the variant by language only (§9) and must be able to call the same entries with the same bindings. Differences in entry *parameters*
can only be seen by parsing and are a warning (`script-variant-mismatch`, `deep` level).

### 5.5 Resource entries

| Member | Required | Meaning |
|---|---|---|
| `id` | yes | resource id |
| `language` | no | BCP 47 tag; absent = language-neutral |
| `type` | yes | media type from §8 |
| `path`, `size`, `sha256` | yes | the entry |
| `durationMs` | for `audio/mpeg` only, and required there | the logical duration of the recording in milliseconds, 1–600,000 (§8.1). Not allowed for other types |
| `description` | no | localized text |

`(id, language)` is unique, as for scripts, and all variants of one resource id have the same `type` (`manifest-invalid`), so a script
validated in one language cannot meet a type mismatch in another. Paths are unique across all entries (`duplicate-path`).

### 5.6 Example

*Example* (a complete manifest; the other examples are in [`examples/pack/`](../examples/pack)):

```json
{
  "characterpack": "1.0",
  "id": "org.example.robot-tutor",
  "version": "1.2.0",
  "name": { "en": "Robot Tutor", "cs": "Robotí učitel" },
  "description": { "en": "A robot that teaches the basics of loops.", "cs": "Robot, který učí základy cyklů." },
  "authors": [ { "name": "Example Studio", "url": "https://example.org" } ],
  "copyright": "Copyright 2026 Example Studio",
  "license": "CC-BY-4.0",
  "licenseText": "license",
  "languages": [ "en", "cs" ],
  "preview": "preview",
  "defaultCharacter": "robot",
  "defaultScript": "intro",
  "requires": { "characterScript": "1.0" },
  "characters": [
    { "id": "robot", "path": "characters/robot.acs", "size": 1843210,
      "sha256": "5b1d0c8e4f6a2b9d7e3c1a0f8e6d4c2b0a9f8e7d6c5b4a39281706f5e4d3c2b1",
      "name": { "en": "Robo", "cs": "Robo" }, "languages": [ "en", "cs" ], "icon": "robot-icon" }
  ],
  "scripts": [
    { "id": "intro", "language": "en", "path": "scripts/en/intro.charscript", "size": 1290,
      "sha256": "0e9c7a5b3d1f2e4c6a8b0d9f7e5c3a1b2d4f6e8a0c9b7d5f3e1a2c4b6d8f0e9a", "entries": [ "Main" ] },
    { "id": "intro", "language": "cs", "path": "scripts/cs/intro.charscript", "size": 1361,
      "sha256": "7d2f4b6e8a0c1e3d5f7b9a2c4e6d8f0b1a3c5e7d9f2b4a6c8e0d1f3b5a7c9e2d", "entries": [ "Main" ] }
  ],
  "resources": [
    { "id": "preview", "type": "image/png", "path": "images/preview.png", "size": 48211,
      "sha256": "a3c5e7f9b1d2a4c6e8f0b2d4a6c8e0f1b3d5a7c9e2f4b6d8a0c1e3f5b7d9a2c4" },
    { "id": "robot-icon", "type": "image/png", "path": "images/robot-icon.png", "size": 2210,
      "sha256": "c4e6a8b0d2f4e6a8c0b2d4f6a8e0c2b4d6f8a0e2c4b6d8f0a2e4c6b8d0f2a4e6" },
    { "id": "license", "type": "text/markdown", "path": "docs/license.md", "size": 1022,
      "sha256": "e1f3a5c7b9d0e2f4a6c8b0d2e4f6a8c0b1d3e5f7a9c2b4d6e8f0a1c3e5b7d9f2" }
  ]
}
```

## 6. Names and references

### 6.1 Entry paths

A path names an archive entry and appears verbatim in the manifest:

* ASCII only; segments separated by `/`; 1–8 segments; at most 200 bytes.
* A segment matches `[a-z0-9_-]([a-z0-9._-]{0,62}[a-z0-9_-])?`: lowercase letters, digits, `.`, `_`, `-`; it does not start or end with
  `.`, so `.`, `..` and hidden names are impossible.
* The part of a segment before its first `.` is not a Windows device name (`con`, `prn`, `aux`, `nul`, `com1`–`com9`, `lpt1`–`lpt9`).
* `characterpack.json` at the root is the manifest and is never declared as an entry. `signatures/` at the root is reserved for detached
  signatures (§11.3): no manifest path may start with it, and a 1.0 package contains no entry under it (`reserved-path`; for a newer
  minor version see §14).

Consequences: no absolute paths, drive letters, backslashes, parent references, Unicode normalization differences or case collisions
can occur, and every path is a valid file name on Windows, macOS, Linux, iOS and in browsers. Matching is exact byte comparison.
Display names with any Unicode text belong in the manifest's localized text, never in paths.

### 6.2 Identifiers

| Identifier | Rule | Scope |
|---|---|---|
| Character, script, resource id | `[a-z][a-z0-9-]{0,63}` | unique per kind within the package (resources and scripts per language); a character, a script and a resource may share an id |
| Language tag | a well-formed RFC 5646 `langtag` of at most 35 characters, without a repeated variant subtag or extension singleton; grandfathered tags and private-use-only tags (`x-…`) are rejected; validity against the IANA registry is not checked. Compared ignoring ASCII case | everywhere a tag appears (`manifest-invalid`) |
| Language tag of a variant | as above; the tag `und` itself (compared ignoring case; `und-…` tags are ordinary tags) is not allowed (a neutral variant omits `language`) | must appear in the package's `languages` (`manifest-invalid`), so that rule 3 of §9 is always defined |
| Package id | identifiers joined by `.`, at most 128 characters | global by convention |
| Global character identity | `<package id>/<character id>`, for example `org.example.robot-tutor/robot` | hosts and registries |

### 6.3 References

| From | To | Form |
|---|---|---|
| Manifest | entries | `path` |
| Manifest | other manifest items | ids (`defaultCharacter`, `preview`, `licenseText`, …) |
| CharacterScript inside the package | characters | `LoadCharacter("robot")` (CS §8.1): the id must be a character of the same package (`script-reference`) |
| CharacterScript inside the package | host-supplied characters and objects | `HostCharacter("guide")`, `HostObject("editor")` (CS §8.1, §10.2); declared in the script entry (`hostCharacters`, `hostObjects`, §5.4) |
| CharacterScript inside the package | resources | `LoadResource("intro-audio")`, `LoadResString("welcome-text")` (CS §10.3), resolved with the running script variant's language (§9) |
| Host application | anything | ids through the loading API (§12), never paths |

**External URLs are not permitted** in version 1: a package is self-contained. Host applications can still supply characters and
objects through `HostCharacter` and `HostObject` (CS §8.1, §10.2); what they bind is a host policy, outside the package.
Because `LoadCharacter`, `LoadResource`, `LoadResString`, `HostCharacter` and `HostObject` take constant arguments (CS §8.1), deep
validation (§12.1) checks every reference of every script without running it.

## 7. Characters

An entry of `characters` is an ACS 2.x or ACS 1.5 file, detected by its signature (ACS.md §2, ACS15.md). It is loaded with the existing
reader and runtime only when requested (§12). A character that cannot be decoded is reported with the reader's format code
(`character-invalid`, plus the ACS code); it does not make the rest of the package unusable.

## 8. Resource types

| Media type | Use | Content check (`content-type-mismatch`) |
|---|---|---|
| `image/png` | previews, icons, documentation images | PNG signature |
| `image/jpeg` | previews | SOI marker FF D8 FF |
| `audio/wav` | recorded speech (`Speak … Audio:=`, CS §8.3), sounds used by applications | RIFF/WAVE accepted by the runtime's portable WAVE decoder under its decoding policy (CF §5.5 codecs) |
| `audio/mpeg` | recorded speech only (`Speak … Audio:=`); requires `durationMs` (§8.1) | MPEG-1 or MPEG-2 Layer III (MPEG-2.5 is excluded): a valid frame header (a header with the reserved emphasis value 2 is not valid) at offset 0, or after one ID3v2 tag at offset 0 (versions 2–4, synchsafe size, plus the footer of 10 bytes when a version 4 tag declares one); the next frame header follows where the first frame's length says and has the same MPEG version and sample rate |
| `text/plain`, `text/markdown` | documentation, license text, text read by scripts with `LoadResString` | valid UTF-8 |
| `application/json` | declared application data (for example quiz content a host reads) | valid UTF-8 JSON (RFC 8259) without a byte-order mark |

Characters and scripts have their own lists, so they need no media type. Any other media type is `unsupported-media-type`. HTML, SVG,
JavaScript, executables, archives and fonts are deliberately absent: nothing in a package is ever executed, rendered as active content
or extracted to a filesystem by the runtime. Other compressed audio formats (AAC, Opus) are deferred (§18).

### 8.1 MP3 recorded speech (approved, with runtime extension R3)

MP3 decoding is a platform service (browsers, AVFoundation, Media Foundation; the portable decoder has none, and .NET outside Windows
has no built-in decoder), and decoders disagree about encoder delay and padding. The decoded length is therefore **never** used for
anything a script or a conformance fixture can observe. The rule is: **the logical duration of MP3 speech is the declared
`durationMs`, on every platform, whatever the audio does.**

The script host submits the speech with R3 (CS §8.4, RT §16.5): encoded audio, its media type and the declared duration. The runtime times the
speech exactly as recorded speech with a given duration (RT §16.1): balloon pacing, word progress, request completion, the held
Speaking animation and idle all follow `durationMs`. Mouth shapes come from the runtime's approximation from the text (RT §15.1),
because MP3 carries no mouth cues.

| Case | Logical behaviour (portable, conformance-checked) | Presentation (platform, not checked) |
|---|---|---|
| Decoded audio longer than `durationMs` | unchanged: the speech ends at `durationMs` | playback is stopped at the speech end; the remaining audio is never heard, so it cannot overlap the next speech |
| Decoded audio shorter than `durationMs` | unchanged | silence until the speech ends |
| The platform cannot decode MP3 | unchanged; the `Speak` succeeds; the script sees no error | the speech is silent; the host receives a `speech-audio` runtime error (RT §18) once per speech |
| Malformed audio detected only by the decoder (after the content check of §8 passed) | unchanged | silence from the point of failure; `speech-audio` runtime error |
| Playback fails (no output device, device lost, interruption by the operating system) | unchanged | silence from the point of failure; `speech-audio` runtime error |
| The speech is cancelled, interrupted or stopped (`Stop`, `StopAll`, cancellation of the execution, a losing `Parallel Any` branch, CS §9.4, §9.6) | the runtime's cancellation rules for speech (RT §16.1) | playback stops at the logical time of the cancellation |
| Pause and resume (host pause, debugger suspension, CS §9.3) | logical time does not advance | playback stops; on resume it restarts at the offset of the logical time (RT §9) |
| A late start (the player advances in large steps) | unchanged | playback starts at offset = advance time − speech start; audio that would start after its end is skipped (RT §9) |
| The entry fails its integrity or content check when read (§10.2) | `Speak` fails before submission with run-time error 1042 (*Resource invalid*, CS §10.3); the same on every platform, because the checks are portable | nothing is played |

A platform difference can therefore change only what is heard, never logical time or control flow; no tolerance is involved. The
content check (§8) and the duration estimate below are byte-level rules implemented identically in every SDK, so their results are
portable too.

**Duration estimate (validation warning).** At the `deep` level the validator walks the frame headers from the first frame (after the
optional ID3v2 tag of the content check): the frames must tile the entry to its end, or to an ID3v1 tag (`TAG` at end − 128) that ends
it; bit rates may vary from frame to frame (VBR). It computes `estimate = ⌊frames × samplesPerFrame × 1000 ÷
sampleRate⌋` in integer arithmetic, ignoring Xing/LAME information, encoder delay and padding. If the walk fails (a header that is not a valid
frame header of the same version and sample rate, or frames that do not end exactly at the end or at the ID3v1 tag), the resource is
`content-type-mismatch`. If `|estimate − durationMs| > max(500, durationMs ÷ 20)` (integer division),
the validator reports the warning `audio-duration-mismatch`. The warning never changes behaviour: `durationMs` remains the duration.
*Note:* packaging tools (for example `characterstudio pack-create`) compute `durationMs` from a decode of the source recording, so
the warning catches hand-edited manifests and mismatched files.

## 9. Language selection

Hosts open scripts and resources with an ordered list of preferred BCP 47 tags (default: the package's `languages`). For an id:

1. For each preferred tag, in order, compared case-insensitively: a variant whose `language` equals the tag; otherwise, repeatedly
   remove the last subtag (`de-CH` → `de`) and look again (RFC 4647 lookup).
2. Otherwise the language-neutral variant.
3. Otherwise the variant whose language appears first in the package's `languages`.
4. Otherwise `unknown-id`.

Preferred tags are host input and are not validated: each is looked up as given, comparing only ASCII letters case-insensitively. The
language-neutral variant has no language, so step 1 never selects it: a range that shrinks to nothing (from a malformed tag such as `-`
or `-cs`) matches nothing, and lookup goes on with the next preferred tag.

A script instance resolves `LoadResource` and `LoadResString` with the language of the script variant that is running, falling back by
the same steps.

## 10. ZIP profile and safe reading

### 10.1 Archive structure

A reader must verify, in this order, and fail with the first violated code. Each row is checked before the next; a condition that a
later row checks is never reported early by an earlier one (an entry's data or descriptor running into the central directory or past
the archive is found by row 11 or 12, not by row 10):

| Check | Code |
|---|---|
| Size at most the limit (§13). The end-of-central-directory record is at the offset *p* of the **last** occurrence of the signature `50 4B 05 06` in the archive (searched in its last 65,557 bytes, from the end), and its comment length *c* gives *p* + 22 + *c* = archive size: the comment ends the archive exactly, so there is **no trailing data**. No signature begins after *p*, neither in the comment nor overlapping the record's own fields (for example comment length 0x4B50 and a comment starting `05 06`), so readers that take the last signature (Python zipfile, Info-ZIP) find the same record. An earlier signature, in entry data or an extra field, is never an end record, whatever its comment length | `archive-structure` |
| No ZIP64 locator or record (the 4 bytes at end record − 20 are checked for the ZIP64 locator signature `50 4B 06 07` unconditionally); disk numbers 0 (also each central record's disk-start number; otherwise `unsupported-archive-feature`); entry counts equal; central directory size and offset end exactly at the end record (no prepended data, no gaps) | `archive-structure` / `unsupported-archive-feature` (ZIP64, multi-disk) |
| Entry count at most the limit | `entry-limit` |
| Per central record: version needed ≤ 20; no encryption (flag bits 0, 6, 13); method 0 (stored) or 8 (deflate); stored entries have equal sizes; no ZIP64 extra field (0x0001) and no Unicode Path extra field (0x7075) | `unsupported-archive-feature` |
| Name is a valid path (§6.1) or a directory entry: a valid path followed by `/`, with both sizes 0; anything else is invalid | `invalid-path` |
| File type, under every made-by host (extracting tools read the high 16 bits as a Unix mode for several hosts, `ditto` for every host): bits 12–15 of the high 16 bits of the external attributes. `0xA000` (symbolic link) is `symlink`; a type other than 0 (unset), `0x8000` (regular file) and `0x4000` (directory) is `invalid-entry`; a directory type on a file entry, a regular-file type on a directory entry, or the MS-DOS directory attribute (0x10) on a file entry is `invalid-entry` | `symlink` / `invalid-entry` |
| No two records with the same name | `duplicate-entry` |
| Declared uncompressed size at most the per-entry limit; sum at most the total limit | `size-limit` |
| No path is both a file and a directory: no entry name equals a proper prefix (up to a `/`) of another entry's name, and a directory entry `a/` coexists with no file `a` | `path-collision` |
| Local header at the offset the central record gives: its 30 fixed bytes, name and extra field lie before the central directory (at an offset inside the central directory or the end record, or past the archive, there is no local header, whatever bytes are there); signature; the name bytes, method and general-purpose flags equal to the central record; CRC-32 and both sizes equal to the central record; no ZIP64 (0x0001) or Unicode Path (0x7075) extra field, else `unsupported-archive-feature`. When flag bit 3 is set, each of these three local fields is either 0 or equal to the central record (writers differ) | `archive-structure` |
| Data descriptor (flag bit 3): allowed for stored and deflated entries; it follows the compressed data, whose length is the central record's compressed size. It is 16 bytes (signature `50 4B 07 08`, CRC-32, two 4-byte sizes) or 12 bytes (no signature), and its CRC-32 and sizes equal the central record. The form is the one whose fields match **and** whose end is where the next range begins (the next local header or the central directory); if neither or both qualify, the archive is rejected. A 24-byte ZIP64 descriptor is not allowed. Without bit 3 there is no descriptor | `archive-structure` |
| Entry ranges: an entry's range runs from its local header to the end of its data and descriptor. Ranges must not overlap each other or the central directory, and, sorted by offset, they must tile the bytes before the central directory exactly: the first starts at offset 0 and each next one starts where the previous ends (no gaps, no hidden data). Checked in offset order (equal offsets in central-directory order), the first finding is reported: a range starting before the previous one ends is `overlapping-entries`, one starting after it (or a first range not at offset 0) `archive-structure`; then a last range ending after the start of the central directory is `overlapping-entries`, one ending before it `archive-structure` | `overlapping-entries` / `archive-structure` |

Entry names are reported in diagnostics as text: ASCII as is, other bytes decoded as UTF-8 with U+FFFD for invalid sequences (such a
name is never a valid path). An extra field is read as blocks of a 2-byte id and a 2-byte data size from its first byte; a block header that starts at least 4 bytes before the end of the field counts even when its data runs past it. The Unicode Path field is refused, not compared: names are ASCII, so no compliant writer needs it, and readers that honour it (libarchive from the local header, others from the central record) would see another path. Other blocks (including Unicode Comment 0x6375) and the archive comment are ignored. The central directory is authoritative for sizes; the local header
and descriptor must agree with it. Together the checks leave no unaccounted byte in the archive: before the central directory the
entry ranges tile the bytes exactly, the central directory is followed directly by the end record, and the comment ends the file.

### 10.2 Reading an entry

Every read of an entry, by any operation of §12, performs these steps in order and stops at the first failure:

1. **Inflate, bounded on both sides.** The inflater receives exactly the entry's compressed bytes. Inflation must reject
   (`decompression`) a DEFLATE stream that ends before the last compressed byte of the entry (**trailing data inside the entry**), that
   requires input beyond it (truncation), that would produce more than the declared uncompressed size (it is stopped before producing
   more), or fewer bytes, and malformed data. A deflated entry is at least one final block: zero compressed bytes are `decompression`.
   A stored entry is copied as is. No ratio heuristic is needed: the declared sizes are bounded and inflation never produces more.
   *Exact terms* (the DEFLATE format is RFC 1951; the outcome for every stream is the one zlib's `inflate` gives with window bits −15):
   * The stream **ends** with the end-of-block code of the first block whose BFINAL bit is 1. The unused high bits of the byte holding
     the last bit of that code are padding: their values are ignored. A stream whose blocks all have BFINAL 0 never ends (truncation),
     even when its last block is complete or an empty stored block (the output of a "sync flush").
   * **Trailing data** is any whole byte of the entry's compressed data after the byte that holds the stream's last bit.
     **Truncation** is the end of the entry's compressed data before the stream ends, including inside a block header, a Huffman
     code, the extra bits of a length or distance, a stored block's LEN/NLEN or its data.
   * **Malformed** is each of: block type 3; a stored block whose NLEN is not the one's complement of LEN; HLIT above 29 or HDIST
     above 29 (more than 286 literal/length or 30 distance codes); a code-length repeat (symbol 16) with no previous length, or a repeat
     beyond the number of code lengths declared; an over-subscribed code-length, literal/length or distance code; an **incomplete** such
     code, except a literal/length or distance code with exactly one code, of length 1, and a distance code with no codes at all; no code
     for the end-of-block symbol 256; the literal/length symbols 286 and 287 and the distance symbols 30 and 31; a distance greater
     than the number of bytes the entry has produced so far (there is no preset dictionary).
   * The output size is checked against the declared size; equal output and a CRC-32 mismatch is step 2. Which of these conditions is
     reported first when a stream has several is not specified: each is `decompression`.
   * The shortest valid stream is 2 bytes (`03 00`, an empty fixed-Huffman final block); `01 00 00 FF FF` (an empty stored final
     block) is valid too.
   *Method* (implementations must not rely on a platform inflater to report trailing or truncated input, CS §20.2 V-5): feed the
   compressed bytes in slices such that the last compressed byte is fed alone; an inflater that asks for more input after the last byte
   was fed means truncation; a slice, or the last byte, that the inflater did not need before its stream ended means trailing data; and
   request exactly the declared size plus one probe byte of output, so that a longer stream is detected without producing more than one
   extra byte. An inflater with a push interface that reports the unconsumed input and the end of the stream exactly (zlib's `inflate`:
   `avail_in` and `Z_STREAM_END`) applies the same method by feeding every byte but the last, then the last byte: the stream ending
   before the last byte is fed, or ending with input left unconsumed, is trailing data; no end after the last byte is consumed is
   truncation. An inflater that reports neither its demand for input nor its unconsumed input (for example `DecompressionStream`,
   which reports only output and errors) is acceptable only if it is verified to raise an error for both trailing data and truncation;
   the P02 fixtures decide.
2. **Size and CRC-32** equal the central record (`decompression`).
3. **SHA-256** equals the manifest's `sha256` (`integrity`).
4. **Content check** of the declared media type (§8; `content-type-mismatch`). Characters and scripts have no content check here: the
   ACS reader and the CharacterScript parser are their checks.

Nothing is written to a filesystem. Hashes are verified on **every** read, not only by `validate`, so a character is never handed to
the ACS reader unverified.

**Invalid entries.** A failed read makes only that entry unavailable: the operation that read it fails with the code, and the package
stays open with every other entry usable — the same rule as for a character the ACS reader rejects (§7). A script reading an invalid
resource gets run-time error 1042 (CS §10.3); a player opening an invalid character gets `character-invalid`. A package with any
invalid entry fails `validate` at the `content` level; whether a host still uses its valid parts is the host's decision.

### 10.3 Manifest consistency

| Check | Code |
|---|---|
| `characterpack.json` present; its declared size at most 1 MiB **before** it is read; valid JSON per §5.1 (duplicate keys rejected) | `missing-manifest`, `manifest-syntax` |
| Version supported (§14) | `unsupported-version` |
| Required members present, types and value rules of §5–§6 | `manifest-invalid` (with the JSON pointer of the member) |
| Ids unique; paths unique | `duplicate-id`, `duplicate-path` |
| Every declared path exists; its declared size equals the central record | `missing-entry`, `size-mismatch` |
| Every archive entry except the manifest and directory entries is declared (for a newer minor version see §14) | `undeclared-entry` |
| No declared path and, for format 1.0, no archive entry under `signatures/` | `reserved-path` |
| `requires.characterScript` present when `scripts` is; variant rules of §5.4–§5.5 and §6.2 (same entries and host requirements, same resource type, listed language, no `und`); `durationMs` exactly on `audio/mpeg` resources | `manifest-invalid` |
| Every id reference resolves to the right kind and type: `unknown-id` when no item of the referenced kind has the id, `invalid-reference` when the item exists with the wrong media type | `unknown-id`, `invalid-reference` |

An archive entry named by the `path` of a manifest item is declared even when that item has other errors (no `undeclared-entry` follow-on). `undeclared-entry` also rejects archive-tool debris such as `__MACOSX/` and `.DS_Store` (and the latter is not even a valid path).

**Order.** After the manifest has been read as JSON (`missing-manifest`, `manifest-syntax`), its checks run in phases, and within a
phase in manifest document order:

1. **Version**: `unsupported-version` (a malformed `characterpack` is `manifest-invalid`); nothing else is checked after it.
2. **Members**: `manifest-invalid`, `unknown-member`, `unsupported-media-type` (the member and value rules of §5–§6 and §8), with
   `empty-package` last.
3. **Duplicates**: `duplicate-id`, `duplicate-path`.
4. **Entries**: `missing-entry`, `size-mismatch`.
5. **Undeclared**: `undeclared-entry`.
6. **Reserved**: `reserved-path`.
7. **Variants**: the variant rules (`manifest-invalid`).
8. **References**: `unknown-id`, `invalid-reference`.

`open` reports the first error in this order; validation reports all of them (§15).

## 11. Integrity and authenticity

### 11.1 Entry hashes

`sha256` (64 lowercase hexadecimal digits) and `size` are **required** for every declared entry. They are computed over the
uncompressed entry bytes exactly as stored in the archive, so they do not depend on the compression level or the tool that wrote the
archive. Readers verify them whenever they read an entry (§10.2).

### 11.2 Package digest

The **package digest** is the SHA-256 of the manifest's canonical serialization (CF §3.2: sorted keys, no whitespace, integers only —
which §5.1 guarantees). Because the manifest contains every entry's hash, the digest identifies the complete content independently of
ZIP layout and compression; two packages with equal digests are interchangeable. Tools report it; it is not stored in the package.

### 11.3 Authenticity (deferred)

Hashes detect corruption and inconsistent packages; they do not prove who made a package. Digital signatures are **deferred**: a later
minor version can add detached signatures over the package digest in the reserved `signatures/` directory, using an established
mechanism (for example CMS with X.509 certificates or a Sigstore bundle). No custom cryptographic scheme is defined. Until then, hosts
that need authenticity obtain packages from a trusted channel (an app bundle, a signed installer, an HTTPS origin they control).

## 12. Loading API

Language-neutral operations (each SDK follows its own naming conventions and idioms):

| Operation | Meaning |
|---|---|
| `open(input, options) → pack` | Reads the end record, central directory and manifest; runs §10.1 and §10.3; decodes nothing else |
| `pack.manifest`, `pack.digest` | Parsed manifest; package digest |
| `pack.characters`, `pack.scripts`, `pack.resources` | Entry metadata (ids, names, languages, types, sizes) |
| `pack.validate(level, scriptChecker?) → report` | §12.1 |
| `pack.openCharacter(id) → CharacterSource` | Reads and verifies the entry, then calls the existing ACS reader; the result is loaded into any AgentHost by existing APIs |
| `pack.readScript(id, languages?) → { text, language }` | Verified script text; parsing is the CharacterScript module's job |
| `pack.readResource(id, languages?) → { bytes, type, language }` | Verified bytes |
| `pack.close()` | Releases the input; entries already returned stay valid |

| Input | .NET | TypeScript | Swift |
|---|---|---|---|
| File | path | — (browser) / bytes in Node.js | `URL` (memory-mapped `Data`) |
| Byte buffer | `ReadOnlyMemory<byte>` | `ArrayBuffer`, `Uint8Array` | `Data`, `[UInt8]` |
| Stream | seekable `Stream`; a non-seekable one is buffered up to the package size limit + 1 byte, and a stream longer than the limit is `size-limit` | — | `FileHandle` |
| Browser file | — | `Blob`/`File` (random access with `slice`) | — |
| Network response | the host passes bytes or a stream | the host passes `await response.blob()` | the host passes `Data` |

Opening never decodes characters, never inflates more than the manifest and needs no writable filesystem, so it works in browsers and
sandboxed iOS applications. Every entry is read only when it is requested (lazy loading). Entry reads are asynchronous in TypeScript
(`Blob` and `DecompressionStream` are asynchronous) and synchronous elsewhere. A pack is immutable and safe to read from several threads.

### 12.1 Validation levels

| Level | Checks | Needs |
|---|---|---|
| `structure` | everything `open` checks: §10.1, §10.3, §14 | the Pack module only |
| `content` | + every entry read as in §10.2 (inflation, CRC-32, SHA-256, content checks); the header of every ACS file decoded under the host's ACS decode limits (§13) (signature, GUID against `guid`, animation and state names); every script **parsed**, its `Version` header compared with `requires.characterScript` (`script-version`, only for scripts that parse; a script the parser refuses with `unsupported-version` is `script-invalid` with that CharacterScript code), its `Public Sub` names compared with `entries` (`script-entries`) | the Pack module; a script checker for the script steps |
| `deep` | + every ACS file decoded completely: every animation prepared and checked as the runtime would before playing it (images, composition), and an ACS 1.5 file with an unavailable animation (ACS15.md §7) reported as `character-invalid` with the detail `legacy-<category>`; every script **validated** against an environment made of the package's characters (animation and state names from the ACS headers) and resources (ids, languages, types; for a language-neutral script variant every resource variant, for a script variant in language L the variant of each resource id that §9 selects for L): references (`script-reference`), host requirements (`script-requirements`), the CharacterScript static and resolution rules (`script-invalid`); entry parameters across variants (`script-variant-mismatch`, warning); the MP3 duration estimate (§8.1, `audio-duration-mismatch`, warning) | as `content` |

The report lists the diagnostics and a **result**: `valid`, `invalid` (any error) or `valid-unchecked` (no error, but some part could
not be checked). Without a script checker, or with one whose `supportedVersion` is lower than `requires.characterScript`, the script
steps are not performed: each script gets the warning `script-unchecked` and the result can be at best `valid-unchecked` — never
`valid`. Host interfaces are known only to the host: their members are checked only if the host passes interface descriptions to the
checker; otherwise the CharacterScript warning `unchecked-member` is reported and the result is again `valid-unchecked` (CS §10.2), as
it is for `unchecked-name`. CharacterScript warnings are reported with their own codes.

### 12.2 Script checker contract

The Pack module does not depend on the CharacterScript module, and the CharacterScript module does not depend on the Pack module;
neither the ACS reader nor the runtime core depends on either. The pack defines a small **port**; a **bridge** in the integration
layer, which depends on both modules, implements it with the CharacterScript `parse` and `validate` operations (CS §10.1). There is no
circular dependency, and the Pack module works alone for players that only show characters. *Note:* the bridge is small; the .NET SDK
ships it as its own package, `CharacterRuntime.ScriptPack`, which depends on `CharacterRuntime.Script` and `CharacterRuntime.Pack`;
other SDKs may provide it as a function or a small target.

The bridge also builds the CharacterScript **resolver** (CS §8.1, §10.3) from an opened pack and the language of the running script
variant: `LoadCharacter` resolves the pack's characters (`openCharacter`), `LoadResource` and `LoadResString` its resources
(`readResource` with the language selection of §9). A script whose `requires.characterScript` is above the bridge's
`supportedVersion` is reported as `script-unsupported` without parsing (§14).

| Port member | Meaning |
|---|---|
| `supportedVersion` | the highest CharacterScript `major.minor` the checker implements |
| `check(request) → result` | analyses one script variant; never throws for problems in the script |

`request` (plain data): the script text (already verified by §10.2); the script entry (id, language, `entries`, `hostCharacters`,
`hostObjects`); the level (`content` or `deep`); for `deep` the **environment**: the package's characters (`id`, animation names,
state names) and the resources visible to this variant (`id`, the resolved language, `type`, `durationMs`), plus any host interface
descriptions the caller supplies. `result` (plain data): the CharacterScript diagnostics (code, severity, span; CS §16.3) and the
**facts** the pack compares with the manifest — the `Version` header, the `Public Sub` names with their parameters, the `LoadCharacter`,
`LoadResource` and `LoadResString` ids, the `HostCharacter` names and the `HostObject` names with their declared interface types.

The pack maps the result: `character-unresolved` and `resource-unresolved` become `script-reference`; every other CharacterScript error
becomes `script-invalid` carrying the CharacterScript code (also `unsupported-version`, for which there are no facts); the facts produce `script-version`, `script-entries` and
`script-requirements`. The bridge contract is exercised by the P05 fixtures (CF §15).

## 13. Limits

| Limit | Default | Code |
|---|---|---|
| Package size | 512 MiB | `size-limit` |
| Entries | 2,048 | `entry-limit` |
| Uncompressed size of one entry | 128 MiB | `size-limit` |
| Total uncompressed size | 1 GiB | `size-limit` |
| Manifest size; JSON depth | 1 MiB; 16 | `manifest-syntax` |
| Characters; scripts; resources | 256; 1,024; 2,048 | `manifest-invalid` |

Hosts may lower these limits. The ACS reader's own decode limits (ACS.md §10; the host's character limits, `CharacterLimits` in
.NET) and the CharacterScript limits (CS §17) still apply to the content, and `content` validation applies the ACS limits exactly as
`openCharacter` and `deep` validation do. Entries are read into memory one at a time (at most the per-entry limit); streaming reads are
deferred. *Note:* an implementation must not allocate an entry's declared size before its data arrives: output buffers grow with the
inflated data, so a forged size cannot reserve memory by itself.

## 14. Compatibility

| Case | Behavior |
|---|---|
| `characterpack` major ≠ 1 | `unsupported-version`; nothing is read |
| Minor ≤ the reader's | Unknown members are errors (`manifest-invalid`): they are typos, not extensions |
| Minor > the reader's | Unknown members are ignored with a warning (`unknown-member`); a resource with an unknown media type is the warning `unsupported-media-type`, is omitted from `pack.resources`, and `readResource` of it fails with `unsupported-media-type`. An archive entry not declared in any member the reader knows (a newer version may declare it in a member the reader does not know, for example a signature under `signatures/`) is the warning `undeclared-entry` instead of an error, but it must still pass every structural check of §10.1 (valid path, limits, ranges, no collisions); it is never exposed by the API, and `content` validation inflates it and checks its CRC-32 only. Every other check of §10 stays an error; the package opens |
| New minor versions | may add optional members, media types and reserved directories; never change the meaning of existing members or make an optional member required |
| `requires.characterScript` higher than the installed CharacterScript module, or no module | the package opens; its characters and resources work; `readScript` still returns the text, and a player that asks the CharacterScript module to run it gets `script-unsupported` from the bridge (§12.2) without parsing; validation reports `script-unchecked` (§12.1) |
| Missing optional resources | impossible by construction: every declared entry must exist (`missing-entry`); optional means "not declared" |
| Runtime release | never part of compatibility |

## 15. Diagnostics

Each diagnostic has a `code`, a `severity`, the entry `path` or manifest JSON pointer it concerns, and a non-normative message. Codes:
`archive-structure`, `unsupported-archive-feature`, `entry-limit`, `size-limit`, `invalid-path`, `invalid-entry`, `symlink`,
`duplicate-entry`, `overlapping-entries`, `decompression`, `integrity`, `missing-manifest`, `manifest-syntax`, `unsupported-version`,
`manifest-invalid`, `unknown-member` (warning), `duplicate-id`, `duplicate-path`, `missing-entry`, `size-mismatch`,
`undeclared-entry`, `unknown-id`, `invalid-reference`, `unsupported-media-type`, `content-type-mismatch`, `empty-package`,
`character-invalid`, `character-mismatch`, `script-invalid` (with the CharacterScript diagnostics), `script-reference`,
`script-entries`, `script-version`, `script-requirements`, `script-variant-mismatch` (warning), `script-unsupported`,
`script-unchecked` (warning), `path-collision`, `reserved-path`, `audio-duration-mismatch` (warning).

Severity is fixed by the code, except `undeclared-entry` and `unsupported-media-type`, which are warnings only under the newer-minor
rule of §14 (`reserved-path` for an entry under `signatures/` applies to format 1.0 only; in a newer minor such an entry is the
`undeclared-entry` warning). Validation reports every diagnostic it finds, at most 1,000, together with the total number found
(`TotalDiagnostics` in .NET), so that a truncated report is recognizable. Diagnostics are never merged: two findings with the same code and path are two diagnostics, and both count. When more than 1,000 are found, which 1,000 are listed is implementation-defined (the total stays exact); `open` and entry reads stop at the first error, in the order of
§10 (§10.3 for the manifest).

## 16. Manifest schema

JSON Schema 2020-12 for the structure. **The prose of §5–§14 is normative; the schema is a convenience that must agree with it.** If they
ever differ, the prose wins and the schema is corrected; a validator must implement the prose rules, and passing the schema alone never
makes a manifest valid. Rules the schema cannot express are checked by the validator only: uniqueness of ids per kind and of
`(id, language)`, references, entry existence, variant consistency, languages listed in `languages`, localized text containing the
first language, and the newer-minor rules of §14.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "characterpack-1.0.schema.json",
  "type": "object",
  "required": ["characterpack", "id", "version", "name", "characters"],
  "additionalProperties": false,
  "properties": {
    "characterpack": { "const": "1.0" },
    "id": { "type": "string", "maxLength": 128, "pattern": "^[a-z][a-z0-9-]{0,63}(\\.[a-z][a-z0-9-]{0,63})*$" },
    "version": { "type": "string", "maxLength": 64, "pattern": "^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)(-[0-9A-Za-z.-]+)?(\\+[0-9A-Za-z.-]+)?$" },
    "name": { "$ref": "#/$defs/text200" },
    "description": { "$ref": "#/$defs/text4000" },
    "authors": { "type": "array", "maxItems": 32, "items": {
      "type": "object", "required": ["name"], "additionalProperties": false,
      "properties": { "name": { "type": "string", "maxLength": 200 }, "url": { "type": "string", "maxLength": 500, "pattern": "^https://" },
                      "email": { "type": "string", "maxLength": 200 } } } },
    "copyright": { "type": "string", "maxLength": 500 },
    "license": { "type": "string", "maxLength": 200 },
    "licenseText": { "$ref": "#/$defs/id" },
    "languages": { "type": "array", "minItems": 1, "maxItems": 64, "uniqueItems": true, "items": { "$ref": "#/$defs/language" } },
    "preview": { "$ref": "#/$defs/id" },
    "icon": { "$ref": "#/$defs/id" },
    "defaultCharacter": { "$ref": "#/$defs/id" },
    "defaultScript": { "$ref": "#/$defs/id" },
    "requires": { "type": "object", "additionalProperties": false, "required": ["characterScript"],
      "properties": { "characterScript": { "type": "string", "pattern": "^(0|[1-9][0-9]{0,2})\\.(0|[1-9][0-9]{0,2})$" } } },
    "characters": { "type": "array", "maxItems": 256, "items": { "$ref": "#/$defs/character" } },
    "scripts": { "type": "array", "maxItems": 1024, "items": { "$ref": "#/$defs/script" } },
    "resources": { "type": "array", "maxItems": 2048, "items": { "$ref": "#/$defs/resource" } }
  },
  "dependentRequired": { "scripts": ["requires"] },
  "$defs": {
    "id": { "type": "string", "pattern": "^[a-z][a-z0-9-]{0,63}$" },
    "language": { "type": "string", "maxLength": 35, "pattern": "^[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*$", "not": { "pattern": "^[Uu][Nn][Dd]$" } },
    "path": { "type": "string", "maxLength": 200, "pattern": "^[a-z0-9_-]([a-z0-9._-]{0,62}[a-z0-9_-])?(/[a-z0-9_-]([a-z0-9._-]{0,62}[a-z0-9_-])?){0,7}$" },
    "sha256": { "type": "string", "pattern": "^[0-9a-f]{64}$" },
    "size": { "type": "integer", "minimum": 0, "maximum": 134217728 },
    "text200": { "oneOf": [ { "type": "string", "minLength": 1, "maxLength": 200 },
      { "type": "object", "minProperties": 1, "propertyNames": { "$ref": "#/$defs/language" }, "additionalProperties": { "type": "string", "minLength": 1, "maxLength": 200 } } ] },
    "text4000": { "oneOf": [ { "type": "string", "maxLength": 4000 },
      { "type": "object", "minProperties": 1, "propertyNames": { "$ref": "#/$defs/language" }, "additionalProperties": { "type": "string", "maxLength": 4000 } } ] },
    "entry": { "type": "object", "required": ["path", "size", "sha256"],
      "properties": { "path": { "$ref": "#/$defs/path" }, "size": { "$ref": "#/$defs/size" }, "sha256": { "$ref": "#/$defs/sha256" } } },
    "character": { "allOf": [ { "$ref": "#/$defs/entry" } ], "type": "object", "required": ["id"], "unevaluatedProperties": false,
      "properties": { "id": { "$ref": "#/$defs/id" }, "name": { "$ref": "#/$defs/text200" }, "description": { "$ref": "#/$defs/text4000" },
        "languages": { "type": "array", "maxItems": 64, "items": { "$ref": "#/$defs/language" } },
        "preview": { "$ref": "#/$defs/id" }, "icon": { "$ref": "#/$defs/id" },
        "guid": { "type": "string", "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$" } } },
    "script": { "allOf": [ { "$ref": "#/$defs/entry" } ], "type": "object", "required": ["id", "entries"], "unevaluatedProperties": false,
      "properties": { "id": { "$ref": "#/$defs/id" }, "language": { "$ref": "#/$defs/language" }, "title": { "$ref": "#/$defs/text200" },
        "entries": { "type": "array", "minItems": 1, "maxItems": 256, "uniqueItems": true, "items": { "type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,254}$" } },
        "hostCharacters": { "type": "array", "maxItems": 64, "uniqueItems": true, "items": { "type": "string", "maxLength": 64 } },
        "hostObjects": { "type": "array", "maxItems": 64, "items": { "type": "object", "required": ["name", "interface"], "additionalProperties": false,
          "properties": { "name": { "type": "string", "maxLength": 64 }, "interface": { "type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,254}$" } } } } } },
    "resource": { "allOf": [ { "$ref": "#/$defs/entry" } ], "type": "object", "required": ["id", "type"], "unevaluatedProperties": false,
      "properties": { "id": { "$ref": "#/$defs/id" }, "language": { "$ref": "#/$defs/language" }, "description": { "$ref": "#/$defs/text4000" },
        "type": { "enum": ["image/png", "image/jpeg", "audio/wav", "audio/mpeg", "text/plain", "text/markdown", "application/json"] },
        "durationMs": { "type": "integer", "minimum": 1, "maximum": 600000 } },
      "if": { "properties": { "type": { "const": "audio/mpeg" } } }, "then": { "required": ["durationMs"] },
      "else": { "not": { "required": ["durationMs"] } } }
  }
}
```

The schema describes format 1.0 as written by a 1.0 writer; a reader applies §14 for higher minor versions before schema validation.

## 17. Decisions

All decisions of CharacterPack 1.0 are approved by the owner and are normative text of this document.

**Format decisions:** the ZIP container with the `.charpack` extension (§2, former O-1); the manifest (§5); SHA-256 for every entry
(§11, former O-2); lowercase ASCII paths (§6.1, former O-3); no undeclared entries (§10.3, former O-4, with the newer-minor rule of
former O-11, §14); no ZIP64 (former O-5); no encryption; bounded decompression (§10.2); no external URLs (§6.3); lazy loading (§12);
language variants (§9); host requirements in script entries (former O-10); the system zlib on Apple platforms with no custom DEFLATE
decoder (§2.3, former O-7, narrowed on 2026-12-03); independent Pack and CharacterScript modules (§12.2); MP3 recorded speech with `durationMs` and runtime
extension R3 (§8.1, former O-8); `application/json` as the generic data type (former O-6) and exact tiling (former O-9).

**Consistency resolutions**, approved by the owner on 2026-12-02:

| Id | Subject | Rule |
|---|---|---|
| C-1 | script steps of validation | they go through the script checker port (§12.2); without it they are reported as unchecked, never as valid (§12.1) |
| C-2 | `requires.characterScript` | required whenever `scripts` is present; each script's `Version` header is checked against it (§5.2) |
| C-3 | host requirements of a script | a complete declaration, equal to what the script uses (`script-requirements`, §5.4) |
| C-4 | language variants | the same entries and host requirements per script id, the same type per resource id; languages must be listed; `und` is not allowed (§5.4, §5.5, §6.2) |
| C-5 | `signatures/` | not allowed in 1.0 (`reserved-path`); a newer minor version's entries there are warnings that still pass §10.1 (§6.1, §14) |
| C-6 | schema and prose | the prose wins; `durationMs` exactly on `audio/mpeg` (§5.5, §16) |
| C-7 | data descriptors | the form that matches and tiles; local fields under flag bit 3 are 0 or equal to the central record (§10.1) |
| C-8 | end record and trailing data | the end record is the last end signature and its comment ends the archive (no signature after it, in the comment or overlapping its fields; refined on 2026-12-03); nothing after the comment; trailing bytes inside an entry are `decompression` (§10.1, §10.2) |
| C-9 | invalid entries | the entry alone is unavailable; content checks on every read; script error 1042 (§10.2) |

**Security resolutions** under the owner's policies of 2026-12-03 (no ambiguous end record or central directory; no conflicting entry paths
between compliant readers; no symlinks or special files from any writer):

| Id | Subject | Rule |
|---|---|---|
| C-10 | path-altering extra fields | the Unicode Path extra field (0x7075) is refused in central and local headers (`unsupported-archive-feature`); no alternative name is ever resolved (§10.1) |
| C-11 | file types | the Unix file type in the external attributes is checked under every made-by host, together with the MS-DOS directory attribute on files (§10.1) |

The CharacterScript decisions D-13 … D-17 (CS §20.1) do not change the package format. Verification item V-5 is resolved by the method of §10.2 step 1 (§2.3).

## 18. Deferred features

Digital signatures (§11.3); external resources and URLs; dependencies on other packages; localized string tables; script lip-sync cue
sidecars (mouth cues for MP3 speech); compressed audio other than MP3 (AAC, Opus); streaming reads of large entries; per-character package-level defaults (position, scale) for players; streaming
installation of partially downloaded packages; delta updates.

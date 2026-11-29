# CharacterRuntime conformance suite

The conformance suite, its fixture format and the canonical trace format (protocol `characterruntime-conformance/1`). An
implementation proves that it behaves as [ACS.md](ACS.md), [ACS15.md](ACS15.md) and [Runtime.md](Runtime.md) specify by executing
every fixture and reproducing every expected result. The format is language-independent: every implementation produces the same
bytes and hashes. Sections of this document are cited as **CF §n**.

## 1. Principles and evidence labels

* A fixture is an **input** and an **expected canonical result**. An implementation executes the input with its own runtime, builds
  the canonical result and compares it — as a value, or by its SHA-256.
* Results contain **only deterministic, specified quantities**: logical times of a manual clock, indexes, codes, hashes of decoded
  data. They contain no wall-clock time, no platform or implementation name, no error message text, no display names, no font or
  layout metrics, and no output of a real speech engine.
* **No floating-point numbers appear anywhere.** Every real quantity is written as an integer number of thousandths of its unit (§3.3).
* Text (messages, request display names, voice decisions, event descriptions) is never normative. **Codes are.**

Every fixture carries a `label` saying what its rules rest on (the labels of the specifications in brackets):

| `label` | Meaning |
|---|---|
| `verified-native` | verified on Microsoft Agent 6.1 x86 and x64 (**N**) |
| `binary-fact` | confirmed binary fact: corpus measurement, exact consumption, ACD pairs (**F**) |
| `characterruntime` | CharacterRuntime's own documented behavior: native behavior unknown, a native defect, or deliberately modern (**CR**) |
| `verified-native+characterruntime` | a natively verified rule whose remaining details are CharacterRuntime behavior |

Platform-dependent behavior (**P**) and unknown fields (**U**) are outside conformance. A fixture labelled `verified-native` tests a
rule with native evidence; its expected values are still produced by the reference implementation and reviewed against the rule (and,
for LZ, against an independent token model and natively decoded vectors).

## 2. Repository layout and manifest

```
manifest.json                 {"format", "suiteSha256", "fixtures":[{"id","file","sha256"}], "inputs":[{"name","file","sha256","length"}]}
inputs/<name>.b64             standard base64 (RFC 4648 §4) of one binary input, in lines of 100 characters; whitespace is ignored
fixtures/C01 … C14/<id>.json  one fixture per file
vectors/RandomVectors.json    random-generator test vectors (Runtime.md §3)
tools/random-vectors/         independent Python and JavaScript checks of the vectors
```

`manifest.format` is `"characterruntime-conformance/1"`. `manifest.fixtures[].sha256` is the fixture's `expectedSha256`;
`manifest.inputs[].sha256` and `length` describe the decoded bytes. `manifest.suiteSha256` is the digest a conforming implementation
must reproduce: SHA-256 of the UTF-8 text made of one line `<id> <expectedSha256>` + LF (U+000A) per fixture of the manifest, in
ordinal order of the ids (§8). A manifest whose `suiteSha256` does not match its fixture list is invalid.

The inputs are synthetic characters (0.3–7 KB each): a baseline ACS 2.1 character, a character with a state for every runtime request
kind, characters for branching, exit, return, presentation, metadata and limit cases, and synthetic ACS 1.5 files. **No third-party
character is distributed.** Every input byte is produced by the fixture generator (§11).

## 3. Canonical values

### 3.1 Value model

A value is `null`, `true`/`false`, an integer (64-bit signed range), a string, a list, or an object with string keys. Keys are ASCII.

### 3.2 Canonical serialization and hash

| Item | Rule |
|---|---|
| Encoding | UTF-8, no byte-order mark, no trailing newline |
| Whitespace | none outside strings |
| Object members | sorted by key in ordinal order of UTF-16 code units (keys are ASCII, so this is byte order); no duplicate keys |
| Integers | decimal, optional leading `-`, no leading zeros, no `+`, no exponent, no fraction; `-0` is written `0` |
| Strings | `"` … `"`; escapes: `\"`, `\\`, and `\u00XX` (four lowercase hexadecimal digits) for U+0000–U+001F. Every other character, including `/`, U+007F and all non-ASCII characters, is written literally in UTF-8. Unpaired surrogates are not allowed |
| Lists | `[` items separated by `,` `]`, in their defined order |
| Hash | SHA-256 of the canonical bytes, written as 64 lowercase hexadecimal digits |
| Byte hashes | every hash of binary data (pixels, samples, inputs) is SHA-256 of the bytes, lowercase hexadecimal |

Check vectors: `{}` → `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a`; `null` →
`74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b`; `[]` →
`4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945`. The object with members `b` = [1, −2, null, true, false],
`a` = the 10-character string (11 UTF-16 units) x, U+0022 ("), y, U+005C (\), z, U+000A, U+0001, U+00E9 (é), U+2212 (minus sign),
U+1F600 (one character, two UTF-16 units), `A` = {} and `aa` = 0 serializes to
`{"A":{},"a":"x\"y\\z\u000a\u0001é−😀","aa":0,"b":[1,-2,null,true,false]}` (UTF-8: é = C3 A9, − = E2 88 92, 😀 = F0 9F 98 80) with
hash `50a61e5aa2cb3571489c8cd8cb0423626044929fe4925d001c5e708569ab0679`.

Files may be stored in any readable JSON layout (the committed fixtures are indented, with short objects on one line, LF line ends):
the value is parsed and re-serialized canonically before hashing. A JSON number with a fraction or exponent is a fixture error.

### 3.3 Numbers, units and rounding

| Quantity | Unit in a result | From a real value x |
|---|---|---|
| Times (`t`, `started`, `ended`, `end`), durations (`duration`), audio offsets (`offset`) | **microseconds** | ⌊x<sub>ms</sub> × 1000 + 0.5⌋ |
| Positions (`x`, `y`, `from`, `to`, `position`, `anchor`), scale | thousandths of a logical unit | ⌊x × 1000 + 0.5⌋ |
| Frame durations in a parsed character (`ms`) | milliseconds (exact: ticks × 10) | — |
| Counts, indexes, sizes, sample rates, sample frames, palette and color words | plain integers | — |
| Script **inputs** (`ms`, `step`, `maxMs`, `x`, `y`, `speed`, speech offsets) | integer milliseconds / logical units | — |

Rounding is "half up" (⌊v + 0.5⌋). A value whose fractional part (after scaling) is within 10⁻³ of one half is **a fixture error**
(`rounding-tie`): its rounding would depend on the last bits of a floating-point computation, so the generator refuses to write such
a fixture and a runner reports it instead of rounding. Animation and request times are exact integers of milliseconds by
construction (anchor + integer offsets, Runtime.md §2); only speech-derived times (approximate lip-sync) are fractional, and they are
exact multiples of a microsecond in every committed fixture.

Culture: nothing is formatted with regional settings; integers use ASCII digits; there are no dates.

## 4. Fixtures

| Member | Meaning |
|---|---|
| `format` | `"characterruntime-conformance/1"` |
| `id` | unique, `C<nn>-<name>` |
| `group` | `C1` … `C14` (§10) |
| `kind` | the operation: `parse`, `lz`, `image`, `frame`, `mouth`, `audio`, `random`, `script` (§5, §6) |
| `title` | what the fixture verifies (not normative) |
| `rules` | references into the specifications: `ACS §n` = [ACS.md](ACS.md), `ACS15 §n` = [ACS15.md](ACS15.md), `RT §n` = [Runtime.md](Runtime.md), `CF §n` = this document |
| `label` | evidence of the tested rule (§1) |
| `input` | the operation's input (§5, §6) |
| `expected` | the canonical result |
| `expectedSha256` | the hash (§3.2) of `expected` |

Named inputs: `"character": "<name>"` refers to `inputs/<name>.b64`; `"characterSha256"` next to it is the SHA-256 of the decoded
bytes (a runner must check it). `"mutations"` (optional) is a list applied to the bytes in order before use:

| `op` | Members | Effect |
|---|---|---|
| `truncate` | `length` | keep the first `length` bytes |
| `set` | `offset`, `hex` | overwrite bytes at `offset` |
| `u16` / `u32` | `offset`, `value` | overwrite a little-endian 16-/32-bit value |
| `append` | `hex` | append bytes |
| `insert` | `offset`, `hex` | insert bytes |

## 5. Format fixtures

An expected failure is the result `{"error": "<code>"}` (§7). There is never a message.

### 5.1 `parse` (C1, C2, C14)

Input: a character (with optional mutations). Result: the character as the runtime loads it:

| Member | Content |
|---|---|
| `format` | `"acs2"` or `"acs15"` |
| `version` | `[major, minor]` |
| `guid` | lowercase `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx` (the GUID's standard text form) |
| `width`, `height`, `transparentIndex`, `style`, `headerWord` | header fields (`headerWord` = the u32 after Style) |
| `names` | list of `{language, name, description, extra}` in file order |
| `palette` | `{count, sha256}`: SHA-256 of the palette words as stored, four bytes each (little-endian u32: blue, green, red, reserved) |
| `states` | list of `{name, animations}` sorted by `name` (ordinal); names exactly as stored |
| `animations` | list in file order of `{name, storedName, returnType, returnName, trailingBytes, frames}` |
| frame | `{ms, sound, exit, layers: [[image, x, y]…], branches: [[target, percent]…], mouths: [[shape, replace, imageIndex, x, y, anchorX, anchorY]…]}` |
| `imageCount`, `soundCount` | index sizes |
| `tts` | `null` or `{engine, mode, speed, pitch, voice}` with `voice` = `null` or `{language, languageText, gender, age, style}`; GUIDs as above |
| `balloon` | `null` or `{lines, charsPerLine, foreColor, backColor, borderColor, fontName, fontHeight, fontWeight, unknownWord1, unknownWord2}` (colors as stored COLORREF words) |
| `ttsMalformed`, `balloonMalformed` | the block is present but not well formed (it is then preserved opaque) |
| `retained` | preserved data that is **not interpreted**, in reading order: `{kind, length, sha256}` (kinds: ACS.md §11) |
| `unavailable` | names of animations the file lists but cannot provide (ACS 1.5 damaged streams), sorted |

For ACS 1.5 the same model describes the loaded character (ACS15.md §6).

### 5.2 `lz` (C3)

Input: `stream` (base64), `size` (expected output bytes), optional `complete: true` (the stream must end with the end marker,
1-padding and only 0xFF bytes: the region-suffix mode, ACS.md §8). `modelSha256`, when present, is the output of an independent token
model and equals the expected hash. Result: `{length, sha256}` of the decoded bytes, or `{"error": "compression"}`.

### 5.3 `image` (C4, C5)

Input: character, `image` (index). Result: `{width, height, indices, rgba}`: `indices` = SHA-256 of the palette indices top-down,
left to right, without row padding (width × height bytes); `rgba` = SHA-256 of width × height × 4 bytes R, G, B, A top-down (the key
index is 0, 0, 0, 0; every other pixel is its palette color with A = 255).

### 5.4 `frame` (C6) and `mouth` (C7)

Input: character, `animation` (name, matched without regard to case), `frame` (index); `mouth` also `shape` (0–6).
Result: `{width, height, rgba}`: the composed canvas (character width × height × 4, straight-alpha RGBA, top-down). `mouth` adds the
record used — `image` (integer), `x`, `y` (integers) and `replace` (**boolean**: the Replace byte is 1) — or is
`{"refusal": "<code>"}` when the shape is not drawn (§7). A frame that cannot be composed is `{"error": code}` (ACS.md §7).

### 5.5 `audio` (C8)

Input: character and `sound` (index), or `wave` (base64 of a RIFF/WAVE file). Result: `{codec, sampleRate, channels, frames, pcm16}`:
`codec` = the WAVE format tag of the source, `frames` = sample frames, `pcm16` = SHA-256 of the samples as interleaved 16-bit
little-endian PCM. 8-bit PCM is widened as (sample − 128) × 256. MPEG Layer-3 (decoded by the platform) has `pcm16: null`.

### 5.6 `random` (C9)

Input: `seed`, `draws`: a list of bounds (0 = one raw 32-bit word, n > 0 = `NextInt(n)`). Result: `{state: [s0, s1, s2, s3], values}`
(the state right after seeding; Runtime.md §3).

## 6. Script fixtures (`script`, C9–C14)

### 6.1 Input

```json
{"agents": [{"id": "a", "character": "runtime", "characterSha256": "…", "seed": 0, "visible": true, …}],
 "steps":  [{"op": "play", "animation": "Greet"}, {"op": "run", "ms": 300, "step": 100}]}
```

Agents are created in list order on one host with one manual clock starting at 0, and are advanced in that order.

| Agent member | Default | Meaning |
|---|---|---|
| `id` | — | the agent's name in the result (process-wide agent numbers never appear) |
| `character`, `characterSha256`, `mutations` | — | the character file |
| `seed` | 0 | seed of the agent's random generator (Runtime.md §3) |
| `samples` | — | a list of percent samples that replaces the generator (scripted random source; bounded integers are drawn from it by the documented rejection, Runtime.md §3); running out of samples is a fixture error |
| `visible` | true | initial visibility (Visible or Hidden) |
| `x`, `y` | 0 | initial position |
| `idle` | false | `true` = default idle options; an object `{firstDelayMs, intervalMs, plays}` sets them |
| `soundEffects` | true | frame sound effects |
| `speed` | 400 | default movement speed (units per second) |
| `speechProvider` | false | attach the scripted speech provider (§6.4) |
| `speechEnabled` | unset | `true`/`false`; unset follows the character's Style TTS bit |
| `voice` | — | explicit voice id |
| `balloon` | Style | word balloons on or off |

Every agent has a recording sound-effect output and a recording speech output (§6.2 `audio`).

Steps (`agent` is optional and defaults to the first agent):

| `op` | Members | Call |
|---|---|---|
| `play` | `animation`, `interrupt` | Play |
| `playState` | `state`, `interrupt` | PlayState |
| `show`, `hide` | `fast` | Show, Hide |
| `moveTo` | `x`, `y`, `speed` | MoveTo |
| `gestureAt` | `x`, `y` | GestureAt |
| `speak` | `text`, `speech` (§6.4), `recorded`, `balloon`, `interrupt` | Speak (recorded: Speak with recorded content) |
| `think` | `text`, `interrupt` | Think |
| `speechReady` | — | completes the oldest deferred synthesis |
| `wait` | `target`: a request id of the same agent, or `{agent, request}` | Wait |
| `cancel` | `request` (id or `{agent, request}`) | the request's Cancel(); the boolean result is recorded in `calls` |
| `stopAll` | `kinds`: absent (default mask), `"all"`, or a list of kind names | StopAll; the count is recorded in `calls` |
| `reset`, `pause`, `resume`, `dismissBalloon` | — | the same-named calls |
| `setPosition` | `x`, `y` | SetPosition |
| `set` | `idle`, `soundEffects`, `balloon`, `speechEnabled` | session settings |
| `unload` | — | remove and dispose the agent |
| `advance` | `ms` | advance the clock by `ms` (may be 0), then advance the host **once** |
| `run` | `ms`, `step` (default 10) | repeat `advance` with `step` (the last one shorter) until `ms` have passed |
| `runUntilIdle` | `step` (10), `maxMs` (30000) | advance the host once at the current time; then, while any loaded agent has a running or queued request and less than `maxMs` passed, advance by `step` |

Only `advance`, `run` and `runUntilIdle` advance the host. Every other step is just its call: events it causes (also at its own
logical time) are returned by the **next** host advance, in their place in that advance's order; `frames` are sampled only after a
host advance. Step numbers (`calls[].step`) are **zero-based** indexes into `steps`.

Request ids are the ids the runtime assigns: 1, 2, 3 … per agent in submission order (idle requests the runtime creates itself take
ids from the same sequence). A call that throws because of misuse is recorded in `calls` as
`{"step", "op", "throws": "invalid-argument" | "disposed"}`. An agent that cannot be created (for example a character with duplicate
animation names, ACS.md §3) makes the whole result `{"error": "invalid-argument"}`.

### 6.2 Result

| Member | Content |
|---|---|
| `events` | every typed event returned by the host's advance calls, in the order returned (per advance: agents in host order; per agent: by logical time, ties in causal order) |
| `requests` | every request the script submitted, by agent and id: `{agent, id, kind, status, reason, code, started, ended}`; `status` ∈ queued, running, completed, cancelled, failed; `reason` ∈ none, completed, cancelled-by-caller, interrupted, stopped, disposed, failed; `code` = the failure code or null |
| `frames` | after each host advance, for each loaded agent in host order: a sample `{t, agent, animation, frame, mouth, blank, visible, x, y, image}` is recorded when **any member other than `t`** (the canonical, rounded values) differs from that agent's previous sample; the first sample of an agent is always recorded. `t` is the **clock** time of the sample; `animation`/`frame` are −1 when nothing is presented; `mouth` is a shape 0–6 or null; `image` is the key into `images`, or null when there is nothing to draw |
| `images` | always present; an object with one member per agent **that composed at least one image** (`{}` when none did). Per agent: `"<animation>/<frame>"` or `"<animation>/<frame>/<mouth>"` → SHA-256 of the composed RGBA canvas (§5.4), or `"error:<code>"` |
| `audio` | what was sent to the outputs: `{t, agent, channel, op: "play", pcm16, duration, offset}` and `{t, agent, channel, op: "stop"}` (a stop is recorded only when it cuts a clip that is still sounding). `t` is the clock time of the call; `channel` ∈ effects, speech |
| `calls` | results of `cancel` and `stopAll`, and thrown misuse: `{step, op, result}` |
| `final` | per agent: `{visibility, x, y, idleLevel, animation, frame, blank, active, queued, paused, balloon}` or `{"unloaded": true}`. `idleLevel` is the level the next idle animation would use, whether or not idle is enabled: the current level of the progression, initially the lowest level (1–3) whose state has a usable animation, and 0 when the character has none. `active` is the running request's id or null; `queued` a count; `balloon` whether a balloon is visible |
| `end` | the clock time at the end |

### 6.3 Events

Every event has `t` (its logical time), `agent` and `type`:

| `type` | Members |
|---|---|
| `request-queued` | `request`, `kind` |
| `request-started` | `request`, `kind`, `animation` (index of the request's own animation, −1 = none) |
| `request-completed` | `request`, `kind` |
| `request-cancelled` | `request`, `kind`, `reason` |
| `request-failed` | `request`, `kind`, `code` |
| `animation-started` | `request`, `animation`, `frame`, `cause` ∈ animation, named-return, interrupt-exit, release-exit |
| `frame` | `request`, `animation`, `frame`, `return` (exit path or return), `resting` (a resting image: no duration, no sound cue) |
| `sound-cue` | `request`, `animation`, `frame`, `sound` |
| `state-requested` | `request`, `state` (the state name as stored in the character) |
| `paused`, `resumed` | — |
| `visibility` | `value` ∈ hidden, showing, visible, hiding |
| `idle-level` | `level` |
| `move-started` | `request`, `from`, `to`, `duration` |
| `move-ended` | `request`, `position`, `completed` |
| `position` | `position` |
| `scale` | `scale` |
| `speech-started` | `request`, `text`, `voice` (voice name or null), `lipSync` ∈ none, provider-visemes, phonemes, recorded-cues, approximate, `duration` |
| `speech-word` | `request`, `word`, `start`, `length` (UTF-16 offsets into the text) |
| `speech-ended` | `request`, `completed` |
| `mouth` | `request`, `shape` (0–6 or null = the frame's own mouth) |
| `balloon` | visible: `request`, `visible`, `kind` ∈ speech, thought, `revealed`, `complete`, `lines` (count of wrapped lines), `visibleLines` (list of strings), `anchor`; hidden: only `visible: false` |
| `runtime-error` | `source` ∈ speech, speech-audio, exit-cycle, return-skipped |

A request that fails **at submission** (unknown, unavailable or invalid animation, unknown or unusable state, `resource`,
`queue-limit`) produces only `request-failed` — no `request-queued` and no `request-started`; its `started` is null and its `ended`
is the submission time. A request that fails when it starts or while it runs has `request-queued` and `request-started` first.

Request kinds: play, state, show, hide, move, gesture, speak, think, wait, idle. Zero-duration (control) frames produce no event;
their effect is visible in the frames that follow and in `frames`.

### 6.4 Scripted speech

With `speechProvider: true` the agent's provider offers two voices, in this order: `conformance-en-US-female` ("Conformance English",
en-US, female) and `conformance-cs-CZ-male` ("Conformance Czech", cs-CZ, male). A `speak` step's `speech` object is what the provider
returns for that call (and, with `recorded: true`, the recorded content):

| Member | Meaning |
|---|---|
| `durationMs` | speech duration |
| `words` | `[[offsetMs, textStart, textLength]…]` word marks |
| `visemes` | `[[offsetMs, shape or null]…]` mouth cues in ACS shapes |
| `phonemes` | `[[offsetMs, durationMs, ipa]…]` |
| `audio` | true: silent 8 kHz, 8-bit, mono PCM of `durationMs` (8 samples of value 0x80 per millisecond) |
| `fail` | the synthesis fails |
| `deferred` | the synthesis completes only at a later `speechReady` step |

Real speech engines are outside conformance: their voices, audio and timing are platform-dependent by definition.

## 7. Codes

**Format errors** (`{"error": code}`; the code of the first failed check, ACS.md §2 and §10, ACS15.md §7): `signature`,
`unsupported-format`, `unsupported-version`, `bounds`, `limit`, `string-terminator`, `unsupported-string`, `duplicate-state`,
`asset-reference`, `container`, `legacy-version`, `legacy-envelope`, `legacy-compression`, `legacy-structure`, `image-index`,
`image-bounds`, `image-length`, `image-limit`, `unsupported-image`, `unsupported-region`, `palette`, `compression`, `animation-index`,
`frame-index`, `sound-index`, `mouth-record`. (`layer-limit`, `image-cache-limit` and `animation-limit` exist in implementations only
in diagnostics of request checks and whole-animation exports; they never appear in a canonical result.) Sounds: `not-supported` (not
RIFF/WAVE, a codec that is not decoded, longer than 60 s) and `invalid-argument` (a malformed supported file).

**Mouth refusals** (`{"refusal": code}`), checked in this order: `mouth-shape` (shape not 0–6), `mouth-no-layers`,
`mouth-too-many-records` (more than seven), `mouth-shape-missing`, `mouth-shape-duplicate`, `mouth-image-out-of-range`,
`mouth-replace-flag` (Replace byte above 1).

**Request failures** (`code` of a failed request, Runtime.md §4.2): `unknown-animation`, `unavailable-animation`,
`invalid-animation`, `unknown-state`, `state-unusable`, `resource`, `queue-limit`, `update-limit`, `transition-limit`,
`effect-duration`, `random-sample`, `refused`.

**Runner errors** (never an expected outcome): a fixture a runner cannot execute yields `{"runnerError": code}` (`input-hash`,
`fixture`, `fixture-kind`, `rounding-tie`, `random-exhausted`, `non-finite`), which never matches an expected value.

## 8. Result files and the suite digest

A runner writes one result file per run:

```json
{"format": "characterruntime-conformance-result/1", "implementation": "…", "platform": "…",
 "total": …, "passed": …, "failed": 0, "suiteSha256": "…", "expectedSuiteSha256": "…",
 "groups": {"C1": {"passed": …, "total": …}, …},
 "fixtures": [{"id": "…", "pass": true, "sha256": "…"}, …]}
```

`suiteSha256` = SHA-256 of the UTF-8 text made of one line `<id> <sha256 of the actual result>` + LF per fixture, in ordinal id
order. `expectedSuiteSha256` is the same over the expected hashes and equals `manifest.suiteSha256` when every fixture was run.
`implementation` and `platform` are free text and **are not part of any hash**. Two runs agree exactly when their `suiteSha256` are
equal; an implementation conforms when its `suiteSha256` equals `expectedSuiteSha256`. A failed fixture also carries
`expectedSha256`, `difference` (the path of the first difference) and `actual`.

## 9. Excluded from results

| Excluded | Reason |
|---|---|
| Message and detail text, request display names, voice decision text | wording is not a contract; codes are |
| Wall-clock times, platform, runtime and implementation names | not deterministic; only in the unhashed header of a result file |
| Stops of an output that is not sounding | output protocol, not behavior |
| Scheduler-internal records (control frames, queue clearing) | not part of the typed event contract; their effect is in `frames` |
| Balloon geometry, fonts, colors as rendered; image scaling; window placement | platform presentation (Runtime.md §20) |
| Real speech synthesis, audio device timing | platform services (Runtime.md §20) |

Nothing else is excluded: an unexpected member or event is a difference.

## 10. Catalogue C1–C14

| Group | Subject | Kind | Fixtures | Covers |
|---|---|---|---:|---|
| C1 | Parse | `parse` | 11 | ACS 2.1 (all header parts, TTS, balloon, icon, names, trailer, unusual records) and ACS 1.5 (1.30, 1.31, damaged streams) as canonical metadata; retained blocks by kind, length and hash |
| C2 | Malformed input | `parse` + mutations | 24 | signatures, versions, locators, counts, strings, references, truncation, duplicate states, ACS 1.5 container → error codes |
| C3 | LZ decode | `lz` | 61 | every distance class and boundary (1 … 1,053,247), length boundaries k = 0…11, far lengths, overlaps, bit alignments, end marker and guard variants, k ≥ 12, malformed streams, size policy; three streams decoded natively by Microsoft Agent 6.1 |
| C4 | Image decode | `image` | 19 | raw and LZ records, padding, region suffix, undecodable flags, bounds, limits, ACS 1.5 images |
| C5 | Palette / RGBA | `image` | 6 | key index, duplicate key color, reserved palette byte, index outside the palette |
| C6 | Composition | `frame` | 16 | layer order, clipping, empty frames, undecodable layers, ACS 1.5 frames, name case |
| C7 | Mouth | `mouth` | 21 | seven shapes, Replace, 32-bit image index, every refusal code |
| C8 | Audio decode | `audio` | 25 | PCM 8/16, Microsoft ADPCM, IMA ADPCM, A-law, µ-law, float, chunk handling, errors |
| C9 | Random and branching | `random`, `script` | 33 | generator vectors (seeds 0, 42, −1); branch rule: no first-weight gate, 0 % records, sums above 100, invalid targets, duplicates, backward, last frame, zero-duration frames; seeded runs |
| C10 | Requests | `script` | 80 | FIFO, all kinds, failure codes, cancel, interrupt, Wait (also across agents), StopAll masks, Reset, presentation (the nine natively verified cases), movement, gestures, sound cues, Speak/Think, balloons, voices, ACS 1.5 playback |
| C11 | Interrupt, exit paths, returns | `script` | 23 | exit N / −1 / −2 / below −2 / out of range, cycles, deferred exit cursor, requests without animation, Hide, stop during an exit path, named returns (drop, no chain, missing, self), return type 1, release exit |
| C12 | States, visibility, idle | `script` | 26 | state choice (seeded), unknown and unusable states, Show/Hide (animated, fast, missing or empty Showing), idle timing, levels, reset, hidden |
| C13 | Pause/resume and catch-up | `script` | 16 | the same script at 10/70/250/1,000 ms ticks, pause of animation, move, speech, balloon and idle, late and skipped sound cues, large gaps |
| C14 | Limits | `script`, `parse` | 10 | queue limit, per-update limit, exit-path limit, branch count, return type, move cap, character size |

Not covered by a fixture: the 100,000-transition limit and the 60-second sound policy (their traces or inputs would be megabytes);
MPEG Layer-3 (platform decoding); muted sounds on exit paths; real speech engines, fonts, windows and audio devices (platform services
by definition).

## 11. Implementing and running a runner

An implementation includes this repository (for example as a Git submodule) and proves compatibility as follows:

1. Implement the format and runtime from the specifications. Implement the canonical serialization and SHA-256 (§3; check the
   vectors there first).
2. Write a runner: read `manifest.json`; for each fixture decode its inputs (base64, check `characterSha256`, apply `mutations`),
   execute `input` according to `kind` with a manual clock and the seeded generator, and build the canonical result.
3. Compare each result with `expected` (or its hash with `expectedSha256`). Report failures with the path of the first difference.
4. Write the result file (§8). **The implementation conforms when all fixtures pass, that is, when its `suiteSha256` equals the
   `suiteSha256` of `manifest.json`.** A useful order of work: C3, the C9 random vectors, C4–C8, C1–C2, then C9–C14.
5. Never regenerate expected results from a new implementation. A difference is either a defect of that implementation or a gap in
   the specification; a gap is fixed in the specification and the fixture set together, with the diff reviewed.

The reference runner and the fixture generator are part of
[CharacterRuntime.NET](https://github.com/lubomirklimes/CharacterRuntime.NET), which includes this repository as its `conformance/`
submodule:

```
dotnet test tests/CharacterRuntime.Conformance.Tests -c Release                      # every fixture, generator reproducibility
dotnet run --project tools/ConformanceFixtures -c Release -- conformance --check     # compare the committed fixture set with the generator
```

Changing a rule: change the specification, regenerate the fixture set with the generator (`tools/ConformanceFixtures` without
`--check`), review the fixture diff, and update the hand-derived expectations of the reference implementation where the rule is
pinned.

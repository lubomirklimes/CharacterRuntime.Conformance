# CharacterRuntime conformance suite

The conformance suite, its fixture format and the canonical trace format (protocol `characterruntime-conformance/1`). An
implementation proves that it behaves as [ACS.md](ACS.md), [ACS15.md](ACS15.md) and [Runtime.md](Runtime.md) specify by executing
every fixture and reproducing every expected result. The format is language-independent: every implementation produces the same
bytes and hashes. Sections of this document are cited as **CF §n**.

The repository holds three suites with the same canonical values, hashing and digest rules: the **runtime suite** (§2–§11, groups
C1–C17), the **CharacterScript suite** for [CharacterScript.md](CharacterScript.md) and the **CharacterPack suite** for
[CharacterPack.md](CharacterPack.md) (§12–§15). Each has its own manifest and digest, so an implementation can conform to the runtime
without the optional modules.

## 1. Principles and evidence labels

* A fixture is an **input** and an **expected canonical result**. An implementation executes the input with its own runtime, builds
  the canonical result and compares it — as a value, or by its SHA-256.
* Results contain **only deterministic, specified quantities**: logical times of a manual clock, indexes, codes, hashes of decoded
  data. They contain no wall-clock time, no platform or implementation name, no error message text, no display names (except the voice names the fixture's own provider defines, §6.4), no font or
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
| `characterscript` | a rule of CharacterScript.md (its labels VB6, Restriction, Extension and Difference are not evidence labels; the rule rests on that specification) |
| `characterpack` | a rule of CharacterPack.md |

Platform-dependent behavior (**P**) and unknown fields (**U**) are outside conformance. A fixture labelled `verified-native` tests a
rule with native evidence; its expected values are still produced by the reference implementation and reviewed against the rule (and,
for LZ, against an independent token model and natively decoded vectors).

## 2. Repository layout and manifest

```
manifest.json                 {"format", "suiteSha256", "baselines":[…], "fixtures":[{"id","file","sha256"}], "inputs":[{"name","file","sha256","length"}]}
inputs/<name>.b64             standard base64 (RFC 4648 §4) of one binary input, in lines of 100 characters; whitespace is ignored
fixtures/C01 … C17/<id>.json  one fixture per file
vectors/RandomVectors.json    random-generator test vectors (Runtime.md §3)
vectors/MathVectors.json      fdlibm 5.3 vectors of the CharacterScript mathematical functions (format characterscript-math-vectors/1, §12.5)
tools/random-vectors/         independent Python and JavaScript checks of the random vectors
tools/math-vectors/           reference generator and accuracy check of the math vectors (§12.5)
script/                       the CharacterScript suite (§12)
pack/                         the CharacterPack suite (§12)
```

`manifest.format` is `"characterruntime-conformance/1"`. `manifest.fixtures[].sha256` is the fixture's `expectedSha256`;
`manifest.inputs[].sha256` and `length` describe the decoded bytes. `manifest.suiteSha256` is the digest a conforming implementation
must reproduce: SHA-256 of the UTF-8 text made of one line `<id> <expectedSha256>` + LF (U+000A) per fixture of the manifest, in
ordinal order of the ids (§8). A manifest whose `suiteSha256` does not match its fixture list is invalid.

The inputs are synthetic characters (0.3–7 KB each): a baseline ACS 2.1 character, a character with a state for every runtime request
kind, characters for branching, exit, return, presentation, metadata and limit cases, and synthetic ACS 1.5 files. **No third-party
character is distributed.** Every input byte is produced by the fixture generator (§11).

### 2.1 Baselines

A **baseline** is a named, frozen part of the runtime suite: a list of groups whose fixtures keep their ids, inputs, expected results
and hashes as long as the baseline is listed. `manifest.baselines` lists them:

```json
"baselines": [{"name": "runtime-1.0", "groups": ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11", "C12", "C13", "C14"],
               "fixtures": 371, "suiteSha256": "9c0f5d4dda9b8fb821fe5c079517816471fc1d15201810abf4230e733b6cb320"}]
```

A baseline's digest is computed exactly like `suiteSha256` (one line `<id> <expectedSha256>` + LF per fixture, ordinal id order), over
the fixtures whose `group` is one of the baseline's groups only; `fixtures` is their count. A manifest whose baseline count or digest
does not match its fixtures is invalid. `runtime-1.0` is the runtime suite as published before the extensions R1–R3 (Runtime.md §4.6,
§4.7, §16.5): adding groups C15–C17 (now 59 fixtures) changed `suiteSha256` but not this baseline. Runners report every baseline (§8).
Until the correction of mouth-cue timing (Runtime.md §15.3; Stage 14F.1, which corrected the expectation of
`C10-balloon-wrap-and-scroll`) the `runtime-1.0` digest was `a4a3d5af393b5b75080afd2358dee28be5d812adb16122c7ada3376acd0e7510`, and
until the correction of the `exit-cycle` time (Runtime.md §6; Stage 14E.1, which corrected the expectation of `C14-exit-path-limit`) it
was `05487d93fbadd80dbce423ee9569382a6daead572cd44b1813e1acf072231ccf`; the corrected digest above is authoritative.

The current runtime suite has 430 fixtures (C1–C17) and `suiteSha256`
`1ad305cb5a4676cfa3b58072afb8309862804fb7e0681cfb0e23b1b3816e8680`; the manifest is authoritative.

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
construction (anchor + integer offsets, Runtime.md §2); only speech-derived times (approximate lip-sync) and movement durations (distance ÷ speed) are fractional; they are rounded
as above, and no committed fixture has a rounding tie.

Culture: nothing is formatted with regional settings; integers use ASCII digits; there are no dates.

## 4. Fixtures

| Member | Meaning |
|---|---|
| `format` | `"characterruntime-conformance/1"` |
| `id` | unique, `C<nn>-<name>` |
| `group` | `C1` … `C17` (§10) |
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

## 6. Script fixtures (`script`, C9–C17)

### 6.1 Input

```json
{"agents": [{"id": "a", "character": "runtime", "characterSha256": "…", "seed": 0, "visible": true, …}],
 "steps":  [{"op": "play", "animation": "Greet"}, {"op": "run", "ms": 300, "step": 100}]}
```

Agents are created in list order on one host with one manual clock starting at 0, and are advanced in that order; an agent with a creation time `at` > 0 is created later (below).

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
| `at` | 0 | creation time in whole milliseconds. Agents with `at` = 0 are created before the first step. Any other agent is created when a step first moves the clock to or past `at`: the runner sets the clock to exactly `at`, creates the agent and adds it to the host after the agents created before it, without a host advance, then moves the clock on to the step's time. This applies to `advance`, `run`, `runUntilIdle` and `runDue`; in `runDue` a creation time is not a due time and is not listed. The values must not decrease along `agents` and the first agent's must be 0. An agent whose creation time the script never reaches, or a step that names an agent not yet created, is a fixture error |

Every agent has a recording sound-effect output and a recording speech output (§6.2 `audio`).

Steps (`agent` is optional and defaults to the first agent):

| `op` | Members | Call |
|---|---|---|
| `play` | `animation`, `interrupt` | Play |
| `playState` | `state`, `interrupt` | PlayState |
| `show`, `hide` | `fast` | Show, Hide |
| `moveTo` | `x`, `y`, `speed` | MoveTo |
| `gestureAt` | `x`, `y` | GestureAt |
| `speak` | `text`, `speech` (§6.4), `recorded`, `encoded` (§6.5), `balloon`, `interrupt` | Speak (recorded: Speak with recorded content; encoded: Speak with encoded audio, Runtime.md §16.5) |
| `think` | `text`, `interrupt` | Think |
| `speechReady` | — | completes the oldest deferred synthesis |
| `wait` | `target`: a request id of the same agent, or `{agent, request}` | Wait |
| `timedWait` | `ms`, `interrupt` | timed Wait (Runtime.md §4.6); a duration outside the range is recorded as thrown misuse |
| `nextDue` | `agent` (optional, **no default**) | `NextDueTime()` of that agent, or of the host when `agent` is absent (Runtime.md §4.7); the result (a time, or null; null for an unloaded agent) is recorded in `calls` |
| `cancel` | `request` (id or `{agent, request}`) | the request's Cancel(); the boolean result is recorded in `calls` |
| `stopAll` | `kinds`: absent (default mask), `"all"`, or a list of kind names | StopAll; the count is recorded in `calls` |
| `reset`, `pause`, `resume`, `dismissBalloon` | — | the same-named calls |
| `setPosition` | `x`, `y` | SetPosition |
| `set` | `idle`, `soundEffects`, `balloon`, `speechEnabled` | session settings |
| `unload` | — | remove and dispose the agent |
| `advance` | `ms` | advance the clock by `ms` (may be 0), then advance the host **once** |
| `run` | `ms`, `step` (default 10) | repeat `advance` with `step` (the last one shorter) until `ms` have passed |
| `runUntilIdle` | `step` (10), `maxMs` (30000) | advance the host once at the current time; then, while any loaded agent has a running or queued request and less than `maxMs` passed, advance by `step` |
| `runDue` | `ms` (≥ 0) | advance the host only at the times its `NextDueTime()` names, until `ms` have passed, then at the end (below); the list of times advanced at is recorded in `calls` |

`runDue` (R2). Let S be the clock time before the step and E = S + `ms`. Repeat: let N be the current clock time and D the host's
`NextDueTime()`; target = min(D, E) (E when D is null). If target > N, set the clock to target and advance the host once. If
target ≤ N and D = N, advance the host once without moving the clock; if D = N again immediately after such an advance, the runtime
is defective (Runtime.md §4.7) and the fixture fails. Otherwise (target ≤ N and D ≠ N) stop. After an advance at a target ≥ E, stop
unless `NextDueTime()` equals that target. Every time the host was advanced at is listed, in order (a time may appear twice: once
when the clock moved to it and once more for work that became due there without time passing).

Only `advance`, `run`, `runUntilIdle` and `runDue` advance the host. Every other step is just its call: events it causes (also at its own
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
| `audio` | what was sent to the outputs: `{t, agent, channel, op: "play", pcm16, duration, offset}`, for encoded speech (§6.5) `{t, agent, channel: "speech", op: "play", encoded, type, duration, offset}` (`encoded` = SHA-256 of the encoded bytes, `type` the media type, `duration` the declared duration), and `{t, agent, channel, op: "stop"}` (a stop is recorded only when it cuts a clip that is still sounding). `t` is the clock time of the call; `channel` ∈ effects, speech |
| `calls` | in step order: results of `cancel` (boolean), `stopAll` (count), `nextDue` (time or null) and `runDue` (list of times) as `{step, op, result}`, and thrown misuse as `{step, op, throws}` |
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

### 6.5 Encoded speech (R3)

A `speak` step with `encoded` speaks encoded audio with a declared duration (Runtime.md §16.5); no provider is involved:

| Member | Meaning |
|---|---|
| `data` | the encoded bytes, standard base64 |
| `type` | the media type (`audio/mpeg`; another type tests misuse) |
| `durationMs` | the declared duration |
| `sink` | what the recording speech output does with it: `plays` (default), `unsupported`, `decoder-error`, `playback-error` |
| `decodedMs` | with `plays`: how long the output sounds (default `durationMs`), so that audio longer or shorter than the declaration can be tested |

The recording output records every encoded audio it receives (§6.2 `audio`). With `plays` the audio sounds for `decodedMs` from its
offset (a stop that cuts it is recorded); with the other behaviors the output reports a problem to the runtime synchronously and does
not sound.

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
`fixture`, `fixture-kind`, `rounding-tie`, `random-exhausted`, `non-finite`, `exception` — the implementation threw), which never matches an expected value.

## 8. Result files and the suite digest

A runner writes one result file per run:

```json
{"format": "characterruntime-conformance-result/1", "implementation": "…", "platform": "…",
 "total": …, "passed": …, "failed": 0, "suiteSha256": "…", "expectedSuiteSha256": "…",
 "baselines": {"runtime-1.0": {"suiteSha256": "…", "expectedSuiteSha256": "…", "passed": …, "total": …}},
 "groups": {"C1": {"passed": …, "total": …}, …},
 "fixtures": [{"id": "…", "pass": true, "sha256": "…"}, …]}
```

`suiteSha256` = SHA-256 of the UTF-8 text made of one line `<id> <sha256 of the actual result>` + LF per fixture, in ordinal id
order. `expectedSuiteSha256` is the same over the expected hashes and equals `manifest.suiteSha256` when every fixture was run.
`implementation` and `platform` are free text and **are not part of any hash**. Two runs agree exactly when their `suiteSha256` are
equal; an implementation conforms when its `suiteSha256` equals `expectedSuiteSha256`. A failed fixture also carries
`expectedSha256`, `difference` (the path of the first difference) and `actual`.

`baselines` has one member per baseline of the manifest (§2.1): `suiteSha256` and `expectedSuiteSha256` computed as above over the
fixtures of the baseline's groups only, and their `passed` and `total` counts. An implementation conforms to a baseline when both
digests equal the baseline's `suiteSha256` in the manifest; an implementation without the extensions R1–R3 can thus still prove
conformance to `runtime-1.0`.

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

## 10. Catalogue C1–C17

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
| C15 | Timed wait (R1) | `script` | 17 | Runtime.md §4.6: a timed wait alone, after a request, hidden, `Wait(0)` inside the call and behind a running request, the range 0…600,000 ms (misuse outside), the queue limit, cancellation, interrupting and interrupted waits, `StopAll` (default mask and a mask without Wait), `Reset`, pause and submission while paused, idle suppression, host ticks of 10 and 333 ms |
| C16 | Scheduling query (R2) | `script` | 24 | Runtime.md §4.7 and §12: idle timed from an agent's creation (agent member `at`); recorded mouth cues after a fractional start (Runtime.md §15.3) at due times and in 1 ms steps; `nextDue` for frame ends and a sound clip a request waits for, movement, idle, a hidden agent, think and the balloon hide time, a timed wait, a paused agent, each agent and the host, work due at the processed time (undelivered events, a cancellation that starts the next request, a finished asynchronous synthesis, a cross-agent wait); `runDue` reproducing the events of 1 ms stepping (the scripts of C13-tick-0010 and C13-large-gap-idle, exit paths and returns, speech with pause, two agents); the exit-path limit of C14-exit-path-limit at a coarse tick, a split tick, due times and 1 ms steps, whose `exit-cycle` record is at the same time in all four |
| C17 | Encoded recorded speech (R3) | `script` | 18 | Runtime.md §16.5: timing by the declared duration with approximate lip-sync and no word marks, estimated mouth cues at fractional offsets (Runtime.md §15.3) at due times and in 1 ms steps, decoded audio longer or shorter than the declaration, a zero duration, a hidden agent, the Speaking state, cancellation, interruption, pause and resume, late starts (from an offset, skipped), an output that cannot play the type, a decoder or playback error (one `speech-audio` error per speech), misuse (another media type, a duration outside 0…600,000 ms, text over the limit), `runDue` |

C1–C14 form the baseline `runtime-1.0` (§2.1); C15–C17 test the extensions R1–R3.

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
4. Write the result file (§8), including the baseline digests (§2.1). **The implementation conforms when all fixtures pass, that
   is, when its `suiteSha256` equals the `suiteSha256` of `manifest.json`.** A useful order of work: C3, the C9 random vectors, C4–C8,
   C1–C2, then C9–C14, then C15–C17. The CharacterScript and CharacterPack suites are run the same way with their own manifests
   (§12).
5. Never regenerate expected results from a new implementation. A difference is either a defect of that implementation or a gap in
   the specification; a gap is fixed in the specification and the fixture set together, with the diff reviewed.

The reference runner and the fixture generator are part of
[CharacterRuntime.NET](https://github.com/lubomirklimes/CharacterRuntime.NET), which includes this repository as its `conformance/`
submodule:

```
dotnet test tests/CharacterRuntime.Conformance.Tests -c Release        # every fixture, generator reproducibility
dotnet run --project tools/ConformanceFixtures -c Release -- conformance [--check] [--suite runtime|script|pack] [--cross-check]
dotnet run --project tools/ConformanceFixtures -c Release -- conformance --run runtime|script|pack [--result <file>] [--full]
```

The first form regenerates the fixture sets (all suites, or the one named by `--suite`), or with `--check` compares the committed
sets with the generator; `--cross-check` adds the generator's additional consistency checks. The second form runs the reference
implementation against one suite and can write its result file (§8, §12.4) with `--result`; `--full` selects the tool's complete run
mode (see the tool's help for its exact scope).

Changing a rule: change the specification, regenerate the fixture set with the generator (`tools/ConformanceFixtures` without
`--check`), review the fixture diff, and update the hand-derived expectations of the reference implementation where the rule is
pinned.

## 12. The CharacterScript and CharacterPack suites

### 12.1 Layout and manifests

```
script/manifest.json                  {"format", "suiteSha256", "fixtures":[{"id","file","sha256"}], "inputs":[{"name","file","sha256","length"}]}
script/fixtures/S01 … S17/<id>.json   one fixture per file
script/inputs/<name>.b64              the runtime suite's synthetic characters the script fixtures use, encoded as in inputs/ (§2)
pack/manifest.json                    the same members
pack/fixtures/P01 … P06/<id>.json     one fixture per file
pack/inputs/<name>.b64                small synthetic package archives, encoded as in inputs/ (§2)
```

| Item | Rule |
|---|---|
| `format` | `"characterscript-conformance/1"` (script suite), `"characterpack-conformance/1"` (pack suite) |
| `file` members | paths relative to the repository root (for example `script/fixtures/S04/S04-rounding.json`, `inputs/runtime.b64`, `pack/inputs/pack-minimal.b64`), as in the runtime manifest |
| `inputs` | every input the suite's fixtures name, with its `name` (unique in the manifest), `file`, `sha256` and `length` of the decoded bytes. Characters are copies of runtime-suite characters in `script/inputs/` (`runtime`, `behavior`), with the same names and bytes; archives are in `pack/inputs/` |
| `suiteSha256` | computed by the rule of §2 and §8 over the suite's own fixtures. The script suite currently has 354 fixtures, digest `a19f5c23ab5c0b37e5a44a42d84011953084d51ef01ea2a76202eab50c9b32c8`; the manifest is authoritative |
| Independence | the suites do not change the runtime manifest or its digest; each suite has its own result file and digest |

### 12.2 Fixtures

A fixture has the members of §4: `format` (the suite's format), `id` (`S<nn>-<name>` or `P<nn>-<name>`), `group` (`S01` … `S17`,
`P01` … `P06`, §15), `kind` (§13, §14), `title`, `rules` (`CS §n` = [CharacterScript.md](CharacterScript.md), `CP §n` =
[CharacterPack.md](CharacterPack.md), `RT §n`, `CF §n`, `ACS §n`), `label` (`characterscript` or `characterpack`, §1), `input`,
`expected` and `expectedSha256`. Named inputs, their hashes (`characterSha256`, `archiveSha256`, `inputSha256`) and `mutations`
follow §4. The canonical values and units of §3 apply unchanged: results contain no floating-point numbers (script values of the
floating-point types are written by their bits, §12.3), and times are microseconds (§3.3). A fixture input that does not satisfy this
section is a fixture error (`{"runnerError": "fixture"}`, §7).

### 12.3 Typed script values

Script values in inputs (entry arguments, host results, host properties, host event arguments) and in results are typed:

| Type | Form | Example |
|---|---|---|
| Byte, Integer, Long | `["Byte", n]`, `["Integer", n]`, `["Long", n]` with n in the type's range | `["Integer", -32768]` |
| Boolean | `["Boolean", true]` or `["Boolean", false]` | |
| String | `["String", "…"]`: the Unicode scalar values of the string as a JSON string (§3.2) | `["String", "Ahoj, 😀"]` |
| Single | `["Single", "xxxxxxxx"]`: 8 lowercase hexadecimal digits of the IEEE binary32 bits | `["Single", "3dcccccd"]` (`CSng(0.1)`), `["Single", "80000000"]` (−0) |
| Double | `["Double", "xxxxxxxxxxxxxxxx"]`: 16 lowercase hexadecimal digits of the IEEE binary64 bits | `["Double", "3fb999999999999a"]` (0.1) |

Bits are kept exactly, including the sign of zero. Object values (`Character`, `Resource`, host objects), arrays and records never
appear: they do not cross the host boundary (CS §10.2). An input value is converted to the declared parameter or member type by the
assignment rules (CS §3.2, §10.2), so `["Long", 5]` may be passed to an `Integer` parameter.

### 12.4 Result files

A runner writes one result file per suite and run, exactly as §8 with `format` = `"characterscript-conformance-result/1"` or
`"characterpack-conformance-result/1"`, `groups` keyed by the group names of §15, and no `baselines`. The runner errors of §7 apply.
A fixture that fails the four-granularity rule (§13.6) is a failed fixture whose `difference` is `"<variant>:<path>"`, with
`<variant>` one of `step10`, `step70`, `oracle`.

### 12.5 Mathematical function vectors

`vectors/MathVectors.json` (format `characterscript-math-vectors/1`) holds bit-exact vectors for `Sin`, `Cos`, `Tan`, `Atn`, `Log`,
`Exp` and the general case of `^` (CS §6.4, §11.4): the results of fdlibm 5.3 in IEEE binary64 with round to nearest and no fused
multiply-add, each input and result written as the 16 lowercase hexadecimal digits of its bits. Every implementation of
CharacterScript reproduces every vector bit for bit; the vectors are not fixtures and are not part of a suite digest.
`tools/math-vectors/` holds the reference generator (it compiles the pinned original fdlibm 5.3 sources, checked by SHA-256 and never
committed, and checks the committed file with `--check`) and an independent accuracy check; its README gives the commands, the format
and the pinned source hashes.

## 13. Script fixtures

### 13.1 Common input members

| Member | Kinds | Meaning |
|---|---|---|
| `source` | all | the script text; the runner encodes it as UTF-8 without a byte-order mark |
| `sourceBase64` | all | instead of `source`: the exact bytes of the script (standard base64), for encoding cases (BOM, invalid UTF-8, line ends) |
| `limits` | `script-parse`, `script-validate`, `script-eval`; `scriptCreate` | host limits (CS §17) that differ from the defaults; members below |
| `seed` | `script-eval`; `scriptCreate` | the instance seed (CS §11.5), default 0 |

`limits` members (each an integer from 1 to twice the default of CS §17; any other member or value is a fixture error):

| Member | CS §17 limit | Member | CS §17 limit |
|---|---|---|---|
| `scriptSize` | script size (bytes) | `arrayElements` | elements of one array |
| `blockNesting` | block nesting | `storageCells` | storage cells of an instance (CS §17.1) |
| `parallelNesting` | `Parallel` nesting | `stringData` | string data of an instance (CS §17.1) |
| `expressionDepth` | expression depth | `callDepth` | call depth |
| `expressionNodes` | expression nodes | `statementsPerTime` | work units of an execution at one logical time (CS §17) |
| `statements` | statements in a script | `statementsPerAdvance` | not an instance limit: sets the script host's per-advance budget in work units (CS §9.3, *Partial advance*), for `script-eval`'s headless host and `script-run`'s script host; results never depend on it (CS §9.8) |
| `procedures` | procedures | `requestsPerExecution` | requests per execution |
| `moduleVariables` | module variables | `characters` | characters loaded by an instance |
| `recordTypes`, `recordFields` | record types; fields per record | `queuedEvents` | queued events per instance |
| `parameters` | parameters per procedure | | |

Positions in results are the line and column of the **start** of a diagnostic's span (CS §4.1: 1-based, columns in UTF-16 code
units). Statement ids are those of CS §16.1. Every list of diagnostics is sorted by line, column, code and then severity (ordinal);
codes are the codes of CS §16.3.

### 13.2 `script-parse` (S01, S02)

Input: the source and optional `limits`. Result: `{"tree": <canonical tree>}` (CS §16.1, §16.5) when the parser reports no error;
otherwise `{"diagnostics": [{code, line, column}]}` with every reported parse diagnostic in the order of CS §16.3 (category `parse`,
at most 100). Both the `tree` (CS §16.5) and the diagnostic results are normative.

### 13.3 `script-validate` (S03 and others)

Input: the source, optional `limits` and an optional `environment`:

| Member | Content | Absent |
|---|---|---|
| `characters` | `[{id, animations: [names], states: [names]}]`: the characters `LoadCharacter` can resolve | character ids and names are not checked |
| `resources` | `[{id, type, language?, durationMs?}]`: the resources `LoadResource`/`LoadResString` can resolve | resource ids are not checked |
| `interfaces` | interface descriptions (CS §10.2). A present member, even `[]`, means interfaces are checked: a host interface type no description names is `unknown-type` (CS §5.1) | members of host interface types are not checked (`unchecked-member`) |
| `hostCharacters` | names `HostCharacter` can bind | not checked |
| `hostObjects` | `[{name, interface}]` that `HostObject` can bind | not checked |

Result: `{"diagnostics": [{code, severity, line, column}]}` with every diagnostic of categories `parse`, `static` and `resolve`. When
parsing reports an error the result holds the parse diagnostics only (validation needs a tree).

### 13.4 `script-eval` (S04–S09, S14, S15)

Evaluation without the runtime: values, conversions, operators, formatting, built-ins, procedures, arrays, records and errors.

Input: the source, optional `entry` (default `"Main"`), `arguments` (a list of typed values by position, or an object mapping
parameter names to typed values), `seed` and `limits`. The runner validates the script without an environment (CS §16.3), then creates one instance with no characters, host objects or
resources, runs the entry and advances the script host to each `Sleep` deadline while the execution sleeps (there are no agents, so
nothing else happens). An execution that waits for anything else (an event, a request, a host call) can never continue: the run stops
there.

Result:

| Member | Content |
|---|---|
| `status` | `completed`, `failed`, `ended` (an `End` statement) or `running` (stopped at a wait that can never continue) |
| `raised` | every `RaiseEvent` in order: `[event name in its declared spelling, [typed arguments]]` |
| `errors` | every `script-error` (CS §16.4) in order: `{number, statement, handled}` |
| `error` | `null`, or the execution's final error `{number, statement}` |

In `errors` and `error`, `statement` is `null` for an error that has no statement (a frame that could not be allocated, CS §12.2).

When validation reports an error the result is `{"diagnostics": …}` as in §13.3; when `createInstance` or `run` refuses, it is
`{"refused": [codes]}` (sorted).

*Example:*

```json
{"format": "characterscript-conformance/1", "id": "S04-rounding-and-mod", "group": "S04", "kind": "script-eval",
 "rules": ["CS §6.2", "CS §6.3"], "label": "characterscript",
 "input": {"source": "Version 1.0\nEvent Out(ByVal S As String)\n\nPublic Sub Main()\n    Dim N As Long\n    N = 2.5\n    RaiseEvent Out(CStr(N) & \" \" & CStr(3.5 \\ 1) & \" \" & CStr(-7 Mod 3) & \" \" & Str$(5) & \" \" & CStr(-2 ^ 2))\nEnd Sub\n"},
 "expected": {"status": "completed", "raised": [["Out", [["String", "2 4 -1  5 -4"]]]], "errors": [], "error": null}}
```

### 13.5 `script-run` (S10–S17)

Execution with the runtime and the script host (CS §9.3), on agents created as in §6.1.

**Input.** `agents` and `steps` as in §6.1, plus:

| Member | Content |
|---|---|
| `source` / `sourceBase64` | the script |
| `bindings.characters` | `{binding name: agent id}`: the agents `HostCharacter` binds |
| `bindings.loadable` | `{character id: {character, characterSha256, mutations?}}`: the host's character resolver for `LoadCharacter` (CS §8.1); an id not listed is unresolvable (error 1031) |
| `bindings.hostObjects` | `[{name, interface, behavior, properties}]`: scripted host objects. `interface` is an interface description (CS §10.2). `behavior` maps a method name to `{"result": typed value}` (completes at once; `null` for a `sub`), `{"defer": true}` (completes at a later `hostCallComplete` step) or `{"error": {"number": n}}` (completes at once with error n, 20,000–29,999; without `number`, error 1060). An `optional` member without an entry is absent from the host (error 438); a required member without an entry is a fixture error. `properties` gives the initial value of every property; a read returns the current value, a write replaces it; property access produces no script event |
| `resources` | `[{id, type, language?, durationMs?, input, inputSha256}]` or with `base64` instead of `input`: the host's resource provider for the script (CS §10.3). The provider applies the content check of CP §8 for `type` when a resource is first used; a failure is error 1042 |

The agents are created first, then the steps run in order. A character the script loads becomes a new agent on the fixture's host
with the defaults of §6.1 except that it starts hidden (CS §8.1); in results it is named by its character id, and a character loaded
again after `Unload` by the id followed by `#` and its load number (`owl`, `owl#2`). Fixture agent ids never contain `#`.

**Steps.** The runtime steps of §6.1 may be used, on the fixture's agents, to model a host that uses a host-bound character, except
`advance`, `run`, `runUntilIdle` and `runDue`: only the script steps below move the clock.

| `op` | Members | Call |
|---|---|---|
| `scriptCreate` | `seed`, `limits`, `instance` | `createInstance` with the fixture's bindings; one per fixture, unless the fixture creates several instances, each named by `instance` |
| `scriptRun` | `entry` (default `"Main"`), `arguments`, `instance` | `instance.run`; executions are numbered 1, 2, … per fixture in start order (handler executions included) |
| `scriptCancel` | `execution` | `execution.cancel()`; the boolean result is recorded in `calls` |
| `scriptDispose` | `instance` | `instance.dispose()` |
| `reportClick`, `reportDoubleClick` | `agent`, `instance` | character input (CS §8.3) |
| `hostEvent` | `object`, `event`, `arguments` | the host object bound as `object` raises `event` with typed arguments (to every instance that observes it) |
| `hostCallComplete` | `call`, and `result` (typed value or `null`) or `error` (`{number?}`) | completes deferred host call number `call` (host calls are numbered 1, 2, … per fixture in call order); a call already completed or cancelled is ignored (CS §10.2) |
| `advance` | `target` (milliseconds, integer) | `scriptHost.advance(target)`, repeated until `reachedTarget` is true (CS §9.3, *Partial advance*) or an instance is suspended by the debugger (CS §9.3, *Paused execution*: T stays where the instance was suspended); one step advances until the target is reached unless the debugger suspends an instance |
| `debugBreakpoints` | `statements`, `instance` | `setBreakpoints(statements)` |
| `debugResume` | `instance` | `resume` |
| `debugStep` | `mode` (`into`, `over`, `out`), `instance` | `stepInto` / `stepOver` / `stepOut` |
| `debugSuspend` | `instance` | `suspend` (CS §16.6) |
| `debugCancelSuspend` | `instance` | `cancelSuspend`; the boolean result is recorded in `calls` |
| `debugInspect` | `instance`, `frames`, `module`, `elements` | the inspection operations of CS §16.6, recorded in `inspections` (below) |

`instance` is required in fixtures with several instances and absent otherwise. A refusal of `scriptCreate` or `scriptRun` (CS §10.1)
is recorded in `calls` as `{step, op, refused: [codes]}` (sorted); misuse (an `advance` to an earlier time, a step on a disposed
instance) as `{step, op, throws: "invalid-argument" | "disposed"}`.

**Result.** The members of §6.2 (`events`, `requests` — every request submitted by a step or by the script, grouped by agent in the order of the fixture's `agents`, then the agents of characters the script loaded in load order, and by id within an agent —, `frames`, `images`,
`audio`, `calls`, `final`, `end`) and:

| Member | Content |
|---|---|
| `script` | the script events (CS §16.4) in trace order (CS §9.3), each `{t, type, …}` with `t` in microseconds and the members below |
| `executions` | every execution in start order: `{execution, entry, status, error}` with `status` ∈ running, completed, failed, cancelled, ended and `error` = `null` or `{number, statement}` |

Canonical members of script events: `execution`, `statement`, `request`, `call`, `number` are integers; `agent` and an event `source`
of a character are fixture agent ids, `object` and the `source` of a host object event are binding names; `entry`, `member` and
`event` are names in their declared spelling; `arguments` and `result` are lists of typed values and typed values (`null` for none);
`status`, `by` and `reason` are the strings of CS §16.4; `script-host-result` carries `call` and either `result` (a typed value, `null` for a `sub`) or `error`: `{"number": n}` (n an integer); `code` is a failure code or `null`; `error` is `null` or `{number, statement}`, with `statement` `null` for an error without a statement (CS §12.2), as in `script-error`; `branch` is the list of the statement ids of the enclosing `Branch` headers, outermost first (`[]`
outside `Parallel`); `callStack` is a list of `{procedure, statement}`, innermost first; `source` of `script-error` is `Err.Source`.
`instance` is added to every script event and execution record in fixtures with several instances. `script-statement` events are not
recorded (conformance runs without tracing); `script-paused` is recorded (debugger steps above), and a resumption shows only
through the events that follow.

**Inspection.** A result has the member `inspections` only when the fixture has a `debugInspect` step: one record per such step, in step
order. The step's members say what is read besides the contexts: `frames`, a list of contexts `{execution, branch}` whose
`frames(context)` are recorded; `module` (boolean, default false) to record `moduleVariables()`; `elements`, a list of element pages
`{execution, branch, frame, variable, fields, start, count}` — the array is the variable named `variable` of frame `frame` (0 = innermost)
of the context `{execution, branch}`, or the module variable when `execution` is absent, followed through the record fields named in
`fields` (default `[]`), and `elements(array, start, count)` is recorded. A record is:

| Member | Content |
|---|---|
| `step` | the step index |
| `suspended`, `suspendPending` | the instance is suspended; a pause is pending |
| `contexts` | `contexts()` in order, each `{execution, branch, kind, parent, parallel, state, wait, until, procedure, statement, suspension, callStack}`: `parent` the parent's branch path or `null`; `parallel` `{statement, any, index}` or `null`; `wait` a string or `null`; `until` in microseconds or `null`; `procedure` and `statement` `null` when the context has no frame; `callStack` as in script events |
| `frames` | per requested context `{execution, branch, frames}`, each frame `{procedure, statement, variables}` |
| `module` | the module variables, or `null` when not requested |
| `elements` | per requested page, its list of elements |

A variable is `{name, type, category, passing, withEvents, line, column, value}`: `passing` `null` except for parameters; `line` and
`column` of the declared name, `null` for elements; `value` a typed value (§12.3) for a scalar, `null` for `Nothing`,
`{"character": agent}` (the fixture agent id, as for `source`), `{"resource": id}` or `{"hostObject": name}` for an object,
`{"fields": [variables]}` for a record, and `{"array": {elementType, allocated, fixed, rank, bounds, count}}` for an array, with `bounds`
a list of `[lower, upper]` pairs (`null` without storage).

### 13.6 The four-granularity rule

Every `script-run` fixture whose steps contain no host input (`reportClick`, `reportDoubleClick`, `hostEvent`, `hostCallComplete`) is
run four times:

| Variant | Execution |
|---|---|
| as written | each `advance {target}` calls `scriptHost.advance(target)` once |
| `step10`, `step70` | each `advance {target}` is replaced by calls `advance(min(T + k·10, target))` (or 70), k = 1, 2, …, ending exactly at `target`, where T is the processed time before the step; each call is repeated as in §13.5 `advance` (until `reachedTarget` or a debugger suspension), and the remaining calls of a step after a suspension return no events |
| `oracle` | each `advance` as written, with the script host in its test mode: in the loop of CS §9.3 each R2 candidate `agentHost.NextDueTime()` later than T is replaced by T + 1 ms, so the clock moves one millisecond at a time without R2; work already due at T (a candidate equal to T) is processed at T as in the normal algorithm. Work due at a non-integral time is therefore processed at the next whole millisecond (RT §4.7) |

All four must give the same `script`, `executions`, `requests`, `calls` (step indexes refer to the original steps), `inspections`, `final` and
`end`, and, **per agent**, the same `events` and the same `audio` (each agent's subsequence, in order and with its times; the
interleaving of different agents' records depends on how the runtime advances, RT §17.2). `frames` and `images` are excluded. Sound
cues are selected per advance (RT §9), so the effect clips sent can depend on the stepping when frames with sounds play while no
script waits for them; fixtures run in the four variants therefore produce no sound cue outside the requests a script awaits (the
fixture generator checks this). The as-written result is compared
with `expected`; the other variants are compared with the as-written result. This is the tick independence the blocking model claims
(CS §9.1, §9.3), and the oracle checks that the R2-driven algorithm never skips a time at which something happens. Fixtures run in
the four variants have only integral due times (the fixture generator checks this), because RT §4.7 states the equivalence of R2
stepping and 1 ms stepping for integral due times only.

### 13.7 `script-semantic` (S17)

The semantic model of CS §16.7. Input: the source, optional `limits`, an optional `environment` (§13.3), `builtins` (boolean, default
false) and `queries`, a list of `{op, line, column}` with `op` ∈ `scope`, `visible`, `symbol`, `signature` (a position, §13.1), or
`{"op": "members", "type": name}`. The runner parses the source and analyses the tree with the environment.

Result: `{"complete": boolean, "symbols": [...], "queries": [...]}`, plus `"builtins": [...]` when requested; when parsing returns no tree
the result is `{"diagnostics": …}` as in §13.2. A symbol (also a built-in name or a member) is
`{name, kind, type, container, line, column, access, entry, handler, parameters, value, withEvents, bounds, writable, request}`, every
member present and `null` where it does not apply (`line` and `column` for built-ins and members; `entry` and `withEvents` are booleans
only for procedures and module variables, `writable` only for properties and `request` only for methods); `parameters` is a list of
`{name, type, passing, optional, default}` (`passing` `null` for built-ins and members, `default` a typed value or `null`); `value` a
typed value; `bounds` a list of `[lower, upper]` pairs. Query results: `scope` → `{"procedure": name}` (`null` at module level);
`visible` → a list of `{name, kind}`; `symbol` → a symbol or `null`; `signature` → `{"callee": symbol, "argument": n}` or `null`;
`members` → a list of symbols or `null` (an unknown or undescribed type). Names in results are declared spellings.

## 14. Pack fixtures

### 14.1 Common input members

| Member | Meaning |
|---|---|
| `archive` | an input name of the pack manifest (§12.1) |
| `archiveSha256` | SHA-256 of the decoded archive bytes before mutations; the runner checks it |
| `mutations` | as §4, applied to the archive bytes |
| `limits` | optional lower limits of CP §13: `packageSize`, `entries`, `entrySize`, `totalSize` (bytes or counts) |

Paths in results are entry paths (CP §6.1), JSON pointers into the manifest (RFC 6901, beginning with `/`), or `""` for the archive as
a whole. `language` is `null` for a language-neutral entry. Diagnostic and warning lists are sorted by `path`, then `code` (ordinal).

### 14.2 `pack-open`

`open` (CP §12). Result: `{digest, characters, scripts, resources, warnings}`: `digest` = the package digest (CP §11.2);
`characters` = `[{id, path, size}]`, `scripts` = `[{id, language, entries}]`, `resources` = `[{id, language, type, size,
durationMs}]` (`durationMs` `null` when absent), each in manifest order; `warnings` = `[{code, path}]`, the warnings `open` reports
(CP §14). A failure is `{"error": code}`, the code of the first failed check in the order of CP §10.

### 14.3 `pack-read`

Input: the archive members and `reads`: `[{kind, id, languages?}]` with `kind` ∈ `character`, `script`, `resource` and `languages`
the preferred tags (default: the package's `languages`). The reads are performed in order on one opened package. Result:
`{"reads": [...]}` with, per read, `{id, language, type, sha256}` or `{"error": code}`: `language` is the selected variant's (CP §9;
`null` for characters and neutral variants), `type` is `acs2` or `acs15` for a character (the format the ACS reader detected; a
character it cannot load is `character-invalid`), `text/x-charscript` for a script and the media type for a resource, and `sha256`
is the SHA-256 of the verified entry bytes (CP §10.2). If opening fails the result is `{"error": code}`.

### 14.4 `pack-validate`

Input: the archive members, `level` (`structure`, `content`, `deep`), `scriptChecker` (`"none"`, or `{"supportedVersion": "M.m"}`:
the SDK's bridge, CP §12.2, declaring that version; a lower version models an older checker) and optional `interfaces` (interface
descriptions passed to the checker). Result: `{"result": "valid" | "invalid" | "valid-unchecked", "diagnostics": [{code, severity,
path}]}`, every diagnostic of CP §15, duplicates kept (no fixture finds more than 1,000, so the truncation choice of CP §15 is never tested). A `script-invalid` diagnostic carries the CharacterScript code as `scriptCode`
and is sorted after `code` by it; CharacterScript warnings are reported with their own code and severity `warning` at the script's
entry path, and `unchecked-member` and `unchecked-name` make the result at best `valid-unchecked`.

## 15. Catalogue S01–S17 and P01–P06

Script suite (`script-parse`, `script-validate`, `script-eval`, `script-run`):

| Group | Subject | Covers |
|---|---|---|
| S01 | Lexical | encoding (BOM, invalid UTF-8, line ends), line continuation, `'` and `Rem`, string doubling, literal types (`32767` Integer, `32768` Long, `2147483648` Double, `&HFFFF` = 65,535 Long), refused type suffixes, the `$`-form names, case-insensitive keywords, the version line and `unsupported-version`, source positions in UTF-16 code units |
| S02 | Syntax and canonical tree | every statement; single-line `If`; `Call` and the parentheses rule (`Owl.Play ("Wave")` and `Call Owl.Play("Wave")`, CS §15.5); a parenthesized `ByRef` argument; labels; `Case Is` operators; named arguments give the same tree as positional ones; `Type … End Type` |
| S03 | Static validation | declarations and `As` clauses (`missing-type`), `Set` required or not allowed, `Const` expressions and `constant-error`, `byref-type-mismatch`, `array-byval`, `record-byval`, `array-fixed`, `redim-fixed`, `index-count`, constant `LoadCharacter`/`HostObject`/`LoadResource` names, handler signatures, named arguments to built-ins (`unknown-argument`), `character-conflict`, `branch-assignment`, `invalid-in-branch`, `state-preempted`, static limits including the storage limits of CS §17.1 |
| S04 | Numeric types and conversions | Byte, Integer and Long boundaries and error 6 one step beyond (including `-(-32768)` and `Abs(-2147483648)`); unary minus on Byte; result types and promotion of every operator; Single rounding (`CSng(0.1) = 0.1` is False, `CSng(16777217)` = 16777216, double rounding of `CSng("…")`); implicit narrowing with banker's rounding; `\` and `Mod` operand rounding and signs; division by zero (11) and `0 / 0` (6); comparisons across types; bitwise operators; Boolean mixed with numbers; formatting of Single (7 digits) and Double (15 digits), thresholds and `E±XX`; `Val`, `Str$`; `CBool` text matched with ASCII case folding only (Unicode lookalikes such as U+017F are error 13) |
| S05 | Mathematical functions | bit-exact vectors for `Sin`, `Cos`, `Tan`, `Atn`, `Log`, `Exp` and `^` from fdlibm 5.3 (CS §11.4): exact zeros and signs, values next to multiples of π/2 up to the ±500,000 limit and error 5 beyond, `Log` of subnormals and of x ≤ 0, `Exp` overflow (6) and underflow, `^` with negative bases, `0 ^ -1`, overflow; `Sqr`, `Abs`, `Sgn`, `Int`, `Fix`, `Round` on negatives and halves; `Pi`; `Rnd` and `Randomize` against the RT §3 vectors; control flow that branches on results at a boundary; verification items V-2, V-6, V-7, V-8 (CS §20.2) |
| S06 | Strings and other built-ins | `+` and `&`; `Replace` with a start position; `Mid$`, `InStr`, `InStrRev` on non-BMP scalars; `UCase$` simple mapping; string limits (14) |
| S07 | Procedures and references | `ByVal` and `ByRef`; parenthesized arguments as temporaries; aliasing; elements, fields and module variables passed `ByRef`; array locking (error 10); object references `ByVal` and `ByRef`; `Optional` and named arguments; recursion with `ByRef` parameters; references surviving `Sleep` and requests |
| S08 | Arrays | fixed and dynamic arrays, explicit and negative bounds, 1 to 8 dimensions, error 9 for every index and for arrays without storage, `LBound`/`UBound` with a dimension, `ReDim` changing the rank, `ReDim Preserve` and its error 9, `Erase`, array parameters, array assignment, the order of checks of CS §5.2, allocation limits and error 7 including products that overflow 32 bits, failures leaving the array unchanged |
| S09 | Records | defaults, value copy on assignment, nesting, fixed-array fields, arrays of records with `ReDim Preserve`, `ByRef` passing of records and fields, functions returning records, `recursive-type`, `Public Type` (`not-supported`), storage cells of records |
| S10 | Sequential execution and the exact clock | `Play` blocking until terminal; request ids per agent on two characters; `LoadCharacter` (hidden start, `Show`, `Unload`, a new agent `owl#2`) and error 1031; a submission failure (1001, case 7) and a request ended by the host (1020); host requests in FIFO order with the script's (case 11); `PlayState` preempted (V-10); `Sleep` and `Sleep 0`, `Sleep` out of range (5); the V-1 twins (cases 1, 3, 4 on the `behavior` character, 5, 8, 9, 10); the clock of CS §9.3: repeated `advance` to the same time and an earlier target (misuse), a cancelled awaited request, a paused agent, a debugger breakpoint freezing T, Step Over a request, Step Into and Step Out, an infinite same-time loop failing with 1050 |
| S11 | Parallel | `Parallel` (branch start order, end with the last branch) and `Parallel Any` (losers cancelled, not an error); aliased `ByRef` writes through parameters, array elements, record fields and a `Static` local (error 1032 before any branch); the same agent through two variables (error 1030); lease passing into a nested block and back; `Parallel Any` cancelling only the losing branch's own requests; `Stop` from another branch; one random generator shared in the interleaving order; each branch's own `Err` with a handled and an unhandled error |
| S12 | Events | a `Click` handler as a new execution at idle; `DoubleClick` with an unobserved `Click` ignored; `DoEvents` running queued handlers as executions of their own; a failing handler run by `DoEvents`; an event during a pending host call; `Unload` keeping queued events; queue capacity 64 and `script-event-dropped`, FIFO handlers; `RaiseEvent` with converted arguments; re-`Set` discarding stale events in a timeout race; one host object bound to two instances; `Wait For` taking an event at its delivery time |
| S13 | Host objects | synchronous and deferred calls, completion order and a second completion ignored, properties (synchronous, no script event), an optional member absent (438, `On Error Resume Next`), host errors 20000–29999 and 1060, cancellation of a pending call |
| S14 | Errors and cancellation | `On Error GoTo`, `Resume Next` (the resumption statement, block headers as a whole), `Resume label`, `On Error GoTo 0`, `Err` and `Err.Raise`; propagation through calls and recursion; errors after `ByRef` writes; no partial assignment; errors from host calls, requests (1001–1012, 1020) and blocking points; handled errors still reported; fail-fast; `Unload`, `End`; cancellation not being an error |
| S15 | Limits | work units at one logical time (1050; the same-time loop is in S10), bulk units of string built-ins (argument lengths summed before flooring, scalar lengths, per-call floors, the 65,536 limit, nested and repeated calls), call depth (28), storage cells and string data (7, CS §17.1), string length (14), requests per execution, characters per instance, queued events |
| S16 | Resources and recorded speech | `LoadResString` and errors 1040, 1041 and 1042; `Speak … Audio:=` with WAV (the length of its audio) and MP3 (R3: exactly `durationMs`, the next request starts then); cancellation of MP3 speech |
| S17 | Debugger and tooling (CS §16.6, §16.7) | `script-run` with `debugInspect`: execution contexts (an entry, a handler, `Parallel` branches, nested branch paths, `Parallel Any` losers, states and blocking points), the suspended context in `script-paused`, frames of a selected context, the reasons `breakpoint`, `step` and `pause` and their precedence, pending pauses (withdrawal, persistence after the execution ends, no effect while suspended), no branch starting while suspended, variable categories, array metadata and element pages, recursion; `script-semantic`: scopes, visible symbols, resolution ignoring case, declarations, signatures, record and object members, built-in names, invalid and incomplete source, UTF-16 positions with CR LF and supplementary characters |

The script-run fixtures are 70 in S10–S13 and S16 (S10 31, S11 12, S12 11, S13 9, S16 7), one each in S14 and S15, and 8 in S17 (80 in all); S17 also has 5 `script-semantic` fixtures.

**V-1 twins.** Each V-1 case of S10 is a pair of fixtures: in the *queued* twin the requests are queued together; in the *script*
twin a script submits them one by one at each end time. The per-agent runtime events must be identical, except the
time of `request-queued` records, for the cases CS §9.1 marks *expected equivalent*; the specified differences have fixtures that pin
the specified script behaviour. The expected results of every pair satisfy this comparison (`events` split per agent, `request-queued` records compared without `t`), so an implementation that passes both fixtures of a pair demonstrates V-1. `audio` is not part of V-1: an effect cue reached inside a runtime step's submission is selected at the next runtime advance with its lateness (RT §9), so the twins of case 10 differ there by construction (the queued twin's cue is more than 250 ms late at its first advance).

Pack suite (`pack-open`, `pack-read`, `pack-validate`):

| Group | Subject | Covers |
|---|---|---|
| P01 | Manifest, references and languages | required members, types, version rules, unknown members by minor version, `requires` with scripts, ids, defaults, variant rules (same entries, host requirements and type; listed languages; no `und`), language selection, prose rules beyond the schema; malformed preferred tags (a range that shrinks to nothing never selects the neutral variant) |
| P02 | Archive structure and inflation | stored and deflate; data descriptors of 12 and 16 bytes, including the ambiguous form; local fields under flag bit 3; comments, a comment containing the end signature, trailing data after the end record; the end record is the last end signature (signatures overlapping the comment length, an end record as the comment, end signatures in extra fields, a comment of the maximum length); ZIP64 and encryption refused; exact tiling; truncated DEFLATE, trailing bytes after the final block, bombs stopped at the declared size (V-5); local-header offsets outside the entry ranges (into the central directory, at a central record or the end record, past the archive) and entries whose header or data reach the central directory |
| P03 | Security | traversal-like names, uppercase, device names, symlinks, duplicates, `path-collision`, overlaps, undeclared entries in 1.0 and in a newer minor version, `signatures/`; file types under every made-by host (symlinks, devices, FIFOs, sockets, the MS-DOS directory attribute, ordinary writers' attributes) and the Unicode Path extra field (central, local, aliases, traversal, invalid UTF-8) |
| P04 | Integrity and invalid entries | size, CRC-32 and SHA-256 mismatches; content checks on every read; one invalid entry leaving the rest usable |
| P05 | Validation levels and the script checker | `structure`, `content`, `deep`; `valid`, `invalid`, `valid-unchecked`; without a checker and with an older checker (`script-unchecked`); `script-version`, `script-entries`, `script-requirements`, `script-reference`, `script-variant-mismatch`; host interfaces supplied or not |
| P06 | Content and MP3 | content checks for every media type; the MP3 frame walk with ID3 tags; `audio-duration-mismatch` at the thresholds; `durationMs` on other types refused; an invalid ACS file inside a valid package; `script-unsupported` |

# ACS 2.x binary format

Normative description of the ACS 2.x character file as a CharacterRuntime implementation reads it. ACS 1.5 files are specified in
[ACS15.md](ACS15.md), runtime behavior in [Runtime.md](Runtime.md), and the conformance fixtures that test both in
[Conformance.md](Conformance.md). Fixtures cite this document as **ACS §n**.

## 1. Conventions and evidence labels

All integers are little-endian. `STR` = u32 count of UTF-16 code units, the units, then a u16 0 terminator **only when the count is
not 0** (ACS 1.5 strings have no terminator). `GUID` = 16 bytes in Windows memory order (u32, u16, u16 little-endian, 8 bytes).
`COLORREF` = `0x00BBGGRR`.

Every rule carries one label:

| Label | Meaning |
|---|---|
| **N** | verified natively: observed on Microsoft Agent 6.1 (6.1.7600.16426), x86 and x64 |
| **F** | binary fact: measured on a corpus of 815 distinct parseable ACS 2.1 files (and 32 ACS 1.5 files) by independent tools, confirmed by exact consumption of every byte, or corroborated by pairs of compiled characters and their ACD sources |
| **CR** | CharacterRuntime behavior: a policy of this reader, not a property of the format or of Microsoft Agent |
| **P** | platform-dependent |
| **U** | unknown or unresolved: preserved, never interpreted (§12) |

Corpus counts are evidence, not requirements: a reader must not rely on a value merely because every examined file has it. The
corpus is not distributed; the conformance fixtures use synthetic characters only.

## 2. Files, signatures and the container

| u32 at offset 0 | File | Reader |
|---|---|---|
| `0xABCDABC3` (bytes `C3 AB CD AB`) | ACS 2.x character | §2–§9 — **F** |
| `0xE011CFD0` (bytes `D0 CF 11 E0 A1 B1 1A E1`) | OLE compound file: ACS 1.5 candidate | [ACS15.md](ACS15.md) — **F** |
| `0xABCDABC4` | ACF (not a character file) | refused `unsupported-format` — **CR** |
| `0xABCDABC1` | the signature *inside* the ACS 1.5 `char.acf` stream; at offset 0 of a file it is not ACS 2 | refused `unsupported-version` — **CR** |
| anything else | — | refused `signature` |

**Directory** (offset 4, 32 bytes): four `{u32 offset, u32 size}` locators: header, animation index, image index, sound index (**F**).
Every non-empty block lies at or after offset 36 and inside the file; a reader restricts every read to the declared block. Blocks may
be in any order: Microsoft Agent 6.1 loads files whose header comes first (**N**); original compilers write data first and indexes
last (**F**). No alignment or padding exists or is required.

**Reading order and the first failing check** (determines the error code, §10):

1. File larger than 256 MiB → `limit`.
2. The u32 signature. A file shorter than 4 bytes fails here with `bounds`: reading outside the data is always `bounds`.
3. The signature value (table above).
4. The four locators, read and then validated one by one (`bounds`; a file shorter than 36 bytes fails while reading them).
5. Header block: version (`unsupported-version`), names locator (`bounds`), GUID … Style, header word, TTS block, balloon block,
   palette count (`limit`) and palette, icon, states (`duplicate-state`).
6. The names block.
7. Image index, then sound index. Every entry's record locator is validated as it is read (a record outside the file → `bounds` at
   load, although the record itself is decoded only when used).
8. Animation index, each entry's locator validated likewise.
9. Each animation record in index order (frame and layer totals → `limit`, references → `asset-reference`).
10. After the whole file parsed: more than 20,000 images → `image-limit`; then the character frame size (width or height 0 or above
    2,048, or width × height × 4 above 16 MiB) → `image-limit`.

**Counts.** Only three kinds of counts are checked against what their block can hold, and fail with `limit`: the palette count
(above 256, or above remaining bytes ÷ 4), the animation-index count and the image- and sound-index counts (above 100,000, or above
remaining bytes ÷ 12, the minimum entry size). All other counts (names, states, animations of a state, frames, layers, branches,
mouths) are not pre-checked: reading the announced entries past the end of the block fails with `bounds`.

**Strings (`STR`), checks in order:** count 0 → the empty string, nothing more is read (no terminator); count above 65,536 → `limit`;
more than 16,000,000 units in all strings of the file → `limit`; the units lie outside the block → `bounds`; an unpaired UTF-16
surrogate → `unsupported-string`; the terminator lies outside the block → `bounds`; the terminator is not 0 → `string-terminator`.

**Versions.** The header starts `u16 minor; u16 major`. Only major 2 is read (**CR**; every corpus file is 2.1). Microsoft Agent 6.1
refuses 1.x and 2.0 with `AGENTPROVERROR_CHARACTERVERSION` and 3.x with `AGENTPROVERROR_VERSION` (**N**). Sixteen corpus files have
high-entropy header and index blocks (§12); they are refused as `unsupported-version`, as Microsoft Agent 6.1 refuses them (**N**).

## 3. Header block

| Offset | Type | Field | Label |
|---|---|---|---|
| +0 | u16, u16 | minor, major version | **F** |
| +4 | u32, u32 | localized-names locator (absolute; in every corpus file inside the header block, right after the states) | **F** |
| +12 | GUID | character GUID | **F** |
| +28 | u16, u16 | frame width, height (the canvas of every frame) | **F** |
| +32 | u8 | transparent palette index (color key) | **F**, **N** |
| +33 | u32 | Style (§3.1) | **F**, **N** |
| +37 | u32 | header word: 2 in every corpus file; not validated by Microsoft Agent 6.1 (**N**); meaning unknown (§12) | preserved |
| +41 | — | TTS block, present iff Style & 0x20 (§3.2) | **F** |
| … | — | balloon block, present iff Style & 0x200 (§3.3) | **F** |
| … | u32, u32 × n | palette: count (0–256), then words `0x00RRGGBB` (bytes B, G, R, reserved) | **F** |
| … | u8 [, u32 len, bytes, u32 len, bytes] | icon: flag; when not 0, two length-prefixed bitmaps (color, mask) | **F**; content preserved, not interpreted (**CR**) |
| … | u16, states | state count; each `STR name; u16 n; STR[n] animation names` | **F** |
| names block | u16 count; each `u16 LANGID; STR name; STR description; STR extra` | at the names locator | **F** |

State names are unique **as stored**: two states whose names are identical code unit for code unit are `duplicate-state` (**CR**);
names that differ only in case are two states. Lookups of states and animations by name ignore case (ordinal, invariant upper/lower
mapping; index names and stored names differ only in case in the corpus, **F**); when several states match, the first in file order is
used. Animation names that occur twice in the animation index (ignoring case) are not a format error — the file parses — but no agent
can be created for the character: creating one is refused as misuse, so no request and no request code exists (**CR**).

*Deferred compatibility question (owner decision of 2026-12-03).* For names outside ASCII, the case mapping is not pinned to a
particular algorithm or Unicode version; the .NET reference compares with `StringComparison.OrdinalIgnoreCase`. The existing behaviour
is kept unchanged, and the question is revisited only if the TypeScript or Swift ports find a concrete discrepancy.

**The names block** is wherever its locator points: inside the header block (every corpus file) or anywhere else in the file. It is
read through its own locator, never as "the rest of the header". The TTS block as the reader delimits it is 38 bytes, the `hasVoice`
byte and, **when that byte is not 0**, `u16; STR; u16; u16; STR`; the balloon block is 14 bytes, one STR and 10 bytes. These extents
are what is retained as `tts` and `balloon` (§11). The typed view of a TTS block is *malformed* only when `hasVoice` is above 1 (the
bytes are then still delimited as above); a balloon block that can be delimited is always well formed.

### 3.1 Style

| Bit | Meaning | Label |
|---|---|---|
| 0x00000010 | voice: none | **F** (exactly one of 0x10/0x20 in every corpus file); name unverified |
| 0x00000020 | voice: TTS — the TTS block is present | **F**, **N** |
| 0x00000100 | balloon: none | **F** (exactly one of 0x100/0x200 in every corpus file); name unverified |
| 0x00000200 | balloon: on — the balloon block is present | **F**, **N** |
| 0x00010000 | balloon size-to-text | **F** (corroborated by ACD sources) |
| 0x00020000 | balloon no-auto-hide | name from one reference source only; runtime use **CR** |
| 0x00040000 | balloon no-auto-pace | as above |
| 0x00100000 | system character | **F**; not used by the runtime |
| other bits | never set in the corpus; preserved | **U** |

Microsoft Agent 6.1 refuses (0x80070570) a Style without exactly one of 0x100/0x200, with both voice bits, or whose block presence
disagrees with 0x20/0x200 (**N**). A reader does not validate these bits: it reads the blocks the bits announce (**CR**). Writers must
not produce such Styles (§13).

### 3.2 TTS block

`GUID engine; GUID mode; i32 speed; i16 pitch; u8 hasVoice;` and, when `hasVoice` = 1:
`u16 LANGID; STR languageText; u16 gender; u16 age; STR style` (**F**: every corpus block re-serializes identically).

* `gender`: 0 neutral, 1 female, 2 male (SAPI 4 convention, **F** by ACD sources).
* `speed`, `pitch`: −1 presumably means "engine default" (unverified, **U**). `languageText`: meaning **U**.
* The GUIDs name historical SAPI 4 engines and modes. They are metadata only; no runtime reproduces the voice (Runtime.md §16.2).
* A `hasVoice` above 1 makes the block *malformed* (the only way; its extent is still delimited as in §3): it is preserved opaque and
  the runtime treats the character as having no TTS metadata (**CR**).

### 3.3 Balloon block

`u8 lines; u8 charsPerLine; COLORREF fore; COLORREF back; COLORREF border; STR fontName; i32 fontHeight; u16 fontWeight; u16 w1; u16 w2`
(**F**). `fontHeight` is a LOGFONT-style height (negative = character height in pixels, **F**). `fontWeight` is 400 or 700 in the
corpus. `w1`, `w2`: **U** (§12), preserved, never interpreted (italic is not inferred).

## 4. Animation index and animation records

Index: `u32 n; n × {STR name, u32 offset, u32 size}` (**F**).
Record: `STR storedName; u8 returnType; STR returnName; u16 frameCount; frames…`. Nothing follows the last frame in any corpus record
(**F**). Bytes after the last frame are *trailing bytes*: preserved (§11); the runtime refuses to play a character that has any (**CR**).

| returnType | Meaning | Label |
|---|---|---|
| 0 | named return animation (`returnName`) | **F**, **N** |
| 1 | "use exit branches": at natural completion nothing plays (Runtime.md §6) | **F**, **N** |
| 2 | none | **F**, **N** |
| > 2 | not in the corpus; the runtime refuses the animation (`invalid-animation`) | **CR** |

The return type byte corresponds to the ACD `TransitionType` (**F**).

Frame:

| Field | Type | Rule | Label |
|---|---|---|---|
| layer count | u16 | 0 … | **F** |
| layers | n × `{u32 image, i16 x, i16 y}` | image index and offset in frame coordinates; **layer 0 is in front** (§6.3) | **F**, **N** |
| sound | i16 | −1 none; ≥ 0 sound index; other negative values (−2 occurs) play nothing and are preserved | **F**; negative semantics **U** |
| duration | u16 | in 1/100 s ("ticks": 1 tick = 10 ms); 0 = untimed control frame | **F**, **N** |
| exit | i16 | ≥ 0: zero-based target frame; −1, −2 and values below −2: Runtime.md §6 | **F**, **N** |
| branch count | u8 | 0–3 in the corpus | **F** |
| branches | n × u32 | low u16 = zero-based target frame, high u16 = percent | **F**, **N** |
| mouth count | u8 | 0–7 used | **F** |
| mouth records | n × 14 bytes | §5 | |

Exit and branch targets are zero-based in ACS files and one-based in ACD sources (**F**). A layer image index or a sound index that is
not below the respective index size is refused at load (`asset-reference`, **CR**). Targets outside the animation, percent sums above
100 and exit values below −2 are **valid input** (**N**); their meaning is runtime behavior (Runtime.md §5, §6).

## 5. Mouth overlay record (14 bytes)

| Offset | Type | Field | Label |
|---|---|---|---|
| 0 | u8 | shape: 0 Closed, 1 Wide1, 2 Wide2, 3 Wide3, 4 Wide4, 5 Medium, 6 Narrow | **F** (ACD names correspond one to one) |
| 1 | u8 | Replace: 1 = the overlay replaces layer 0 (the front image) | **F**; 0 and 1 are drawn; other values are not drawn (**CR**, not verified natively) |
| 2 | **u32** | image index — one 32-bit value over bytes +2…+5 | **N**: Microsoft Agent 6.1 reads four bytes; an index not below the image count is silently not drawn |
| 6 | i16, i16 | overlay offset in frame coordinates | **F**, **N** |
| 10 | i16, i16 | anchor offset: Microsoft Agent 6.1 aims the balloon tail at (offset + anchor) of the first present shape (**N**); **not used by CharacterRuntime** (**CR**), preserved | |

Drawing rule (Runtime.md §8): a shape is drawn on a frame when the frame has at least one image layer, carries at most seven records,
has **exactly one** record of that shape, that record's Replace byte is 0 or 1 and its image index is below the image count.
Otherwise the frame is drawn without an overlay. Duplicate shapes, shape values ≥ 7 and Replace values above 1 are not verified
natively; CharacterRuntime's rules for them are **CR**.

## 6. Palette, indexed pixels and composition inputs

### 6.1 Palette and transparency

* A palette word is `0x00RRGGBB`; the reserved high byte is **not** alpha and is ignored (**F**).
* **Only the header's transparent index is transparent** (**N**). A palette entry whose color equals the key color is opaque.
* A decoded pixel is RGBA: the transparent index → (0, 0, 0, 0); any other index i → (R, G, B, 255) of palette[i].
* An index that is not the transparent index and not below the palette count makes the image *undecodable* (`palette`, **CR**).

### 6.2 Indexed pixel layout

An image is `width × height` palette indices, one byte each, stored as **rows bottom-up**, each row padded to a multiple of four
bytes: stride = (width + 3) & ~3; stored size = stride × height (**F**, and **N** by pixel comparison). Padding bytes are data of the
stream but not pixels.

### 6.3 Composition

The frame canvas is width × height of the header, initially transparent. Layers are painted from the **last** listed to the first,
so **layer 0 is in front** (**N**). Each layer's pixels are placed at its offset, clipped to the canvas; transparent pixels leave the
canvas unchanged. A mouth overlay is painted last, in front of everything; with Replace = 1, layer 0 is not painted (**N**). Runtime
rules: Runtime.md §8.

## 7. Image index, image record and auxiliary region

Index: `u32 n; n × {u32 offset, u32 size, u32 word3}`. `word3` is not a checksum of the content (**F**), is not validated by
Microsoft Agent 6.1 (**N**) and is preserved; new files write 0 (§12).

Record: `u8 flag; u16 width; u16 height; u8 compression; u32 payloadBytes; payload; [region suffix]`.

| Field | Rule | Label |
|---|---|---|
| flag | 1 = image. Any other value: the image is undecodable — nothing is drawn | **N** |
| compression | 0 = payload is the stored pixels (exactly stride × height bytes); 1 = payload is an LZ stream (§8) of stride × height bytes; other values: undecodable | **N** |
| payload | must lie inside the record | **CR** (`image-bounds`) |
| region suffix | **optional**; see below. Windows region rectangles (RGNDATA) of the non-transparent pixels | **F**; never used for drawing or hit testing (**N**) — a reader ignores its content |

**Region suffix.** A record may end exactly at its payload. When bytes follow the payload, they are `u32 packed; u32 expanded;` then
`packed` bytes of LZ-compressed RGNDATA when the image is compressed, or `u32 0; u32 expanded;` and `expanded` raw bytes when it is not
(raw suffixes occur exactly on the uncompressed images of the corpus, **F**). The bytes after the payload must be at least 8 and
`packed` must not exceed the bytes after the 8-byte envelope — otherwise `unsupported-region` (**CR**). Nothing else is checked: the
region bytes are never expanded or interpreted, so a corrupt region stream is **not** an error, a raw region (`packed` = 0) has no
length rule, and extra bytes after the region are ignored.

**Check order** (the first failing check gives the code): header shorter than 10 bytes → `image-bounds`; flag ≠ 1 →
`unsupported-image`; width or height 0, above 2,048, or width × height × 4 above 16 MiB → `image-limit`; padded size above 16 MiB →
`image-limit`; payload beyond the record → `image-bounds`; compression 0 with a payload that is not stride × height → `image-length`;
LZ failure → `compression`; unknown compression → `unsupported-image`; bad region envelope → `unsupported-region`; pixel index outside
the palette → `palette`.

An *undecodable* image (codes `compression`, `image-bounds`, `image-length`, `unsupported-image`, `palette`) is not an error of the
character (Runtime.md §8). `image-limit`, `unsupported-region` and `image-index` are **not** in that group: a frame with such a layer
cannot be composed at all (the composition reports the code), and a request for an animation that uses such an image fails with
`resource` (Runtime.md §4.2).

## 8. LZ codec

Used for image payloads, region suffixes and both ACS 1.5 envelopes. Every rule below is **N** (87 vectors decoded pixel-exactly by
Microsoft Agent 6.1 on x86 and x64) unless marked.

**Stream.** Byte 0 is `0x00`. The stream is at least 8 bytes. Bits are read **LSB-first**, starting at byte 1. The stream ends with
`0xFF` bytes: Microsoft Agent requires the last **6** bytes to be 0xFF; CharacterRuntime requires the last **5** (**CR**: more lenient
by one byte; a file with exactly five decodes in CharacterRuntime and shows nothing in Microsoft Agent).

**Tokens.** Read one bit:

* `0` → literal: the next 8 bits are one output byte.
* `1` → match. The distance class is given by further bits:

| Bits after the 1 | Distance field | Distance | Length bias |
|---|---|---|---|
| `0` | 6 bits | value + 1 (1 … 64) | 1 |
| `1 0` | 9 bits | value + 65 (65 … 576) | 1 |
| `1 1 0` | 12 bits | value + 577 (577 … 4,672) | 1 |
| `1 1 1` | 20 bits | value + 4,673 (4,673 … 1,053,247); value `0xFFFFF` is the **end marker** | 2 |

  Length: count one-bits up to the first zero bit → k (**k ≤ 11**; a twelfth one-bit is an error); read k more bits → L;
  length = 2^k + L + bias (2 … 4,096; far class 3 … 4,097). Copy `length` bytes from `distance` bytes back, **byte by byte**
  (overlapping copies are valid and repeat data).

**Decoding to a known size.** The output size is known from the container (stride × height, or the envelope's size field). Decode
tokens until the output is full. Errors (`compression`): the stream is shorter than 8 bytes, byte 0 is not 0, fewer than five trailing
0xFF bytes; bits run out; k > 11 (Microsoft Agent 6.1 stops decoding at such a token); a distance larger than the bytes written; a
length larger than the room left (no partial copy); the end marker before the output is full; an output size above 16 MiB (**CR**
policy; Microsoft Agent refuses padded images above 10,000,000 bytes — static evidence only, not verified natively).

An output size of 0 still applies the three stream checks (length, first byte, trailing 0xFF) and then reads nothing (**CR**).

**Complete streams.** For images, bits after the output is full are not read (the end marker is optional, **N**). Where a *complete*
stream is required (region suffixes, **CR**), after the output is full the next 24 bits must be the end marker, the remaining bits
of that byte must be 1 and every following byte must be 0xFF.

**Malformed streams.** Microsoft Agent draws the correctly decoded prefix and leaves the rest transparent, without an error (**N**);
CharacterRuntime treats the image as undecodable and draws nothing for it (**CR**, Runtime.md §8).

**Writers** (§13): never emit k ≥ 12; a far match needs length ≥ 3; end with the end marker, 1-padding to a byte boundary and five
0xFF bytes (which always yields at least six trailing 0xFF bytes).

## 9. Sound records

Index as in §7. Each record is a complete RIFF/WAVE file stored verbatim (**F**). A reader walks the chunks (`fmt `, `data`,
optional `fact`; unknown chunks are skipped; a chunk of odd size is followed by one padding byte) inside the RIFF size, which must not
exceed the record. The padding byte counts as part of the chunk: a chunk whose header, body **or padding byte** lies beyond the RIFF
size is `invalid-argument` (so an odd-sized last chunk needs its padding byte inside the RIFF size).

| Format tag | Codec | Decoding | Label |
|---|---|---|---|
| 1 | PCM 8- or 16-bit, 1–2 channels, 8,000–192,000 Hz | used as stored (portable PCM16: 8-bit samples widened as (s − 128) × 256) | **F** |
| 2 | Microsoft ADPCM (4-bit) | §9.2; only the standard seven predictor pairs | **F**; output equal to the Windows ACM codec on 560 corpus sounds |
| 0x11 | IMA/DVI ADPCM (4-bit) | §9.3 | **F**; output equal to the Windows ACM codec on 67 corpus sounds |
| 6, 7 | G.711 A-law, µ-law | §9.4 | **F** |
| 3 | IEEE float 32/64-bit | sample × 32,768, rounded half to even, clipped to −32,768 … 32,767; NaN → 0 | **CR** |
| 0x55 | MPEG Layer-3 | frame headers give rate, channels and duration; **decoding is a platform service** | **P** |
| other | — | preserved, not played (`not-supported`) | **CR** |

A `fact` chunk's sample count shortens the decoded length when it is smaller (ADPCM, G.711, float). Policy (**CR**): a sound longer
than 60 s or a record above 16 MiB is not decoded. A sound the runtime cannot decode never fails a request (Runtime.md §9).

### 9.1 Checks and codes (in this order; **CR**)

`not-supported`: fewer than 12 bytes, more than 16 MiB, or not `RIFF`…`WAVE`. `invalid-argument`: the RIFF size + 8 exceeds the
record or is below 12; a chunk header or body beyond the RIFF size; a second `fmt ` chunk or one shorter than 16 bytes. At the `fmt `
chunk: a format tag other than those of the table (including 0xFFFE WAVE_FORMAT_EXTENSIBLE) → `not-supported`; sample rate above
192,000 or byte rate above 768,000 → `invalid-argument`. A second `data` chunk → `invalid-argument`. No `fmt ` chunk →
`invalid-argument`. Then by codec:

* **PCM**: channels 1–2, rate 8,000–192,000, 8 or 16 bits, blockAlign = channels × bits ÷ 8, byteRate = rate × blockAlign, a data
  chunk of more than 0 bytes whose length is a multiple of blockAlign (a partial last frame is an error) — otherwise
  `invalid-argument` (so are 24-bit PCM and blockAlign 0). Frames = data bytes ÷ blockAlign.
* **G.711, float**: channels 1–2, rate 4,000–192,000, 8 bits (G.711) or 32/64 bits (float), blockAlign and byteRate as for PCM, data
  present — otherwise `invalid-argument`. Frames = ⌊data bytes ÷ blockAlign⌋ (a partial last frame is dropped; no complete frame →
  `invalid-argument`).
* **ADPCM** (both): the `fmt ` chunk has at least 20 bytes; channels 1–2; rate 4,000–96,000; 4 bits; `cbSize` (u16 at +16) at least 2
  and inside the chunk; `samplesPerBlock` = u16 at +18 — otherwise `invalid-argument`. No data → `invalid-argument`.
* Longer than 60 s → `not-supported` (all codecs).

### 9.2 Microsoft ADPCM (tag 2)

Format extension after `samplesPerBlock`: `u16 coefficientCount`, then that many pairs `i16 c1, i16 c2`. `cbSize` below 4, a count
below 7 or above 256, or `cbSize` below 4 + 4 × count → `invalid-argument`. The first seven pairs must be (256, 0), (512, −256),
(0, 0), (192, 64), (240, 0), (460, −208), (392, −232); otherwise the sound is `not-supported`. blockAlign must exceed 7 × channels
and samplesPerBlock must equal 2 + (blockAlign − 7 × channels) × 2 ÷ channels (`invalid-argument`).

Block: per channel `u8 predictor` (an index below the coefficient count, else `invalid-argument`); then per channel `i16 delta`;
then per channel `i16 sample1`; then per channel `i16 sample2`. Output first `sample2` of every channel, then `sample1` of every
channel. The remaining bytes are 4-bit codes, **high nibble first**, alternating channels (channel 0 first). For each code n
(signed value s = n − 16 when n ≥ 8, else n), with the channel's coefficients (c1, c2):

```
predicted = (sample1 × c1 + sample2 × c2) >> 8            (arithmetic shift)
sample    = clamp(predicted + s × delta, −32768, 32767)
sample2 = sample1;  sample1 = sample;  output sample
delta   = max(16, (ADAPT[n] × delta) / 256)                (integer division truncating toward zero)
ADAPT   = 230, 230, 230, 230, 307, 409, 512, 614, 768, 614, 512, 409, 307, 230, 230, 230
```

A **trailing partial block** that holds at least the 7 × channels header bytes is decoded as far as its bytes go (frames = 2 + (bytes
− header) × 2 ÷ channels); a shorter remainder is ignored.

### 9.3 IMA/DVI ADPCM (tag 0x11)

blockAlign must exceed 4 × channels, (blockAlign − 4 × channels) must be a multiple of 4 × channels, and samplesPerBlock must equal
1 + (blockAlign − 4 × channels) × 2 ÷ channels (`invalid-argument`).

Block: per channel a 4-byte header `i16 predictor; u8 stepIndex (0–88); u8 0` (other values → `invalid-argument`); the predictor is
the channel's first output sample. Then groups of 4 bytes per channel, interleaved by channel (channel 0's four bytes, channel 1's
four bytes, …); each group is eight 4-bit codes, **low nibble first**. For each code n:

```
step = STEP[stepIndex];  diff = step >> 3
if n & 4: diff += step;  if n & 2: diff += step >> 1;  if n & 1: diff += step >> 2
predictor = clamp(n & 8 ? predictor − diff : predictor + diff, −32768, 32767);  output predictor
stepIndex = clamp(stepIndex + INDEX[n], 0, 88)
INDEX = −1, −1, −1, −1, 2, 4, 6, 8, −1, −1, −1, −1, 2, 4, 6, 8
STEP  = 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
        157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411,
        1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442,
        11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767
```

A **trailing partial block is ignored**, as the Windows codec does. Data without one complete block → `invalid-argument`.

### 9.4 G.711

µ-law code c: u = ~c & 0xFF; m = (((u & 0x0F) << 3) + 0x84) << ((u & 0x70) >> 4); sample = (u & 0x80) ? 0x84 − m : m − 0x84.
A-law code c: a = c ^ 0x55; m = (a & 0x0F) << 4; seg = (a & 0x70) >> 4; m = seg 0: m + 8; seg 1: m + 0x108; else (m + 0x108) << (seg − 1);
sample = (a & 0x80) ? m : −m.

## 10. Resource limits and error handling

Reader policy (**CR**). Limits are refusals with a code, never undefined behavior. They are *minimum* capabilities: another
implementation may accept more, but the conformance fixtures expect these refusals.

| Limit | Value | Code |
|---|---|---|
| File size | 256 MiB | `limit` |
| Record counts (animations, images, sounds; also a count larger than its block can hold) | 100,000 | `limit` |
| Palette entries | 256 | `limit` |
| One string | 65,536 UTF-16 units; all strings together 16,000,000 | `limit` |
| Frames in a character / layers in a character | 100,000 / 1,000,000 | `limit` |
| Character or image dimension | 1 … 2,048; width × height × 4 ≤ 16 MiB | `image-limit` |
| Images in a character | 20,000 | `image-limit` |
| LZ output | 16 MiB | `compression` |
| Layers on one frame | 1,024 | `layer-limit` — checked when an animation is checked for a request (the request then fails with `resource`) and by whole-animation exports; composing a single frame does not check it, so the code never appears in a canonical result |
| Sound record / duration | 16 MiB / 60 s | `not-supported` |
| ACS 1.5 decoded stream cache | 8 MiB by default (a budget, not a refusal) | — |

Errors while loading a character (first failing check, §2): `signature`, `unsupported-format`, `unsupported-version`, `bounds` (a
locator or a read outside its block or the file, a truncated block), `limit`, `string-terminator`, `unsupported-string` (an unpaired
UTF-16 surrogate), `duplicate-state`, `asset-reference`, `image-limit` (character size), and the ACS 1.5 codes of
[ACS15.md](ACS15.md) §7. Failures are reported as codes; **message wording is not normative**. Loading is all-or-nothing for ACS 2
(no partially parsed character) and per animation for ACS 1.5. Image and sound problems surface when the asset is used (§7, §9).

## 11. Preserved data

Data that is not interpreted is kept byte for byte and never presented as understood. A reader exposes it as *retained blocks*,
listed in this order, each only when it has at least one byte:

1. `tts`, `balloon` (also parsed into typed views when well formed, §3);
2. `icon` (always present: at least its flag byte);
3. `header-tail`: from the end of the states to the end of the header block (in corpus files this is the names block);
4. `names-tail`: from the end of the last name entry to the end of the names block;
5. `animation-index-tail`, `image-index-tail`, `sound-index-tail`;
6. every `file-gap` in ascending offset;
7. `file-trailer`.

Gaps are computed over the *known blocks* — the four directory blocks, the names block, every animation record, image record and
sound record (non-empty ones), sorted by offset, starting at offset 36: bytes between the covered end so far and the next block are a
`file-gap`; bytes after the last covered byte are the `file-trailer`. Each animation also retains its trailing bytes (§4).

Unknown fields kept verbatim inside interpreted blocks: the header word (+37), unknown Style bits, palette reserved bytes, index
`word3` values, mouth anchors, balloon words `w1`/`w2`, TTS `languageText`, negative sound values, region suffixes.

## 12. Unknown and partially understood fields

| Field | Observed | Status | Treatment |
|---|---|---|---|
| Header word (+37) | 2 in every corpus file | meaning **U**; not validated by Microsoft Agent 6.1 (**N**) | preserved; writers emit 2 |
| Style 0x10 / 0x100 | exactly one bit of each pair 0x10/0x20 and 0x100/0x200 | pairing **F** and required by Microsoft Agent 6.1 (**N**, §3.1); the names "voice none" and "balloon none" come from reference sources only | preserved |
| Other Style bits | never set in ACS 2.x corpus files | **U** | preserved |
| TTS `languageText` | "", "US English", "Standard", "American English" | **U**; plausibly a SAPI 4 dialect or language name (unverified) | preserved |
| TTS `speed` / `pitch` = −1 | speed −1 in 538 of 728 blocks, pitch −1 in 325 | presumably "engine default" (unverified) | preserved |
| Balloon `w1`, `w2` | `w1` = 0 in every block; `w2` 0 (740 blocks) or 1 (21 blocks) | **U**; reference sources guess strikeout and italic (unverified) | preserved, not interpreted |
| Palette reserved byte | non-zero in 3 files | not alpha (**F**); origin unknown | preserved, ignored |
| Image and sound index `word3` | never 0; identical blocks inside one file carry different values | not derived from the content (**F**); not validated by Microsoft Agent 6.1 (**N**); purpose **U** (perhaps a provenance tag of the source asset, unverified) | preserved; writers emit 0 |
| Region suffix `nRgnSize` | often inconsistent with the rectangle bytes | stale metadata of the original GDI call (corroborated) | preserved; region content is never interpreted (§7) |
| Mouth anchor (+10, +12) | (0, 0) in most records; otherwise one point per frame, inside the union of the shapes' opaque boxes and near its centre | Microsoft Agent 6.1 aims the balloon tail at offset + anchor (**N**) | preserved, not used (**CR**) |
| Mouth bytes +4, +5 | 0 in every corpus record | high bytes of the 32-bit image index (**N**, §5) | read as part of the index |
| Exit values −1 and −2 | −1 in 133,094 frames, −2 in 50,152 | meaning verified natively (**N**, Runtime.md §6) | interpreted |
| Negative sound values other than −1 | −2 occurs | **U** | play nothing; preserved |
| Image flag other than 1 | none in the corpus | only flag 1 draws (**N**, §7) | undecodable image |
| High-entropy files | 16 corpus files with high-entropy header and index blocks; animation bodies are plain | cause **U** (protection or damage); Microsoft Agent 6.1 refuses them (**N**) | refused `unsupported-version` |

Not verified natively (static reading only): duplicate mouth shapes, shape values ≥ 7, Replace values above 1, more than three branch
records on a frame, and Microsoft Agent's 10,000,000-byte image limit.

## 13. Writer conventions

Not required of a runtime: the conventions an authoring tool follows so that Microsoft Agent 6.1 loads the file.

| Convention | Value | Label |
|---|---|---|
| Version | 2.1 | **N** (others are refused) |
| Style | exactly one of 0x100/0x200; never both voice bits; blocks agree with 0x20/0x200. New characters: 0x110 | **N** |
| Header word | 2 | **F** (not validated natively) |
| Image flag / compression | 1 / 1 or 0 | **N** |
| LZ streams | k ≤ 11; far matches from length 3; end marker + 1-padding + five 0xFF | **N** |
| Image padded size | ≤ 10,000,000 bytes (Microsoft's limit; static evidence) | warning only |
| Index `word3` | 0 | **N** (not validated) |
| Mouth image index | 32-bit; bytes +4/+5 are 0 below 65,536 | **N** |
| Mouth anchor | 0, 0 for new records (the native balloon tail then aims at the overlay's top-left) | **N** |
| Branch records per frame | ≤ 3; percent sums ≤ 100; targets inside the animation | **F** (authoring limit) |

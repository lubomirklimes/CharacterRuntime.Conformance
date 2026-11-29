# ACS 1.5 container and binary format

Normative description of ACS 1.5 character files, which CharacterRuntime reads (read-only) and plays through the ACS 2.x model.
The ACS 2.x format, its LZ codec and its sound records are specified in [ACS.md](ACS.md); runtime behavior in [Runtime.md](Runtime.md).
Fixtures cite this document as **ACS15 §n**.

## 1. Conventions and evidence

Primitive types as in [ACS.md](ACS.md) §1, except `STR` = `u32 n` + `n` UTF-16LE code units with **no terminator**.

Labels as in ACS.md §1. For ACS 1.5, **F** means measured on a corpus of 32 distinct ACS 1.5 files (913 streams: 32 headers and 881
animation streams); layouts are confirmed by exact consumption (every header and every decodable, undamaged animation stream is read
to its last byte). **No ACS 1.5 behavior has been verified on a Microsoft runtime**: every runtime rule for ACS 1.5 is **CR**.

The compound-file reading of the corpus was checked against Microsoft's own structured-storage implementation (`ole32`
`StgOpenStorage`): all 913 streams are equal in name, length and SHA-256.

The field order claimed by the GPL-licensed Double Agent source was used as a starting hypothesis only (read as evidence; no code
copied or translated). Two of its claims are contradicted by exact consumption and must not be followed: style is a **u32** (not a
u16 and a skipped byte) and the TTS block has no skipped byte between the mode GUID and the speed; the u16 after the balloon weight
belongs to the balloon block and the palette count is a **u32**. Its policy of linking an empty return name to `<name>Return` (§8) and
its gender heuristic (pitch ≥ 200) describe that implementation, not the file.

## 2. Compound-file container

**Identification** (**F**, 32/32):

| Test | Value |
|---|---|
| File bytes 0–7 | `D0 CF 11 E0 A1 B1 1A E1` (MS-CFB signature) |
| Root storage CLSID (directory entry 0, bytes 80–95) | `{BB64DF2F-88E4-11D0-9E87-00C04FD7081F}` — report it, do not require it |
| Stream `char.acf` | present; first 4 bytes `C1 AB CD AB` (u32 `0xABCDABC1`) |

Detection order: CFB signature → open root → `char.acf` exists → signature `0xABCDABC1` → decoded version major = 1.

**Observed properties** (**F**): CFB major version 3 (minor `0x3E`), byte order `0xFFFE`, sector size 512, mini sector size 64,
mini-stream cutoff 4,096, no DIFAT sectors, a flat root (no storages other than the root), zero stream CLSIDs and timestamps, file
length a multiple of 512. A reader must nevertheless handle version 4 (4,096-byte sectors), DIFAT chains and mini streams generically,
because other tools may have re-saved files.

**Streams.** Exactly one `char.acf` (the character header, §3–§4) and one `animN.aaf` stream per animation (§3, §5). In the corpus
the names are `anim1.aaf … animN.aaf`, contiguous, in the order of the animation list, with no unlisted streams; a reader nevertheless
resolves each stream by the `streamName` of its list entry, **ignoring case** (as CFB does), never by position. Streams below 4,096
bytes live in the mini stream.

**Required safety properties of a compound-file reader:**

1. Input bounded by the 256 MiB file policy; stream sizes not above the remaining file (or mini stream) size.
2. Every sector number checked against the sector count before use; `ENDOFCHAIN`, `FREESECT`, `FATSECT` and `DIFSECT` handled
   explicitly.
3. Cycle detection on every chain (FAT, mini FAT, DIFAT, directory): a chain may not be longer than the number of sectors.
4. Directory entries validated (name length ≤ 64 and even, type ∈ {0, 1, 2, 5}); stream lookup by a linear scan of the root's
   entries (no recursion through the tree), names compared ignoring case.
5. Mini-stream reads bounded by the root entry's stream size.
6. Version 3 and 4 headers; unknown sector shifts refused.
7. A pure function of the input bytes: no file-system access beyond the opened data, no writes.
8. Decoded sizes bounded by 16 MiB.

## 3. Envelopes

`char.acf`:

| Offset | Type | Field |
|---|---|---|
| 0 | u32 | signature `0xABCDABC1` |
| 4 | u32 | decoded size |
| 8 | u32 | encoded size; 12 + encoded size = stream length |
| 12 | bytes | LZ stream (ACS.md §8) |

Animation stream:

| Offset | Type | Field |
|---|---|---|
| 0 | u32 | version word; equals the version decoded from `char.acf` (`0x0001001F` = 1.31, `0x0001001E` = 1.30) |
| 4 | u32 | checksum; in intact files equal to the checksum of this animation's list entry (§7) |
| 8 | u8 | flag: 1 in every corpus stream; meaning **U** (perhaps "compressed", unverified); any other value makes the animation unavailable |
| 9 | u32 | decoded size |
| 13 | u32 | encoded size; 17 + encoded size = stream length |
| 17 | bytes | LZ stream (ACS.md §8) |

Both LZ streams use the ACS 2.x codec in image mode (a complete stream is not required). Every corpus stream ends with at least six
0xFF bytes.

## 4. Decoded `char.acf`

Sections follow each other without padding or locators; the decoded stream must be consumed exactly.

| # | Field | Type | Notes |
|---|---|---|---|
| 1 | version | u32 | high word major = 1, low word minor = 31 or 30 |
| 2 | animation count | u16 | |
| 3 | animation list | count × `{STR name; STR streamName; STR returnName; u32 checksum}` | `checksum` is unique within a character in the corpus |
| 4 | character GUID | GUID | |
| 5 | name | STR | |
| 6 | description | STR | |
| 7 | extra description | STR | empty in every corpus file; corresponds to the ACS 2.x `extra` text |
| 8 | frame width, height | u16, u16 | |
| 9 | transparent index | u8 | |
| 10 | style | **u32** | same bit positions as ACS 2.x (§4.1) |
| 11 | TTS block | if style & 0x20 | §4.2 — 38 bytes |
| 12 | balloon block | if style & 0x200 | §4.3 — version-dependent tail |
| 13 | palette count | u32 | |
| 14 | palette | count × u32 | bytes B, G, R, reserved (reserved byte 0 in every corpus file) |
| 15 | state count | u16 | |
| 16 | states | count × `{STR state; u16 n; n × STR animation}` | members name animations of the list, ignoring case |

There is **no** localized-names block, **no** icon, **no** header word and **no** return-type byte.

### 4.1 Style

The TTS block is present iff 0x20 and the balloon block iff 0x200 (**F**). Exactly one of 0x10/0x20 and exactly one of 0x100/0x200
is set in every corpus file, the same pairing as ACS 2.x. Bit 0x10000 (size-to-text) and 0x20000 (no-auto-hide) occur. Bit
**0x1000** is set in exactly the version-1.30 files and in no 1.31 file; its meaning is **U** (a version marker or a feature flag).
Bit names are corroborated only by the ACS 2.x correspondence.

### 4.2 TTS block (38 bytes)

| Offset | Type | Field |
|---|---|---|
| 0 | GUID | engine |
| 16 | GUID | mode (in the corpus equal to the engine GUID except its last byte) |
| 32 | i32 | speed (−1 occurs; presumably "engine default", unverified) |
| 36 | i16 | pitch (−1 occurs, as above) |

No `hasVoice` byte, LANGID, language text, gender, age or style string (ACS 2.x has them). Both GUIDs are valid RFC 4122 version-1
GUIDs only under this alignment, which is part of the evidence for the u32 style.

### 4.3 Balloon block

`u8 lines; u8 charsPerLine; COLORREF fore; COLORREF back; COLORREF border; STR fontName; i32 fontHeight; u16 fontWeight;` then a
**tail of 4 bytes in version 1.31 and 3 bytes in version 1.30** (**F** by exact consumption). The meaning of the tail bytes is **U**:
ACS 2.x has two u16 words here, the second 0 or 1, and the one corpus 1.31 file with tail `00 00 01 00` matches a second word of 1.

## 5. Decoded animation stream

| # | Field | Type | Notes |
|---|---|---|---|
| 1 | sound count | u16 | |
| 2 | sounds | count × `{u32 n; n bytes}` | each a complete RIFF/WAVE file (ACS.md §9) |
| 3 | image count | u16 | |
| 4 | images | count × image record (§5.1) | local to this stream |
| 5 | frame count | u16 | 0 occurs |
| 6 | frames | count × frame record (§5.2) | |

The decoded stream must be consumed exactly.

### 5.1 Image record

| Offset | Type | Field |
|---|---|---|
| 0 | u32 | pixel byte count n = ((W + 3) & ~3) × H, with W × H = the **character frame size** (**F**; rows are padded) |
| 4 | u8 | flag: 0 in every corpus record; meaning **U** (perhaps a per-image "compressed" flag, unused because the stream is compressed as a whole) |
| 5 | n bytes | 8-bit palette indices, **bottom-up rows**, each padded to 4 bytes |
| 5 + n | u32 | region byte count r |
| 9 + n | r bytes | Windows `RGNDATA`, **uncompressed**: `RGNDATAHEADER {dwSize = 32, iType = 1, nCount, nRgnSize, rcBound}` + `RECT[nCount]` in top-down image coordinates; r = 32 + 16 × nCount (**F**) |

There is no per-image width or height: every image is a full frame. The region equals the set of non-transparent pixels in all but a
few corpus images (stale regions); it is not interpreted. Images are not shared between animations.

### 5.2 Frame record

| Offset | Type | Field |
|---|---|---|
| 0 | u16 | image index into **this stream's** images; `0xFFFF` = no image (blank frame) |
| 2 | i16 | sound index into this stream's sounds; −1 none |
| 4 | u16 | duration, read as 1/100 s as in ACS 2.x (corroborated by the value distribution only; not verified natively) |
| 6 | u16 | unknown; 0 in every corpus frame |
| 8 | u16 | unknown; 0 in every corpus frame |
| 10 | u8 | branch count (0–3 in the corpus) |
| 11 | u32 × count | branch: low u16 zero-based target frame, high u16 percent (layout as ACS 2.x) |
| … | u8 | mouth overlay count |
| … | overlays | §5.3 |

No layer list, no per-layer offset and **no exit field**. The two unknown words might be an image offset or an exit target
(unverified hypotheses); they are not interpreted.

### 5.3 Mouth overlay record (variable length)

| Offset | Type | Field |
|---|---|---|
| 0 | u8 | mouth shape 0–6 (names as ACS 2.x; shapes visually corroborated) |
| 1 | u32 | pixel byte count n; **0 = empty record, nothing follows** |
| 5 | u8 | flag (only when n > 0): 0 in every corpus record; meaning **U** (perhaps "replace", unverified) |
| 6 | i16, i16 | x, y of the overlay in frame coordinates (top-left) |
| 10 | i16, i16 | overlay width w, height h; n = ((w + 3) & ~3) × h |
| 14 | n bytes | 8-bit indices, bottom-up rows padded to 4 bytes |

The overlay carries its **own bitmap inline** (ACS 2.x stores an image index) and has **no region** and **no anchor**.

## 6. The loaded model

What a runtime works with after reading an ACS 1.5 file, and what the conformance kind `parse` reports (**CR**):

| Member | Value |
|---|---|
| version | as stored: major 1, minor 30 or 31 |
| header word | **0** (ACS 1.5 has none; the value 2 is synthesized only when a character is *compiled to ACS 2.1*, an authoring operation) |
| Style | **as stored, including bit 0x1000**; the bit is removed only when compiling to ACS 2.1 |
| names | one entry: LANGID 0x0409, the stored name, description and extra text (the file stores no language; English is assumed) |
| states | as stored |
| animations | the **available** animations (§7) in list order; `storedName` = name; an explicit return name → return type 0, otherwise type 2 (implicit `<name>Return` links are not inferred, §8); no trailing bytes |
| frames | duration in ticks as stored; exit −1; branches as stored; the frame image is one layer at (0, 0), `0xFFFF` is a frame without layers; sound −1 or the global sound index |
| images | numbered globally: for each available animation in list order — first its frame images in stream order, then, going through its frames in order, each **non-empty** mouth bitmap in record order (one new image per mouth record; nothing is shared or deduplicated). Frame images have the character's size; mouth images their own width × height |
| sounds | numbered globally: the sounds of each available animation in list and stream order |
| mouth records | one 14-byte record per non-empty mouth: shape, Replace 0, the global image index, the stored x and y, anchor (0, 0). Empty mouth records are dropped. The overlay flag is not interpreted |
| `tts`, `balloon` | the blocks **re-serialized in the ACS 2.1 layout** (ACS.md §3.2 with `hasVoice` = 0; ACS.md §3.3 with `w1`, `w2` = the first and second little-endian u16 of the tail, a 3-byte 1.30 tail being extended with one zero byte at its end). These re-serialized bytes are the retained `tts` and `balloon` blocks; nothing else is retained |

Animations, sounds and images otherwise follow the ACS 2.x rules: palette and transparency (ACS.md §6), the branch rule
(Runtime.md §5), sound decoding (ACS.md §9).

## 7. Errors and damaged streams

**Errors of the file** (the character does not load):

| Condition | Code |
|---|---|
| not a compound file, or a damaged one | `container` |
| no `char.acf` stream, shorter than 12 bytes, or not starting with `C1 AB CD AB` | `unsupported-format` |
| 12 + encoded size ≠ stream length | `legacy-envelope` |
| decoded size above 16 MiB | `limit` |
| LZ failure | `legacy-compression` |
| a version other than 1.30 or 1.31 | `legacy-version` |
| any structural problem of the decoded header: truncation, trailing bytes, empty or duplicate animation names, frame size outside 1–2,048, palette count outside 1–256, duplicate state names | `legacy-structure` |
| more than 20,000 images | `image-limit` |

Animation names are duplicates when they are equal **ignoring case**, state names only when they are identical (as in ACS 2.x).

**Damaged animation streams** (the character loads). A stream makes **its animation unavailable** when: the stream is missing; it is
shorter than 17 bytes; its version word differs from the header's; its flag byte is not 1; 17 + encoded size ≠ stream length; its
decoded size exceeds 16 MiB; LZ decoding fails; or the decoded content is malformed (wrong image size, image flag not 0, an image or
sound reference out of range, a mouth bitmap whose size does not match, truncation, trailing bytes). An unavailable animation is not
part of the model (it contributes no images or sounds), is listed by name (`unavailable`), is skipped by state lists, and a request
for it fails with `unavailable-animation`; nothing is substituted and no partial output is drawn. The reason categories (missing
stream, envelope, compression, structure) are diagnostics, not codes of canonical results.

Damaged streams exist: 7 of the 881 corpus animations (in 5 of 32 files) fail to decode or decode to malformed content. The
container bytes of these streams are equal to `ole32`'s and two independent decoders agree, so the damage is in the data, not a codec
variant. A reader must isolate failures per animation stream, not per file.

**Checksums.** The animation stream's checksum word is compared with the header's list entry; a difference is **reported as a
finding only**, and the animation stays available. The algorithm is **U** (it is not CRC-32, Adler-32, a sum, XOR, FNV-1a or an MD5
prefix of any tested range), so the value cannot be verified against the content and is never recomputed.

## 8. Unknown fields and open questions

| Field or question | Observed | Treatment |
|---|---|---|
| Frame words at +6 and +8 | 0 in every corpus frame | not interpreted; the frame image is placed at (0, 0) and the exit is −1 |
| Mouth overlay flag | 0 in every record | Replace 0 |
| Per-animation checksum | equal in list and stream; unique per character | compared, never recomputed (§7) |
| Balloon tail (§4.3) | 4 bytes (1.31), 3 bytes (1.30) | re-serialized as `w1`, `w2` (§6) |
| Style bit 0x1000 | exactly the 1.30 files | kept in the loaded model |
| Animation envelope flag (offset 8) | 1 | required |
| Image record flag | 0 | required |
| Language of the single name | not stored | 0x0409 |
| Duration unit | 10 is the most common value | ticks of 10 ms, as ACS 2.x (unverified) |
| TTS speed and pitch −1; absent LANGID, gender, age, style | — | speed and pitch kept; `hasVoice` = 0 |
| Empty return name although `<name>Return` exists | 78 corpus animations | no return; never inferred (whether Agent 1.5 linked them implicitly is unknown) |
| Stale regions | a few images whose region differs from the opaque mask | region never interpreted |
| Mouth anchor | absent | (0, 0) |
| Sound records with sloppy RIFF sizes | a few corpus sounds | the ACS 2.x sound rules apply (ACS.md §9); such a sound may be undecodable, which never fails a request |
| Version-1.30 differences beyond the balloon tail and style bit | only three corpus samples, all with TTS and balloon | 1.30 and 1.31 accepted, other minors refused |

Only a Microsoft runtime that loads ACS 1.5 files can settle the meaning of the frame words, the overlay flag, the language, implicit
return links, the duration unit, the TTS defaults and the 0x1000 Style bit.

## 9. Differences from ACS 2.x

| Element | ACS 2.x | ACS 1.5 |
|---|---|---|
| Container | flat file: 36-byte prologue with four locators | compound file, one stream per animation |
| Compression | per image (and per region) | whole `char.acf` and whole animation streams; images inside are raw |
| Lookup | absolute offsets | stream names from the animation list |
| Version | 2.1 (`u16 minor, u16 major`) | 1.30 / 1.31 (one u32, same order) |
| Strings | terminator after a non-empty string | no terminator |
| Names | names block: LANGID + name + description + extra, several languages | one unlabelled name, description and extra |
| Header | GUID, size, transparent index, style, header word, TTS, balloon, palette, icon, states | animation list, GUID, names, size, transparent index, style, TTS, balloon, palette, states |
| TTS | 38 bytes + `hasVoice` (LANGID, language text, gender, age, style) | 38 bytes only |
| Balloon tail | u16, u16 | 4 bytes (1.31) / 3 bytes (1.30) |
| Animation header | stored name, return type, return name | list entry: name, stream, return name, checksum |
| Images | global records with their own width, height and LZ region | per animation, raw full-frame indices, raw RGNDATA |
| Frame | n layers, sound, duration, **exit**, branches, mouths | one image (0xFFFF none), sound, duration, two zero words, branches, mouths |
| Mouth | 14 bytes: shape, Replace, image index, offset, anchor | shape, size, flag, offset, size, **inline bitmap** |
| Sounds | global | per animation |
| Integrity | index `word3` (not a content checksum) | per-animation checksum duplicated in list and stream (algorithm unknown) |

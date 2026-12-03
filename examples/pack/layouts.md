# Example package layouts

Illustrative only. Each layout below is the content of one `.charpack` archive, described by the manifest named in its heading. A
script entry that is a CharacterScript example in [`../script/`](../script) carries that file's real size and SHA-256. Every other
size and hash (characters, images, audio, text, and the `cs` and `de` script variants of layout 5) is a synthetic placeholder, not
the value of a real file, so a package built from these manifests needs the real files and their real sizes and hashes. Character ids
and resource names are invented; no ACS character is supplied.

## 1. Single character — `01-single-character.json`

```
characterpack.json
characters/owl.acs
images/preview.png
images/owl-icon.png
```

The smallest useful package: one character, a preview for package pickers and an icon. No scripts, so no CharacterScript support is
needed to use it.

## 2. Character with an introductory script — `02-character-with-script.json`

```
characterpack.json
characters/robot.acs
scripts/intro.charscript        CharacterScript example 01-introduction
```

The script loads the character with `LoadCharacter("robot")`, which must name a character of the same package. `defaultScript` lets a
player offer it without asking the user; its entry point is `Main`.

## 3. Two characters with a shared dialogue — `03-dialogue.json`

```
characterpack.json
characters/ada.acs
characters/bit.acs
scripts/sorting-dialogue.charscript   CharacterScript example 07-dialogue
scripts/introductions.charscript      CharacterScript example 05-procedures
```

Both scripts use both characters. There is no `defaultCharacter`: a player loads the characters a script loads.

## 4. Educational assistant with recorded audio — `04-educational-assistant.json`

```
characterpack.json
characters/tutor.acs
scripts/lesson.charscript       CharacterScript example 13-educational-assistant
audio/intro.wav                 resource "intro-audio"
audio/step1.wav                 resource "step1-audio"
audio/step2.wav                 resource "step2-audio"
audio/step3.wav                 resource "step3-audio"
data/exercises.json             application data the host reads (the runtime never interprets it)
docs/license.md
```

The script plays recorded speech with `Tutor.Speak "…", Audio:=LoadResource("step1-audio")`. Its entries are `Lesson` and `Repeat`,
and its manifest entry declares the host object it needs (`hostObjects`: `editor` of interface `CodeEditor`), so a player without a
code editor knows it cannot run the lesson. The `guid` member lets the loader confirm that the ACS file is the expected character.

## 5. Localized character collection — `05-localized-collection.json`

```
characterpack.json
characters/owl.acs
characters/fox.acs
characters/bear.acs
images/preview.png
scripts/en/welcome.charscript   CharacterScript example 14-pack-resources
scripts/cs/welcome.charscript   the same script (only its comments are translated)
scripts/de/welcome.charscript
audio/en/welcome.mp3            resource "welcome-audio", language en (audio/mpeg, durationMs 9120)
audio/cs/welcome.mp3            resource "welcome-audio", language cs (durationMs 9740)
audio/de/welcome.mp3            resource "welcome-audio", language de (durationMs 10430)
data/en/welcome.txt             resource "welcome-text", language en (the words of the recording)
data/cs/welcome.txt             resource "welcome-text", language cs
data/de/welcome.txt             resource "welcome-text", language de
docs/en/teachers.md             resource "teacher-guide", language en
docs/cs/teachers.md             resource "teacher-guide", language cs
```

Characters are shared by all languages. A host that prefers `de-AT` gets the `de` script, audio and text; one that prefers `sk` gets the
first language of the package, `en` ([CharacterPack.md §9](../../specifications/CharacterPack.md#9-language-selection)). The teacher guide has no German variant, so a German host receives the
English one. Each script calls `LoadResource("welcome-audio")` and `LoadResString("welcome-text")` and receives the variants of its own
language. Because resources carry the translation, the three script variants could equally be one language-neutral script.

The recorded speech is MP3 ([CharacterPack.md §8.1](../../specifications/CharacterPack.md#81-mp3-recorded-speech-approved-with-runtime-extension-r3)). Each variant declares `durationMs`, and that declared value, not the decoded
length, is the duration of the speech on every platform: a host that cannot decode MP3 still times the speech identically.

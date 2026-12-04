# CharacterRuntime runtime behavior

Normative behavior of every CharacterRuntime implementation: how a loaded character is scheduled, presented, voiced and timed. There
are no compatibility modes, behavior selectors or alternative policies. The file format is specified in [ACS.md](ACS.md) and
[ACS15.md](ACS15.md); the conformance fixtures and the canonical trace in [Conformance.md](Conformance.md). Fixtures cite this
document as **RT §n**.

## 1. Conventions

| Label | Meaning |
|---|---|
| **F** | ACS format fact (ACS.md §1) |
| **N** | verified natively: behavior observed on Microsoft Agent 6.1 (6.1.7600.16426), x86 and x64 |
| **CR** | CharacterRuntime behavior: a documented decision where native behavior is unknown, defective, or deliberately modernized |
| **P** | platform-dependent (§20) |

Type and member names are those of the C# reference implementation (CharacterRuntime.NET); another implementation follows its own
language's conventions. Only the members of the portable contract (§20) are normative. Codes and event sources are normative; message
and display text never is.

## 2. Clock and logical time (CR)

| Concept | Rule |
|---|---|
| Runtime time | Milliseconds as a finite, non-negative real number, supplied by the host clock (system, manual or delegate clock) or passed to `Advance(now)`. It never decreases (the scheduler refuses an earlier time) |
| Integer units | Frame durations, deadlines of animation frames, idle delays, balloon pacing and every default are whole milliseconds; with a manual clock advanced in whole milliseconds every scheduler time is an integer. Only times derived from a speech provider or from the spelling approximation of lip-sync may be fractional |
| ACS duration ticks | One tick = 10 ms (**F**, **N**). A frame's duration in milliseconds is an exact integer |
| Logical deadlines | Each animation segment has an anchor (its start time) and an integer offset (the sum of whole-millisecond durations): deadline = anchor + offset. A fractional anchor (from a host clock) therefore never accumulates rounding error: 10,000 frames of 100 ms started at 0.1 ms end exactly at 0.1 + k × 100 |
| Event times | Logical, not host times: a frame event carries its deadline even when the host advances late; a request submitted at host time t starts at t |
| Host rendering ticks | Only sample the logical timeline. Coarse, fine, irregular or late ticks produce the same events at the same logical times |
| Late ticks | The bounded pump catches up (at most 2,048 steps per advance, §19); sound cues more than 250 ms late are skipped (§9); speech audio starts at the right offset |
| Pause / resume | `Pause` freezes logical time for the agent; `Resume` shifts every pending deadline, the running activity (movement, speech), the idle reference and the balloon hide timer by the paused duration. Speech audio stops on pause and restarts at its offset. While paused the presented position is the position at the pause time and no mouth overlay is shown; a move cancelled while paused ends at its paused position |
| Manual clock | Moves only when the host sets or advances it; with it every run is deterministic |
| Next due time | `NextDueTime()` (§4.7, extension R2) reports the earliest logical time at which an agent has unprocessed work — the processed time itself for work that became due without time passing — so that a host driving a manual clock can step it exactly to that time; the query changes nothing |
| System clock | Derived from a monotonic counter as the integer difference since creation on every read (no accumulated drift) |
| Cross-agent time | Agents of one host share its clock and are advanced in a fixed order (§17) |

No runtime component starts a timer or thread for logical behavior: idle, movement, speech progression and balloon pacing are all
evaluated inside `Advance`.

## 3. Random generator (CR)

Microsoft's generator is not reproduced. Each agent has one generator of this specification (version 1):

| Item | Rule |
|---|---|
| Algorithm | **xoshiro128\*\*** (Blackman and Vigna 2018, public domain): state of four unsigned 32-bit words s0–s3 |
| Seeding | **SplitMix64** (Steele, Lea, Flood 2014; the seeding the xoshiro authors recommend). The seed's 64-bit two's-complement value is the SplitMix64 state (seed −1 → 0xFFFFFFFFFFFFFFFF). Output 1 → s0 = low 32 bits, s1 = high 32 bits; output 2 → s2 = low, s3 = high. An all-zero state (no known seed produces it) becomes s0 = 1 |
| SplitMix64 step | state += 0x9E3779B97F4A7C15; z = state; z = (z ^ z>>30) × 0xBF58476D1CE4E5B9; z = (z ^ z>>27) × 0x94D049BB133111EB; return z ^ z>>31 (all modulo 2^64) |
| xoshiro128\*\* step | result = rotl(s1 × 5, 7) × 9; t = s1 << 9; s2 ^= s0; s3 ^= s1; s1 ^= s2; s0 ^= s3; s2 ^= t; s3 = rotl(s3, 11) (all modulo 2^32) |
| `NextInt(n)`, 1 ≤ n < 2^31 | threshold = 2^32 mod n; draw words until one is ≥ threshold; return word mod n (exactly uniform; the number of draws is deterministic) |
| `NextPercent()` | `NextInt(100)`: the branch sample in [0, 100) |
| Arithmetic | none beyond the stated modular arithmetic; no floating point |

The generator needs only 32-bit integer multiplication for xoshiro (for example `Math.imul` in JavaScript, `&*` in Swift) and 64-bit
integers once per seed.

**Streams and draw order.** One generator per agent, created from the agent's seed (default 0) or injected. Every draw happens at a
defined point of the logical timeline, so the order of draws is the order of logical events:

| Draw | When | Sample |
|---|---|---|
| Branch | when a frame **with at least one branch record** ends (also when every record is 0 %, §5). On an exit path only for frames whose exit value is −2 | `NextPercent()` |
| Exit start | when a request starts the exit path of a stopped frame whose exit value is −2 and that has branch records | `NextPercent()` |
| State choice | when a request that plays a state starts (PlayState, Show, Hide, Speak with the Speaking state, MoveTo, GestureAt, idle) and the state has **more than one** usable animation | `NextInt(count)` over the usable animations in the state's listed order, duplicates removed |

A state with exactly one usable animation, a fast Show, and frames without branch records draw nothing. Nothing else draws: time,
host ticks, pause, cancellation and speech never consume a sample.

A *scripted source* (tests, conformance `samples`) supplies percent samples instead of a generator; `NextInt(n)` for n ≤ 100 then
draws percent samples, rejects those ≥ 100 − (100 mod n) and returns sample mod n.

**Test vectors** (all vectors in `vectors/RandomVectors.json`; verified by independent Python and JavaScript implementations in
`tools/random-vectors/`):

| Seed | State after seeding (s0, s1, s2, s3) | First NextUInt32 | First NextPercent | NextInt(1, 2, 3, 7, 10, 100, 1000, 2^31−1) in sequence |
|---|---|---|---|---|
| 0 | 2065550767, 3793791033, 2713282036, 1853398634 | 3737715805, 2584255861, 2876756834, 3286328325 | 5, 61, 34, 25, 62, 74, 44, 56 | 0, 1, 2, 0, 2, 74, 944, 606668309 |
| 42 | 803958421, 3184996902, 2993090819, 686809907 | 1776835114, 4165204688, 17111135, 2317295270 | 14, 88, 35, 70, 33, 22, 71, 31 | 0, 0, 2, 3, 3, 22, 271, 97082584 |
| −1 | 459615264, 3839455607, 3690365641, 3919575143 | 477689756, 2493998634, 555695776, 607808419 | 56, 34, 76, 19, 79, 76, 84, 30 | 0, 0, 1, 1, 9, 76, 284, 418392683 |

SplitMix64 from state 0: 16294208416658607535 (0xE220A8397B1DCDAF, the widely published first value), 7960286522194355700,
487617019471545679.

## 4. Requests

### 4.1 One queue for every request kind

Play, State, Show, Hide, Move (MoveTo), Gesture (GestureAt), Speak, Think, Wait (on another request, §4.4, or timed, §4.6) and Idle
requests share the agent's single FIFO queue
(**N** for the FIFO order; limit 32 queued, §19). A request consists of an optional animation (fixed, or chosen when it starts: a
state's animation, a direction) and an optional *activity* (movement, speech, balloon pacing, visibility, waiting). The scheduler
starts the activity when the request's own animation begins (after any exit path or return of the previous animation, §6) and
completes the request when both are finished. A *held* animation (Moving, Speaking) plays until its activity finishes, then leaves
through the exit branch of the frame it shows (`release-exit`, §6) or at once when that frame has no exit branch. A request without an
animation keeps showing the current frame and leaves the previous animation's pending exit path or return for the next animation
request.

### 4.2 Lifecycle, operations and failures

```
            submit ──► Queued ──► Running ──► Completed
                         │           │
                         ├───────────┴──────► Cancelled (CancelledByCaller | Interrupted | Stopped | Disposed)
                         └──────────────────► Failed    (Failed, with the reason)
```

Every accepted request reaches **exactly one** terminal state. Submission never throws for request problems: an unknown or
unavailable animation, an invalid animation, a full queue or a resource refusal produce a `Failed` request at once. Misuse throws
(null arguments, text over the limit, a disposed agent) and submits nothing.

| Operation | Meaning |
|---|---|
| Submit (`Play`, `Speak`, …) | Returns the request handle immediately (`Queued`, already `Running`, or `Failed`). Work due at the submission time (a request with nothing to wait for) completes before the call returns |
| Wait for start | the handle's start signal → true when it started; false when it ended without starting |
| Wait for completion | the handle's completion → result (status, reason, detail, start and end times). Never faults or cancels |
| Cancel a queued request | `Cancel()`: removed from the queue, `Cancelled`/`CancelledByCaller`, never starts |
| Gracefully stop the running request | `Cancel()`: `Cancelled` now; the frame it shows stays and its exit path plays (silently) inside the next request that plays an animation — exactly what an interrupt does (§6) (**N**) |
| Interrupt | a request submitted with `interrupt` (any kind): cancels the running request and the whole queue (`Interrupted`), then the new request starts through the interrupted frame's exit branch (**N**) |
| Stop all | `StopAll(kinds)`: graceful cancel of queued and running requests of those kinds (reason `Stopped`). The default mask is all kinds except Show and Hide, so a visibility transition always finishes (**CR**); `All` includes them (**N**) |
| Immediate reset | `Reset()`: cancels everything at once, no exit path, the pending return and the presented frame are forgotten |
| Repeated cancellation | returns false; no state change |
| Disposal | every non-terminal request becomes `Cancelled`/`Disposed`; all handles complete |

Asynchronous convenience calls return the request result. A cancelled cancellation token cancels *that request* gracefully, and the
call still returns its result: task cancellation is never used to report a request outcome. Callers that prefer an exception can ask
the result to ensure completion.

**Failure codes** (normative; the reason text is not). A request fails only with one of these:

| Code | Cause | When |
|---|---|---|
| `unknown-animation` | the character has no animation of that name | submission (or at start for an animation chosen then) |
| `unavailable-animation` | the animation is listed but cannot be provided (damaged ACS 1.5 stream, ACS15.md §7) | as above |
| `invalid-animation` | return type above 2, more than three branch records on a frame, a negative percentage | as above |
| `unknown-state` / `state-unusable` | PlayState: no such state / no usable animation | submission |
| `resource` | the animation's images exceed a policy or cannot be prepared (see below) | submission or start |
| `queue-limit` | 32 requests are already queued | submission |
| `update-limit` | more than 2,048 scheduler steps in one update (the queued requests are then cancelled with reason `Failed`) | running |
| `transition-limit` | more than 100,000 frame transitions | running |
| `effect-duration`, `random-sample` | an invalid value from a host-supplied audio duration or random source | running |
| `refused` | a host-defined refusal without its own code | submission |

A missing named return is skipped, never a failure (§6).

**Scope of `resource`.** Checked for the animation a request plays (at submission for Play, at start for an animation chosen then):
every image named by a **frame layer** of that animation must be readable. An *undecodable* image (ACS.md §7) is fine; any other image
error (`image-limit`, `unsupported-region`, `image-index`) and more than 1,024 layers on a frame fail the request. Not part of the
check: mouth overlay images (a problem there only means the shape is not drawn or the frame cannot be composed), sounds (a sound that
cannot be decoded or exceeds the sound policy is skipped silently and counts 0 ms) and cache budgets. A named return that fails the
same check is skipped with `return-skipped`.

**Start times.** A queued request starts at the **logical end time of the request before it** (its completion, cancellation or
failure time), not at the time of the host advance that observes it: several requests can start and finish inside one advance, each
at its own logical time. A request submitted to an empty queue starts at its submission time. A cross-agent wait is the one case
bounded by processed time (§4.4). While paused nothing starts; a request submitted while paused starts at resume.

**Record order at a start.** `request-started` comes first; a `return-skipped` record (a named return that cannot play) follows it
and precedes the request's own `animation-started`; an exit path or named return, when there is one, starts with its own
`animation-started` before the request's own.

**Events of a failure.** A failure at submission emits only the failed record (no queued and no started record; the request never
starts: start time null, end time = submission time). A failure at start or later follows the queued and started records. A failed
request never leaves an exit path of its own; one that fails before it presented a frame keeps the pending exit path or named return
for the next animation request.

### 4.3 Interruptible requests (CR)

State requests (`PlayState`) and idle requests are **interruptible**: any later request preempts a running interruptible request
through its exit path, and an interruptible request that would start while later requests are already queued is skipped
(`Cancelled`/`Interrupted`). Show, Hide, Speak, Think, MoveTo, GestureAt, Wait and Play requests are never interrupted implicitly.

### 4.4 Waiting across agents

`agent.Wait(otherRequest)` holds this agent's queue until `otherRequest` (of any agent) is terminal, for any terminal state (**N**:
cross-agent waits exist natively). Waiting for a request that is already terminal completes at once. A wait on an earlier request of
the same agent is allowed and completes when that request ends (**CR**). A wait completes at the later of its own start and the
target's end, never earlier than time this agent already processed: an agent advanced *before* the target's agent in a host tick sees
the end one tick later.

**No circular wait can form.** A wait can only name a request that already exists, and every queue is FIFO; every request therefore
depends only on requests submitted before it (those ahead of it in its own queue and its wait target), and the dependency graph is
acyclic by construction. No cycle detection is needed. A wait on a request that never ends (a looping animation) waits until that
request is cancelled; disposal of the other agent cancels it and therefore releases the wait. Cancelling a wait affects only the
waiting agent.

### 4.5 Bounded history

The scheduler keeps at most 127 terminal request records plus the queued and running ones (also for idle requests); handles are
owned by the caller and keep their outcome. Events are drained on every advance (at most 8,192 per operation, §19).

### 4.6 Timed wait (R1, CR)

`Wait(durationMs, interrupt = false)` submits a request of kind Wait that waits for a duration instead of another request (extension
R1, used by CharacterScript's `Character.Wait`, CharacterScript.md §8.3). It keeps the agent busy and ordered with its other requests.
The asynchronous form `WaitAsync(durationMs, cancellation)` returns the request result like every asynchronous call (§4.2); the
largest duration is exposed as a constant (`MaxWaitMs` = 600,000 in .NET).

| Item | Rule |
|---|---|
| Duration | an integer number of milliseconds, 0 … 600,000; any other value is misuse (the call throws and submits nothing, §4.2) |
| Queue | FIFO with every other request (§4.1); it starts by the start-time rule of §4.2 |
| Completion | at its start time + duration. A zero duration completes at its start; `Wait(0)` submitted to an empty queue therefore completes inside the submission call (§4.2) |
| Interrupt | with `interrupt`, it interrupts the running request and the queue like any interrupting request (§4.2) |
| Animation | none: it keeps showing the current frame and leaves a pending exit path or named return for the next animation request (§6) |
| Idle | no idle request starts while the wait is queued or running; like any non-idle request, its submission resets the idle progression and the first delay counts from its end (§12) |
| Cancellation | cancellable like every request: `Cancel()`, an interrupting request, `StopAll` with the Wait kind (part of the default mask), `Reset`, disposal; it is never interrupted implicitly (§4.3) |
| Pause | its end shifts by the paused duration (§2); a wait submitted while paused starts at resume (§4.2) |
| Hidden agent | unchanged: the wait takes its duration |
| Events | `request-queued`, `request-started` (animation −1: none), then `request-completed` or `request-cancelled`, all with kind `wait` (Conformance.md §6.3) |

### 4.7 Scheduling query (R2, CR)

`NextDueTime()` (extension R2) exists on the agent and on the host. On an agent it returns the earliest logical time at which that
agent has **unprocessed work**, or *none* when nothing is scheduled; on the host it returns the earliest of its agents' results, or
*none*. The *processed time* P is the time of the latest `Advance` (of the host, or of the agent; before the first one, the clock's
time at creation). The query is read-only: it changes no agent, request, random stream or event and may be called any number of times.

| Item | Rule |
|---|---|
| Work due later | every time after P at which `Advance` would change the agent's state or produce an event: the end of a frame, the end of a sound clip a request waits for (§9), the end of an activity (movement, timed wait, §4.6), the word marks, mouth changes and end of a speech, the idle due time (§12), the balloon's hide time (§14) |
| Work due without time passing | the result is **P itself** when work became due at P without time passing: events and sound cues that a call (a submission, `Cancel`, `Pause`, `Resume`, …) recorded and only an `Advance` delivers or starts; a synthesis that finished after its speech's turn (§16.1); the end of another agent's request that a cross-agent wait observes (§4.4) |
| Not scheduled | anything that does not depend on the clock: a pending asynchronous synthesis, a cross-agent wait whose target has no scheduled end, the requests and timers of a **paused** agent (its undelivered events still count) and the idle of a hidden agent |
| Never | a time before P |
| Guarantee | no agent produces an event or changes state at a time strictly between P and the result unless the host calls it (a submission, a cancellation, a pause) in between. An `Advance` at P processes all work due at P: immediately after it, with no call in between, the result is greater than P or *none* |

A host that advances a manual clock only to the reported times (advancing at once, without moving the clock, when the result equals
P) observes exactly the events and samples it would observe with 1 ms steps (§2 *Host rendering ticks*), when all due times are whole
milliseconds. With 1 ms stepping, work due at a non-integral time is processed at the next whole millisecond; that stepping is the
reference. CharacterScript's script host
relies on this query (CharacterScript.md §9.3).


## 5. Branch selection (N)

For a frame with records r₀…rₙ₋₁ (target tᵢ, percent pᵢ): draw s = `NextPercent()` ∈ [0, 100) once — also when every pᵢ is 0, so
there is no first-weight gate. Walk the records in order; the first i with s < pᵢ wins, otherwise s −= pᵢ. No winner → the next frame.

* Sums above 100 % are not normalized.
* A winner whose target is outside [0, frame count) continues with the next frame; its interval is kept, so later records are
  unaffected.
* Duplicate targets add up.
* Frames may branch backward, from the final frame, and from zero-duration frames (zero-duration frames are processed).
* The same rule serves request playback and exit paths (§6).
* Animations with more than three records on a frame are refused with `invalid-animation` (**CR**, not verified natively).

## 6. Exit paths and returns

* **Natural completion** leaves the last presented image (§7). Return type 0 stores its named return; types 1 and 2 store nothing
  (**N**).
* **Stop, cancel or interrupt** of a request that is playing an animation completes it at once and stores an *exit cursor*
  (animation, presented timed frame); a pending named return is dropped (**N**). A request stopped before it presented a frame of its
  own keeps the cursor it inherited.
* The **next request that plays an animation** (Play, a state, Speak/MoveTo/GestureAt with a state animation, Show/Hide with a
  Showing/Hiding animation) first plays the exit path or the named return, attributed to that request (after its `request-started`
  record), with full durations and sampled branches (**N**). Frame sounds are muted on exit paths that follow a stop or interrupt
  (cause `interrupt-exit`). Requests without an animation (Think, Speak on a frame with mouths, fast Show/Hide, Wait, MoveTo while
  hidden) leave the cursor and the return pending. With nothing queued, the stopped frame stays until such a request arrives.
* **Exit path**: from the cursor frame, exit value N in range → N; −2 → the branch rule (§5) or the next frame; −1, values below −2
  and out-of-range targets → end (**N**). Each following frame applies the same rule. The path ends at the physical end too.
  Stopping the request that is playing exit frames keeps the path pending, continued from the interrupted frame's own exit value
  (**N**).
* **Named return**: played from frame 0 inside the next request that plays an animation (cause `named-return`); its own return is not
  scheduled, so returns do not chain; a self-reference plays once (**N**). A missing or unavailable name is skipped with a
  `return-skipped` runtime error; the request is not failed (**CR**).
* **Release exit**: the end of a held Moving or Speaking animation (§4.1) follows an explicit exit target only and is not silent
  (cause `release-exit`, **CR**).
* **Bounds** (**CR**): a frame reached again on an exit path without a random draw in between, or more than 256 exit transitions, ends
  the path with an `exit-cycle` runtime error. Microsoft Agent never ends such a cycle (a native defect, not reproduced). The error's
  time is that of the refused transition: the end (deadline) of the frame the path would leave, where the request's next frame or
  animation starts — never that frame's start, however the host's ticks fall (§2). A `random-sample` failure (§4.2) of a branch draw
  is likewise at the end of the frame being left. The total transition limit (100,000) and the per-update limit (2,048) still apply
  (§19).

## 7. Presentation (N)

Every frame on the reached path (including exit paths and returns) updates the presented image:

| Frame | Presented |
|---|---|
| positive duration, with images | the frame, for its duration |
| positive duration, without images | nothing (transparent) |
| zero duration, with images | the frame (stays when it is the last reached frame) |
| zero duration, without images | unchanged (the previous image or nothing) |

The presented state stays after completion until a request presents something else. When the resting image is a zero-duration frame,
a frame event with `resting` = true is raised at the completion time (no duration, no sound cue). There is no backward search for an
earlier image, and the native one-refresh flash of intermediate zero-duration frames is not reproduced (**CR**).

Show without a usable Showing animation clears the presentation: nothing is shown until an animation draws. A fast Show presents the
Showing animation's resting image computed by the table above over its frames in physical order, without playing it, without timed
events and without a random draw (the first usable animation of the state).

The **presented frame** of an agent consists of: the animation and frame of the table above, the mouth shape (or none), *blank* (a
presented frame without image layers: nothing is drawn), visibility (nothing is drawn while Hidden, but the frame is kept), position,
scale and size.

## 8. Composition and mouth overlays

* **Frame**: the canvas of the character size, transparent; the frame's layers painted from the last listed to the first, so layer 0
  is in front (**N**); pixels of the transparent index are skipped — only that index is transparent, a palette entry with the key
  color's RGB is opaque (**N**); layers are clipped to the canvas; auxiliary regions are not used (**N**). A frame without layers is a
  transparent canvas.
* **Undecodable image** (ACS.md §7): painting stops at the first undecodable layer met from the back — it and the layers in front of
  it are not drawn (**CR**; Microsoft Agent draws nothing for images whose flag is not 1 and a decoded prefix for corrupt streams).
* A layer image with any other error (`image-limit`, `unsupported-region`, `image-index`) makes the frame impossible to compose; the
  presenter reports the code and shows nothing, without stopping the request.
* **Mouth**: a shape is drawn only where the mouth rule of ACS.md §5 allows it, with the record's 32-bit image index checked against
  the character's image count (**N**). The overlay is painted last; with Replace = 1 layer 0 is not painted (**N**). An undecodable
  overlay image leaves the frame's layers (without layer 0 when Replace = 1). Anchor words are not interpreted (**CR**). While the
  agent is paused, and outside a speech, the mouth is the frame's own (no overlay). Missing overlays are never synthesized.
* Blending is not needed for ACS pixels (alpha is 0 or 255); a general compositor uses straight-alpha source-over.

## 9. Sound effects and audio scheduling (CR)

* One **effect voice** and one **speech voice** per agent: speech and effects may overlap, and several agents may sound at once.
  Outputs are platform services (an audio sink that plays a clip from an offset and stops it); the rules below decide *what* is sent
  *when*.
* A `sound-cue` event is raised for every timed frame whose sound index is ≥ 0, whether or not audio is on or the clip can be decoded.
* **Effect selection**, once per advance: among the timed frames reached in this advance, the **latest** one with a decodable sound is
  the cue. Frames of an exit path that follows a stop or interrupt (`interrupt-exit`) are silent. With lateness = advance time −
  frame time, the cue is skipped when lateness > 250 ms **or** lateness ≥ the clip's duration (a cue seen exactly one clip length late
  is skipped); otherwise the voice is stopped and the clip starts at offset = lateness. A cancelled request stops the clip it started;
  pause stops the voice.
* **Completion**: while effects are on, a request completes no earlier than frame time + clip duration of every sounding frame it
  played (clips of at most 60 s; an unsupported clip counts 0). This is logical: it does not depend on whether the cue was actually
  sent to the output, skipped as late, or replaced by a later cue. With effects off, sound never affects timing. Because clip
  durations are part of logical time, effects are on by default even without an audio device.
* **Speech audio** starts when the speech starts, at offset = (advance time − speech start); audio that would start after its end is
  skipped (with a `speech-audio` runtime error). Cancel, interrupt and pause stop it; resume restarts it at the offset of the logical
  time.
* MPEG Layer-3 clips are timed from their frame headers; decoding them is a platform service (**P**). Encoded recorded speech is
  timed by its declared duration instead (§16.5).

## 10. Visibility

`Hidden → Showing → Visible → Hiding → Hidden`. A new agent starts `Hidden` unless its options say otherwise.

| Request | Rule |
|---|---|
| `Show()` | Already visible: completes at once, no animation, the presented image is kept. Otherwise `Showing` while one animation of the Showing state plays, then `Visible`. No usable Showing animation (no state, a missing animation, 0 frames, a resource refusal): `Visible` at once, **nothing presented** until an animation draws; the request completes with the problem in its detail (**N**). `fast`: `Visible` at once presenting the Showing animation's resting image (§7) |
| `Hide()` | Already hidden: completes at once. Otherwise `Hiding` while a Hiding animation plays, then `Hidden` (the balloon closes). `fast` or no Hiding animation: `Hidden` at once |
| Repeated Show/Hide | FIFO like every request; each one observes the visibility when it starts |
| Show while Hide is pending | Hide runs, then Show |
| Hide during an animation or speech | queued after it; for an immediate hide: `StopAll()` then `Hide(fast)` |
| Cancelled after it began | Show → `Visible` (it was appearing). Hide → `Visible` (the hide did not happen). Cancelled while queued: no change |
| `StopAll()` | does not stop Show or Hide unless they are named in the mask |
| Requests while hidden | processed normally (logical time, events, sounds) but nothing is presented; MoveTo is instant; GestureAt and Speak choose no animation; idle stops |

## 11. States

State names are matched ignoring case; when several states match, the first in file order is used. A state's *usable* animations are
those it lists that the character can play (unknown or unavailable names are skipped).

`PlayState(name)` plays one usable animation of the state, chosen when the request starts: the only one, or one draw of the agent's
random stream among several (§3). Microsoft documents that the services "randomly choose"; the specified generator makes the choice
reproducible (**CR**). Unknown state or no usable animation: the request fails at submission. State requests are interruptible (§4.3).

The runtime chooses its own states the same way: Showing, Hiding, Speaking, MovingLeft/Right/Up/Down, GesturingLeft/Right/Up/Down (or
GestureLeft/Right/Up/Down), IdlingLevel1–3. Every rule works without any of these states: in the corpus none of them is defined by
every character, a few characters spell the gesture states without "-ing", and some states list no usable animation.

## 12. Idle

| Item | Rule (defaults of the idle options) |
|---|---|
| Eligibility | idle enabled, agent `Visible`, nothing running or queued, not paused |
| First delay | 4,000 ms after the later of the last request's end and the last non-idle submission; for an agent that has neither, after its creation (the clock's time when it was created) (**N**: 4.0 s) |
| Interval | 4,000 ms from the end of one idle animation to the next (**N**) |
| Levels | IdlingLevel1 → level 2 after 10 completed idle animations (from the 11th pick), → level 3 after 10 more (from the 21st); level 3 persists (**N**, counted in picks). Missing or empty levels are skipped; a character with none never idles (**CR**: Microsoft Agent stalls without level 1, not reproduced) |
| Selection | one usable animation of the level's state per idle request (a random draw when there are several) |
| Idle request | kind `Idle`, interruptible (§4.3), starts at its exact logical due time, independent of the host tick rate |
| Reset | any non-idle submission resets the progression to the first level and restarts the delay (**N**) |
| Speech, movement | they are requests, so the agent is not idle while they run |
| Hidden | no idle; after Show completes the delay starts from the completion. A fast Show is a request like any other, so idle follows 4 s later (**CR**: Microsoft Agent does not arm idle after a fast Show alone, cause unknown, not reproduced) |
| Pause / resume | the idle reference shifts by the paused duration |
| Host configuration | enablement and the three timings (first delay, interval, picks per level) only; no alternative policies |

## 13. Movement and gestures (CR)

### 13.1 Coordinates

* Positions are logical surface units, real numbers. On WPF they are device-independent pixels, in a browser CSS pixels, headless
  arbitrary (**P**). The runtime never converts to physical pixels, screens or windows.
* `Position` is the top-left corner of the character frame. `Scale` (> 0, default 1) is logical units per character pixel; the
  presented size is width × scale by height × scale. Scale is a presentation property: frames are never re-encoded.
* Position changes are independent of visibility.
* Desktop-wide movement (a character walking across the screen in its own window) is a host matter: a host places its surface; the
  portable runtime has no window or screen concept (**P**).

### 13.2 MoveTo

`MoveTo(x, y, speed)`: duration = Euclidean distance ÷ speed × 1,000 ms (speed in units per second, default 400, capped at 60 s);
speed ≤ 0, zero distance or a hidden agent → instant, without an animation. Position(t) is linear between start and target over the
logical clock, independent of the host frame rate.

The animation is one of the Moving state for the direction, **relative to the character** (Microsoft documents states relative to the
character facing the user): moving toward the screen's right → MovingLeft, left → MovingRight; vertical when |dy| > |dx|: MovingUp or
MovingDown (a diagonal tie is horizontal). The animation is held until the movement ends, then leaves through its exit branch. A
missing directional state → the move happens without an animation (no other direction is substituted). Cancel, interrupt or stop:
the position stays where it was at that time. `SetPosition` is immediate (not queued); a running move continues from there for the
remaining time.

### 13.3 GestureAt

`GestureAt(x, y)`: direction from the character's centre (position + size × scale ÷ 2) to the point, mirrored like movement (a point on
the screen's left → GesturingRight); vertical when |dy| > |dx|. State lookup: Gesturing&lt;Direction&gt;, else Gesture&lt;Direction&gt;.
No such state, a point at the centre, or a hidden agent → the request completes at once without an animation.

### 13.4 Presenting an agent

Hosts present the presented frame (§7) by composing it on demand through bounded caches (one frame per presented state and mouth
shape, never all combinations) and drawing it at position and scale. Logical scheduling never depends on the host's render loop,
dispatcher or timers. Each view owns its presentation cache and releases it when it is removed or disposed; each agent owns its
resources. Presentation through windows, z-order, click-through, activation and monitors is platform-dependent (**P**).

## 14. Speak, Think and word balloons

The **logical** balloon state is normative (**CR**; the 1.5 s auto-hide is the Microsoft Agent 6.1 value, **N**). Rendering, fonts,
geometry and placement are platform services (§20).

### 14.1 Speak and Think

| | Speak | Think |
|---|---|---|
| Audio | provider synthesis when speech is enabled and a provider is set (§16); recorded audio with recorded speech content; otherwise none | never |
| Mouth | lip-sync (§15) | none |
| Animation | none if the shown frame has mouth overlays, else the Speaking state held until the speech ends (§15.3) | none |
| Balloon | speech balloon if enabled | thought balloon if enabled |
| Duration | audio duration; without audio the reading-time pacing | reading-time pacing |
| Completion | when the duration has passed (and a held Speaking animation has left through its exit branch) | after the pacing |
| Balloon disabled (for the session, or for the call) | speech only | paced, nothing shown |
| Hidden agent | speech plays, no balloon, no animation | paced, nothing shown |
| Cancel / interrupt / StopAll | audio stops, mouth restored, balloon closes now | balloon closes now |

**Reading-time pacing**: each word takes 120 ms + 45 ms per text element (grapheme), at least 1,200 ms per Speak or Think without
audio; word *k* is revealed at the sum of the preceding words' times.

### 14.2 Balloon model

The balloon state of an agent (portable, no rendering): request id, kind (speech or thought), text, revealed length, visible,
complete, style, lines (all wrapped lines), visible lines (the window shown), anchor (top centre of the character in logical units)
and preferred side (top). A balloon event carries each new state.

The **balloon style** comes from the character (read-only): the balloon block's colors (COLORREF), border color, font name, font height
(LOGFONT style, negative = pixel height), font weight, lines, characters per line; the Style bits size-to-text, no-auto-hide (→ no
auto-hide) and no-auto-pace (→ no auto-pace). The unknown balloon words and unverified Style bits are preserved in the character and
not interpreted (italic is not inferred). Characters without a balloon block use the default style: black on light yellow, Tahoma 13,
2 lines × 32 characters. Balloons are enabled by default when the Style's balloon-on bit is set; hosts may change this for the session.

### 14.3 Text, wrapping and progression

* Wrapping: at whitespace, at most *characters per line* text elements per line (grapheme clusters: diacritics and combining
  sequences count once); explicit line breaks are kept; longer words are broken.
* Auto-pace: words are revealed at their word marks (provider or recorded), otherwise at the reading-time pacing; the visible window
  is the last *lines* lines containing revealed text (the balloon scrolls). Without auto-pace the whole text is shown at once and the
  window shows the last *lines* lines once complete; renderers may show the full text when size-to-text is set.
* Bounds: text ≤ 4,096 UTF-16 code units (longer text is misuse: the call throws and submits nothing); one balloon per agent; a new
  Speak or Think replaces it before its hide delay.

### 14.4 Dismissal

With auto-hide the balloon hides 1,500 ms after its request completed (**N**), immediately when the request was cancelled, and when the
agent becomes hidden. Without auto-hide it stays until the next Speak or Think, `DismissBalloon()`, `Reset()`, or hiding. The hide
timer pauses with the agent.

### 14.5 Rendering (P)

A renderer draws a rounded border in the style colors, the visible lines in the style font, and a pointed tail (speech) or small
circles (thought) toward the anchor; it places the balloon above the character and below it when there is no room, kept inside the
surface horizontally (**CR** for the .NET hosts). Microsoft Agent aims the tail at the mouth anchor (ACS.md §5); CharacterRuntime does
not use the anchor.

## 15. Lip synchronization (CR)

### 15.1 Sources, in order of preference

| Source (`lipSync`) | When | Accuracy |
|---|---|---|
| `provider-visemes` | the provider reported visemes | the engine's own timing |
| `recorded-cues` | mouth cues supplied with recorded speech | the caller's timing |
| `phonemes` | only IPA phonemes reported | phoneme timing mapped through the SAPI classes |
| `approximate` | no timing beyond words (or none) | **approximate; not phoneme-accurate** |
| `none` | no words (or Think) | no mouth movement |

### 15.2 One mapping to the seven ACS shapes

Every source ends in the SAPI 5 viseme classes (SPVISEMES 0–21, Microsoft SAPI 5 documentation) and one class-to-shape table:

| SAPI class | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12–20 | 21 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ACS shape | none | Wide2 | Wide4 | Medium | Wide3 | Wide2 | Medium | Narrow | Narrow | Medium | Narrow | Wide3 | Wide1 | Closed |

Class 0 (silence) means *no overlay* (the frame's own mouth), not the Closed overlay.

* **Phonemes** (IPA) → class: æ ə ʌ a → 1; ɑ ɒ → 2; ɔ → 3; ɛ e eɪ ʊ → 4; ɝ ɚ ɜ → 5; j i ɪ y → 6; w u → 7; oʊ o əʊ → 8; aʊ → 9;
  ɔɪ → 10; aɪ → 11; h → 12; ɹ r ɾ → 13; l → 14; s z → 15; ʃ tʃ dʒ ʒ → 16; θ ð → 17; f v → 18; d t n → 19; k g ŋ → 20; p b m → 21
  (length and stress marks ignored; unknown symbols by their first character, else 19).
* **Spelling approximation**: each word gets its interval from the word marks (or the text distributed by length); 85 % of the
  interval (at least all but 80 ms) is divided equally among its letters, then the mouth closes until the next word. Letter classes:
  a → 2, e → 4, i/y → 6, o → 8, u/w → 7, m/b/p → 21, f/v → 18, other letters → 19, punctuation → 0. Latin diacritics map to their base
  vowel (á → a, ě → e, ů → u, …).

### 15.3 Presentation

* The mouth overlay is applied to the **frame currently shown**: when Speak starts on a frame that can draw at least one mouth shape,
  no animation is played; otherwise one animation of the Speaking state is held until the speech ends; with no Speaking state the
  current frame stays without mouth movement (**N** for the frame choice).
* A shape is drawn only where the mouth rule allows it on that frame (§8); otherwise the plain frame is shown.
* Composition goes through bounded caches: one frame per shape on demand, never a precomposed speech animation or all shape
  combinations.
* Timing follows the runtime clock: a cue at offset c takes effect at the logical time start + c, and shape(t) = the shape of the last
  cue with start + c ≤ t; a mouth event at each change, at that time. Implementations compare these logical times (start + c ≤ t) for
  events, the presented mouth and `NextDueTime` (§4.7) alike and never compute t − start, which can round below c and lose or delay a
  change; stepping only to the reported due times and stepping every millisecond therefore give the same mouth events. After the
  speech, on cancellation, interruption or pause the mouth returns to the frame's own (null). At most 4,096 cues per speech; later
  cues are merged away (§19).

## 16. Speech providers and voices (CR)

### 16.1 Provider contract

```csharp
public interface ISpeechProvider
{
    string Name { get; }
    IReadOnlyList<SpeechVoice> GetVoices();                                   // Id, Name, Language (BCP 47), Gender, Provider
    Task<SpeechAudio> SynthesizeAsync(SpeechSynthesisRequest request, CancellationToken cancellation);  // Text, Voice, RatePercent
}
// SpeechAudio: optional audio, duration, word marks (offset, text start, length), visemes (offset, ACS shape),
//              phonemes (offset, duration, IPA), voice, note
```

* The runtime depends on no speech technology. A provider may complete synchronously or asynchronously.
* Synthesis starts when Speak is **submitted**, so it overlaps the wait in the queue; the speech starts when the request's own part
  begins and synthesis is ready, no earlier than the time already processed (a slow provider delays the start, never the clock).
* Text: at most 4,096 UTF-16 code units; Unicode; line breaks allowed.
* Cancelling or interrupting the request cancels pending synthesis and stops the speech audio. A faulted or cancelled synthesis is a
  provider failure: the speech is presented without audio, with reading-time pacing and approximate lip-sync, a `speech` runtime error
  and a note on the speech-started event; the request still completes.
* Audio is played through the platform's speech audio sink (a second voice; effects keep theirs).
* Recorded speech: Speak with recorded content (audio, optional duration, word marks and mouth cues); no provider involved. Recorded
  content may also be **encoded audio with a declared duration** (§16.5).
* Completion: when the speech duration (audio or paced) has passed; a held Speaking animation then leaves through its exit branch.
* Several agents may speak at the same time with independent speech streams (the native single-stream limit is not reproduced).

### 16.2 Speech enablement and voices

Session settings, never written to the character file:

| Setting | Default | Rule |
|---|---|---|
| speech provider | from the agent options | none → no audio |
| speech enabled | unset → the character's Style TTS bit (0x20) | false → balloon and approximate mouth only |
| voice id | unset → automatic | an explicit installed voice for this session |
| voice decision | — | the chosen voice and the reason (always reported) |

The default (unset → the Style TTS bit) is the only default that depends on the character file alone; "on whenever a provider and an
output exist" would make logical behavior (speech duration, lip-sync source, events) depend on the platform. A Speak that is silent
because of this default, or because no provider is configured, is reported with a `speech-audio` runtime error; an explicit
`speech enabled = false` is only stated in the speech's audio status and note. Hosts that want speech for every character enable it
explicitly.

**Automatic voice selection.** The character's TTS block (engine and mode GUIDs, LANGID, gender; ACS.md §3.2) is read, never changed.
First an installed voice with the same language and gender, then the same language, then the same base language, then the provider's
first voice. An explicit voice id overrides the TTS metadata; an explicit voice that is not installed falls back to the provider's first
voice. The decision text names the TTS engine and mode and states that CharacterRuntime does not provide them: historical SAPI 4 voices
are never claimed to be reproduced. LANGIDs are mapped by a fixed table (identical without platform globalization data), with the
platform's culture data as fallback.

### 16.3 Deterministic providers

A fake provider for tests and headless hosts: 60 ms per character, word marks at their character offsets, mouth cues from the spelling
approximation (as a viseme-reporting engine would), optional silent 8 kHz PCM audio, optional failure and latency. The conformance
suite uses its own scripted provider (Conformance.md §6.4).

### 16.4 Platform providers (P)

What a provider can report is platform-dependent:

* **SAPI 5** (Windows, through System.Speech): classic and OneCore voices, synthesis to an in-memory WAVE stream, word boundaries,
  visemes (SAPI classes 0–21) and IPA phonemes, all as audio offsets. The rate percent maps to SAPI −10…10 in 10 % steps.
  Windows.Media.SpeechSynthesis reports word and sentence boundaries but no visemes.
* **Web Speech API** (browsers): speaks directly and cannot render audio data, so the provider returns speech **without audio**,
  paced by the runtime's reading-time pacing or by a speaking rate measured from earlier utterances of the voice, with no visemes or
  phonemes (lip-sync `approximate`). The browser speaks when the runtime starts the speech and is cancelled when the speech is stopped,
  interrupted or paused.
* Other engines (AVSpeechSynthesizer, cloud or embedded services) implement the same contract: audio (or none) plus whatever timing
  they have. Lip-sync falls back automatically to the best available timing (§15.1).

### 16.5 Recorded speech from encoded audio (R3)

`Speak(text, encodedAudio, options)` (and its asynchronous form) speaks recorded content made of **encoded audio** — the bytes, their
media type and a **declared duration** (`EncodedAudio` in .NET) — without a provider (extension R3, used for MP3 speech from
CharacterPack resources, CharacterPack.md §8.1). The declared duration is the logical duration of the speech on every platform,
whatever the audio contains.

| Item | Rule |
|---|---|
| Media type | `audio/mpeg` (MPEG-1 or MPEG-2 Layer III) only in this version. Any other type, including `audio/wav`, is misuse; WAVE speech is recorded speech with decoded audio (§16.1), decoded by the portable codecs |
| Declared duration | an integer number of milliseconds, 0 … 600,000; any other value, a media type other than `audio/mpeg` or text over the limit (§19) is misuse (the call throws and submits nothing, §4.2) |
| Timing (logical, normative) | the speech is timed exactly as recorded speech with the declared duration and without word marks or mouth cues: speech duration, balloon pacing (§14.3), request completion and the held Speaking animation (§4.1, §15.3), and idle (§12) follow the declared duration. There are **no word marks** and therefore no `speech word` events. The decoded length of the audio is never used |
| Lip-sync | `approximate`, from the text (§15.1, §15.2) |
| Zero duration | the speech starts and ends at its start time; nothing is sent to the output and nothing is reported |
| Audio (platform) | when the speech starts, the encoded audio is handed to the agent's speech audio output at offset = advance time − speech start (§9); the output decodes it. The output is stopped at the logical end of the speech (audio that is longer is never heard), on cancel, interrupt, stop and pause; resume hands it over again at the offset of the logical time; audio that would start after the speech's end is skipped (§9) |
| Failures | an output that cannot decode or play the audio (unsupported type, malformed data, no device, device lost) reports the problem to the runtime and changes nothing logical: the speech completes as specified. The agent reports **at most one** `speech-audio` runtime error per speech (a skipped late start, §9, included), also when the audio is handed over again after a resume |
| Content | the runtime does not parse the encoded audio and never derives a duration from it; checking the bytes is the caller's responsibility (CharacterPack.md §8, §10.2) |

The audio-output contract gains one member: play encoded audio from an offset and report a problem through a callback
(`IEncodedAudioSink.PlayEncoded(audio, offsetMs, problem)` in .NET); stopping uses the output's existing stop. How an output decodes
MPEG audio is a platform service (**P**, §20): for example, a Web Audio output decodes it with `decodeAudioData`, and a WPF output plays it
from a temporary `.mp3` file through `MediaPlayer`.

## 17. Multiple agents and the host (CR)

### 17.1 Independence

Each agent has its own identity, position, scale, visibility, request queue and scheduler, random stream, idle state, speech state,
balloon, effect and speech voices, and resources (with their own cache budgets). Loading the same character twice creates two
independent agents with nothing mutable in common: different seeds affect only their own agent, and cancelling a request of one never
touches the other. Immutable data may be shared only when the caller passes the same character source and, explicitly, shared
resources; the runtime never shares across characters on its own.

### 17.2 The host

| Member | Rule |
|---|---|
| Clock | every agent of a host uses it; agents on another clock are refused |
| Load / create / add | agents are advanced in the order they were added |
| `Advance()` | advances every agent to the clock's time and returns all their events |
| `Unload(agent)` | removes and disposes one agent; its requests are cancelled (`Disposed`), which releases waits of other agents on them |
| `RunUntil(predicate)` | manual-clock helper for deterministic hosts |
| `NextDueTime()` | the earliest due time of its agents (§4.7, extension R2) |
| Dispose | disposes every agent; every handle completes |

The host and every agent are thread-safe; agents that wait for each other should be advanced by one host (one thread), so that the
update order — and therefore the wait timing — is deterministic.

### 17.3 Waiting and cancellation across agents

`b.Wait(requestOfA)` (§4.4). Interrupting another agent's request is that request's `Cancel()`. Cancelling never crosses agents
implicitly.

## 18. Events and diagnostics

`Advance` returns the events since the previous call and raises them in logical time order on the calling thread. Ties keep causal
order (a service event follows the scheduler records emitted before it). Every event has a time (its logical time) and an agent. The
canonical, language-independent form of every event is Conformance.md §6.3.

| Category | Event | Payload |
|---|---|---|
| Request | queued, started, completed, cancelled, failed | request id, kind; the request's own animation (started); end reason (cancelled); failure code (failed) |
| Animation | animation started | animation, first frame, cause: `animation`, `named-return`, `interrupt-exit`, `release-exit` |
| | frame | animation, frame, return (exit path or named return), resting (a resting image: no duration, no sound cue, §7). Timed frames and resting images only; zero-duration control frames produce no event |
| | sound cue | the frame's sound index (whether audio played is the audio output's concern) |
| | state requested | the state name as stored |
| | paused, resumed | — |
| Visibility | visibility changed | Hidden, Showing, Visible, Hiding |
| Idle | idle level changed | level 1–3 |
| Movement | move started, move ended, position changed, scale changed | from, to, duration; final position and completed flag; immediate position; scale |
| Speech | speech started | text, voice name, lip-sync source, duration, note (fallbacks are stated here) |
| | speech word | word index, text start and length (UTF-16 offsets into the text) |
| | mouth changed | ACS mouth shape or null (the frame's own mouth) |
| | speech ended | completed or stopped |
| Balloon | balloon changed | the full balloon state (§14.2) |
| Errors | runtime error | source and message |

**Runtime errors** are problems that fail no request. Their sources are normative: `speech` (provider failure; the speech is paced
without audio), `speech-audio` (a Speak without audio that the host did not choose, §16.2, speech audio skipped as late, §9, or encoded
audio that could not be decoded or played, at most once per speech, §16.5),
`exit-cycle` (§6), `return-skipped` (§6).

**Other diagnostics.**

* Requests fail only with a failure code (§4.2). A failure is data on the request, an event and a result — never an exception from
  `Advance`.
* Loading reports the format and version, format warnings, unavailable animations (ACS 1.5) with their reasons, and whether the TTS
  or balloon block is malformed. Format failures carry the codes of ACS.md §10 and ACS15.md §7.
* Presentation problems (a frame that cannot be composed) are reported by the presenter and show nothing; they never stop the
  request.
* Display strings (event descriptions, request names, details, notes, voice decision text) are diagnostics in the invariant culture;
  their wording is not a contract. An implementation may additionally keep a scheduler-internal trace; it is not part of the event
  contract.

## 19. Limits (CR)

| Limit | Value | Outcome |
|---|---|---|
| Queued requests per agent (besides the running one) | 32 | the request fails: `queue-limit` (an interrupting request is not limited) |
| Scheduler steps in one update | 2,048 | the running request fails (`update-limit`); every queued request is cancelled with reason Failed |
| Frame transitions of one request | 100,000 | the request fails: `transition-limit` |
| Exit-path transitions; a frame repeated without a draw | 256; first repeat | the path ends with an `exit-cycle` runtime error (§6) |
| Branch records on a frame; return type | 3; 2 | the animation is refused: `invalid-animation` |
| Speak/Think text | 4,096 UTF-16 units | the call throws (misuse); nothing is submitted |
| Speech duration; lip-sync cues of one speech | 600,000 ms; 4,096 | capped; later cues are merged away |
| Timed wait duration (§4.6) | 0 … 600,000 ms (`MaxWaitMs`) | other values are misuse: the call throws, nothing is submitted |
| Declared duration of encoded recorded speech (§16.5) | 0 … 600,000 ms | other values are misuse: the call throws, nothing is submitted |
| Movement duration | 60,000 ms | capped |
| Sound-effect duration counted for completion | 60,000 ms | a longer value fails the request: `effect-duration` |
| Late sound cue | 250 ms | skipped (§9) |
| Terminal requests remembered | 127 | older records are forgotten (handles keep their outcome) |
| Events of one operation | 8,192 | hosts drain events on every advance |

Cache budgets (decoded images, composed frames, sounds, presented frames) bound memory, not behavior: with any budget the same frames
are presented. The .NET reference defaults are 64 MiB of decoded resources and 16 MiB of sounds per agent and 32 MiB of presented
frames per view.

## 20. Deterministic behavior and platform services

**Normative and deterministic** (covered by conformance; identical on every platform for the same character, commands, manual clock
and seed): the logical time of every event; request states, reasons and failure codes; every random draw; which frame is presented
and its composed pixels; the mouth shape at every logical time for given cues; the balloon's logical state (text, revealed length,
wrapped lines, visible window); positions and scale on the logical surface; which clip is sent to an output, when and from which
offset; decoded PCM of the portable codecs; error codes of the format reader.

**Platform services, not normative** (**P**; an implementation documents its own):

| Service | What may differ |
|---|---|
| Font metrics and text rendering | balloon size in pixels, glyphs, the font actually used; the *logical* wrapping by characters per line is normative, pixel layout is not |
| Balloon geometry | shape, tail, placement above or below, clamping to a surface |
| Presentation timing | when a host calls `Advance` (display refresh, timers, throttled background tabs); logical times do not depend on it |
| Pixel presentation | scaling filter, DPI, color management; the composed RGBA canvas is normative |
| OS windows | desktop windows, z-order, click-through, activation, monitors |
| Speech synthesis | available voices, the voice chosen for a language, audio, duration, word marks, visemes, latency; the *use* of what a provider returns is normative (§16) |
| Audio output | device latency, mixing, sample-rate conversion, MPEG Layer-3 decoding |
| Text segmentation | "text element" = extended grapheme cluster; identical for precomposed Latin text, may differ between Unicode versions for other scripts |
| Threads | which thread completes request tasks; events are always raised on the thread that advances |

**Portable contract.** The members a second implementation provides: the agent with Play, PlayState, Show, Hide, MoveTo, GestureAt,
Speak (including recorded speech from encoded audio with a declared duration, §16.5), Think, Wait (on a request, §4.4, and timed,
§4.6), Cancel, StopAll, Reset, Pause, Resume, SetPosition, DismissBalloon and Advance; its session settings (idle, sound effects,
balloon, speech enablement, voice); its state (visibility, position, scale, presented frame, balloon, idle level, active and
queued requests); the request handle (id, kind, status, reason, failure code, start and end times); the host (one clock, agents
advanced in the order added); `NextDueTime()` of the agent and of the host (§4.7); the manual clock; the random generator (§3); the typed events (§18); the
speech-provider and audio-output contracts (the speech output also accepts encoded audio with its media type, §16.5). Caches, schedulers and diagnostic traces of an implementation are not part of the portable contract.

## 21. Compatibility with Microsoft Agent 6.1

Deliberate or known differences from native behavior (each also stated where the rule is defined):

| Area | Microsoft Agent 6.1 | CharacterRuntime |
|---|---|---|
| Random numbers | its own generator | the specified generator (§3); identical rules, different samples |
| LZ trailing bytes | requires six 0xFF bytes | requires five (ACS.md §8) |
| Corrupt LZ image | draws the decoded prefix | draws nothing for the image; painting stops at it (§8) |
| Exit cycles | never end | end with `exit-cycle` (§6) |
| Missing named return | — | skipped with `return-skipped` (§6) |
| Intermediate zero-duration frames | flash for one refresh | not shown (§7) |
| Idle without IdlingLevel1 | stalls | missing levels are skipped (§12) |
| Idle after a fast Show alone | not armed (cause unknown) | armed (§12) |
| Speech streams | one at a time | independent per agent (§16.1) |
| Play while hidden | `AGENTERR_CHARACTERNOTVISIBLE` (0x8004200A) | plays without presenting (§10) |
| Wait on one's own request | `AGENTREQERR_CANTWAITONSELF` (0x80042105), a call error | allowed: queued behind that request (§4.4) |
| StopAll default | mask 0 or 0xFFFFFFFF stops everything | the parameterless default excludes Show and Hide; `All` includes them (§4.2) |
| Balloon tail | aims at the mouth anchor | anchor not used (§14.5) |
| SAPI 4 voices | historical engines | modern voices chosen by language and gender (§16.2) |

Native request status codes and their CharacterRuntime equivalents (names as listed in the Microsoft Agent SDK reproduced by Double
Agent, not an original Microsoft header): a stopped running request, 0x8004210C (`AGENTREQERR_INTERRUPTEDCODE`) ↔ `Cancelled` with
reason CancelledByCaller, Stopped or Interrupted; a removed queued request, 0x80042108 (`AGENTREQERR_REMOVED`) ↔ `Cancelled` while
`Queued`; unloading the character a request refers to, 0x80042009 (no name in the SDK list) ↔ `Cancelled`/`Disposed`.

ACS 1.5 behavior has not been verified natively; every runtime rule for it is **CR** (ACS15.md §1).

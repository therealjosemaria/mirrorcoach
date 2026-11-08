# Technique response v1: consolidated result

**Implemented and offline-tested.** Three parallel component workers delivered
stance, hip-back and torso adapters. A shared response-history policy and causal
queue now select coaching from both current measurements and prior delivered
advice. Existing geometry, reference bank and earlier coach remain unchanged.
This is an opt-in prototype, not a newly promoted autonomous live trainer.

## Useful gain

The previous dictionary offered alternative wording for six admitted conditions.
The new session distinguishes partial progress still outside, unchanged later
attempts, confirmation, recurrence and supported stance overshoot. It acknowledges
actual queue playback start rather than assuming offered text was heard; reminds
at most twice after response time and new-attempt evidence; prioritizes adjustments;
cancels stale offers/queue entries. No per-frame chatter or guessed reverse cues.

The original18 phrases remain intact. There are now34 distinct combined phrases,
including16 additional unique state-conditioned strings. This is language coverage,
not34 new fault detectors. `LANGUAGE_INVENTORY.json` lists exact strings.

Example controlled stance sequence:

1. Move your feet a little farther apart.
2. Better. Move your feet slightly wider.
3. Step your feet a little wider. (later unchanged attempt)
4. That's it. Keep your feet there. (confirmed match)
5. Bring your feet a little closer together. (supported opposite departure)

Controlled trajectories are **synthetic numeric inputs**, not observed human
responses. They do not establish that a trainee can follow the instructions.

## Same-recording end-to-end cached replay

`integration/same_recording_replay.py` processes the same Healthfx demonstrator,
chronologically, with one session/queue, default two-sample confirmation, existing
MediaPipe Pose Full geometry, three adapters and measured Kokoro Michael durations.
Person/view/exercise/placement/phase context is supplied from prior admission.

| Source time | Component | Generated cue |
| --- | --- | --- |
|50.0s|Stance adjustment|Move your feet a little farther apart.|
|54.2s|Stance confirmation|That's it. Keep your feet there.|
|65.0s|Hip affirmation|Good, hips back.|
|67.6s|Torso affirmation|Good, keep your chest up.|

No overlap, at least1.2s gap; no renewed correction from58.4–58.8s ankle jitter.
Front-to-side context resets explicitly. Two distinct hip currentframes64.8/65.0
share one64.2s setup anchor and are correlated. Geometry reproduces historical
values; they are not new independent labels. Actual torso67.4/67.6 bank positives
remain positive. Review-window ending73s is a caller event, not detected set end.
The replay does not assess every intervening frame. Queue starts/acknowledgements
are simulated; no physical listener or new audio/video render is claimed.

Earlier cross-source consolidation remains in `ACTUAL_REPLAY.json`, with a separate
measured-duration derivative. Text estimates delivered stance affirmation54.4s;
actual Michael PCM durations permit54.2s without changing evidence/messages.

## Coverage: real versus controlled versus still missing

| Component/case | Evidence/result | Remaining limit |
| --- | --- | --- |
|Narrow stance / later match|Real previously admitted Healthfx setup correction and confirmation retained|Selected target, not universal width|
|Too-wide stance / both-way overshoot|Source-practice-grounded direction + controlled tests|No real reviewed overwide corrective trial|
|Hip-back following|Six old windows plus two same-bout dense Healthfx windows retained|Three recordings; correlated windows, not independent people|
|Hip-back needed / progress / recurrence|Sourced direction + controlled numeric tests|Real not-following response accuracy unmeasured|
|Hip excessive-back reverse|Optional finite-bound arithmetic control only|No learned upper or supported move-forward cue; unavailable for coaching|
|Torso accepted inclination|All21 retained fitted-bank positives reproduced exactly; own family excluded|Known context, unchanged bank6950ba79, no new blind accuracy|
|Torso chest-lift adjustment/progress|Sourced direction + controlled departures|No new independently reviewed real corrective case|
|Torso below compatible region|Numeric departure logged|No sourced lean-forward cue; no spinal-rounding inference|
|Missing/jitter/paused|Controlled tests preserve established state, revoke stale offers, no fresh fault/praise|Visibility/activity admission supplied|
|Walking out/lying down/person/view changes|Supplied off-task/context-event handling tested|No autonomous visual activity or exit detector|

## External review and speech checks

**Gemini3.8FlashHigh**, two calls/two rounds: actual initial/revised controlled
sequences, then timestamped Healthfx anchors and PureGym1/2/4fps sheets. It
qualitatively supported the reviewed stance/torso/PureGym hip cues and improved
language. Initial/revised prompts/responses and adoption/rejection reasons are in
`review/`. Its unsupported spinal-shape and exact visual-latency claims were rejected.
Its visual review used the earlier cross-source replay; the final added Healthfx
hip windows were checked from raw cached geometry and by an independent worker,
not retrospectively claimed as reviewed by Gemini. No continuous video/audio review.

**Kokoro-82M v1.0 quantized ONNX, Michael (`am_michael`)** synthesized eight phrases
privately. All PCM finite/nonzero; durations1.216–2.496s. **Groq
whisper-large-v3-turbo** transcribed all47 words exactly after punctuation
normalization, one API call. This is intelligibility smoke evidence, not human
naturalness approval, device playback or concurrent live latency. No stand-alone
audio was uploaded/committed. No new video was made: existing footage already
supports the visual cases, and another render would not validate real response.

## Sampling and preservation

PureGym3.6–6.8s:1fps missed the cached bottom-hold episode;2fps exposed all proxy
phases (largest relevant exposure delay0.40s);4fps exposed all (0.16s). Source
presentation timestamps verified. These are cached knee-slope conventions, not
human movement ground truth. Use2fps active review,4fps disputed fast windows,
sparse/1fps stable context; no change to pose-inference rate.

All55 pre-existing Python modules match the clean publishing baseline byte for
byte. Component/source hashes and fitted-bank hash remain preserved. No new pose
inference, source download, reference fit or neural training. The user's unrelated
working tree and staging index are not staged/reset by this cycle.

## Failure audit and final validation

Independent QA found five stale-acknowledgement/chronology failures, then two
moving-reference-cause failures. All seven were repaired with original semantic
expectations retained. A changed band cannot masquerade as physical improvement
or overshoot through two-sample confirmation. Wording assertions alone changed
for approved paraphrases, with direction/causal requirements preserved.

The first full sandbox run had703passes plus four localhost bind-permission
failures/errors. An unchanged network-enabled run passed707tests; final reviewed
language/audit additions passed **716tests plus24subtests**, two existing skips
and the existing pytest configuration warning; see `evaluation/FINAL_TESTS.txt`.
Clean publishing tests exposed one private-input dependency in a new hip test.
It was replaced by the exact two source-hashed numeric measurement pairs, with
local provenance checked against the excluded source files; no image/raw-pose
files or changed expected results.

Independent language audit passes35combined checks; sampling five helper tests
pass. Integration scripts assert messages, source ordering, no overlap, jitter
suppression and input preservation and reproduce identically.

## Tough cycle reassessment

**Keep:** separate component ownership, shared contract frozen first, cached raw
geometry, one-source consolidation, independent adversarial audit before promotion,
reviewer findings checked against evidence, actual audio lengths instead of guesses.

**Fix in our method:** the first integration mixed sources unnecessarily because
we initially reused only the old hip pair. Inspecting the raw dense cache found
usable same-bout observations without inference. Next cycle starts with an evidence
inventory for the single desired deliverable, not adapter/test count alone. Brittle
word-for-word tests also needed semantic direction checks for approved paraphrases.

**Avoid:** another video of already positive cases, bigger corpus/training by
habit, geometry refits from Gemini prose, invented symmetric reverse cues, or
calling activity/context policy an activity recognizer. Source examples and model
critique support progress but are not independent correctness labels.

**Next bounded useful gap:** a real source-admitted too-wide stance and resulting
closer-feet instruction, with fixed target/view and retained narrow/match controls.
Then check real response or a controlled volunteer replay before broad live claims.
Training is not justified by a missing reviewed case or missing sourced upper bound.
This cycle advances response-aware coaching; it does not finish arbitrary live
activity recognition or all possible squat variations.

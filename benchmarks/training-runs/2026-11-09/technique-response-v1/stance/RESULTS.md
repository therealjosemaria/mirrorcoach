# Selected-reference stance response

## Actual result

51 focused new and legacy stance tests passed; the existing unknown-pytest-option
warning remains. All five protected file hashes are unchanged. No new pose calls,
reference fitting, neural training, downloads, audio, video or reviewer calls.

The adapter is `mirrorcoach.stance_response.assess`. Upstream **MediaPipe Pose
Full** supplied the cached landmarks; our existing geometry supplied normalized
ankle-span / shoulder-span measurements. The adapter receives current/reference
relative width, a compatible selected reference and explicit placement evidence.
It is not a model trained to recognize foot movement.

Frozen real replay: 7/7 admitted/evidence-gated cases behave as expected:

| Healthfx source time | Evidence/expected result | Actual text |
| --- | --- | --- |
| 49.0, 50.0 s | Clearly narrower setup | Move your feet a little farther apart. |
| 54.4 s | Confirmed selected-width match | Good stance. |
| 58.4, 58.6, 58.8 s | Planted-foot ratio flags, no confirmed new placement | No fresh cue |
| 62.8 s | Actual pivot/turn; comparison no longer admitted | No cue |

These are adapter proposals, not five spoken instructions: the shared session
must suppress duplicate proposals and retain the established match through jitter.
The 7/7 includes four unavailable-evidence controls, not seven independent
correct-form examples. Actual values and reasons are in `REPLAY.json`.

Controlled inputs verify below/inside/above, inclusive boundaries and missing or
invalid inputs. Above the same selected target, the action is “Bring your feet a
little closer together.” This reverse direction is **synthetic coverage**, not a
new independently observed too-wide coaching success. The historical comparator's
unsupported-wide error and old outputs remain unchanged. No universal ideal width
or aggregate bell curve is established by the inherited +/-10% target band.

## Thorough source review

Primary: **Healthfx squat demonstration**, source `t_QsjDtqHN4`. The full cached
ASR transcript was inspected; its exact source path, hash and segments are in
`SOURCES.json`. The cached `shoe-contact.png` was visually inspected across setup,
the outward repositioning, stable later placement and final pivot. It shows real
outward repositioning from 50.2 through approximately 51.8 seconds, contrasting
with later coordinate changes without corresponding shoe movement. Source labels
remain those frozen by the earlier continuity review, not new after-the-fact labels.

The narration first explains sitting back and later demonstrates front and side
views. Around 50.72–54.52 s ASR contains a noisy shoulder-width-apart passage;
it is corroborated rather than quoted as a clean verbatim instruction. The later
medicine-ball progression (about 69 s onward) is outside this unloaded target.
Knee-tracking, depth and weight-in-heels passages do not create extra stance rules.

Three cached corroborating transcripts were inspected: Royal Navy (`9jzO-mRvLok`,
13.18–16.81 s), Washington (`MdUaeVJGyR0`,18.2–21.08 s), and Emily (`AjS8ibRzTiU`,
0–8.68 s). Navy/Washington describe shoulder-width-related setup. Emily permits
hip-width or a little wider for comfort. That variation is evidence against a
universal fixed stance; this adapter guides toward a caller-selected compatible
practice. Narrow/wide cue directions are our short target-relative paraphrases,
not time-aligned trainer diagnoses of a demonstrated error. No source in this
bounded review supplied an independently labelled too-wide corrective event.

## Remaining boundary and useful gain

The useful increment is a bidirectional, auditable selected-target stance adapter
that does not modify old policies. Geometry still cannot by itself establish
true foot repositioning, person identity, exercise activity or comparable view.
`placement_confirmed` and context are caller-supplied; ordinary raw ratios during
a set must not be promoted to new placement observations. Progress, stagnation,
overshoot, recurrence, quiet intervals and context interruption belong to the
shared session integration, not this stateless component.

Keep the real cached controls and explicit synthetic-wide label. Next useful
evidence would be a clearly visible real selected-target over-wide setup and
response—not more wording variants or a new model before that measurement gap.

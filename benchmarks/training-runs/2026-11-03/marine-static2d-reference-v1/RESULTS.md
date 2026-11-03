# Marine static2D extraction completes; tempo-reference suitability not accepted

**Clip: Marine Bodyweight Squat — ORIGINAL — 14 seconds, first repetition.**
Exact reviewed clip hash e3f83730...0a086, native clip times0–2.75s,45frames at16fps,
public-playback offset17s. This exposed reference is not a fresh validation source.
No new acquisition, training, optimizer/checkpoint change or live-device work.

**Outcome:45/45pose measurements returned, but reference not accepted for tempo
advice.** Same MediaPipe0.10.21Full static-image configuration and model/detector
hashes as Athletic, smoothing/segmentation off,minimum detection confidence0.5.
Fixed model-right24/26/28chain, no side switching or inference retry. Minimum
model visibility0.9910; that is not a probability of correct anatomical placement.
First overlay plausible, but dense/enlarged review exposes unstable projected
knee geometry near the low position. Do not turn coverage into a coaching pass.

| Native clip time | Estimated angle | Projected hip–knee span | Minimum visibility |
| --- | ---: | ---: | ---: |
|0.0000s|175.8degrees|36.0pixels|0.9955 |
|1.0625s|131.8degrees|7.4pixels|0.9930 |
|1.1250s|149.5degrees|6.3pixels|0.9931 |
|1.1875s|130.9degrees|7.7pixels|0.9915 |

The very short projected segment makes the angle sensitive to small landmark
changes. Oblique view/foreshortening and localization error cannot be independently
disentangled from these images. We do not assert a clinically verified wrong
joint, a real sudden change of posture, or an acceptable speed correction.
Anatomical side and between-frame physical identity remain independently unverified.

## Shared computation, different reliability

Before inference, froze a shared prospective calibration: upper=mean first/last
angle,lower=minimum observed angle,relative bands0.1/0.9. The same rule was applied
to the newly extracted Marine sequence and the saved Athletic sequence without
new Athletic inference. This is a new matched-rule calculation; the earlier
Athletic anchors, intervals, results and criteria remain unchanged.

| Band-to-band measurement | Marine static2D | Athletic cached static2D, shared rule |
| --- | --- | --- |
| Lowering |1.0625–1.1875s|0.7–0.9s |
| Lower region |0.1875–0.3125s|0.7–0.9s |
| Rising |0.3125–0.4375s|0.6–0.8s |

One ordered computed cycle with crossing brackets0.0625s was found on Marine,
so the automatic arithmetic gate passed. The visual reference-suitability gate
did not. These intervals are diagnostic outputs, not accepted target durations
or full phase times. The lower region is not a demonstrated stationary pause.
The shared extractor/normalization resolves the earlier world-space versus2D
definition mismatch, but does not resolve viewpoint/conditioning/localization
limitations. Do not compare these intervals to the reviewed full-phase1.1svalues
as though they measured the same events. No live cue or slower/quicker advice
was issued for Athletic. The metric identifier does not establish view invariance.

## Reproduction and boundaries

Pi verified the reviewed clip hash, selected the first45native16fpsframes,
scaled the whole512x288frame to342x192,padded to384x192in RGB and removed only
synthetic side padding with crop[20,0,364,192]. All body/context retained,344x192
PNGs; tiny integer resizing/aspect rounding is not anatomical calibration.
Packet6,049,197bytes stayed within the frozen8MiBcap. Only this packet/manifest
transferred; full clip remains on Pi. All45hashes/dimensions and whole-person/no-cut
input contact sheet checked before inference. Raw images/overlays remain ignored.

Constructor-only preflight passed with zero process calls; first image processed
and reviewed before the remaining44. Generalized the staged runner's packet paths,
frame count and fixed side while preserving its default legacy configuration;
existing results were not rerun. New endpoint/minimum calibration is optional.
Frozen runner/card/input hashes in runner-contract.json. Raw45landmark records,
computed intervals and geometry review retained as text. NORM_RECT warning remains.

Mac storage ran out before any Marine pose call. User explicitly chose to free
space personally; no agent deletion occurred. After verifying15GiBfree, resumed
within the original card deadline and unchanged45-frame budget. Scientific outcome
recorded about1086s after freeze, plus5minutes reserved for initial preparation,
within30minutes including the storage interruption. No budget extension, new leg,
threshold retuning or repeat inference. Automatic-review delay on a read-only
process check did not establish an unsafe action or authorize cache deletion.

406engineering tests plus four subtests passed before the storage block; code
unchanged afterward. Two optional Pillow tests skipped; existing configuration
warning. Four new tests cover Marine clock/offset selection and refusal, shared
calibration/range refusal and staged31/45frame caps. Tests are not neural accuracy.

Review: successful extraction gives reusable same-estimator landmark evidence;
the attempted reliable cross-view tempo reference was not achieved. A single
knee's projected angle was useful for local side-view comparisons but is an
insufficiently robust timing signal in this oblique demonstration. More training
is not yet justified by this geometric failure. Preserve the data and avoid
manufacturing a speed correction from the computed numbers.

Next proposed smallest test: use pelvis height relative to ankles from the saved
Marine/Athletic landmarks as a timing signal, keeping posture-angle measurements
separate. Evaluate against existing Marine reviewed event marks and known clock
changes with zero new pose calls, an explicit uncertainty/failure gate and no
new human timestamps. This is a hypothesis, not a validated alternative or an
automatically authorized next experiment. No training follows this result.

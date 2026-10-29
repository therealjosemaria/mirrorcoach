# Evaluation plan and current limits

`python3 benchmarks/run_synthetic.py` checks direct/reflected kinematics and the
coaching path. Generated skeletons are not gym footage. The saved report labels
real-mirror accuracy and capture-to-audible latency as unmeasured.

## Benchmark before selecting a pose model

Use consented recordings from the actual glasses/iPhone, with a trained reviewer
labelling completed curl cycles and agreed visible deviations. Keep recordings
in `benchmarks/private/` (gitignored) and do not collect bystanders without consent.
No gym footage was supplied in this handoff; the real-video benchmark is pending.

Record each clip's content hash, consent reference, split, phone/iOS version,
glasses/firmware, resolution/FPS, model revision, inference delegate and thermal
state. Annotate rep event times, selected anatomical side, occlusions, mirror
orientation, confidence failures and reviewer-labelled deviation intervals.

Compare Apple Vision, MediaPipe Lite/Full and MoveNet Lightning/Thunder on the
**same frames**. Include full/partial body framing; 1–4 m mirror distance; gym
lighting; head movement; both anatomical sides; weights occluding wrists; partial
reps; loss/reacquisition; direct versus reflected views; people entering/exiting;
and two mirrors. Split by participant, not adjacent frames. Use at least 20 sets
across multiple participants before interpreting the first 95% target.

Report exact set-count agreement, total absolute count error / labelled reps,
rep-event precision/recall within a declared timing tolerance, joint visibility
and tracking dropout rate, angle error versus reviewed labels, form-cue
precision/recall, dropped frames, inference median/p95 and energy/thermal behaviour.
Use confidence intervals and failure-case clips; don't infer form accuracy from
count accuracy. Reviewer labels and sample size remain required inputs.

Capture-to-audio latency needs separate instrumentation: capture/PTS → decode →
pose → counter event → cue scheduling → speech request → **audible onset** measured
with loopback recording or synchronized external audio. A Python timer, HTTP
round-trip or call to `speak()` cannot establish audible latency below one second.

Hardware milestone acceptance: a controlled mirror scene, ten labelled curls,
correct audible counts, agreed useful technique cue, saved set, and no phone
interaction during the set. Then validate >=95% count accuracy on the declared
test set and median capture-to-audible latency <1 s. Neither target is claimed yet.

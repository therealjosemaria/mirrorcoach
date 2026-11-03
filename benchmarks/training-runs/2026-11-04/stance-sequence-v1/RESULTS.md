# UCLA causal setup replay: one timely cue, no repeats, quiet settled interval

User approved one bounded chronological setup replay with a single source-grounded
instruction,retaining stance method/thresholds. No training,new footage,model change,
retuning or inference retries. No exercise-tempo or additional-body-part task.

**Video: UCLA — BHIP How to: Air Squat — white UCLA shirt — setup feedback.**
Review artifact: `/Users/josemosciaro/meta_pt/benchmarks/private/stance-sequence-v1/ucla-setup-one-cue-with-reference.mp4`.
8.008seconds,291628bytes,one local Samantha voice utterance,selected target shown
beside the annotated replay. Original draft without reference retained separately.
Images/audio/videos stay ignored;Git contains code,hashes and compact results.

## Frozen behavior and actual result

| Check | Actual result |
| --- | --- |
|Exactly one instruction|“Move your feet a little farther apart to match this stance.”|
|Cue starts while clearly narrow|Source11.7117s,replay0.2002s,after three observations|
|Clearly narrow raw classifications|16/16narrower|
|Settled raw classifications|25/25matches|
|Repeated cue events|0|
|Speech in settled window|None;decoded active audio0.20–3.18s,settled begins5.5055s|
|Processed samples|80/80;80new pose calls within81cap|
|Retuning/training|0/0|

Native sequence11.5115–19.4194ssampled at0.1001sintervals (nearest native frame to
10Hz targets). Source starts from the requested11.512–19.486swindow. Renderer uses
these measured sample intervals and holds the last frame for one sample,so it is
an8.008ssampled replay,not new observations beyond the last timestamp. Source
frames are displayed at their relative native clock;no synthetic speed change.

Before inference,visually reviewed native contact sheet and froze conservative
clearly-narrow11.5115–13.013s,transition/unscored13.013–17.017s,and settled17.017–
19.4194sintervals. Boundary13.013belongs to the scored narrow window;transition is
not given an exact movement-state truth. No new manual timestamps from Jose.
These are qualitative reference labels,not independent clinical ground truth.

Every decision used the current frame and prior cue-gate state only. The reference
was already selected in the previous task and loaded from its hash-verified cache;
it was not learned by reading future sequence frames. Evaluation intervals were
used only after prediction for scoring/stopping,not for cue selection. The gate
requires three consecutive narrower observations,no gap above0.15s,and emits once
per setup. Unknown/matched frames reset an unissued run. The latch never resets
within this sequence;new-session reset behavior remains outside this task.

Raw stance classification first entered the match band at13.8138s,during the broad
transition interval. This is NOT independently established as completion of the
physical adjustment. The frozen settled-window audit starts later. Suppression
alone cannot hide bad perception:every settled raw measurement had to match or
the attempt would stop. All80samples were observable;there was no real occlusion
in this clip. Missing-visibility behavior remains supported by prior static
control/synthetic gate tests,not a newly measured dynamic-occlusion result.

## Preserved components and new work

Original MediaPipe0.10.21Full assets/configuration,projected ankle/shoulder width
proxy,visibility/span checks,10%relative band and exact approved sentence remain
byte/hash-unchanged. New work is the causal cue gate,chronological runner and review
renderer. Required-joint overlays were inspected across all80samples using four
sheets,with native first-frame inspection before processing the remaining79.
Placement remained plausible on the intended shoulders and shoes;not anatomically
calibrated truth. Actual minimum required visibility:0.9046.

No clinical form,safety,injury,pressure,rotation,universal stance width or squat
execution-speed conclusion follows. The film actor's adjustment was prerecorded;
we did not demonstrate that our advice caused a person to adjust. The result is
one timely,nonrepeating offline setup-coaching output on an exposed reference
sequence,not a general personal trainer or live phone/glasses integration.

## Preparation and runtime verification

Pi reverified UCLA video SHA77206d21...275bb7 and decoded only80native frames,
45598903bytes,below64MiBpacket limit. Transferred only the checked packet,no full
new video. Exact frame hashes and native854x470dimensions checked on Mac. Earlier
transfer report854x480was a documentation error;its actual frozen input files and
results were not changed. This sequence uses lossless decoded PNGs rather than
the previous sampled JPEG encodings,without spatial crop/rotation/resize.

Before inference,verified installed interpreter/version,model hashes,dependency
consistency and zero-image constructor. First image processed/reviewed before the
remaining79. Static-image pose settings retain no temporal smoothing/tracking.
Unchanged MediaPipe signature/NORM_RECT warnings were observed;no workaround or
threshold change was introduced. Native timing and selected-frame processing do
not establish calibrated camera geometry or event-detection accuracy.

Pure pose processing total2.254s,
median0.0263s/frame,max0.1029s.
These exclude startup,I/O,review,voice and transport. The0.2002scue offset is in
SOURCE-REPLAY time,not measured end-to-end audible live latency.

## Audio/review verification

Samantha was verified available locally. One synthesis of the exact sentence at
180words/minute produced3.022857sof audio. Original and reference-visible exports
reuse that file;decoded final audio is identical between them.20msRMSanalysis
confirms active audio0.20–3.18sand none during the settled interval. This checks
energy/timing,not independent speech transcription or a glasses-output route.
FFprobe confirms audio/video,clock,duration and geometry. Rendered frame reviewed.

Presentation review found that the first draft did not show the reference needed
to understand “match this stance.” Added the already-selected target beside the
same replay,without new inference or TTS. Retained both drafts and render hashes.
A screenshot command's decimal timestamp syntax was corrected;no scientific
result or inference was rerun. Renderer tests were separated from frozen inference
tests;an extra trailing newline was restored to the exact original frozen hash.
Original inference freeze still matches after artifact work.

## Tests,effort and cycle review

422engineering tests plus four subtests pass,two optional skips and one existing
configuration warning. Five new tests cover causal evidence/reset/latch behavior,
source-clock sampling/caps,raw settled errors despite a silent latch,and replay
clock preservation. Earlier417tests unchanged. Tests are mechanism evidence;
the real-image/replay outputs above are the bounded behavioral evidence.

Completed the measured experiment/render in1143sfrom the preparation
clock,within the original60-minute cap. That clock includes source preparation;
no budget extension,extra source or new inference after the80samples.

Keep the working stance component and one-shot gate. Change review presentation
to show the target so the instruction is understandable. Retain separate raw-state
and emitted-cue scoring so silence cannot masquerade as correct perception.

This is positive progress on one offline setup feedback event. Speed assessment
was explicitly not added. No next experiment is automatically authorized. Choose
one named remaining task after reviewing this artifact;do not re-open generic
free-form coaching,many-body-part training or failed cross-view tempo calibration
as an unbounded continuation.

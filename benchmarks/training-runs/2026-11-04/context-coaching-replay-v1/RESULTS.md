# Complete context-to-coaching replay: PASS

**Healthfx — Body Squat,a physiotherapy perspective — CACHED-EVIDENCE CONTEXT
REPLAY,12seconds.** Four existing images at source64.600/65.667/67.300/68.367s
are held between timestamps;the final image is held while context controls run.
The video explicitly labels cached frames and scripted selection/set events.

## Actual delivery

One event emitted **“As you lower, move your hips back.”** at replay0.5s,after
bodyweight-squat selection established the preparation context. The existing
local macOS Samantha speech-output path rendered that one emitted event once.
Speech lasts1.98195s,ends at2.48195s,and is muxed once into the review video.
The known squat context lasts0.5–7.0s. No exact descent timing was required.

The18-event causal trace carries context through preparation,in-set observations,
standing between sets,another explicit set-start/finish,and duplicate same-exercise
selection. Eligible candidates persist but generate no repeated delivery. Ending
the exercise at7.0s and selecting leg extension at8.0s both disable raw squat
eligibility. This is checked separately from delivery suppression;silence does
not conceal a context mistake. Before selection,raw eligibility is also false.

## Checks and artifact

- One delivery event;18/18raw eligibility decisions match the frozen context
  window. Observations remain unchanged and never acquire an observed-defect claim.
- No future source evidence:an observation is consumed only after its last source
  input is available on the mapped replay clock. Single-frame start/lower posture
  descriptions are derived from already saved poses,not new model inference.
- Previous9eligibility cases preserved. Historical6pose predictions and all
  protected stance/source/score records remain unchanged;old Washington W1failure,
  W3pass and W2unrun are not rescued or rerun.
- Five focused causal-wrapper tests passed;full suite **458tests plus4subtests
  passed**,two optional skips and the existing pytest configuration warning.
- Reviewed the cue-visible preview and rendered post-change frame. ffprobe
  confirms one video/one audio stream and12-second duration. PCM speech RMS is
  about5221,with no meaningful audio after the exercise-ended interval. This is
  a controlled local speech render,not ASR validation or live audio-route latency.
- Output:120317bytes,960×600,10fps,H.264/AAC. Media stays ignored on the Mac at
  benchmarks/private/context-coaching-replay-v1/healthfx-context-one-cue.mp4.
  RENDER.json contains output/audio/preview hashes and stream metadata. No source
  media,generated audio,images or weights are included in Git;no new Pi backup.

Zero pose/student/teacher inference calls,zero training/new acquisition/paid
compute. Exactly one local operating-system speech-output render is recorded
separately. Existing checked Pi frames were consumed;no source preprocessing or
new model dependency was introduced. SUMMARY.json records elapsed review time;
publication follows within the original30-minute cap.

## Parent result and limits

**Parent-v2 PASS for the bounded selected-exercise offline teaching path.** The
separate completion receipt maps all five unchanged criteria to evidence. The
contract remains immutable;the general personal-trainer objective is not closed.

Selection/set/end events are explicit replay inputs,not inferred activity or labels
of the demonstrator's actual sets. No filmed leg-extension performance or second
squat set is invented:the final source frame is held and the context controls are
labelled scripted. The replay proves context continuity and one actual local
delivery,not autonomous recognition,form correction,safe technique,continuous
tracking,live latency or effectiveness on a person. The cue remains affirmative
source-grounded teaching,not a detected error or new learned-model capability.

## Methodology review and next decision

Keep the existing eligibility adapter,the cached evidence and simple causal
selection context. Reusing them avoided new pose/VLM calls,training and another
phase-calibration loop. Freezing the events and checking raw eligibility as well
as delivery prevented repeat suppression from hiding an incorrect exercise state.
The video is small and its limits are visible,not concealed by interpolated motion.

This completes the context/delivery scope. The remaining product gap is choosing
useful guidance from observable posture,not another cue-clock/silence guard. A
future bounded proposal should use existing trainer footage to establish one
visible reference-relative posture difference and instruction,keeping acceptable
variants and uncertainty. No bad-form catalogue,new user timestamps,training,
model sweep or new acquisition is automatically required. Admit evidence and
freeze the next question before execution;no next experiment runs automatically.

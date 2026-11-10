# Current model-reuse decision —10November2026

See [local adopt/adapt/retain assessment](../research/reuse-assessment-2026-11-10/RESULTS.md).
Keep existing coaching working. No new generic VLM is admitted by the six-call
local test. Verify a compatible specialized release or define a bounded local port
before another custom expansion/training run. Pi first, Mac fallback, cloud deferred.
The earlier complete-input proposal and historical entries below are not automatic
next tasks; the user has explicitly prioritized contextual model reuse assessment.

# Current next priority — 9 November 2026

Read [the goal-alignment review](GOAL_ALIGNMENT_REVIEW.md). Next proposed product
step: one complete cached-input squat coaching slice, preserving all working
components, rather than another isolated example or training run. The history
repair and its new checks are documented there. Full-input execution remains
prospective. Entries below are retained historical context, not automatic tasks.

# Next increment and cycle record

Latest squat-guided-replay-v1: user-requested movement-following sequence on the exposed Healthfx demonstration. Existing teaching and initial stance correction, then Michael says lower down, “Good stance. Now stand back up,” and “Now try six squats.” Return and near-standing cues derive causally from cached MediaPipe Pose Full knee measurements; stance affirmation requires an existing retained match. No universal90-degree rule. Narrower/unknown stance alternatives are synthetic-tested, not real transfer evidence. Known exercise/view/person/window supplied; thresholds exploratory. Earlier coach/model/video preserved, redundant affirmations condensed in this presentation. No new posecalls/refits/training. Current52-second MP4: docs/review-videos/healthfx-guided-squat-michael.mp4; direct http://100.64.230.61:8768/squat-guided-v1/healthfx-guided-squat-michael.mp4 (Tailscale,24h).643tests+4subtests pass,2skips. Read benchmarks/training-runs/2026-11-08/squat-guided-replay-v1/RESULTS.md. User review pending; live/general recognition not validated.


Latest voice delivery: user selected Kokoro-82M Michael. The current52-second teaching/coaching video is docs/review-videos/healthfx-squat-coaching-michael.mp4, with all8original cue texts/times and the H264 visual stream exactly preserved; only the embedded voice changes. Direct private playback http://100.64.230.61:8768/squat-michael-v1/healthfx-squat-coaching-michael.mp4 (Tailscale; existing24-hour service). Same model tested twice on Pi5:1.325sload,2.315sfirst/2.278swarm synthesis for2.517s audio; no network/playback/concurrent-pose latency measured. Temporary Pi runtime, no persistent API.638tests+4subtests pass,2skips; no posecalls/refits/neuraltraining. Read benchmarks/training-runs/2026-11-07/kokoro-michael-coaching-v1/RESULTS.md.


Latest voice research: Kokoro-82M v1.0 quantized ONNX tested locally on Apple M1 Pro in an isolated temporary environment, with American male Michael and Adam reading the same coaching cue. Direct13-second video with embedded audio: http://100.64.230.61:8768/kokoro-voice-audition/kokoro-male-voice-audition.mp4 (existing Tailscale review service,24-hour limit). See benchmarks/training-runs/2026-11-07/kokoro-voice-research-v1/RESULTS.md. User preference and Pi5 latency are unmeasured; existing trainer voice and coaching remain unchanged. No pretrained weights or standalone audio in Git.


Latest squat-teaching-intro-v1: user-selected squat gets four source-grounded, naturally spaced introductory instructions, followed by the preserved Healthfx correction and affirmations. Current52second phone MP4 with American male audio embedded: docs/review-videos/healthfx-squat-teaching-and-coaching.mp4. Direct private playback http://100.64.230.61:8768/squat-teaching-v1/healthfx-squat-teaching-and-coaching.mp4 (Tailscale; existing24hservice). Read benchmarks/training-runs/2026-11-07/squat-teaching-intro-v1/RESULTS.md and SOURCES.md. Reusable SquatTeachingSession gives one introduction and can use a caller-supplied standing state; it does not detect standing/toe direction. Fitted model and prior coach unchanged; zero posecalls/refits/training. User wording review pending.636tests+4subtests pass,2skips.


Latest delivered reference-context-replay-v2: complete Healthfx109.60sWebM with American male audio,measurement overlays and4naturallyqueued cues. Same fitted reference bank6950ba79; known squat context supports approximate component matching without exact endpoint veto. Newtorso affirmation uses actual67.4/67.6reference matches; preserved stance/hip-start cues unchanged. All40torso samples retained,ownfamily excluded; zero newposecalls/refits/neuraltraining.631tests+4subtests pass,two skips;13protected hashes and oldStageB scores unchanged. Read benchmarks/training-runs/2026-11-06/reference-context-replay-v2/RESULTS.md,CONTRACT.json,AUDIT.md and FINAL_MEDIA.json. Final video: docs/review-videos/healthfx-approximate-reference-coaching.webm. This is a completed known-context offline replay,not autonomous arbitrary-video/live validation. Earlier failed endpoint criteria remain historical; no further experiment follows automatically.


Latest executed reference-posture-run-v1 STOPPED at frozen Stage B:37fit rows/8families,23calibration rows/4families; one reference fit/calibration,111new pose calls,no retries/neural training. Known-bottom affirmation22/24passes overall but one family4/6fails; endpoint recognition23/38fails; one neutral new cue and only1/1real guidance opportunity fail frozen gates. No Stage C,video delivery or promotion. Original13protected hashes unchanged. Read benchmarks/training-runs/2026-11-06/reference-posture-run-v1/RESULTS.md,STOP.json,FIT_RESULT.json and evaluation/CANDIDATE_SCORE.json. This supersedes older UNEXECUTED planning notes. Candidate6950ba79 remains rejected/private; old coach preserved. No automatic refit,retuning,new sources or training. Evaluation panel now exposed; sealedfinal untouched. Proposed next: read-only six-case endpoint-neighbourhood diagnosis,not an authorized run.


Latest user clarification: this development cycle must run end-to-end through preparation,reference fitting,evaluation and complete video delivery. A packet or fitted model alone is not completion. Read the End to end cycle completion contract in docs/REFERENCE_GUIDED_POSTURE_PLAN.md. Deliver actual fitted-model decisions,visible reference measurements and American male audio embedded in one complete playable WebM,verify media/regressions,upload to private GitHub and verify commit. No separate audio upload. A/B/C are internal checkpoints,not extra routine permission gates. Existing caps,split,scope and regression stops remain; failure is reported honestly,not substituted with an incumbent replay. No execution is claimed by this documentation update.


Latest user realignment,6November2026: accepted-pattern conformity IS the static posture coaching objective. Affirm within compatible learned regions; otherwise guide toward nearest compatible accepted region using sourced cue directions. Evaluate pattern matching,deviation measurement and instruction direction; no separate universal-correctness gate or exhaustive bad-form catalogue. Score position and posture separately; candidate rejection/silence counts as a miss on source-admitted opportunities. Read docs/REFERENCE_GUIDED_POSTURE_PLAN.md and2026-11-06/reference-guided-posture-realignment-v2/PROPOSED_SETTINGS.json. Scope,budgets,split and existing coach preserved. Planning only; no execution.


## Proposed next work: reference guided static posture model

The user asked for a thorough plan,not execution. [Full proposed plan](REFERENCE_GUIDED_POSTURE_PLAN.md) defines one bottom-squat torso-inclination task with accepted reference patterns and sourced directional guidance. Reference fitting,not neural fine-tuning,is recommended first. Up to20existing trainingpool recordings proposed;exact frame admission and run freeze remain pending. Model fits,posecalls and neuralupdates0. Preserve combined stance/hip/torso coach,official split and old failures. No automatic training/inference,footdirection,movementmodel or new exercise follows this plan.


## Latest delivered: measurement-driven three-component decisions

[Cycle result](../benchmarks/training-runs/2026-11-05/measurement-driven-coach-v1/RESULTS.md):5causal measurement events,fourspoken cues,full Healthfx109.6s replay,2.58MBWebM,American male embedded audio.588tests+4subtests pass,two skips;zero detections/training. No handpicked cue times or old predictions enter the coach. Context/admission metadata remains supplied;later true posture changes are not continuously handled. Next useful work should target one of those real gaps within the combined coach. Do not impose another isolated hip-transfer gate. Foot remains deferred. No separate audio uploads.


## Latest delivered: combined full-source replay

[Complete replay result](../benchmarks/training-runs/2026-11-05/three-component-full-replay-v1/RESULTS.md): stance,torso inclination and hip-start on the entire109.69s Healthfx source, American male voice,4naturally spaced cues, mathematical lines and unmodified raw bands/rates. Cached assessment only49-72.8s; other parts remain visible/unassessed. Zero detections/training;575tests+4subtests pass. User explicitly chose combined progress over an isolated hip-transfer prerequisite. Assess the actual combined coaching before choosing another narrowly useful improvement; foot remains deferred.


## Historical proposal: isolated hip-start transfer (superseded)

[Repair result](../benchmarks/training-runs/2026-11-05/hip-start-repair-v1/RESULTS.md): one exposed start opportunity passed with a specific past-tense affirmation, zero new detections/training; old3/4failure unchanged. Next proposed task is the exact start-only policy on one existing eligible cached recording, with old capabilities protected. If it fails, defer hips and proceed with stance/torso as requested. Foot direction remains deferred. No automatic source run or training.


[Latest result](../benchmarks/training-runs/2026-11-05/hip-five-transfer-v1/RESULTS.md):
We Lift You gives3supported affirmations and one unsupported bottom-position
correction across four checks. Nine pose calls, no training; later4sources unrun.
Healthfx/PureGym/stance and old results preserved. The frozen90minute wall cap
had already expired before inference after interruption; ledger started27,389s
after freeze. Record this as a process failure,not within-budget work.

Foot direction remains deferred. Next proposed bounded question: inspect the
existing hip-to-ankle anchor against source movement/depth before another rule,
cue or inference. No automatic retuning,training or expanded-source run.

## Previous: foot deferred; continue hip-back posture on remaining recordings

User explicitly deferred foot direction. No more foot calibration or direction
work now. Preserve completed audits without promoting or rescuing their results.
Next active task: freeze a hip-back-only continuation for the five remaining
existing recordings,using setup-selected locked legs,source-only eligibility
and protected regression checks. No training. Stance/torso/earlier successes stay
protected; unsuitable views are coverage gaps,not bad form. No scope expansion.

## Previous: geometric view conditions tested; choose the next claim explicitly

[Latest results](../benchmarks/training-runs/2026-11-05/foot-view-conditions-v1/RESULTS.md):
Six known synthetic camera/foot scenes recover12angles;12missing/mismatched
conditions reject. Real XHIT/FITTRmetadata lacks complete independent metric-plane,
endpoint-height,body-frame and error evidence:0/39complete metric inputs. This
is not bad form or proof qualitative coaching is impossible. All old results
preserved;583combinedtests+4subtests pass,two skips,existingwarning. Zero new
inference/training or coaching promotion;5sources remain untested.

Next task must choose either one independently calibrated reference packet for
the metric route, or a narrow qualitative foot-setup/view task with trainer-supported
accepted variations and independent cue evaluation. Do not impose calibration on
the whole app or confuse a projected pattern with individual physical yaw. No new
capture,acquisition,inference,training or remaining-five evaluation follows
automatically from this audit.

## Previous: cached foot investigation completed; projected signal is not foot yaw

[Audit results](../benchmarks/training-runs/2026-11-05/cached-foot-audit-v1/RESULTS.md):
39/39cachedXHIT/FITTRframes have a stable projected heel/toe endpoint-spread sign.
Six sampled axes align plausibly with shoes. The oldXHIT sign flip is reproduced;
an estimated foot-vector change alone flips it in the frozen8combination check.
A parallel-feet perspective control also produces positivefan, so no coaching
replacement follows. OldXHITfailure/allworkingcontrols remain exact. Zero new
posecalls/training;576combinedtests+4subtests pass,two skips,existingwarning.

Next proposed task: establish the camera/view condition and independent orientation
evidence needed for trainer-supported foot direction, including acceptable forward
or slightly outward variants, before a corrective policy. Keep the diagnostic as
an inspection tool. Do not retune the old sign, automatically promote image fan,
resume the5stopped sources or train from these exposed positives alone.

## Previous: six-source continuation stopped at XHIT foot-direction failure

[Actual result](../benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/RESULTS.md):
XHIT expected outward-foot affirmation;8/22supported,14/22unsupported corrections,
all22usable.22calls only,44unscored packet frames not inferred;remaining5stopped.
Healthfx/PureGym/FITTR/stance preservation exact.576combinedtests+4subtests pass,
two skips,existingwarning. Initial proposed correction was wrong; retaining it
with continuity would not solve this measurement failure. Original scores frozen.

Next proposed task:cached-only camera-conditioned shoe-axis measurement audit,
using the same XHIT pixels/landmarks and existing FITTR/Healthfx controls. Verify
landmark alignment and what projection can establish before choosing a new rule.
No changed foot criterion, training or additional inference is automatically
authorized. Do not reopen the5remaining sources merely to average away this miss.

## Previous: setup-selected locked leg passes cached PureGym hip task

[Latest result](../benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/RESULTS.md):
PureGymrightchain selectedonce from3.6s setup,lockedthrough17postsetup samples;
4/4frozen loweringchecks yield the source-supported hip-back affirmation. Three
earlier samples remainunassessed. Healthfx selectsleft,exactoldmeasurements and
all4componentoutputs/fiveoldspoken events preserved.557main tests+4subtests pass,
two skips,existingwarning;zero newposecalls/training. Old0/4result stillfrozen.

This completes the authorized cached-only task. The broader20source cycle is not
retroactively a pass. Any continuation of its6unopened tests needs a separately
bounded task and unchanged/prospectively frozen criteria;do not automatically
expand,train or claim a new-source/correction/live-coaching milestone here.

## Previous: twenty-source expansion stopped at failed early coaching gate

[Actual results](../benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/RESULTS.md):
12reference sources reviewed;8development tests selected,only2opened. FITTR
outwardfoot affirmation17/17eligible checks passes. PureGymhip opportunity0/4
usable because fixedmodel-leftkneevisibility isbelow unchanged0.8;oppositeleg
isclearlytracked.71newposes,noretries/training;remaining6UNRUN/unopened. No
stance/torso cross-person target wasinvented.565combinedtests+4subtests pass,
two skips,existingwarning. Policy/posecontext and fullcoaching validation distinct.

Next proposed bounded task:inspect/select one visible leg atsetup fromcached
PureGymlandmarks,lockitthroughdescent/ascent andprotectHealthfx. No newimages,
modelcalls,training or thresholdlowering needed to investigate. This changed
measurementtask is NOT executed or automaticallyauthorized byitsproposal.
Preserve failedscores and allrawdata;do not continue6tests toaverageawaythemiss.

## Previous: math replay and real stance setup guidance completed

[Latest measured replay](../benchmarks/training-runs/2026-11-04/four-component-measurement-v2/RESULTS.md):
Healthfx49–72.8s,completefront/side demonstrations;current/referencegeometry,
bands,rollingcounts,Englishaudio.1realsetupwideningcue+4affirmations,sequential.
49/50s ratios0.5978/.5845ofselectedtargetgive"Move your feet a little farther
apart.";stablematch54.0/.2/.4then gives"Good. Keep your feet at that width."
112dense5Hzsamples,6pixel-identicalcaches,110newdetections,notraining/retuning.
541combinedtests+4subtests pass,two skips,existingwarning. Media/rawposesoutofGit.

Actualmatchrates:frontF1stance22/28feet28/28;F2stance18/20feet18/20;sideS1hips
12/12lowtorso1/4;S2hips10/10lowtorso3/3. Othercomponents/viewnotassessed.
See PER_REP.json forcoverage/preconditionexclusions. No fittedGaussian,universal
angleortruepostureaccuracy claimed. Priorv1fourpositivepointswerenotfull-set
acceptanceproof. S1torsooutliersare≤1.107degreesbeyondband,not5degrees;other
flagsclusternearstanding/turns. Do notautomaticallyspeakthem asvalidatedfaults.

Nextsmallqualitygap:inspecttheexistingflaggedmeasurementsagainstvisiblefoot/
jointplacement andphasecontext;distinguish realmovement fromproxy/detector
instability before changingcriteria. Retain the supportedrealsetupcue. No
automaticnewmodelcalls,training,sourcecollectionorbroadercoachingexpansion.
Thewallallowanceoverran duringassembly andisrecorded;reuse thesetoolsnexttime.
Spinalrounding remainsexcluded. Historicaljoint/componentnotes belowpreserved.

## Previous joint request and results

[Joint replay](../benchmarks/training-runs/2026-11-04/four-component-set-replay-v1/RESULTS.md):
one continuous23.8sHealthfxfront/side demonstration,4appropriate selected
affirmations,4sequentialEnglishutterances,1.6–4.647squietgaps,zerooverlap/discards.
2newfrontdetections+3cachedsideposes;unchanged4policies.528tests+4subtests pass,
two skips,existingwarning. Media+MP3local/ignored. No actualcorrection or per-rep
acceptance was measured;do not infer full-set compliance from four checkpoints.

Latest user request:show mathematical measurementlines,currentvalues,stored
references/tolerances,and per-rep reference-match rates/coverage;find/test one
real correctiveopportunity from existing100sources,onecomponent sufficient.
Independent childreview in four-component-measurement-v2 admits the same Healthfx
49–50s narrowerfrontsetup toward selected55.2s stance. Existing10%rule stays.
By52–53s sourcevisiblywidens;exactthresholdcrossing remains unmeasured. Four full
repwindows(twofront/twoside) are visually bracketed independently of classifiers.

Freeze childprocessing/data/call budgets and definitions before inference. Reuse
Pipreparedsource/canonical transforms and preserve all v1outputs. Prefer this
existing real opportunity over a broad search or invented syntheticcorrection.
There is no fittedGaussian correctnessdistribution;report actual criterion-match
counts,eligiblecoverage and exclusions,not clinical technique accuracy. No
training,newmodel,newexternalfootage or spinalroundingwork. New child will have
its own result;older component status below is preserved history.

## Previous component status

Preselected bodyweight squat only: stance width, foot direction, hip positioning
and back posture. Two English outcomes: specific affirmation or sourced-practice
adjustment. No tempo, glasses, counts or exercise recognition. Feet/hips assess
current practice without a runtime trainer target image.

[Latest actual test](../benchmarks/training-runs/2026-11-04/torso-inclination-feedback-v1/RESULTS.md):
Healthfx67.300s receives **"Good. Keep your chest lifted."** Two separately labelled
synthetic extra-forward anglecontrols receive **"Lift your chest a little."**
Real affirmation1/1,synthetic direction2/2;real required-adjustment accuracy remains
unmeasured. No new image/model calls,training,downloads or retuning. Ten new policy
tests and504fullsuite+4subtests pass,two optional skips,existing warning.
104protectedfiles unchanged. Four components now have real positive feedback
examples:4/4prototypecoverage,not full real correction or combined-video validation.

Latest user clarification chooses hip-to-shoulder torso inclination toward a
professionally demonstrated pattern,not spinal rounding. Three workers completed
[source/measurement/evaluation preparation](../benchmarks/training-runs/2026-11-04/torso-inclination-v1/RESULTS.md).
Six cached Healthfx/Washington observations measured using the existing formula;
four isolated tests and494repositorytests+4subtests pass,two optional skips and
existing warning. Zero new inference/training/downloads. Images/weights stay private.
An isolated adapter audits source transforms and pixelaspect;the core is unchanged.

Emily's cached upright-torso cue supports qualitative maintenance,but her oblique
view cannot define a side-view sagittal-angle range. Athletic demonstrates that
forward torso lean and narrated straight/flat back can coexist. Source speech and
presenter qualifications were not independently reverified in this preparation.
That preparation established no coaching output;the separate latest test above
now adds one real specific affirmation. Source verification limits remain.

Current status:

- **Stance:** selected offline two-outcome milestone preserved.
- **Hips:** two real following windows affirmed; adjustment tested synthetically.
  Real not-following accuracy remains unmeasured.
- **Feet:** Form First and woman-only Runna crop affirmed. Original wrong-person
  stop and Navy unrun remain frozen. Real adjustment accuracy remains unmeasured.
- **Torso inclination:** one selected-pattern real affirmation plus two synthetic
  direction checks pass. Real required-adjustment accuracy remains unmeasured.
  Earlier spine-head smoke preserved;spinalrounding is outside current scope.

Completed criterion:Healthfx65.666667s low-position reference27.02464degrees;
experimental band23.55278–30.63817from +/-1deliveredpixel midpoint sensitivity.
Current67.300s measures30.04530degrees. Both values were already exposed before
criterionfreeze;this is not blindvalidation. The band is a numerical heuristic,
not calibrated detector uncertainty or a professionally prescribed angle range.
Reference preparation is offline;no second trainer image is needed at runtime.
Supplied exercise/view/depth context is required;automatic recognition is not tested.

Next evidence gap:one real supported adjustment opportunity at comparable low-
squat context,with expected direction independent of this policy. Do not mistake
a different acceptable style/depth/view for a fault or use synthetic controls as
real correction accuracy. Complete-video four-component performance remains open.
No new image call,training,retuning,acquisition or model work follows automatically.
HMR2GPU/SMPL work is unnecessary;spinalrounding stays outscope. Preserve the other
components and rejected branches. No manual user timestamping or wrong-form
catalogue is required.

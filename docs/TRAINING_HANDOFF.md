# Mirror PT — portable training and pipeline handoff

Latest squat-guided-replay-v1: user-requested movement-following sequence on the exposed Healthfx demonstration. Existing teaching and initial stance correction, then Michael says lower down, “Good stance. Now stand back up,” and “Now try six squats.” Return and near-standing cues derive causally from cached MediaPipe Pose Full knee measurements; stance affirmation requires an existing retained match. No universal90-degree rule. Narrower/unknown stance alternatives are synthetic-tested, not real transfer evidence. Known exercise/view/person/window supplied; thresholds exploratory. Earlier coach/model/video preserved, redundant affirmations condensed in this presentation. No new posecalls/refits/training. Current52-second MP4: docs/review-videos/healthfx-guided-squat-michael.mp4; direct http://100.64.230.61:8768/squat-guided-v1/healthfx-guided-squat-michael.mp4 (Tailscale,24h).643tests+4subtests pass,2skips. Read benchmarks/training-runs/2026-11-08/squat-guided-replay-v1/RESULTS.md. User review pending; live/general recognition not validated.


Latest voice delivery: user selected Kokoro-82M Michael. The current52-second teaching/coaching video is docs/review-videos/healthfx-squat-coaching-michael.mp4, with all8original cue texts/times and the H264 visual stream exactly preserved; only the embedded voice changes. Direct private playback http://100.64.230.61:8768/squat-michael-v1/healthfx-squat-coaching-michael.mp4 (Tailscale; existing24-hour service). Same model tested twice on Pi5:1.325sload,2.315sfirst/2.278swarm synthesis for2.517s audio; no network/playback/concurrent-pose latency measured. Temporary Pi runtime, no persistent API.638tests+4subtests pass,2skips; no posecalls/refits/neuraltraining. Read benchmarks/training-runs/2026-11-07/kokoro-michael-coaching-v1/RESULTS.md.


Latest voice research: Kokoro-82M v1.0 quantized ONNX tested locally on Apple M1 Pro in an isolated temporary environment, with American male Michael and Adam reading the same coaching cue. Direct13-second video with embedded audio: http://100.64.230.61:8768/kokoro-voice-audition/kokoro-male-voice-audition.mp4 (existing Tailscale review service,24-hour limit). See benchmarks/training-runs/2026-11-07/kokoro-voice-research-v1/RESULTS.md. User preference and Pi5 latency are unmeasured; existing trainer voice and coaching remain unchanged. No pretrained weights or standalone audio in Git.


Latest squat-teaching-intro-v1: user-selected squat gets four source-grounded, naturally spaced introductory instructions, followed by the preserved Healthfx correction and affirmations. Current52second phone MP4 with American male audio embedded: docs/review-videos/healthfx-squat-teaching-and-coaching.mp4. Direct private playback http://100.64.230.61:8768/squat-teaching-v1/healthfx-squat-teaching-and-coaching.mp4 (Tailscale; existing24hservice). Read benchmarks/training-runs/2026-11-07/squat-teaching-intro-v1/RESULTS.md and SOURCES.md. Reusable SquatTeachingSession gives one introduction and can use a caller-supplied standing state; it does not detect standing/toe direction. Fitted model and prior coach unchanged; zero posecalls/refits/training. User wording review pending.636tests+4subtests pass,2skips.


Latest delivered reference-context-replay-v2: complete Healthfx109.60sWebM with American male audio,measurement overlays and4naturallyqueued cues. Same fitted reference bank6950ba79; known squat context supports approximate component matching without exact endpoint veto. Newtorso affirmation uses actual67.4/67.6reference matches; preserved stance/hip-start cues unchanged. All40torso samples retained,ownfamily excluded; zero newposecalls/refits/neuraltraining.631tests+4subtests pass,two skips;13protected hashes and oldStageB scores unchanged. Read benchmarks/training-runs/2026-11-06/reference-context-replay-v2/RESULTS.md,CONTRACT.json,AUDIT.md and FINAL_MEDIA.json. Final video: docs/review-videos/healthfx-approximate-reference-coaching.webm. This is a completed known-context offline replay,not autonomous arbitrary-video/live validation. Earlier failed endpoint criteria remain historical; no further experiment follows automatically.


Latest executed reference-posture-run-v1 STOPPED at frozen Stage B:37fit rows/8families,23calibration rows/4families; one reference fit/calibration,111new pose calls,no retries/neural training. Known-bottom affirmation22/24passes overall but one family4/6fails; endpoint recognition23/38fails; one neutral new cue and only1/1real guidance opportunity fail frozen gates. No Stage C,video delivery or promotion. Original13protected hashes unchanged. Read benchmarks/training-runs/2026-11-06/reference-posture-run-v1/RESULTS.md,STOP.json,FIT_RESULT.json and evaluation/CANDIDATE_SCORE.json. This supersedes older UNEXECUTED planning notes. Candidate6950ba79 remains rejected/private; old coach preserved. No automatic refit,retuning,new sources or training. Evaluation panel now exposed; sealedfinal untouched. Proposed next: read-only six-case endpoint-neighbourhood diagnosis,not an authorized run.


Latest user clarification: this development cycle must run end-to-end through preparation,reference fitting,evaluation and complete video delivery. A packet or fitted model alone is not completion. Read the End to end cycle completion contract in docs/REFERENCE_GUIDED_POSTURE_PLAN.md. Deliver actual fitted-model decisions,visible reference measurements and American male audio embedded in one complete playable WebM,verify media/regressions,upload to private GitHub and verify commit. No separate audio upload. A/B/C are internal checkpoints,not extra routine permission gates. Existing caps,split,scope and regression stops remain; failure is reported honestly,not substituted with an incumbent replay. No execution is claimed by this documentation update.


Latest user realignment,6November2026: accepted-pattern conformity IS the static posture coaching objective. Affirm within compatible learned regions; otherwise guide toward nearest compatible accepted region using sourced cue directions. Evaluate pattern matching,deviation measurement and instruction direction; no separate universal-correctness gate or exhaustive bad-form catalogue. Score position and posture separately; candidate rejection/silence counts as a miss on source-admitted opportunities. Read docs/REFERENCE_GUIDED_POSTURE_PLAN.md and2026-11-06/reference-guided-posture-realignment-v2/PROPOSED_SETTINGS.json. Scope,budgets,split and existing coach preserved. Planning only; no execution.


## Latest proposed work: reference guided static posture model

User chose accepted static posture patterns and target-directed guidance before transition modelling. Read REFERENCE_GUIDED_POSTURE_PLAN.md and2026-11-05/reference-guided-posture-plan-v1/PROPOSED_SETTINGS.json. Recommended first fit is a family-balanced landmark reference model for bottom-squat torso inclination,not a new landmark network or language-model fine-tune. Standing/neutral examples support position admission. Proposal:up to20trainingpool sources,grouped14fit/6calibration target;official9validation and15sealedfinal preserved. New fit/inference/training counts remain0. Registry100IDs matches split100IDs,not frame-label readiness. Existing combined coach and all earlier results stay unchanged. No automatic execution follows planning.


## Latest: reusable causal decision selection delivered

Read `../benchmarks/training-runs/2026-11-05/measurement-driven-coach-v1/RESULTS.md`. OfflineSquatCoach now generates evidence times from measurements,not handpicked cue times or old cached outputs. Fiveevents,fourspoken cues on full Healthfx;588tests+4subtests pass,two skips;zero newposecalls/training. Knownexercise/view/placement/bout/position contexts remain supplied. One first torso cue does not assess later changes,whose raw nonmatches remain logged. This is a bounded automation gain,not demonstrated improvement in general coaching accuracy. New2.58MBWebM has American male audio embedded; no separate audio uploads. Foot remains deferred.


## Latest: complete original replay with three components and American male voice

Read `../benchmarks/training-runs/2026-11-05/three-component-full-replay-v1/RESULTS.md`. Entire Healthfx original0-end displayed at normal speed,109.6s output, Reed (English (US)),4nonoverlapping cues with2s minimum pause. Cached geometry49-72.8s only; intro/loaded parts visible but unassessed. Stance raw78.6%/90%,torso low-core25%/100%,hip starts2/2; different denominators,not global accuracy.575tests+4subtests pass,two skips;zero detections/training. User approved combined replay instead of another isolated hip gate. Preserve that direction and deferred foot status.


## Latest: hip-start semantics repair passed one cached opportunity

Read `../benchmarks/training-runs/2026-11-05/hip-start-repair-v1/RESULTS.md`. An experimental policy affirms an observed hip-back start once, without requiring continued backward offset at every depth. Original3/4failure and old policy remain unchanged. Zero new detections/training;572tests+4subtests pass,two skips. Exposed replay is not transfer validation. Before promotion, test this exact task on one eligible cached recording; if it fails defer hips per user fallback. Stance/torso protected,foot deferred.


## Latest: We Lift You hip continuation stopped; wall limit missed

Read `../benchmarks/training-runs/2026-11-05/hip-five-transfer-v1/RESULTS.md`,
CONTRACT.json,SCORE-B1-PSPaVhFs.json,STOP.json and independent source audit.
Three of four checks affirm; one bottom-position raw correction is unsupported.
Nine pose calls,no training; four later sources unrun. Old controls,686files and
index preserved;567engineering tests+4subtests pass,two skips,existing warning.
The prior frozen90minute window had expired before inference after interruption:
ledger creation occurred27,389s after freeze. No silent budget reset or further
inference. Foot remains deferred; next proposed work is a bounded cached review
of the hip anchor and depth semantics,not automatic training or other-source work.

## Current priority: foot direction deferred by user

Do not continue foot calibration or foot-direction investigation. Completed
foot-view-conditions-v1 is retained as an audit,not a product promotion. Move to
a separately frozen hip-back-only continuation on the five remaining existing
recordings,using the verified setup-selected leg lock. No training. Preserve all
prior results and stop coaching/retention regressions;do not treat foot deferral
as a pass of its failed XHIT task.

## Latest: metric view conditions tested, real cached geometry remains unverified

Read `../benchmarks/training-runs/2026-11-05/foot-view-conditions-v1/RESULTS.md`,
SCOPE.md and frozen criteria/audits.6known synthetic pairedscenes recover12angles,
12guard cases reject.0/39cachedXHIT/FITTRrows document all needed independent
metric-plane/endpoint/body/error inputs. This is not bad form or a universal
calibration requirement for qualitative coaching. All old outputs/failedscores,
39frame descriptor and71/22call ledgers preserved;656priorfiles/index unchanged.
583combinedtests+4subtests pass,two skips,existingwarning;zero newinference/training.
No productionrule/capture/remaining-five work is enabled. Nexttask must explicitly
select calibratedgeometry or narrower validatedqualitative view/task semantics.

## Latest: cached foot audit finds stable projected geometry, not validated yaw

Read `../benchmarks/training-runs/2026-11-05/cached-foot-audit-v1/RESULTS.md` and
its frozen contract,39frame descriptor results and geometry/preservation audits.
OldXHIT left sign is sensitive to the estimated foot vector. Six matched image
samples show plausible axes; one projected descriptor passes39/39corner checks.
Parallel3Dfeet can also produce positiveimagefan, so no foot coaching replacement
is enabled. OriginalXHIT8AF/14unsupported corrections and all previous successes
remain exact. Zero newposecalls/training;576combinedtests+4subtests pass,two skips,
existingwarning.626priorfiles/index/nine locks preserved;5sources remain untested.
Next task needs observable view/orientation evidence and accepted practice semantics;
no automatic newinference, policy promotion or training is authorized here.

## Latest: remaining-six continuation stopped at XHIT foot feature failure

Read `../benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/RESULTS.md` and
its frozen criteria, SCORE-xqvCmoLULNY.json and independent post-result audit.
XHIT has8supported affirmations/14unsupported corrections in22usable samples;
first proposed cue wrong.22calls,no retries/training/new audio.44cropped/cut
packet frames skipped before model;later5sources unopened/unrun in this cycle.
Exact previous Healthfx/PureGym/FITTR/stance controls preserved;596priorfiles,
case locks and index unchanged.576combinedtests+4subtests pass,two skips,existing
warning. Proposed cached shoe-axis audit is not executed or automatic approval
for a changed rule,newmodel or further inference. Continuity cannot validate an
initially wrong state. Broad personal-trainer reliability remains open.

## Latest: cached visible-leg lock restores PureGym hip feedback

Read `../benchmarks/training-runs/2026-11-05/visible-leg-lock-v1/RESULTS.md`,
CONTRACT.json,REPLAY.json and preservation/evaluation audits. Authorizedright-leg
fallback at3.6s setup passes4/4unchangedPureGymendpoints;leglocked17postsetup
samples,3earlierframespreselection. Healthfxdefaultleftmeasurements and allprior
component/old5speechoutputs exactlypreserved.557main tests+4subtests pass,two
skips,existingwarning;zero newposecalls/training. Old0/4/FITTR17/17 stayfrozen.
Oneproposedhipaffirmation,no newaudio. No automatic continuation to the6unopened
sources,training,scopeexpansion or liveintegration follows this cachedtask.

## Latest: continuity passes; twenty-source expansion stops at early hip gap

Read `../benchmarks/training-runs/2026-11-05/stance-continuity-v1/RESULTS.md`
and `../benchmarks/training-runs/2026-11-05/squat-reference-expansion-v1/RESULTS.md`.
Continuity retains supportedstance with suppliedvisiblechange/contextsignals,
not automaticfoottracking. Expanded12reference review completed;only2of8tests
opened. FITTRfeet17/17supportedaffirmations;PureGymhips0/4usable duefixedleft-leg
visibility,notmissingwholepose. GateFAIL,remaining6UNRUN/unopened.71poses,no
retry/training/chainchange.565combinedtests+4subtests pass,two skips,existingwarning.
No broadernumericstance/torso bands justified. Proposednext:cached-only setup
visiblelegselection andlocking,preserveHealthfx;notrunorautomaticallyapproved.

**Archive date:** 3 November 2026 (UTC).
**Repository:** `therealjosemaria/mirrorcoach`, private, branch `main`.
**Current task:** four-component preselected squat coach:preserved stance width,
foot direction,hip positioning,and torso inclination. Two English
coaching outcomes only:affirmation or sourced-practice adjustment. Current-person
assessment for feet/hips requires no trainer target image or paired-demo prerequisite.
Read [NEXT_INCREMENT.md](NEXT_INCREMENT.md). No tempo,glasses,count or recognition.

## Current: dense math replay and one real stance suggestion completed

four-component-measurement-v2/RESULTS.md records112dense5Hzsamples,6exactcached
anchors,110newposes,unchangedfourcriteria. RealHealthfx49/50narrowersetup passes
widening expectation(relative0.5978/.5845target). Stablematching54.0/.2/.4then
producesaffirmation. Video1120x640/23.8swithcurrent/referencegeometry,bounds,
rollingper-repcounts andEnglishaudio:1realsetupcue+4affirmations,nooverlap.
Allmedia/packets/rawposesprivate.541combinedtests+4subtests pass,two skips,
existingwarning;528main+8metric+5overlay. Existingresults/policies/index unchanged.
Actualcriterion-matchrates:frontF1stance22/28feet28/28,F2stance18/20feet18/20;
sideS1hips12/12lowtorso1/4,S2hips10/10lowtorso3/3. Wrongview/phaseN/A;coverage
denominators explicit. These are not qualityaccuracy or a fittedbellcurve. S1
torsooutsidepointsareonly≤1.107degrees pastband. Do nottreatallflagsasrealform
faults orretuneuntil100%. Nextqualitygap ismeasurement/contextstabilityonexisting
flags;no broadtraining/sourceexpansion. Wallallowanceoverrunrecorded;110callcap
respected,no furtherinference/search,authorizeddeliveryverificationfinished.

## Previous: joint spoken replay completes; stronger measurement child authorized

four-component-set-replay-v1/RESULTS.md records one real continuous Healthfx49–
72.8sfront/side demonstration,4selectedpositivechecks and4sequentialEnglishcues.
Quietgaps1.6/4.647/1.6seconds,zerooverlap/discards.2newfrontdetections,3cachedside
poses;unchanged4policies.528tests+4subtests pass,two skips,existingwarning.24queue
tests covercorrectionpriority/suppression/expiry synthetically;no real correction
inthatreplay. Localvideo+MP3valid,outofGit. Wrongenv/empty sandboxspeech repairs
retained;no modelretry/thresholdchange.90protectedfiles/stagingindex unchanged.
Important:fourcheckedmoments are not continuous or per-rep acceptance evidence.

User now requests mathematical overlays/currentreferencevalues and per-rep rates,
plus one real correctiveopportunity from the existing100sourcecollection. Newchild
four-component-measurement-v2 has independentreview of4repwindows and a promising
real Healthfx49–50s narrowerstance setup toward selected55.2s reference. It is
setupguidance,not a badrepetitiondiagnosis. Freeze newprocessingcaps/criteria before
any childmodelrun;preserve v1historicalscores. No Gaussian correctnessdistribution
is fitted. Use explicitreference-match and eligiblecoverage denominators. No
training,newexternalvideo,newmodel or spinalroundingwork is requested.

## Previous: torso-inclination partial feedback baseline passes

Read torso-inclination-feedback-v1/RESULTS.md under4Novembertraining-runs. User
approved testing inclination and excluded spinalrounding. New isolated policy
gives"Good. Keep your chest lifted." on real Healthfx67.300s;two synthetic
extra-forward anglecontrols give"Lift your chest a little." Zero new model calls,
training,downloads or retunes. Target27.02464degrees from selected65.666667s low
frame;band23.55278–30.63817from +/-1deliveredpixel midpoint perturbations. Explicit
experimental sensitivity heuristic,not true modelerror/professionaluniversalrange.
Both measurements alreadyexposed before criterionfreeze;not blindvalidation.
Supplied exercise/view/position context,no automatic context detection tested.
10newpolicytests and504fullsuite+4subtests pass,two skips,existing warning.
104protectedfiles preserved. All four components now have real positive feedback
examples(4/4prototypecoverage);real correctionvalidation for feet/hips/torso and
combined-video performance remain open. Keep these denominators separate. Next
gap is a real supported adjustment at comparable context,not more anatomy/models.
No automatic nextcalls/training/newsource follows. Spinalrounding remains outscope.

## Previous: clarified torso-inclination preparation completed by three workers

The user's target is overall hip-to-shoulder inclination toward a professionally
demonstrated squat pattern,not spinal rounding. See torso-inclination-v1/RESULTS.md:
source evidence,cached measurement and evaluation prepared separately. Six existing
Healthfx/Washington static2D observations measured with unchanged prior formula;
four isolated tests and494fullsuite+4subtests pass,two skips,existing warning.
No new model/image calls,training,downloads,HMR2GPU or SMPL work. Emily qualitative
upright instruction uses obliqueview,not sagittalanglecalibration;Athletic shows
forwardlean can coexist with narrated flatback. Source speech/qualifications not
freshlyverified. No new coachingoutput/accuracy claim. Next prerequisite is one
selected near-side Healthfx pattern at defineddepth/context with explicit target/
tolerance/uncertainty before scoring a separate current example. Read evaluation
proposal;do not treat its unready inputs as frozen executable coaching criteria.
Preserve variation,view,depth and image-coordinate conventions;do not pool all
positive poses into one angle rule. Sourced instruction and a selected-pattern
match must not be overstated as universal good/bad posture or spinal assessment.
Previous component results remain unchanged. Read completed cycle result before
any next execution;no newcalls/training follows automatically. Source/geometry
preparation alone is not better advice. Source shortlist should be aligned before
parallel workers screen metadata;counts distinguish mediareview from screening.

## Previous: pretrained spine head runs; back coaching remains unmeasured

Read `../benchmarks/training-runs/2026-11-04/spine-head-probe-v1/RESULTS.md`.
HMR2.0b pinned source/checkpoint installed in isolated ignored storage. Exactly
two exposed Healthfx image forwards produce proper image-conditioned local
spine1/2/3 rotation matrices; no training, body model or joint-point coordinates.
CPU8.97/6.37s,peakRSS2.82GB. Weights and63protectedfiles unchanged. Seven isolated
helper tests plus494repositorytests+4subtests pass,two skips,existing warning.
Setup repairs/downloads and authorSHA are recorded. This is a head-only smoke pass,
not the original proposed point-localization/curvature test or back-coaching pass.
Rig rotation magnitudes cannot be treated as measured spinal curvature. Both
images are positive demonstrations,not straight/rounded contrast labels.
Neutral SMPL body asset/terms not acquired/accepted; body buffers excluded. Full
coordinate path needs separate authorized asset access and subsequent visual
validation. No automatic further call/training/download/terms acceptance. Prior
stance/hip/foot records below stay frozen; their older spine setup status is history.

## Previous: one frozen Runna woman crop passes foot affirmation

Read `../benchmarks/training-runs/2026-11-04/foot-runna-crop-v1/RESULTS.md`.
User explicitly authorized crop and1detection. Frozen rectangle280,25,450,480
retains170x455pixels without resize/rotation/re-encodingloss. Correct woman selected;
actual output:"Good. Keep your toes slightly turned outward." Samepose assets,
configuration and corefoot rule.3isolated tests and494fullsuite+4subtests pass,
two optional skips,existing warning.42stance/hip/priorfoot protectedfiles unchanged.
OriginalRunna failure/Navyunrun remain historical;this is a new task pass,not a
rescore. Real foot adjustmentaccuracy stillunmeasured;manual frozen crop is not
general persontracking. No training/newsource or automaticnext experiment.
Back canreuse thecoachingstructure,butspine model assets/runtime/shapeassessment
have not been verified;its candidateplan remains unexecuted.

## Latest: hip affirmation implemented; foot baseline stops on wrong person

Read `../benchmarks/training-runs/2026-11-04/squat-components-v1/RESULTS.md`.
Three workers prepared foot/hip/spine plans. User corrected unnecessary paired-
reference gating;v2plans preserve v1history and assess current sourced practice.
Hip baseline2/2real following windows now affirm specifically;two synthetic
controls select practice reminder. Real not-following accuracy remains unmeasured.
Zero new hip model calls. Foot uses existing MediaPipeworld landmarks in estimated
body-relative plane:FD1affirmation pass,FD2wrong-person STOP,no foot prediction,
FD3unrun;2of3allowed detections. No retries/retuning/training/downloads.
494tests+4subtests pass,two optional skips,existing warning. Prior stance/hip
results and raw coordinates unchanged. World-foot direction is not calibrated
floor/toe yaw;hip-direction sign is not a calibrated tracker-noise threshold.
Spine HMR2.0b candidate is pinned,not installed/run;SMPL asset/terms,dependencies
and back-shape evidence remain unresolved. Overall1completed stance component,
two partial components,back feasibility only. Next foot issue is intended-person
selection;next hip evidence is real not-following current movement,no paired source
needed. No automatic further calls,crop/retry,model acquisition or training.

## Latest result: stance-width affirmation and adjustment both work

Read `../benchmarks/training-runs/2026-11-04/stance-affirmation-v1/RESULTS.md`.
Baseline2/4 to4/4 UCLA windows;Royal Navy2/2cases including a new nonidentical
matched15.24sframe. Actual outputs:"Move your feet a little farther apart." and
"Good. Keep your feet at that width." One new pose call of3allowed;27cached
pose records reused including references. No training,generative calls,downloads,
new model,rules change or default deployment.475tests+4subtests pass,two optional
skips,existing warning. Review HTML/silent video/cards remain ignored.
Same-person selected targets only;two exposed recordings are not broad validation.
This passes the bounded stance-setup component,not all squat-posture coaching.
Missing affirmation was a response-policy gap;no neural failure is shown to train
away. Preserve this component. Later training needs a specific measured gap,
source-separated supervision and settings review. Old12/36update/joint hip-knee
plans remain on hold. No next experiment automatically runs.

## Latest result: hip-only English comparison fails both orders

Read `../benchmarks/training-runs/2026-11-04/hip-only-english-v1/RESULTS.md`.
Exactly2generated responses,unchanged152,English only. First answer confuses
height with front/back and places hips below feet;reversed answer gives the wrong
direction and repeats to80-token limit.0/2visible directional matches. Model and
checkpoint hashes unchanged;no optimizer,training,new images or retries.465tests
plus4subtests pass,two optional skips,existing warning. One exposed pair is not
general validation;no better coaching demonstrated. Joint hip/knee preflight is
still unrun. No automatic next experiment or12/36update training. Consider the
already-working landmark observations before further VLM adaptation;proposal only.

## Latest result: hip-pattern task/data frozen; baseline and settings ready for review

Read `../benchmarks/training-runs/2026-11-04/hip-pattern-readiness-v1/RESULTS.md` and
PROPOSED_SETTINGS.md/JSON. Four existing training-pool sources;ten endpoint
comparisons,two option mappings,20forward scores from unchanged152. Only3similar
controls robust;8/20conditions. All raw top tokens The:forced-label weakness is
not proof of missing visual ability. Input-only patch/order check passed exactly.
Model files/parameters unchanged;zero training.462tests+4subtests pass,two skips.
Proposed12-update isolated classifier pilot needs user settings review,two native
English controls and actual loss/input/isolation preflight. If native comparison
already works,skip training. No new model call or old36-update restart authorized.
Healthfx stays exposed development,excluded from proposed optimizer;other3sources
are candidate-fit only,with official roles and historical exposures preserved.

## Previous result: one delivered instruction in a complete context replay

Read `../benchmarks/training-runs/2026-11-04/context-coaching-replay-v1/RESULTS.md`.
18causal scripted events,one local spoken instruction in a12-second cached-frame
Healthfx review video. Context survives standing/set windows;no repeated message;
raw eligibility false before selection and after end/change. Zero new pose/student/
teacher calls/training/acquisition;one existing local OS speech render. Media stays
ignored.458tests+4subtests pass,two optional skips,existing warning. Previous
policy/pose/stance/source/results preserved. Parent-v2 bounded offline teaching
criteria met;frozen definition unchanged,current completion in separate receipt.
No automatic recognition,adaptive form correction or live effectiveness claim.
No next experiment automatically runs;context/delivery scope is complete.

## Previous result: known exercise-context teaching policy passes

Read `../benchmarks/training-runs/2026-11-04/exercise-context-teaching-v1/RESULTS.md`.
One isolated eligibility adapter allows the source-grounded hip-back instruction
before/during/between sets of a known bodyweight-squat exercise. Exact phase is
not a hard timing gate. Nine cases pass:6allowed opportunities,3blocked unknown/
other/ended contexts. Raw phases/visibility and all6legacy predictions unchanged.
No observed defects claimed.453engineering tests+4subtests pass,two optional
skips,existing warning. Contexts are supplied fixtures,not automatic recognition
or actual-source set labels. Zero new inference,training,media or paid compute.
This passes the policy child only;parent-v2 awaits a complete context-to-coaching
replay. No automatic next run or broader coaching validation is claimed.

## Previous result: unchanged Washington transfer failed

Read `../benchmarks/training-runs/2026-11-04/hip-back-transfer-v1/RESULTS.md`.
Same rules/core model/selected chain;native640x360. Hip-back14.57pixels and knee
bend31.08degrees were estimated,but downward hip movement1.65pixels missed the
unchanged3-pixel phase guard. W1actual phase unresolved/action none;stop after
2of4calls,no ascent run,retry,retuning or training. Upright W3passed;all4original
Healthfx predictions exactly preserved from cached raw poses.431engineering tests
plus4subtests pass,two skips,existing warning. Initial view-label wrapper preflight
failed before image processing;mapping fixed and preserved with original evidence.
No broader posture gain or parent closure. Review saved phase/landmark evidence
before proposing a distinct bounded change;no new experiment automatically runs.

## Latest user clarification: teaching within the ongoing exercise

Positive teaching can be offered before/during or between sets of a known active
squat exercise,including standing. Near execution is preferred,not a hard phase
criterion;three sets is an example,not a requirement. Existing raw observations
and strict-task scores are preserved. Version new exercise-context cue criteria
before changing routing or scoring. No new inference/training occurred after
this clarification;do not tune the hip-down threshold simply to rescue W1.

## Prior result: first-source movement teaching passes

Read `../benchmarks/training-runs/2026-11-04/hip-back-guidance-v1/RESULTS.md`.
Healthfx side-view prisoner squat passes all4frozen cases: grounded hip-back/knee
bending during descent gives the affirmative instruction;ascent and upright still
are silent;clipped feet give cannot-assess. Four new pose calls,two exact cached
poses,no retries/training/new acquisition/retuning. Foreground-chain overlays
reviewed.431tests+four subtests pass,two optional skips,existing warning. Working
stance and semantic task/source freezes unchanged. Isolated geometry-to-action
component added,no default deployment or live integration. Positive first-source
coaching event,not a necessary-correction or general posture-accuracy result.
Parent remains OPEN pending a separately bounded different-recording check.
No next experiment automatically authorized.

## Previous posture-first recalibration

Read `../benchmarks/training-runs/2026-11-04/posture-priority-reset-v1/RESULTS.md`.
Jose approved the five-point recalibration: posture first, preserve working stance,
define a parent movement-coaching milestone, select a visible source-grounded
relationship before implementation, and require priority/gain/effort reviews.
Healthfx side-view prisoner squat supports hips moving back while knees bend;
Washington side view corroborates the theme, with distinct arm setup. These are
exposed positive teaching references, not correction-needed labels or fresh tests.
No inference, training or application code change in this reset. Parent milestone
is OPEN; existing stance setup is a retained component, not an integrated coach.
The speed-source proposal below and old experimental next actions are on hold.
Do not execute a new run merely because a proposal is recorded in these files.

## Historical continuation on 4 November

**Real-video speed task stopped at data admission;zero pose calls.**
Read `../benchmarks/training-runs/2026-11-04/descent-speed-admission-v1/RESULTS.md`.
One UCLA source reviewed;held/frozen initial demo and view edits excluded. Three
later complete frontal reps reviewed with native timestamps. The candidate quicker
descent does not meet a clear faster-than-reference label under unchanged20%band
and retained visual uncertainty. Required faster case0/1;no estimator,training,
retuning,ASR/model inference or new acquisition. Working stance results preserved.
Next source admission is a proposal,not automatic expansion. No model-accuracy
conclusion or new test-count claim follows this gap.

**UCLA chronological setup replay passes one timely,nonrepeating spoken cue.**
Read `../benchmarks/training-runs/2026-11-04/stance-sequence-v1/RESULTS.md`.
80native10Hzsamples,80pose calls;16/16clearly narrow and25/25settled raw states
correct;39transition samples unscored. Event at replay0.2002s;Samantha voice active
0.20–3.18s,settled begins5.5055s. Target shown beside sampled replay. No repeat,
training,threshold change or new source. Original stance/model preserved;causal
gate added.422tests+four subtests pass,two skips,existing warning. Completed within
original60-minute budget. Offline source-clock result,not live latency,tempo or
causal evidence the advice changed a person's movement. No automatic next run.

**Unchanged stance transfer passes2/2on UCLA,including nonidentical match.**
Read `../benchmarks/training-runs/2026-11-04/stance-transfer-v1/RESULTS.md`.
Native11.512/17.217/19.486sframes,reference and two distinct queries. Relative
widths0.59334/1.03690give specific widening cue/no cue under unchanged method and
10%band. Three pose calls,preflight/visual gates,zero retries/training/retuning.
No observed placement/comparison/action failure;no learnable gap established.
417tests+four subtests pass,two skips,existing warning. One additional exposed
recording with its own reference only;not general or live validation. No further
experiment automatically authorized;preserve the working component and scope.

**Runtime restored; unchanged stance-reference task passes3/3locally.**
Read `../benchmarks/training-runs/2026-11-04/stance-reference-run-v2/RESULTS.md`.
Isolated /private/tmp/mirrorpt-pose-0.10.21 restored exact package and model hashes;
resolved dependency versions recorded,not assumed identical to old environment.
Pip consistency and zero-image constructor checks passed before3pose calls.
S1narrower emits approved cue;S2reference match is silent;S3missing feet rejects
stance measurement. Required overlays reviewed;no training,retries or code/threshold
changes. Same-person reference task only,no live/tempo/generalization claim.
Next proposed existing-recording transfer/nonidentity control requires admission
and bounded authorization;not automatically executed. Earlier stop preserved.

**Stance implementation tested; runtime preflight stopped before inference.**
Read `../benchmarks/training-runs/2026-11-04/stance-reference-run-v1/RESULTS.md`.
Agent selected MLX Python without MediaPipe;import failed before constructor or
process call. Zero detections;all3cases unmeasured.415tests+four subtests pass,
two optional skips,existing warning. No runtime retry,training,install or acquisition.
Frozen criteria/source hashes unchanged;native-size wording clarified in run plan.
Next proposed work is matching pose-runtime discovery/recovery;no automatic rerun.

## Latest continuation on 3 November

**Sourced stance-reference task frozen; no implementation or model execution.**
Read `../benchmarks/training-runs/2026-11-03/stance-reference-task-v1/JUSTIFICATION.md`.
Royal Navy setup frames13.20/14.76s show narrower/wider feet;official written squat
guide corroborates stance-width instruction. Pi video/ASR and exact image hashes
verified. Source-video live page unavailable;individual credentials unverified.
Three frozen cases require narrower/matched/unobservable observations and appropriate
specific action or no adjustment. This is reference-relative setup,not universal
correctness or safety. No generic timed reminder can pass. Await execution authority.

**Applicability review and introspection completed; base comparison also fails.**
See `../benchmarks/training-runs/2026-11-03/posture-recalibration-v1/RESULTS.md`.
Original corrective panel still0/6supported opportunities. Positive-maintenance
teaching already exists in the repaired task. Frozen two-case base-vs-cached152
probe processed exact historical Washington inputs;one base generation produced
fenced JSON and off-focus/additional stance,spine,bracing advice. Stopped immediately;
Emily standing not run. No retry/training;parameter fingerprint unchanged.
412tests+four subtests pass,two skips,existing warning. Full process reassessment
separates task drift,duplicate work,late posture checks and engineering proxies
from product progress. Next proposed complete positive-reference coaching event
requires a distinct hypothesis/freeze;no further model run automatically authorized.

**Posture decision panel frozen; evidence admission blocks model testing.**
User approved ten existing-footage cases,one useful posture decision and protocol
anti-drift update,no training. Knee direction chosen from existing trainer sources.
Six opportunity candidates remain unresolved:four positive demonstrations do not
establish a needed correction;two BOST lesson windows clip the feet. Two accepted
variations,one standing and one insufficient-view case complete ten cases across
nine recordings. Criteria,prompt,ranges/roles hash-frozen before candidate testing.
See `../benchmarks/training-runs/2026-11-03/posture-decision-panel-v1/`.
No model run or coaching score. Protocol now subordinates diagnostics to a real
coaching milestone,requires reuse review and stops rolling prerequisite chains.
No pelvis/timing detour or training is automatically authorized by this panel.

**Marine static2Dcompleted; projected-knee tempo reference not accepted.**
Read `../benchmarks/training-runs/2026-11-03/marine-static2d-reference-v1/RESULTS.md`.
Same Athletic staticFull/settings,45nativefirst-rep frames,45poses,min visibility
0.991. First overlay plausible;low-position projected hip–knee span6–8pixels and
132→150→131degree adjacent jumps make dense timing reference unreliable. Shared
endpoint/minimum10/90rule computed on both recordings;historical outputs unchanged.
Arithmetic passes,visual reference suitability does not;no speed advice. User
freed disk space personally;agent deleted nothing. Completed within original
deadline/no retries/training.406tests+four subtests pass,two optional tests skipped,
existing warning. Proposed cached pelvis-to-ankle motion timing test has not run.

**Marine reference/tempo-response controls pass offline; pipeline transfer open.**
Read `../benchmarks/training-runs/2026-11-03/tempo-feedback-probe-v1/RESULTS.md`.
Verified existing clip/features on Pi;45numeric rows transferred,zero new model
calls/training. Five frozen phase-clock replays pass with specific descent/ascent
slower/quicker wording and original silence;ten existing contract controls pass.
Band-to-band durations compared only with same-metric reference bands,not reviewed
full-phase1.1svalues.402tests+four subtests pass,two optional tests skipped,existing
warning. Legacy Marine features are smoothed world-space,not Athletic static2D;
no cross-pipeline accuracy,independent timing or live coaching claim. Proposed
compatible static2Dreference extraction has not run and is not automatic.

**Dense Athletic coverage/reference-band timing passes locally; no speed advice.**
Read `../benchmarks/training-runs/2026-11-03/knee-dense-timing-v1/RESULTS.md`.
Pi source hash matched;31native10Hzsamples22.8–25.8s,1.2MBpacket only transferred.
Same full-person geometry/crop/model-left chain,31/31usable,min visibility0.9196,
overlays plausible. Zero-image preflight and first-frame gate passed. Frozen
10/90prior-reference bands yield0.1scrossing brackets: lower between bands
0.6–0.8s,lower region0.9–1.1s,rise0.4–0.6s. Not full descent/ascent times or
stationary pause;0.1s is sampling resolution,not independently verified event
accuracy. No appropriate-tempo/form judgement.31detections,no retries/training/
downloads/security changes;398tests+four subtests pass,two optional checks skipped,
existing warning. Proposed reference/known-tempo-change evaluation has not run.

**Four sampled Athletic positions pass consistency/order; accurate tempo open.**
Read `../benchmarks/training-runs/2026-11-03/knee-sequence-probe-v1/RESULTS.md`.
Same crop/model-left chain, four native times23.100/23.767/24.800/25.467s;
angles161.8/88.9/72.3/170.4,min visibility0.923or higher. Overlays plausible on
same foreground leg in all four. Reused two hash-checked prior detections; only
two new detections,zero retries/training. Sampled ordering pass,not continuous
tracking or independent anatomy. Observation span2.367s; gaps0.667/1.033/0.667s
leave phase durations/precise tempo unmeasured,null. Do not claim a full rep time
or suitable speed.394tests+four subtests pass,two optional Pillow checks skipped,
existing warning. Next proposed dense packet from the Pi targets phase timing;
not executed or automatically authorized. No new sources/models/checkpoints.

**Same Athletic pair passes after identical pure-black padding removal.**
Read `../benchmarks/training-runs/2026-11-03/knee-padding-probe-v1/RESULTS.md`.
User authorized this one input change,two detections,30minutes,no training.
Frozen full-height crop[136,0,248,192]on both original384x192images yields112x192;
only RGB0columns removed, retained pixels exact, whole person visible. Same
MediaPipeFull/settings/assets and model-left23/25/27chain. A/Boverlays plausible;
161.8/72.3projected degrees,min visibility0.948/0.961. Baseline had A166.3degrees
and no Bpose. Local coverage improves1/2to2/2, but angle shifts show framing
sensitivity, not anatomical calibration or general accuracy. One zero-image
preflight passed; two detections,no retries/training/downloads. Main392tests+four
subtests pass,two optional crop tests skipped there and passed separately in the
existing Pillow environment. Next proposed short-sequence temporal check has not
run and needs its own small budget; no automatic scope expansion.

**Runtime verified; same frozen Athletic pair still has incomplete coverage.**
User authorized initialization repair and the same pair under two detections/
30minutes,no training. Approved unsandboxed constructor-only preflight passed
in0.214s with process()blocked/zero calls and unchanged model hashes. Two still
detections: A plausible foreground model-left23/25/27,min visibility0.960,
projected angle166.3degrees; B no pose. No retry; pair comparison inconclusive,
not a pass or an observed incorrect-angle judgement. Read
`../benchmarks/training-runs/2026-11-03/knee-landmark-transfer-v2/RESULTS.md`.
392tests+four subtests pass, existing warning; runner unchanged. Next proposed
single change is identical padding removal in both existing images while retaining
full-person context; not run or automatically authorized. No training, downloads,
new sources, checkpoints or security settings. Historical v1 failure retained.

**Different-recording knee transfer check ended inconclusive before detection.**
User approved one existing recording, two detections,30minutes and no training.
Athletic side-view squat (grey top and maroon trousers), WTaypN04omQ, fixed
23.100s/24.800s full-body images; pre-inference review expects greater bend inB.
Frozen packet/card and model asset checks passed. Pose graph initialization failed
with kGpuService/NSOpenGLPixelFormat in the restricted sandbox before process();
zero detections, no side selection/angles, no stageB or retry. This is an execution
block, not failed perception. Read knee-landmark-transfer-v1/RESULTS.md under the
same training-runs date. Runner now accepts hash-bound named image packets;
392tests+four subtests pass, one existing warning. Original Healthfx result and
all checkpoint/source roles preserved. Future attempt needs runtime-initialization
preflight before the same frozen pair; no automatic retry or training.

**Two-image fixed-chain pose inspection completed after user approval.** Read
`../benchmarks/training-runs/2026-11-03/knee-landmark-inspection-v1/RESULTS.md`.
Existing MediaPipeFull, unchanged HealthfxA/Bimages. Selected model-left23/25/27
fromAoverlay beforeBinference; same chain plausibly aligns the foreground leg in
both. Projected internal angle160.6to92.0degrees agrees with greater visible bend.
Two still detections only; no language-model call/training/download/new images.
Local ignored overlays show full context and inspection-only enlarged hip-to-foot
views.390tests+four subtests pass. Treat as one-pair observation evidence, not
anatomical accuracy, correct squat form, continuous identity tracking or coaching.

**Narrow knee comparison executed and stopped at the first invalid answer.**
User authorized the fixed four-case probe, but A/B returned "First, second,
similar, or uncertain." No single choice was selected. The invalid-output stop
ended the run after one response; B/A,A/A,B/B are unmeasured. Zero training,
retries, new sources or changed parameters/checkpoint files. This is an untrained
paired-still interface failure, not evidence that knee perception is impossible.
Read `../benchmarks/training-runs/2026-11-03/knee-pair-probe-v1/RESULTS.md` and raw
responses.json.387engineering tests plus four subtests passed. No automatic
prompt change, second recording or further model call follows this result.

**Scope reduced and risk/effort protocol updated at Jose's request.** Follow
`NEXT_INCREMENT.md` and the smallest-useful-increment section of TRAINING_PROTOCOL.md.
Next proposed question is one visible knee's relative bend in a same-person,
same-view image pair, not technique correctness or coaching. One existing model,
one existing exposed source, four diagnostic order/control conditions, no training.
The36update isolation proposal and broader model comparisons are on hold. This
documentation change ran no inference, acquisition or optimization. Expand only
after an evidenced small result; preserve uncertainty, source roles and old results.

**Retention analysis and next settings proposal, without model execution.** Read
`../benchmarks/training-runs/2026-11-03/retention-isolation-proposal-v1/ANALYSIS.md`
and PROPOSED_SETTINGS.md. Saved evidence localizes the observed flip to checks
24–47, not an exact causal update. Shared16LoRA tensors remained mutable for both
tasks despite replay.25positive/22null targets and the largest norm on replay do
not support a simple null-majority/new-cue-dominance diagnosis. Full-answer scoring
with zero direct unknown loss is a separate design risk, not proven causality.
Proposal: immutable152activity state and separate posture copy on one frozen base;
9posture rows,5families,fresh bias-corrected Adam2e-5/full-completion loss,4passes/36updates,
posture then activity checks0/6/12/24/36. Stop at24if0/7complete positive cues;
preserve existing7/7positive,2/2null and exposed diagnostic quality requirements.
Both raw outputs must remain visible; do not copy activity labels into a wrong
posture prediction. No broader activity, routing, latency or coaching validation
is claimed. This is a proposal for user review, not another authorized run.

**Approved repaired-task execution completed and rejected at preservation stop.**
Read `../benchmarks/training-runs/2026-11-03/repaired-task-run-v1/RESULTS.md` first.
The consuming runner passed actual pixel/grid/time/mask preflight for47training
and16evaluation inputs and reproduced the same six old correct cases before updates.
Adam/LoRA/settings/criteria unchanged from the approved freeze.12/24update gates
passed; at47the preserved School case zawXRtyOTuA-2-6 changed squat to
insufficient_view,6/6to5/6. Training stopped before a second pass and before47fit
generation. Candidate branch199is rejected;152retained. Terminal posture and
exposed coaching performance are unmeasured, not zero or improved. All47rows
seen once;16adapter tensors changed,base/parent unchanged,exact saved reload.
Optimizer61.00s,total130.50s,peakMLX5.69GB(notRSS);41generations.384tests plus
four subtests pass with the existing warning. Private candidate/raw receipts are
in benchmarks/private/repaired-task-2026-11-03/run-01; no new Pi backup claimed.
No criteria/role changes, downloads, paid compute, teacher/ASR call or deployment.
No automatic continuation, post-hoc rescoring or restart of199. Next proposal must
address retention and useful posture measurement, not merely add epochs or data.

**Repaired task and criteria now frozen for Jose's settings review.** Read
`../benchmarks/training-runs/2026-11-03/repaired-task-v1/CONTRACT.md` and
`PROPOSED_SETTINGS.md` before the earlier notes below. The eight audit flags are
resolved: seven specific posture targets and a retained reference-only Fittr
illustration excluded from execution training. Proposed fit data:9new/context
rows plus38English coach replay rows across15recordings/families, two passes and
94maximum updates. Eight protected old monitoring rows and eight exposed coaching
diagnostics stay out of optimization. The exact order, source/frame identities,
rubric and tempo contract are hash-bound. Six packet files reproduce byte-for-byte.
Tempo uses the exposed approved Marine pace with explicit uncertainty/context
criteria, not fabricated slow/fast neural labels. No source acquisition, new ASR,
teacher/student/model-processor call or optimizer update ran. Step152 is unchanged.
The new packet's consuming runner and actual model processor/mask receipts remain
pending. Jose explicitly requested the settings before any model run; stop here
for that review. Validation:378tests plus four subtests, existing warning, and no
archive-reference errors. This preparation cycle measures no neural quality gain.

**Pipeline/task audit completed after the rejected field-balanced pilot.** Read
`../benchmarks/training-runs/2026-11-03/pipeline-audit-v1/RESULTS.md` and its
`TASK_CONTRACT.md` first. Thirty sections from sixteen training-pool recordings
were reviewed using existing checked frames and hash-verified cached native ASR.
Twenty-two are contextual candidates and eight require revision; all remain
not training-ready. Eight records belong to previously exposed diagnostic families.
No model calls, optimizer updates, acquisition, split changes or historical
rescoring occurred. Step152 remains incumbent. Next work is an explicit task,
component-specific semantic rubric and packet repair, followed by a separately
declared bounded fit test; no automatic retraining follows this audit.
Validation:365tests plus four subtests pass, with the existing configuration
warning; archive verifier reports2,173mapped references and no errors.

Read `../benchmarks/training-runs/2026-11-03/field-balanced-v1/RESULTS.md` before
using older proposed next actions. The previously proposed equal mean-per-field
objective has now been TESTED: same six fit inputs, full+duplicate-full views,
step152 adapter/Adam start, same order and Adam2e-5. Activity/cue value losses
receive0.5each; other completion tokens receive no deliberate loss. One branch
stopped after12updates at step164, before48, because same-case activity retention
fell6/6→3/6. Positive fit instruction support0/4; complete fit null contexts1/2,
although null-cue silence2/2. Held-specific target failed. Development scores are
unmeasured/null because the fit gate failed; final15sources remain sealed.

Reject field-balanced164; keep152. Parent/frozen-base checks and terminal reload
passed. Optimizer19.56s,total100.22s,peakMLX5.13GB (notRSS).356tests and4subtests
pass with the existing warning. No source acquisition, teacher call, dependency,
paid compute, deployment or checkpoint deletion. Candidate tensors are local
ignored assets; only metadata and compact evidence are published. The historical
24-directory inventory does not include this new separate candidate.

Next work needs a justified data/retention or representation hypothesis, not an
automatic loss-weight/LR/epoch sweep. Deliver numeric settings before a new run.
The archive sections below preserve the earlier state and proposal as history.


This is the current entry point. Read `../AGENTS.md` and `TRAINING_PROTOCOL.md`
after this document. Earlier “not started,” “setup next,” bilingual and proposed
next-action notes are historical. Their originals are preserved in Git and
`docs/history/`. A saved `running` status is not evidence of a live process.

## 1. Actual state

The project has a source-collection/preparation pipeline, real native-video LoRA
training, checkpoint saving and exact optimizer-resume evidence, and reproducible
records of unsuccessful quality experiments. **There is no reliable squat-form
coach yet.** Step 152 is the retained development incumbent for improved activity,
structured output and uncertainty behavior. Its useful coaching cues remain weak.
No later candidate passed the declared coaching and preservation criteria.

The archived paired torso experiment completed two independent 48-update branches
from step 152. Both reached their own global step 200 and were rejected. Neither
branch replaces the incumbent. No training, acquisition, university inference
or deployment was requested as part of that archival task; the later authorized
continuation is recorded above. The Mac audit found no
active project training job. Historical interrupted statuses are retained as evidence.

## 2. Governing product and learning direction

The eventual product is a practical trainer using the reflected wearer seen through
Meta glasses. Standard unloaded bodyweight squat is the initial exercise. Form and
useful movement coaching are primary; tempo, repetition counts and set tracking are
additional requirements. Camera streaming and simultaneous speech were previously
demonstrated, but a trustworthy integrated form coach was not. Live integration is
deferred while offline model behavior is investigated.

Learn positive/recommended movement patterns and explicit trainer instructions.
A mistake catalogue, separate human judge or more manual user timestamps is not a
prerequisite. Source-derived agreement is the development rubric, not independently
validated medical correctness or injury reduction. Narration can precede a visible
demonstration. A prescribed ideal does not prove an observed defect.

Keep variation, load, support, phase, actor, view, visibility and body proportions
explicit. Pulses, pauses, holds, wide stances and weighted squats are separate
contexts. Multiple accepted patterns are possible; no single Gaussian or universal
torso angle is assumed. Frequency is not proof of safety or correctness. Stance,
feet, knees and trunk matter when applicable; arms for balance are usually secondary
in ordinary unloaded squats, not universally unimportant.

Affirmative maintenance guidance on a normal squat is different from asserting a
necessary correction. These uncalibrated videos do not establish exact spinal
curvature, bracing, plantar pressure, muscle force, pain or injury probability.
Do not manufacture those labels. Initial student instructions and outputs are now
**English only**. Spanish source narration can supply faithfully translated evidence;
historical bilingual metrics keep their original denominators.

## 3. Architecture and machine roles

| Component | Actual responsibility | Limit |
| --- | --- | --- |
| Pi | Originals, registry, captions/ASR, reviewed ranges, crops/frames, backups | Linux/CPU preparation; it does not add GPU memory to the Mac |
| Mac | Checked active inputs, MLX updates, evaluation, checkpoint saving/reloading | Apple-silicon MLX; its environment is not a runnable Linux environment |
| University Qwen | Optional cached text extraction and candidate selection | Inference only; no remote optimizer or custom checkpoint export |
| Private GitHub | Code, tests, instructions, compact evidence, hashes and restore maps | No secrets, original media, tensor weights or optimizer tensors |
| Glasses/phone | Earlier camera and speech milestone | Not the current offline model-quality benchmark |

Current guidance puts preprocessing on the Pi and neural training/evaluation on
the Mac. Earlier Mac full-video preparation remains historical. Transfer reviewed
sections/frames, not whole new sources unnecessarily. No production defaults,
retail application, VPN or security permissions were changed during archiving.

### Recorded runtimes

Mac training environment `/tmp/mirrorpt-vision-venv`: macOS 26.6.1 arm64,
Python 3.12.0, MLX 0.32.4, MLX-VLM 0.7.11, Transformers 5.22.1, NumPy 2.5.4,
Pillow 13.0.0, safetensors 0.8.0 and FFmpeg 8.0. Historical hardware measurements
report 16 GiB unified memory. The nominal 6 GiB MLX setting is not a hard process
memory limit; an older weighted run peaked around 9.22 GB MLX allocation.

Mac ASR environment `/tmp/mirrorpt-asr-venv`: Python 3.12.0, mlx-whisper 0.4.3,
MLX 0.32.4. Project tests use `/Users/josemosciaro/meta_pt/.venv`. Temporary
`/tmp` environments can disappear. Preserve version information, not an assumption
that a virtual environment will survive or run on another architecture. No packages
were installed for the initial archive. The separately authorized network
follow-through installed Pi OpenConnect 9.12, as recorded in section 4.

## 4. Locations, connections and access dependencies

Mac Git checkout: `/Users/josemosciaro/meta_pt`.
Historical task workspace:
`/Users/josemosciaro/Documents/Codex/2026-11-01/task-3`.
Preparation deliveries:
`/Users/josemosciaro/Documents/Codex/2026-11-02/task/acquisition-100`.

Pi host: `0905rp5`, existing SSH target `jmos0905@100.64.230.61`.
Its active migrated workspace is:

```text
/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt
```

The immutable migration archive is the sibling `archive/meta_pt`. They are different
locations. Later preparation and experiments were added to the active workspace;
do not assume every later file is in the immutable archive. The old Mac offline-data
folder was removed historically only after a verified Pi copy and specific user
authorization. No removal is part of this handoff.

Mac-to-Pi read-only identity check, verified again during archival:

```sh
ssh jmos0905@100.64.230.61 'hostname'
```

Pi-to-Mac was independently verified by the preparation owner using the existing
account `josemosciaro@100.100.101.1` and a separately verified public host-key pin:

```sh
PI_ROOT=/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes \
  -o UserKnownHostsFile="$PI_ROOT/runs/portable-pipeline-handoff-2026-11-03/mac-known-hosts.verified-public" \
  josemosciaro@100.100.101.1 'hostname'
```

No new credentials were created. The pin is a public host-key record, not a private
key. Do not disable host checking or treat a changed host key as permission to
trust a different machine. Current network rechecks: Mac-to-university TCP succeeds and HEAD returns HTTP 405; direct Pi-to-university TCP times out. The Mac Cisco client is connected; Pi Tailscale is online. No authentication or routing changes were made. See [current connection guide](CONNECTIONS.md). A new SSH shell does not inherit the gateway API key; use cached preparation or the existing securely provisioned Mac gateway. Direct Pi university VPN access is not established..

Tailscale SSH can expire and require normal user approval of a login link. Preserve
state and request the normal approval; do not alter ACLs, keys or network settings.
Working reverse SSH demonstrates a shell route, not that the current Codex execution
connector is independently hosted on the Pi. A new agent must have authorized
access to the machines. During this archive the Mac connector temporarily became
unavailable, demonstrating that dependency.

Cloning Git restores code and evidence, not source media, weights, caches, private
keys, signing assets or university credentials. Do not create persistent access or
copy secrets into Git to remove that dependency.

### Network follow-through after archive commit 24da05f

OpenConnect 9.12 was installed on the Pi under separate user authorization. Two
terminal trials did not authenticate. A later credential-free external-browser
probe returned authentication failure without invoking a browser handler or
submitting credentials. No browser/login URL or authenticated Qwen request was
established. Existing SSH rejected X11 forwarding; no running remote desktop
service provided a user-visible Pi browser. Password failure was not proven.

Final checks at 03:39:06 UTC found no VPN client/tunnel, with default route, DNS
and Tailscale unchanged. Direct Pi-to-university access remains unresolved; the
Mac-assisted route is verified for transport only. No more VPN attempts are
requested. See `CONNECTIONS.md` and the hash-bound follow-through receipts.
No speed improvement or Mac-independent working Qwen pipeline is claimed.

## 5. Base model and exact incumbent identity

Base: `mlx-community/Qwen3-VL-2B-Instruct-4bit`, upstream
`Qwen/Qwen3-VL-2B-Instruct`, revision
`9c4f5209e57b31f4b9dfba735de3fb983739c9cc`. It is Instruct, not Thinking.
The restored 14-file base totals 1,798,016,912 bytes. Main `model.safetensors`
is 1,782,040,921 bytes, SHA-256:

```text
4750d95a2162829e127a94e83ac350d498d02070aab216c4687da48804a06ffb
```

Mac base location:
`task-3/training_smoke_2026-11-02/base/qwen3-vl-2b-4bit`.
Immutable Pi source:
`archive/meta_pt/benchmarks/private/offline/models/qwen3-vl-2b-4bit`.
Restore the tokenizer, processor and chat templates as well as the weight file;
the full archived `restore-manifest.json` records all files/hashes.

Incumbent directory:
`task-3/activity_training_2026-11-02/recovery-run-02/activity-sourcegrounded-step152`.

```text
adapters.safetensors:
c3014dbf09423fd548ad939d15bccb85305dd762a609e0c38a60c67d361a05cd
optimizer_state.safetensors:
1affe19a413637349e02e96ac2394430357c1fa2ab00ed92a2fa3bbac056a56a
```

No model has passed general live-coaching validation. There is no established
validated coaching rollback. The requested policy was best plus one validated
rollback and a temporary candidate; cleanup was not implemented. The Mac audit
found **24 checkpoint directories, 48 adapter/optimizer files, 66,206,592 logical
bytes**, excluding the base. Exact paths, sizes and hashes are in
`archives/2026-11-03/MAC_CHECKPOINT_INVENTORY.json`. Do not claim only two models
remain. Nothing was permanently deleted in this archive.

An earlier result said the step152 backup was blocked. The later receipt supersedes
that status: the Pi backup `runs/activity-training-2026-11-02/` verifies 146 files,
25,278,762 bytes. Do not assume every newer rejected model is also backed up there.
The latest torso branches were verified locally and not duplicated again to Pi.

### Asset recovery

Inspect the destination first. Copy missing required files to a new workspace;
preserve originals and verify every recorded hash. Never use `--delete` or overwrite
an active checkpoint. Example, not executed by the archival task:

```sh
rsync -av --ignore-existing \
  jmos0905@100.64.230.61:/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/archive/meta_pt/benchmarks/private/offline/models/qwen3-vl-2b-4bit/ \
  /chosen/local/base/qwen3-vl-2b-4bit/
```

Restore adapter configuration, adapter tensor, Adam tensor and metadata together.
Recreate the original workspace layout or record a deliberate path adaptation in
an isolated new workspace. Do not copy a Mac virtual environment to Linux and call
it portable training. Native MLX training requires a compatible Apple environment;
a different backend would be a separate approved engineering effort.

## 6. Collection and corpus state

The initial five Instagram clips were successfully obtained through public,
logged-out `yt-dlp`, encoded as lightweight 480p H.264/AAC MP4 with audio. QuickTime
and OBS were explored but were not the successful capture mechanism. No browser
cookies, credential extraction or login bypass was used. One restricted selected
reel was replaced by a public dumbbell-squat lesson. The five include stance/loaded
variations and one instructor/style group, not five independent teachers. The user
confirmed the phone sample's audio and video worked. Exact final URLs/hashes are
in the archived `squat_trial/final_verification.json`.

The Pi audit freshly verified **all 100 source-media hashes**, with zero failures:
489,171,089 bytes total and 95 known publisher/related components. Qualification is
at source-recording level, not 100 trained examples or 100 verified people.
The registry contains 282 records: 131 downloaded, 5 trashed, 41 rejected,
95 candidates and 10 failed. Those older candidates are not authorization to keep
collecting: the 100-source collection task is complete.

Acquisition records original audio selection, public source identity, hashes,
durations, context and duplicate/related-source checks. A new URL, crop or repost
is not automatically independent. Ordinary bodyweight passages are distinguished
from weighted variants and unrelated exercises. Some specifically approved historical
cleanup produced tombstones; no new cleanup was done here.

Public accessibility does not prove ownership or training rights. The user authorized
private processing without an open-licence search prerequisite. Retain actual
provenance/known restrictions, do not label unknown rights cleared, and do not
redistribute original media. Licenced/public-domain-notice examples were used in
the early actual neural pilots; the five Nunzi clips were not silently admitted
into the original neural smoke or activity dataset.

## 7. Official split and exposure

Authoritative file:
`../benchmarks/training-runs/2026-11-03/family-split-v4.json`.
SHA-256:

```text
d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915
```

| Role | Sources | Known related components |
| --- | ---: | ---: |
| Training pool |70|65|
| Exposed diagnostics |6|6|
| Validation |9|9|
| Sealed final |15|15|

The requested 70/15/15 grouping combines six exposed diagnostics with nine
validation sources in the monitoring 15. Calling all fifteen untouched validation
would be wrong. Related publisher/person/repost/derivative groups are kept together;
publisher labels do not prove independent people. Foundation-model pretraining
exposure is unknown.

School of Calisthenics is reused monitoring validation. Lance Goyke and the other
final sources remain sealed. Marine/BOST development material has repeated project
exposure and cannot later be relabelled fresh test. Healthfx, AthleticExpression
and Scott were excluded locally from the torso fit but remain official training-pool
sources with preparation exposure, not official final-test sources.

Count recordings, families, temporal sections, task rows, language/task repetitions,
paired views and optimizer updates separately. Historical School 40 responses are
ten windows times two tasks times two languages. Two synchronized views still
represent one section.

## 8. Transcription, translation and source-grounded selection

All 70 training-pool source transcript statuses were reconciled: 54 normalized
transcripts still requiring English translation/alignment, four low-information
machine transcripts, and twelve with no spoken instruction detected that need
on-screen review. This is not a claim that all 70 are fully aligned training data.
The transcript worker's saved record is no longer running.

Prefer captions before language-appropriate ASR. Early English-only ASR was not
appropriate for every language; multilingual preparation was added. Preserve raw
native text, timestamps and uncertainty. Faithful English translation must retain
body part, action, side, phase, degree and instruction-versus-defect meaning. A
knees-to-feet mistranslation was rejected. Current student output is English only.

Timestamped scripts nominate useful sections. The model returns exact source and
caption segment IDs with short supporting text; timestamps are resolved from those
IDs, not guessed. Inspect adjacent footage for narration offset and select enough
context for the relevant phase or repetition. Variable-length relevant ranges
replace arbitrary first-four-second selection. The historical four-second windows
were curated pilot examples, not an optimal ranking of every source.

Admitted records preserve source/hash, actor, variation, load/support, phase, view,
visibility, instruction evidence, uncertainty, role, exclusion reason and split.
Positive demonstration, setup instruction, maintenance, rest/transition and
visibility contrasts are different roles. A standing setup request can justify a
cue; ordinary standing does not automatically request one. Narrated ideals do not
prove visible defects. Exclude irrelevant intros/ads and ambiguous sections rather
than silently train whole videos.

## 9. University Qwen, caching and loss of access

Existing endpoint `http://10.167.60.148:8000/v1`, requested alias `campus-qwen`,
reported response model `Qwen/Qwen3.8-27B-FP8`. This is response metadata, not a
pinned university custom weight revision. `/v1/models` returned 404; no hidden/admin
endpoint or university weight extraction was attempted.

Credential variable: `ELEC5620_API_KEY`. The earlier authorized source is the
existing retail project's private local `.env`. Secret values are excluded.
Obtain authorized credentials securely from the owner on a new machine; do not
print keys, put them on the command line, copy them to Pi, commit them, or modify
the retail app/VPN. The actual source-file location is described in historical
usage guidance; it is not a distributable secret store.

`mirrorcoach/transcript_prep.py` and `scripts/prepare_transcript_cues.py` provide
optional OpenAI-compatible text preparation. Default budget is zero/cache-only;
network work requires `--allow-text-upload`. Calls are serial and bounded. Cache
records retain source/family, original uncertainty, segment/time support, requested
and response model, prompt version/hash, usage and latency. Results remain usable
offline; there is no fake-data fallback or mandatory independent model judge.
Do not upload source videos or unrelated private material. User authorization
covered relevant transcript sections; full institutional quota/retention policy
was not independently established.

Measured small calls included 3.01 seconds (353 input/242 output tokens), 4.44
seconds (709/393), and 8.74 seconds (1,580/808). These are examples, not a lifetime
quota or guaranteed rate. The Pi audit found 26 cached teacher response files;
that is not proof of exactly 26 total API calls. The original Pi teacher relay used
inline transport; **no original dedicated relay runner was recovered**. Preserve
cached prompts/responses and the current generic client; do not fabricate an
original script or claim it was recovered.

The public FP8 model metadata audit recorded about 30.87 GB of weights before
runtime memory, unsuitable as a straightforward resident model on the 16 GiB Mac
or 8 GiB Pi. It was not downloaded. API access does not imply export or optimizer
access. Own student checkpoints and cached preparation are the practical exit plan.
Local MLX training does not depend on continued university service.

## 10. Section transfer, timing and multiview correctness

Pi keeps source originals and extracts only reviewed sections/frames. Receipts keep
source-relative and clip-relative time, hashes, selected frame PTS, transforms and
audio offsets. A H.264/FLAC Matroska path followed an MP4 boundary/discard-frame
issue; requested seek time must not be confused with actual decoded frame time.
Final downloadable source copies can remain H.264/AAC MP4.

Cache identity includes source/range/recipe. Decode, audio, timestamps, frame count
and hashes are verified before publication/transfer. One measured transfer merged
three ranges into two clips, saving 48.3% of bytes, then transferred zero video
bytes on a cache hit. That is one result, not a universal compression guarantee.
The admitted loader blocks empty, out-of-bounds, excluded, unreviewed and held-out
ranges. It does not implicitly train on entire source videos.

Timing erratum: historical `original_spoken_instruction_segments` sometimes held
visual spans. Native speech authority is `original_instruction_windows` or raw
source-bound ASR; visual authority is frame PTS and section mapping. The correction
changed interpretation, not immutable historical packet bytes/results.

Multiview branches share actor and four source timestamps, preserve shoulders and
pelvis, keep aspect ratio, and review both streams for printed answers/OCR. The
control repeats the full-body stream; the candidate adds the torso crop. Actual
postprocessor text/times/masks/token counts must match. Crop scale, removed
background, padding and static ROI priors remain confounds. Four selected samples
do not establish visibility at every unselected instant. Pi-only historical
builders have fixed paths/publication guards; do not blindly rerun them over a
published packet or import them on the Mac.

## 11. Actual neural training and complete attempt record

The student is pretrained, not random initialization. Actual native-video training
uses `pixel_values_videos` and `video_grid_thw`, not a silent still-image substitute.
Rank-8 q/v LoRA in language layers 24–27 gives 229,376 trainable parameters; actual
residual scale 2, dropout 0, original vision/base frozen. Microbatch one, no
accumulation. Adam used 1e-4 initially and 2e-5 in later controlled branches,
betas (0.9,0.999), epsilon 1e-8, bias correction false, no clipping/scheduler.
Settings are experiment-specific, not established optima.

Completion masks were decoded and checked. Base/checkpoint hashes, adapter changes
and exact reload were verified. An archived first resume harness contains a syntax error and is retained verbatim;
no invocation log was recovered for that revision. The corrected successful
resume script is separate. Step20→21 optimizer resume matched uninterrupted
continuation exactly, including Adam arrays. Restoring moments alone does not prove
LR/scheduler configuration; the effective rate is recorded/set explicitly. An early
helper's stale parent path in step152 metadata was transparently corrected to the
actual clean pretrained-base initialization without changing weights.

`archives/2026-11-03/NEURAL_ATTEMPT_LEDGER.json` contains 21 attempt/stage records
linked to exact configs/results/recovery evidence. Stages are not independent
quality successes.

| Attempt | Actual work | Outcome |
| --- | --- | --- |
| Smoke preflights1/2 |Zero updates |Memory API and bfloat16 hashing failures; preserved |
| Native-video smoke |20 updates; two MMFit examples |Mechanics only |
| Resume/representative |20→21 exact; ten more updates to31 |Eight-frame time/memory and resume proved |
| Teacher51 |31→51; four examples |Arm fixation; rejected |
| Clean teacher60 |60 updates; twelve examples/four MMFit sources |Schema improved, standing called squat; rejected |
| Original activity launch |At least100 logged; no usable saved adapter |Disconnected; no completed model invented |
| Detached recovery |Prepared status, no durable update confirmed |Did not persist |
| Recovered152 |152 updates;76 rows/38 windows/11 videos |Narrow development incumbent, not good coach |
| Unweighted304 |152 further updates;86 rows |Old activity23/32→11/32; rejected |
| Activity-weight4/304 |Same data/order; activity-token weight4 |Old activity12/32; rejected |
| Lower-rate304 |Same data/order; LR2e-5 |Old activity21/32; cue failures; rejected |
| Scope-repair304 |152 updates;68 reviewed rows |New activity gains, old retention/cue failures; rejected |
| Pressure-removal255 |103 matched coaching updates;46 rows |Cue failures unchanged; rejected |
| B preflight |Zero updates |Failure preserved |
| English B206 |54 updates;27 rows, five new/22 replay |Zero/five new criteria fitted; rejected |
| Back188 |36 updates; nine rows |Old activity6/8→4/8; stopped/rejected |
| Foot264 |112 updates; fourteen rows |Old activity6/8→4/8; stopped/rejected |
| Torso control200 |48 updates; six fit sections |Constant cue, null failures, retention loss |
| Torso paired200 |Same48 with closer torso |No advantage; rejected |

Step304 names refer to separate branches from152, not one long model trajectory.
Some status scalars retain intermediate292 or252; final checkpoints and complete
traces establish304 and255. Do not silently rewrite historical statuses.

The86-row continuation used44 new plus42 replay tasks from21 older windows, with
66 rows seen twice and20 once under a matched152-update budget. Replay preserved
source spread but omitted holds. The68-row repair restored holds/actor/scope in a
bundled intervention, not a single-component causal test. Original target languages:
76 rows=48 English/28 Spanish;86=74/12;68=52/16;46-row A=38/8. Later B/back/foot/torso
outputs are English only. Source language and target language are different counts.

Synthetic pressure queries occupied half the original updates and about32% of the
repair run. The user removed them. A omitted49 pressure updates while retaining
103 actual coaching updates, not replacing them with extra practice. It did not
undo pressure learning inherited in152 and did not cure the cue failures. Pressure
causality was not established; visible movement remains the primary objective.

## 12. Earlier reference-learning cycles are not LoRA training

The archive covers **DC001–044**, indexed in `CYCLE_INDEX.json`. DC001–037 documents
and compact local evidence are retained. DC038–044 code, tests and results were
recovered from the Pi working tree as separate historical versions; differing common
files were not silently merged over the newer Mac implementation.

DC038 added 33-landmark component observables. DC039 stored25 phase-aligned cycles
from four recordings (14 accepted,11 provisional), with source exclusions and
component support. This was exemplar/reference fitting, not neural updates.
DC040 replayed32 development events: one framing cue,31 abstentions and zero
validated movement corrections. DC041 found directional geometry uncertified;
projected proxies could not justify anatomical knee/foot advice. DC042 investigated
depth encoding/calibration and an opt-in personal standing-return observable, not
universal depth or knee locking. DC043 audited171 ASR segments across seven videos,
with32 teaching episodes and four excluded warm-up episodes; the five Nunzi clips
were one source/style group. DC044 added transcript-linked descent/bottom features
and stance-conditioned eligibility, not demonstrated better real coaching.

No original standalone DC043 plan document was found; the results document is
preserved. No preregistration was invented. The Pi branch's modules and tests are
mapped in `PI_WORKING_TREE_MAP.json`; it is a historical branch, not a declaration
that the current Mac root now runs every alternative implementation.

## 13. Retained152 and latest torso failure: exact interpretation

Step152 improved old activity8/32→23/32 and reused School11/40→28/40, plus JSON,
standing/no-cue and uncertainty fields. But semantic School cue precision was
only1/6, covering1/4 applicable opportunities. Keyword scoring overstated a Spanish
unilateral instruction. Typed-null corrections did not make its cues reliable.
Those counts repeat tasks/languages over the same windows, not independent videos.

The latest torso packet has12 sections/seven videos/families: six fit/four families
and six pilot development/three separate families. Each has four positive instructions
and two null contexts. The fitted negative is animation, not an occluded person.
Both arms independently resumed152+Adam and used the same labels/order/eight
exposures, four times/two 384 × 192 streams, and 288 actual visual tokens per input.
Microsecond-relative PTS metadata rendered group times; it is not a claim of
one-million-FPS sources.

| Terminal metric | Full+full | Full+torso |
| --- | ---: | ---: |
| Supported positive cue coverage |3/4|3/4|
| Supported emitted-cue precision |3/6|3/6|
| New null-context abstention |0/2|0/2|
| Development activity |6/6|5/6|
| Complete development responses |3/6|3/6|
| Old activity |5/8|5/8|
| Old standing/no-cue |2/2|2/2|

Both lost the same earlier correct `zawXRtyOTuA-2-6` case. Both said “Keep your
chest up” on every development section. A constant cue also covers3/4 positive
criteria and fails both nulls; coverage alone is not evidence of posture grounding.
On fitted inputs JSON remains valid6/6 but activity/cue only3/6 each; neither null
row is learned after eight exposures. Chest theme is3/6 all targets,3/4 non-null,
not a strict majority of all rows.

Activity+cue account for51/175 supervised token positions; other structure,
uncertainty, correction and boundaries account for124. Null cue values occupy only
two of29 cue-value positions per pass. These are token counts, not measured
per-field CE/gradient dominance. No causal claim follows from token shares.

Four synthetic swaps changed activity appropriately4/4 but never changed the cue.
This supports failed applicability despite some coarse visual response, not a
completely broken vision encoder. The moving→held probe used an untrained free-
sentence interface and no baseline. Under the trained JSON prompt all four moving
development sections were recognized as squat. This is prompt sensitivity, not
established general temporal inability.

Total run403.7 seconds, optimizer78.9/77.0 seconds, peak MLX about5.14 GB per arm.
Updates had finite nonzero gradients, frozen base/152 hashes were unchanged and
reloads exact. Both candidates were rejected; no extra epochs or third arm ran.
Raw outputs, masks/times, metrics and qualifications are in
`../benchmarks/training-runs/2026-11-03/paired-torso-v1/`.

The foot postmortem also matters: its head/chest-only fitted input was correctly
null-labelled, not an accidental invisible positive. The inherited model already
hallucinated stance and the foot branch added toe wording. Setup criteria were not
observed-correct stance labels. Metadata validators do not perceive pixels or
sanitize raw generated answers. Tight crops, prompt changes and privileged textual
observations were investigated; none proved a fixed vision encoder or a ready coach.

## 14. Archive contents and exclusions

`docs/archives/2026-11-03/` contains attempt/cycle indexes, exact path/hash maps,
checkpoint inventory, actual Pi-versus-current-checkout comparison, source audit
and historical status snapshots. `archive/mac-workspace/` preserves missing exact
Mac code/config/results. `archive/pi-working-tree/` preserves distinct Pi reference
versions. `archive/pi-pipeline-export/` preserves relevant sanitized Pi pipeline
representations not already present byte-for-byte elsewhere.

Important indexes: `NEURAL_ATTEMPT_LEDGER.json`, `CYCLE_INDEX.json`,
`WORKSPACE_STAGE_INDEX.json`, `MAC_TEXT_ARTIFACT_MAP.json`,
`MAC_CHECKPOINT_INVENTORY.json`, `LEGACY_EVIDENCE_MAP.json`,
`PI_WORKING_TREE_MAP.json`, `PI_PIPELINE_EXPORT_MAP.json`,
`PI_AUDIT_SUMMARY.json`, and `CURRENT_PI_MAC_CODE_COMPARISON.json`.
The old snapshot's103-missing/four-different claim is not current proof. The new
comparison against the actual checkout found91 missing,15 identical and two
different acquisition scripts; missing/different versions are preserved separately.

The supplied Pi export contained1,689 Pi text files and61 Mac reference files.
Some were sanitized: signed/credential-bearing URL components, headers and bulky
format/thumbnail fields were removed. Original/export hashes identify that
transformation. Do not call those sanitized files byte-identical originals.
The initial export tar hash (before later audit-document additions) is
`f8288721305e02b3c81e7d693dca585d46b8c01729ba94a7c3594d5586c1daf8`.

Not in Git: credentials/private keys, `.env` contents, signing assets, raw media,
tensor weights/Adam states, full transcript/caption caches, noisy download logs
and large repeated arrays. Their maps record paths/hashes and verified locations
where known. Some newer external artifacts have no newly proven second copy; no
blanket backup-completeness claim is made. No permanent deletion occurred here.
Historical cleanup scripts are preserved as history, not instructions to rerun.

Original step152 runner, plan, target data, masks, interruption/recovery evidence,
updates and raw evaluation are now mapped into the archive. Git provides code and
evidence portability; external assets and permissions remain explicit dependencies.

The final Pi package contains 1,767 files and is preserved at the active Pi workspace
`runs/portable-pipeline-handoff-2026-11-03/final-handoff-v1/portable-pipeline-evidence/`.
Its final bundle SHA-256 is
`57fea829ddd547b552e14d82da46b5b4383fe7dd6f843e1dc38edb4c713a2bac`.
The receipt and final Pi verification are in `archives/2026-11-03/pi-audit/`.
No active Pi pipeline job remained. All 100 source hashes and 26 cached teacher
responses were verified; the final archive scan found no high-precision credential
patterns or media/weight/private-key payloads. That is not a universal secret guarantee.

## 15. Tests, reproducibility and continuation procedure

Final archival suite: **348 tests plus four subtests**, one pre-existing unknown pytest
configuration warning. These are engineering tests—parsers, loaders, role/timing
checks, geometry/reference logic, policy, persistence and networking—not neural
coaching accuracy. The paired preflight contributes 17 checks; two new archive tests check tampering and path/missing-file rejection.

```sh
cd /path/to/mirrorcoach
.venv/bin/python -m pytest -q
.venv/bin/python scripts/verify_training_archive.py
```

A fresh checkout may need a reviewed compatible environment. No package installation
is implied or performed by writing these commands. Loopback tests need normal
permission. Do not run two MLX jobs concurrently on the 16 GiB Mac.

The self-contained paired runner requires external checked assets:

```sh
MIRRORPT_WORKSPACE=/absolute/task-workspace \
MIRRORPT_PAIRED_PACKET_DIR=/absolute/checked-packet-directory \
  /tmp/mirrorpt-vision-venv/bin/python scripts/training/run_paired_torso_pilot.py
```

This is reproduction documentation, **not** authorization to run now. It refuses
an existing experiment directory. Older exact archived scripts preserve absolute
paths and may require deliberate adaptation/new output directories. Do not overwrite
completed runs or interpret an old script as the next job.

To continue elsewhere:

1. Clone/fetch the existing private repository, verify the desired commit, and read
   this handoff, `AGENTS.md`, protocol, attempt ledger and torso postmortem.
2. Verify required machine connections in both directions. SSH, Tailscale, VPN and
   credentials are external dependencies. Do not recreate access silently.
3. Inspect current processes and resource headroom before new work. No duplicate
   job or arbitrary cleanup; choose a new output directory.
4. Restore only required base/152/config/Adam/input assets and verify recorded hashes.
   Do not copy an entire archive or incompatible virtual environment unnecessarily.
5. Repeat a no-update load check only if environment/assets changed. Exact resume
   was already proven; do not use repeated setup as a proxy for model progress.
6. Before future authorized training, deliver six to ten numeric settings with
   previous/proposed values and reasons: checkpoint/data/splits, batch/accumulation,
   update order/exposure, optimizer, clipping, LoRA, objective/masks/input tokens,
   evaluation and stopping/promotion. Wait for parent relay confirmation when needed.
7. Preserve source families and sealed tests. Evaluate raw cue support/applicability
   and the same old correct cases; loss/tests alone are insufficient.
8. Record actual outcomes, failures, costs and keep/change/stop decision. Commit
   scoped code and compact evidence, scan exclusions, push, and verify remote SHA.

A minimal proposed next ablation would keep full-body data,152 start/order/exposure
fixed and normalize activity-value and cue-value losses separately per example.
That would give a one-token null decision equal cue-field importance to a longer
phrase. It is a hypothesis, not an established cure or a launched run. First require
the two fitted nulls and held-specific target to be learned without losing the
same six old correct cases; then evaluate frozen holdouts once. Exact masks/weights
need a new pre-run report. No automatic extra epochs, new crop/feet branch, paid
model or manual user annotation follows this handoff.

## 16. Honest remaining gaps

No candidate has demonstrated reliable general posture advice or necessary-
correction accuracy. 100 sources do not mean 100 fully aligned/trained videos.
Publisher grouping is not verified person independence. Foundation pretraining,
many source rights, university quota/retention and exact remote weights remain
unknown. The original dedicated teacher-relay runner was not recovered. No DC043
main plan was found. Best-plus-rollback cleanup was not implemented. Source assets,
credentials and some newer backup copies are external dependencies.

Final verification records, including current connection checks and archive scan,
are linked here: [archive verification and coverage record](archives/2026-11-03/FINAL_VERIFICATION.json) and [Pi audit](archives/2026-11-03/pi-audit/PIPELINE_HANDOFF.md). Publication is complete only
after the final scoped commit is pushed and its exact remote SHA is verified.


## VPN readiness diagnostic — offline evidence, not a deployed fix

The later readiness audit found that the previous trial could keep a login dialog
visible after its owning NetworkManager request had ended. Upstream NetworkManager
1.52.1 uses a 120,000 ms secret-agent call deadline; the reviewed timeout-completion
path can unlink the call without sending CancelGetSecrets. This is consistent
with the observed stale dialog. The installed downstream patch set was not diffed,
and this does not explain the gateway TLS push error or prove bad credentials.

A fail-closed readiness controller, narrow owned-dialog identity checks, and a
read-only adapter for public ActiveConnection properties were developed and tested
offline. The stock adapter cannot establish a live pending secret request or
same-client verified TLS viability, so it cannot honestly assert READY. A separate
secret-free event contract was also tested: 34 synthetic tests pass in total.
No real client/process was signaled by these tests, and no VPN or authentication
was started during this archival verification.

Reliable positive instrumentation would require changes in both the native daemon
request lifecycle and the owning TLS client, with trusted correlation, review and
a recovery/rollback plan. This is a design finding, not an installed patch. No
daemon, library, service, route, profile, policy, credentials or persistent access
was replaced or changed. Direct Pi VPN access remains unresolved. Do not restart
old activation helpers or trial scripts from this archive.

See [readiness diagnostic](VPN_READINESS_DIAGNOSTIC.md) and
[archived code/evidence](archives/2026-11-03/network-readiness-v1/RESULT.md).


## Operational decision after trial 12

Jose has stopped direct Pi VPN efforts and chosen to retain the existing
**Pi → Mac → university Qwen** route. Direct Pi access remains unresolved and is
not an ongoing task. Do not start another direct VPN trial, credential attempt,
client replacement or custom instrumentation effort from these archived notes.

Trial 12 used a fresh isolated stock-client request and the corrected GUI monitor
scan. It ended at the conservative 120-second cap without confirmed VPN access.
The user saw no visible response after Login; this does not establish password
rejection or a particular gateway response. Monitor/isolation/cleanup worked:
the trial profile and viewer exited, the normal panel returned, and default
route, DNS and Tailscale matched the baseline. No direct Qwen result was observed.
The proposed daemon/TLS-client instrumentation was not deployed.

The retained route depends on the Mac being awake, reachable through existing
SSH/Tailscale access and connected to its university VPN. Gateway requests also
need their existing securely provisioned API authentication; a fresh SSH shell
does not automatically inherit it. The latest route check verified transport
only, not a fresh authenticated inference. Cached preparation remains usable.

See the [trial 12 result](archives/2026-11-03/network-readiness-v1/TRIAL12_RESULT.md).

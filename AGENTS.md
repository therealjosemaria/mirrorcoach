## PT Plus live app

Develop on GitHub `main` from the Pi (`/home/jmos0905/meta_pt` or a clean
worktree of it); the Mac is not required. On 5 December 2026 `main` was
fast-forwarded to the live line (`f9fd2c4`). The earlier `main` is preserved
as `backup/main-before-live-2026-12-05` (`c537e54`), and `codex/pt-plus-live`
stays at `f9fd2c4` as the record of that line. Start from the current remote
revision, keep unrelated work intact, run the focused checks in
`docs/PT_PLUS_RUNBOOK.md`, and commit and push verified changes to `main`
without force. Send the verified GitHub commit link.
For every commit and push, write a commit body with the change and checks,
then post the push result on the GitHub commit. Attach and verify release notes
on any associated Vercel deployment. Follow the release notes runbook.
Keep temporary rehearsals, media, model weights, credentials, and local
device settings out of commits. A source push and starting a private
workout are separate operations.

Pushing `main` is not a release. Since 6 December, Vercel's `pt-plus` project
builds each push to `main` as a staged deployment without assigning the
public domain (see the runbook's "Public workout without sign-in"). A release
promotes the staged build whose `/preview-config.js` revision matches the Pi
release and switches the Pi service to that revision at the same time. The Pi service
(`pt-plus-public.service`) runs an extracted release directory under
`~/.local/share/pt-plus/public/releases/<sha>`, not a Git checkout; never edit
it in place. Live from 6 December 20:56: `770784b` on both Vercel and the Pi
(cropped-view arming and counting and the oblique-turn lean guard, on top of
forward-lean counting and the experimental front-view lean cue; see
`docs/COACHING_LANGUAGE.md`). Its rollback release is `65773c4`
(`previous-service.conf` in the release directory). In José's 7 December
phone workout on `770784b`, stance, the lean cue and counting with the feet
partly out of view worked; the final three or four squats, after he turned
sideways, did not count. Later `main` commits (counting through that turn)
are staged, not live, until released. Physical iPhone review of each change
is still required. Check `git log <live>..origin/main` and the
public `/preview-config.js` revision before describing what is live.

Latest local reuse assessment10November2026: read
research/reuse-assessment-2026-11-10/RESULTS.md before selecting another model.
BioCoach original fusion archive retrieved/weights-only inspected (9finite tensors),
not full BioCoach reproduction; stock7B/body-feature stack fails local preflight.
FitCoachPipe trained code/weights release remains unverified. Six local generic VLM
calls: Pi SmolVLM2-500M Q8~37–39s/request, unusable structured output; Mac existing
Qwen3-VL-2B4bit~1.7–1.9s but truncated/misgrounded output. Pixel sanity check passes.
No new model promoted; preserve incumbent geometry/reference/audio. Adapt research
designs only with an explicit compatible release/port evaluation, not paper-score
claims. Local-first:Pi,thenMac;cloud last and currently deferred. Zero training or
new pose calls.724tests+24subtests and6helper tests pass. No new video.

Latest goal-alignment review: docs/GOAL_ALIGNMENT_REVIEW.md supersedes the next-task
recommendation in the completed technique-response cycle. A bounded history repair
preserves acknowledged speech and reminder limits across changing references;
progress requires common-basis evidence, not reference movement alone. Old Healthfx
four-cue replay remains exactly unchanged. Current next proposal is one complete
cached-input coaching slice (116observations), before isolated expansion/training.
No new pose/model/audio calls or live integration in this review. See
docs/reviews/2026-11-09-goal-alignment/ for diagnosis, independent audit and checks.

Latest technique-response-v1: three parallel component adapters plus shared
response-history/causal queue and state-conditioned language. Original18 phrases
preserved;34 distinct combined strings,16 additional. Real cached stance/hip/torso
retention and21 fitted-bank positives preserved; progress/recurrence/overshoot/
stagnation tests are synthetic, not real trainee validation. Gemini3.8FlashHigh
reviewed text and sampled frames; unsupported reviewer spine/timing claims rejected.
Kokoro-82M Michael eight phrases transcribe exactly (47 words) via Groq Whisper;
measured-duration queue derivative preserves four cues. No newpose/refit/training.
716tests+24subtests pass,twoexisting skips. One shared Healthfx session/queue
replays allthree components at50.0/54.2/65.0/67.6s; independently audited.
Activity/person/view/attempt context supplied, not floor/walking detection.
No learned hip upper/reverse cue; no sourced torso lean-forward cue. Read
benchmarks/training-runs/2026-11-09/technique-response-v1/RESULTS.md and
review/ADJUDICATION.md before extending. Review2fps active/4fps disputed transitions;
no change to pose inference rate. No new video without useful new evidence.

# Mirror PT: current agent instructions

Latest coaching-dictionary-v1: 18 source-grounded variants across stance width, hip-back and torso inclination, from 8 relevant existing instruction recordings in a 10-recording screen. Read docs/COACHING_LANGUAGE.md and benchmarks/training-runs/2026-11-09/coaching-dictionary-v1/RESULTS.md. mirrorcoach/coaching_dictionary.py maps six explicit admitted performance conditions to affirmation/adjustment alternatives; natural_squat_teaching.feedback prioritizes warranted adjustments over unrelated praise. Variant choice is explicit, not per-frame chatter. Gemini 3.8 Flash High reviewed candidates; two final torso edits followed its critique. 619 full tests plus 4 subtests passed (2 skips), then 17 focused tests passed after final wording edits. No new detection/training/video/threshold changes or expanded real corrective-accuracy claim.

Latest accepted coaching-language update: Gemini 3.8 Flash High feedback is applied prospectively in mirrorcoach/natural_squat_teaching.py. Lowering: "As you lower, move your hips back and keep your chest up." Hip affirmation: "Good, hips back." Keep "Good stance" and the sourced stance adjustment. Read docs/COACHING_LANGUAGE.md before writing or reviewing new scripts. Use timestamped frames plus actual audio transcription for model-assisted review; challenge unsupported findings, preserve within-set timing and natural silence. Existing videos, measurement decisions and historical scores are unchanged; no new render or live integration is claimed. Seven focused teaching/scheduling tests pass.

Latest squat-guided-replay-v1: user-requested movement-following sequence on the exposed Healthfx demonstration. Existing teaching and initial stance correction, then Michael says lower down, “Good stance. Now stand back up,” and “Now try six squats.” Return and near-standing cues derive causally from cached MediaPipe Pose Full knee measurements; stance affirmation requires an existing retained match. No universal90-degree rule. Narrower/unknown stance alternatives are synthetic-tested, not real transfer evidence. Known exercise/view/person/window supplied; thresholds exploratory. Earlier coach/model/video preserved, redundant affirmations condensed in this presentation. No new posecalls/refits/training. Current52-second MP4: docs/review-videos/healthfx-guided-squat-michael.mp4; direct http://100.64.230.61:8768/squat-guided-v1/healthfx-guided-squat-michael.mp4 (Tailscale,24h).643tests+4subtests pass,2skips. Read benchmarks/training-runs/2026-11-08/squat-guided-replay-v1/RESULTS.md. User review pending; live/general recognition not validated.


Latest voice delivery: user selected Kokoro-82M Michael. The current52-second teaching/coaching video is docs/review-videos/healthfx-squat-coaching-michael.mp4, with all8original cue texts/times and the H264 visual stream exactly preserved; only the embedded voice changes. Direct private playback http://100.64.230.61:8768/squat-michael-v1/healthfx-squat-coaching-michael.mp4 (Tailscale; existing24-hour service). Same model tested twice on Pi5:1.325sload,2.315sfirst/2.278swarm synthesis for2.517s audio; no network/playback/concurrent-pose latency measured. Temporary Pi runtime, no persistent API.638tests+4subtests pass,2skips; no posecalls/refits/neuraltraining. Read benchmarks/training-runs/2026-11-07/kokoro-michael-coaching-v1/RESULTS.md.


Latest voice research: Kokoro-82M v1.0 quantized ONNX tested locally on Apple M1 Pro in an isolated temporary environment, with American male Michael and Adam reading the same coaching cue. Direct13-second video with embedded audio: http://100.64.230.61:8768/kokoro-voice-audition/kokoro-male-voice-audition.mp4 (existing Tailscale review service,24-hour limit). See benchmarks/training-runs/2026-11-07/kokoro-voice-research-v1/RESULTS.md. User preference and Pi5 latency are unmeasured; existing trainer voice and coaching remain unchanged. No pretrained weights or standalone audio in Git.


Latest squat-teaching-intro-v1: user-selected squat gets four source-grounded, naturally spaced introductory instructions, followed by the preserved Healthfx correction and affirmations. Current52second phone MP4 with American male audio embedded: docs/review-videos/healthfx-squat-teaching-and-coaching.mp4. Direct private playback http://100.64.230.61:8768/squat-teaching-v1/healthfx-squat-teaching-and-coaching.mp4 (Tailscale; existing24hservice). Read benchmarks/training-runs/2026-11-07/squat-teaching-intro-v1/RESULTS.md and SOURCES.md. Reusable SquatTeachingSession gives one introduction and can use a caller-supplied standing state; it does not detect standing/toe direction. Fitted model and prior coach unchanged; zero posecalls/refits/training. User wording review pending.636tests+4subtests pass,2skips.


Latest phone delivery: docs/review-videos/healthfx-squat-coaching.mp4 is the current29second exercise-only H264/AAC fast-start MP4 with4embedded American-male cues. Direct private playback http://100.64.230.61:8768/healthfx-coaching-v2/healthfx-squat-coaching.mp4 (existingTailscale required; existing24hreviewservice restarted,limits unchanged). Read PHONE_PLAYBACK.json under2026-11-06/reference-context-replay-v2. Prefer direct playable links and phone-compatible MP4 over GitHub blob preview; keep GitHub as archive. Trim to brief setup through3–5safterlastshownrep; demonstration videos need not contain3sets. No separate audio. Full-source WebM and historical scores preserved. No newposecalls/training.


Latest delivered reference-context-replay-v2: complete Healthfx109.60sWebM with American male audio,measurement overlays and4naturallyqueued cues. Same fitted reference bank6950ba79; known squat context supports approximate component matching without exact endpoint veto. Newtorso affirmation uses actual67.4/67.6reference matches; preserved stance/hip-start cues unchanged. All40torso samples retained,ownfamily excluded; zero newposecalls/refits/neuraltraining.631tests+4subtests pass,two skips;13protected hashes and oldStageB scores unchanged. Read benchmarks/training-runs/2026-11-06/reference-context-replay-v2/RESULTS.md,CONTRACT.json,AUDIT.md and FINAL_MEDIA.json. Final video: docs/review-videos/healthfx-approximate-reference-coaching.webm. This is a completed known-context offline replay,not autonomous arbitrary-video/live validation. Earlier failed endpoint criteria remain historical; no further experiment follows automatically.


Current governing clarification,6November2026: follow the **Approximate Reference Coaching Principle** in docs/TRAINING_PROTOCOL.md. We seek familiar approximate accepted posture patterns,not perfection. In a known squat exercise and comparable view,affirm the visible component when it approximately matches;otherwise recommend a sourced practice toward a compatible accepted reference. Keep cues specific and supported;normal variation does not automatically establish a defect. Exact position/phase recognition is supporting information,not a mandatory coaching gate within a known exercise. Evaluate useful advice prospectively;preserve old scores and the positive22/24known-bottom evidence without claiming the earlier frozen run passed. This documentation change starts no experiment.


Latest executed reference-posture-run-v1 STOPPED at frozen Stage B:37fit rows/8families,23calibration rows/4families; one reference fit/calibration,111new pose calls,no retries/neural training. Known-bottom affirmation22/24passes overall but one family4/6fails; endpoint recognition23/38fails; one neutral new cue and only1/1real guidance opportunity fail frozen gates. No Stage C,video delivery or promotion. Original13protected hashes unchanged. Read benchmarks/training-runs/2026-11-06/reference-posture-run-v1/RESULTS.md,STOP.json,FIT_RESULT.json and evaluation/CANDIDATE_SCORE.json. This supersedes older UNEXECUTED planning notes. Candidate6950ba79 remains rejected/private; old coach preserved. No automatic refit,retuning,new sources or training. Evaluation panel now exposed; sealedfinal untouched. Proposed next: read-only six-case endpoint-neighbourhood diagnosis,not an authorized run.


Latest user clarification: this development cycle must run end-to-end through preparation,reference fitting,evaluation and complete video delivery. A packet or fitted model alone is not completion. Read the End to end cycle completion contract in docs/REFERENCE_GUIDED_POSTURE_PLAN.md. Deliver actual fitted-model decisions,visible reference measurements and American male audio embedded in one complete playable WebM,verify media/regressions,upload to private GitHub and verify commit. No separate audio upload. A/B/C are internal checkpoints,not extra routine permission gates. Existing caps,split,scope and regression stops remain; failure is reported honestly,not substituted with an incumbent replay. No execution is claimed by this documentation update.


Latest user realignment,6November2026: accepted-pattern conformity IS the static posture coaching objective. Affirm within compatible learned regions; otherwise guide toward nearest compatible accepted region using sourced cue directions. Evaluate pattern matching,deviation measurement and instruction direction; no separate universal-correctness gate or exhaustive bad-form catalogue. Score position and posture separately; candidate rejection/silence counts as a miss on source-admitted opportunities. Read docs/REFERENCE_GUIDED_POSTURE_PLAN.md and2026-11-06/reference-guided-posture-realignment-v2/PROPOSED_SETTINGS.json. Scope,budgets,split and existing coach preserved. Planning only; no execution.


Latest user requested a THOROUGH PLAN for reference-guided static posture coaching: learn accepted positions,affirm within comparable references,otherwise guide the measured component toward a sourced accepted target. No exhaustive bad-form catalogue required. Read docs/REFERENCE_GUIDED_POSTURE_PLAN.md and2026-11-05/reference-guided-posture-plan-v1/PROPOSED_SETTINGS.json/READINESS.json. Proposed first fitted task: torso inclination at bottom of unloaded near-side squat,standing/neutral for position admission; preserve stance/hip-start. Proposed reference-neighbour model fitting is NOT neural fine-tuning. All new fits,inference and training remain UNEXECUTED; source/frame admission and exact run freeze still pending. Plan uses max20trainingpool sources,official split unchanged;no modelcalls or pixels from sealedfinal. Plan is not automatic execution approval. Two spoken categories remain affirmation and corrective guidance; internal missing/out-of-profile evidence can stay silent. Foot,tempo,movementmodel,spine and live work stay deferred.


Latest authorized measurement-driven-coach-v1 PASSED bounded Healthfx replay: reusable OfflineSquatCoach generated5events from112ordered measurements; queue delivered4spaced American-male cues,duplicate hip suppressed. No manually encoded cue times or old prediction outputs enter engine. View/position/placement/rep contexts still supplied; not autonomous arbitrary-video coaching. Raw torso3nonmatches retained; one torso cue does not cover later changes.588tests+4subtests pass,two skips;43inputs/686olderfiles/index unchanged. Zero pose calls/training. Read2026-11-05/measurement-driven-coach-v1/RESULTS.md. Current final WebM in docs/review-videos is2.58MB,VP9/Vorbis,clean decode. USER DELIVERY RULE: upload only final video with audio embedded; no separate audio files. Historical sample remains historical,never repeat. Foot,tempo,counts,spine and live work remain deferred.


Latest user authorization: compact final coaching review videos now belong in the existing PRIVATE GitHub repository. docs/review-videos/ contains5distinct WebM VP9/Opus final review derivatives (4.07MB total), source credits, hashes and an immediate American-male voice sample. This narrowly supersedes the earlier blanket video exclusion for final review derivatives only. Raw originals, intermediate/duplicate exports, private workout footage,weights and credentials remain excluded. Future completed review milestones should include one compact final video plus report; preserve historical versions/cues and mark the current three-component result. No public redistribution rights are asserted.


Latest user priority supersedes isolated hip-transfer gate: COMPLETE three-component replay now delivered (three-component-full-replay-v1). Entire original Healthfx109.69s displayed,109.6s15fps output; stance,torso,hip-start with American male Reed voice,4spaced cues. Cached geometry only49-72.8s; other sections explicitly unassessed. Raw bands/rates preserved,not population bell curve.575tests+4subtests pass,two skips;zero detections/training. Read2026-11-05/three-component-full-replay-v1/RESULTS.md and VERIFICATION.json. Do not reimpose isolated transfer as mandatory next gate. Foot remains deferred; no full-video autonomous/live capability claimed.


Latest user-authorized hip-start-repair-v1 passed one exposed cached initiation opportunity: at19.2s, "Good. You started the squat by moving your hips back." Separate experimental start-only policy; old full-descent hip policy and historical3/4failure unchanged. No current whole-form claim or production promotion. Zero detections/training;572tests+4subtests pass,two skips. Read2026-11-05/hip-start-repair-v1/RESULTS.md and CONTRACT.json. Next prospective check: same start task on one eligible cached recording. If it fails, user fallback is defer hips and retain stance/torso. Foot remains deferred; no new source run follows automatically.


Latest hip-five-transfer-v1 stopped on We Lift You:3/4supported hip affirmations,
one unsupported raw correction at21.6s; four remaining sources unrun. Nine new
pose calls,zero retries/training. Source-only review does not support the late
correction; the initial setup was already hinged and a whole-pattern label does
not prove hip displacement must remain behind that anchor at every depth. Read
2026-11-05/hip-five-transfer-v1/RESULTS.md,CONTRACT.json,SCORE-B1-PSPaVhFs.json,
STOP.json and evaluation audit. Old controls/686files/index preserved;567tests+
4subtests pass,two skips,existing warning. Process error: frozen90min wall cap
was already exceeded when the9-call pass started after an interrupted turn;
ledger created27,389s after freeze. Do not call it within budget or silently
reset a frozen window. No further inference followed. Foot direction remains
deferred. Next candidate: cached hip-anchor/depth semantics; no automatic run.

Latest user steering: DEFER foot direction and move on. Do not continue foot
calibration,view-condition research or foot-rule changes. Preserve completed
foot evidence and old scores. Resume the remaining five existing recordings as
a separately frozen HIP-BACK posture task using the tested setup-selected leg
lock; no training. Foot failures are not retroactively rescued. Protect stance,
torso,Healthfx,PureGym,FITTR and all prior outputs. Assess only eligible side-view
lowering; record unsuitable views as coverage gaps,not form faults. Stop genuine
coaching/retention regressions. No tempo,counts,spinal-rounding or live work.

Latest foot-view-conditions-v1 completed with zero new inference/training.
One specified metric foot-direction route needs validated plane geometry,
ground-axis endpoints(or height correction),independent body frame,matched
camera/transforms and error bounds.0/39cachedXHIT/FITTRrows document all inputs;
this is a measurement gap,not bad form. Six synthetic paired scenes recover12
angles within1e-8degrees;12missing/mismatch guards reject. Conditional arithmetic
is not real-camera reliability. Read2026-11-05/foot-view-conditions-v1/RESULTS.md,
CONTRACT.json,SCOPE.md,CACHED_VIEW_RESULTS.json and geometry/preservation audits.
583combinedtests+4subtests pass,two skips,existingwarning;656priorfiles/index,
sevenroot/fivegeometrylocks and alloldoutputs/71+22ledgers preserved. No coaching
promotion. These metric requirements are NOT universal prerequisites for
qualitative PT advice. Nexttask must explicitly choose calibrated geometry or
an independently evaluated qualitative view/task;no automatic capture,training,
newinference or reopening the5stopped sources.

Latest cached-foot-audit-v1 completed with zero new inference or training.
Six matched pixel/landmark samples have plausible shoe-axis alignment. Eight
frozen vector combinations reproduce the XHIT sign flip: changing the estimated
left-foot vector alone is sufficient; body-axis changes alone are not in this
pair. One projected endpoint-spread descriptor is corner-stable on39/39exposed
positive frames(22XHIT/17FITTR). This is a limited descriptive pass, NOT foot-yaw
or coaching validation: a parallel-feet perspective control also gives positive
fan. No coaching rule was replaced. Read2026-11-05/cached-foot-audit-v1/RESULTS.md,
CONTRACT.json,CANDIDATE_RESULTS.json,geometry/RESULTS.json and final audits.
626priorfiles/index/nine locks and all old outputs/71+22call ledgers preserved.
576combined tests+4subtests pass,two skips,existing warning. XHIT8/22+14wrong
corrections remain frozen; five later sources remain untested. No automatic
promotion, additional source evaluation, new inference or training follows.

Latest squat-six-transfer-v1 stopped on XHIT, first of the six authorized sources.
Frozen visible outward-foot expectation:8/22supported affirmations,14/22unsupported
"Turn your toes slightly outward." corrections. First proposed cue is wrong;
no new audio.22pose calls,44packet frames skipped before inference,no retries or
training. Five later recordings remain unopened/unrun in this cycle. Read
2026-11-05/squat-six-transfer-v1/RESULTS.md,CONTRACT.json,EVALUATION_RULES.json,
SCORE-xqvCmoLULNY.json and evaluation/POST_RESULT_AUDIT.json. Left estimated3D
outward sign crosses zero despite stable visible shoe/2Daxes; precise cause is
unisolated. Do not label a form fault,retune or rescue with continuity:initial
classification was already wrong. Healthfx/PureGym/FITTR/stance controls unchanged;
596priorfiles/index and11case hashes preserved.576combinedtests+4subtests pass,
two skips,existingwarning;engineering pass does not rescue coaching failure.
Proposed next:cached camera-conditioned shoe-axis measurement audit with XHIT
and preserved positive controls. NOT executed;no automatic new calls or training.

Latest visible-leg-lock-v1 PASSED the user-authorized cachedPureGym task:setup3.6
keepsoldleftifusable,otherwiseusable right;right24/26/28/30/32selectedonce and
lockedthrough17postsetup samples.3earliersamples remainpreselection.4/4frozen
endpoints give"Good. Your hips are moving back as you lower.";one proposedcue,
no newaudio. Healthfx retainsleftandexactoriginalmeasurements/all4components/
fiveoldspeech events.557main tests+4subtests pass(12new),two skips,existingwarning.
578priorfiles/index+10inputhashes unchanged,zero newposecalls/training/downloads.
Read 2026-11-05/visible-leg-lock-v1/RESULTS.md,CONTRACT.json,REPLAY.json andworker
preservation/evaluation audits. OldPureGym0/4/FITTR17/17 stayfrozen;newcachedpass
doesnotrescoreoldfailedcycle or validate anothernewsource. Contextprovided;
no productiondefaultchange. Remaining6developmentcontentsstillunopened/unrun.
No automatic nextcalls/training/expansion;freezeanynextboundedtask separately.

Latest squat-reference-expansion-v1:12reference sources reviewed/72sparseframes,
8development tests selected from training_pool;onlyearly2opened/tested. GateFAIL:
FITTRfeet17/17eligible AFmatchesvisibleoutwardboots;PureGymhips0/4usable despite
visiblebackmovement.71newposes,zero retries/training. Fixedmodel-leftkneeminvis
0.3824–0.6629below0.8;otherlegchain0.9424–0.9917. No changedchaincoachingrun.
Read 2026-11-05/squat-reference-expansion-v1/RESULTS.md,CONTRACT.json,EARLY_RESULTS.json,
INFERENCE_LOCK.json andgeometry/PUREGYM_DIAGNOSIS.json.565combinedtests+4subtests,
two skips,existingwarning;locks/537historicalfiles/index unchanged. Remaining6
testcontents UNOPENED/UNRUN;no automaticextension,retuning,chainchange ortraining.
12references reveal acceptedforward/slightoutfeet and mixedviews/depths;no
universaltoe/stance/torso bandcreated.45native referenceframes prepared butnot
inferred because no usefulpooledcriterionwasjustified. Nextproposal:cached-only
visiblelegselectionatsetup,lockacrossmovement,preserveHealthfx;NOTexecuted.

Latest stance-continuity-v1 PASSED supplied-evidence state replay: supported49s
widening and54.4s affirmation preserved;3preconfirmation flags make no freshcue,
4postconfirmation flags retain matching placement;realshoe pivot62.8 resets.
Read 2026-11-05/stance-continuity-v1/RESULTS.md,CONTRACT.json,REPLAY.json and
evaluation/SOURCE_LABELS.json.15unit+2replay tests,545fullsuite+4subtests pass,
two skips,existingwarning.537protectedfiles/index unchanged,zero newposecalls
or training. Change/confirmation signals are supplied,not automatically detected.
PriorV2speech alreadyavoided latewidening;no measured speech-error reduction.
Historicalrawflags/rates unchanged. User authorized20existingtraining-poolsource
expansion:12reference/8family-separateddevelopment sources. Freeze criteria first;
first2tests are an earlygate,systematicfailure stopsremaining6. No training,
officialvalidation/finalexposure,newacquisition or automatic scope expansion.

## Evidence Continuity Principle

Retain the last clearly observed state until clear evidence shows a change,
within the same person, exercise and continuous observation context. Temporary
occlusion, missing landmarks or detection jitter are not evidence of poor form.
For squat stance, establish foot placement during setup and retain that assessment
through the set unless actual repositioning is observed. Do not mistake changing
estimated ankle coordinates for moving feet. Never assume correctness for a state
that was not established, or carry a fixed-state assumption into moving joints.
See docs/EVIDENCE_CONTINUITY_PRINCIPLE.md for limits and reassessment rules.
The bounded state policy is implemented and tested with supplied evidence events;
automatic change detection remains unvalidated. Historical measurements, criteria
and results remain unchanged.

Latest four-component-measurement-v2 COMPLETE:math/currentreferenceoverlay+audio,
112dense5Hzsamples from one existingHealthfxrecording,6exactcachedanchors,
110newdetections,no training/retuning. Independentlyadmitted49/50s narrower
setup gives real"Move your feet a little farther apart.";relativewidth0.5978/
0.5845ofselectedtarget. Stablematch54.0/.2/.4s gives laterstanceaffirmation.
Read RESULTS.md,PER_REP.json,MEASUREMENTS.json,SCHEDULE.json,MEDIA_VERIFICATION.json
and VERIFICATION.json. Five spokenmessages(1realsetupcorrection+4affirmations),
nooverlap;video/audio private,outofGit.541combinedtests+4subtests pass(528main,
8metric,5overlay),two skips,existingwarning. Oldpolicies/results/index preserved.

Actualrates:notallframesmatch. F1stance22/28,feet28/28;F2stance18/20,feet18/20;
S1hips12/12,lowtorso1/4;S2hips10/10,lowtorso3/3. Othercomponents/viewN/A.100%
eligiblecoverage is not full-rep/full-bodycoverage. Offgrid4anchors excluded.
Thesearecriterion-matchrates,notcorrectnessaccuracy or anempiricalGaussian.
S1torsodeparturesare≤1.107degrees beyondtheheuristicband,not5degrees or proof
ofbadform. Stance/foot flagsnearstanding/turnsneedmeasurement/contextaudit;
do notsilentlyretunecriteriaorvoiceeveryflagasavalidatedfault. Newcorrective
speechfocuswas the independentlysupportedstance setup;otherdenseflagsretained.
V1fourpositivecheckpoints did notestablishwhole-setacceptance. Nextsmallquality
gap is stability/interpretationofexistingflaggedmeasurements,notanothermodel,
sourcecollectionortrainingrun. Spinalrounding remainsoutscope.40minwallallowance
was exceeded duringassembly;recordedhonestly,nomoreinference/searchfollowed,
already-authorizedmedia/verificationcompleted. No automatic nextcalls/training.

Latest four-component-set-replay-v1 completed on one continuous Healthfxsource
49–72.8s:4selectedchecks agree with visible positive execution;4Englishspoken
affirmations fit sequentially with1.6–4.647squietgaps,zerooverlap/discards.
Exactly2newfrontdetections plus3cachedsideposes,unchanged4policies.528tests+
4subtests pass,twooptional skips,existing warning. Read its RESULTS.md,raw
decisions,SCHEDULE.json,MEDIA_VERIFICATION.json and VERIFICATION.json. Source
front/sideview windows explicitly supplied;not everyframe/rep assessed. No actual
correction was triggered;correctionqueue behavior has24syntheticunit tests.
No per-rep acceptance rate or fittedbellcurve exists in that completed replay.

Latest user now authorizes a separately bounded child:mathematical lines,current
measurements/storedreferences/tolerances and per-rep reference-match coverage;
find/test one real corrective opportunity from the existing100collection(one
component is enough). First admitted candidate is the sameHealthfx49–50s narrower
setup toward its selected55.2s stance,with unchanged10%reference criterion.
Independent source/rep-window review is in four-component-measurement-v2/;no new
inference yet there. Use existing source/processor/assets;freeze newcall/data caps
and expectedlabels before testing. Preserve v1sparse outputs;do not retroactively
claim allreps accepted. A tolerance band is not a learnedGaussian or proof of
correctness;differentviews/depths require expliciteligibility. Spinalrounding,
training,new sourceacquisition or modelchanges are not part of this request.

Latest user-authorized torso-inclination-feedback-v1 PASSED its partial baseline:
one real Healthfx67.300s positive =>"Good. Keep your chest lifted.";two explicitly
synthetic anglecontrols =>"Lift your chest a little." No new model calls/training.
Read its RESULTS.md,CONTRACT.json,SUMMARY.json and VERIFICATION.json. Selected
same-view low-squat reference65.666667s,target27.02464degrees,experimental band
23.55278–30.63817degrees from +/-1deliveredpixel midpoint sensitivity. This is
not calibrated pose error,universal technique or independent/blindvalidation;
both reference/current angles were exposed before criteria preparation. No
post-testretuning. Runtime uses currentgeometry+storedcriterion,known exercise/
view/position context;automatic context detection is not validated. Below-band
opposite-direction cases stop internally;do not issue the chestlift cue there.
New mirrorcoach/torso_inclination.py is isolated,no productionroute enabled.
10newpolicytests+504fullsuite+4subtests pass,two skips,existingwarning.
104protectedfiles and old components unchanged. Four components now each have
real positive example feedback:4/4prototypecoverage,NOT full real correction or
combined-video validation. Foot/hip/torso real required-adjustment accuracy remains
unmeasured. Next gap is a real supported adjustment at comparable context;no
automatic calls/sourceacquisition/training follows. Spinal rounding is explicitly
out of the user's scope;do not reopen HMR2/SMPL/GPU work for this inclination task.

Latest user clarification selects TORSO INCLINATION: hip-midpoint to shoulder-
midpoint lean toward a professionally demonstrated pattern,not spinal rounding.
Three workers completed source/cached-geometry/evaluation preparation under
torso-inclination-v1/:6cached observations,4isolated tests;494fullsuite+4subtests
pass,two optional skips,existing warning. Zero new inference/training/downloads.
No coaching test/output or normative angleband established. Emily 'upright' cue
is side-oblique,not sideviewcalibration;Athletic forwardlean is compatible with
its narrated flatback. Source speech/qualifications not independentlyreverified.
Next prerequisite is one selected near-side Healthfx pattern at defineddepth/view,
with explicitmatchtolerance/uncertainty before scoring a separatecurrentexample.
Read root RESULTS.md and evaluation proposal;no automatic newcalls/training.
No HMR2 GPU/SMPL asset work is needed for this scoped task.
Use existing scripts/audit_squat_motion.py features() where suitable;account for
pixel aspect ratio,crop/resize,camera roll/view and comparable squat depth/variation.
Do not turn 'upright' into vertical or a universal angle,or differing good examples
into defects. A selected-pattern match is narrower than universal good/bad form.
Two English coaching outcomes remain affirmation or sourced directional adjustment;
internal unsupported evidence must not be silently praised. Preserve all earlier
stance/hip/foot/spine results. This clarification supersedes the full-spine asset
next-action discussion below for the present inclination task.

Latest authorized spine-head-probe-v1 completed two pretrained HMR2 image forwards.
Read its RESULTS.md, CONTRACT.json, SUMMARY.json and VERIFICATION.json under
benchmarks/training-runs/2026-11-04/. Head-only rotation smoke PASSED; no body model,
joint coordinates, visible-curvature judgement or coaching validation. Healthfx
higher/lowered positives return finite proper local spine1/2/3 matrices. Their
angle magnitudes are rig-relative, not measured spinal curvature or cue thresholds.
Two forwards only, no retries/training; weights and 63 protected files unchanged.
CPU forwards 8.97/6.37s, peak RSS about2.82GB. Seven helper tests and494fullsuite
tests+4subtests pass,two skips,existing warning. Setup/download/loader repairs
are recorded separately from the frozen inference budget; no hidden image calls.
Pinned source MIT notices retained; official checkpoint author SHA verified.
No separately licensed neutral SMPL asset downloaded/terms accepted/body buffers
used. Full joint-coordinate path needs authorized separate asset access, then
visible-shape evaluation; attribution alone is not permission. Do not manufacture
points, map these two positive rig estimates to straight/rounded or claim back
coaching works. Stance preserved,hip/foot affirmation evidence stillpartial.
No automatic extra calls/training/body-asset download follows this completed probe.

Previous cycle (frozen history; spine installation status below is superseded):
Latest separately authorized foot-runna-crop-v1 PASSED after exactly1detection:
"Good. Keep your toes slightly turned outward." FrozenRunna16.76s crop
[280,25,450,480]=>170x455losslessPNG,retainswoman's fullbody/bothshoes,excludes
trainer. Samefoot rule/model/configuration;actorbox transformed to cropped pixel
coordinates beforecall. Constructor0images,no retry/resize/training. Source/crop
pixelhashes and42protected stance/hip/priorfoot files verified unchanged.
3isolatedtests+494fullsuite tests+4subtests pass,two skips,existing warning.
Read benchmarks/training-runs/2026-11-04/foot-runna-crop-v1/RESULTS.md and ACTUAL.json.
OriginalFD2wrong-person failure andFD3UNRUN stay frozen;new positive does not
retroactively rescue that run. Feet now have2selected positive examples including
the croppedRunna;real adjustmentaccuracy and general automaticperson selection
remain unvalidated. Stance/hip results preserved,no nextcall/training authorized.
Back/spine remains candidatefeasibility,not installed/tested;see its plan before
any setup. Samecoaching framework is reusable,but backmeasurement is not ready.

Current user scope:preselected bodyweight squat,with4components:stance width,
foot direction,hip positioning,and back posture. English only;two coaching
outcomes:specific affirmation or sourced-practice adjustment. No tempo,glasses,
count or exercise-recognition work. User explicitly authorized3workers for feet,
hips and separate spine-landmark investigation,then conditional baseline execution.
For feet/hips,a trainer instruction defines a practice assessed on the CURRENT
person/image/movement. No runtime trainer target image,same-person paired-demo
prerequisite,wrong-form catalogue or mandatory manual timestamps/reviewer.
The earlier reference-relative stance task stays unchanged;do not silently alter it.

Latest hip-practice-baseline-v1:2/2real following windows (Healthfx/Washington)
give "Good. Your hips are moving back as you lower." Two synthetic controls
select "As you lower, move your hips back." Real not-following accuracy UNMEASURED.
Zero new model calls/training. New isolated policy uses knee-bending evidence and
hip-back direction,not the old hip-down/cue-phase gate. Old Washington W1FAIL and
W2UNRUN remain frozen. This is partial hip coaching,not a completed second component.

Latest foot-practice-baseline-v1:body-relative world-landmark hypothesis,FD1Form
First outward-foot affirmation passes;FD2Runna stops because detector selects
male trainer instead of intended woman. No foot prediction emitted onFD2;FD3Navy
UNRUN. Exactly2of3allowed new detections,no retries/training/retuning. Inspect
FD2overlay/person-selection error before next work. No automatic crop/rerun or
spending the remaining call. This is partial feasibility,not correction validation.
494tests+4subtests pass,two optional skips,existing warning;new code isolated.

Spine plan:spine-landmark-plan-v1 pins HMR2.0b/4D-Humans candidate only;no assets,
deps or inference. Separate SMPL terms/assets and suitable image evidence remain
unresolved. Inferred spine1/2/3joints are not validated vertebral curvature.
Read squat-components-v1/RESULTS.md and the two actual baseline results under
benchmarks/training-runs/2026-11-04/. Overall stance remains the1completed narrow
offline component;hips/feet partial,back feasibility only. No automatic training,
new source/model acquisition or restart of old12/36update/rejected branches.

Latest stance-affirmation-v1 completed:baseline2/4 to4/4 UCLA windows,plus2/2
Royal Navy cases. Two outputs:"Move your feet a little farther apart." and
"Good. Keep your feet at that width." One new pose detection of3allowed,zero
training/generative calls/new videos/retuning. Existing pose/comparison/gate files
unchanged;new two-message policy isolated. Read RESULTS.md,CONTRACT.json,
CACHED_RESULTS.json,TRANSFER_RESULTS.json and VERIFICATION.json under
benchmarks/training-runs/2026-11-04/stance-affirmation-v1/.475tests+4subtests pass,
two optional skips,existing warning. Review artifacts ignored,not in Git.
This passes selected same-person-reference stance SETUP examples on2exposed
recordings,not universal stance or whole-squat correctness. No third coaching
response in this scoped pilot;unsupported inputs stop execution rather than
being praised. No training follows automatically. Missing affirmation was a
response-policy gap,not a demonstrated neural deficit. Future training must
target a measured gap with source-separated data and proposed settings first.
Preserve this completed component;old12/36update and joint hip/knee plans remain
on hold. No automatic next experiment or body-part expansion.

Latest authorized hip-only English check completed exactly two responses from
unchanged152 on existing Healthfx64.600/65.667s frames,both orders.0/2direction
passes:forward order confuses vertical placement and says hips below feet;reverse
order says farther back instead of forward and repeats to80-token cap. Both English.
Read benchmarks/training-runs/2026-11-04/hip-only-english-v1/RESULTS.md and raw
response JSON. No retries/training/optimizer/new images. Weights/files unchanged.
465tests+4subtests pass,two optional skips,existing warning. This exposed-pair
observation is not a coaching gain or general visual failure. The older joint
hip/knee semantic preflight remains UNRUN;this narrower check does not replace it.
Stop here;no automatic training or new experiment. Existing12/36update proposals
remain on hold. Consider the already-working geometry path before further VLM
adaptation;any next task needs its own bounded authorization.

Latest authorized training-readiness cycle:hip-pattern-readiness-v1 completed
four existing recordings,ten frozen hip-back/knee-bend endpoint comparisons and
20unchanged-step152forward scores. Read its RESULTS.md,CONTRACT.json,SUMMARY.json,
READINESS.json and PROPOSED_SETTINGS.md/JSON under benchmarks/training-runs/2026-11-04/.
Baseline3/10comparisons correct under both answer mappings;8/20individual conditions.
Only similar-pose controls pass robustly;all unconstrained top tokens were The.
This is unreliable constrained comparison,not proof of general visual inability.
Actual H+/H-processor patches/order verified exactly with no extra model call.
No optimizer/backward/update/new checkpoint. Model/152files/in-memory weights
unchanged.462tests+4subtests pass,two optional skips,existing warning.

Proposed settings are REVIEW ONLY:12updates maximum in independent posture adapter,
12fit prompt rows from3candidate-fit source families;8diagnostic rows from exposed
Healthfx family excluded from optimizer. All official roles/history unchanged.
Before any training,after settings review:two frozen plain-English comparisons;
if native comparisons pass,skip label-interface training. Otherwise only proceed
if source/input/four-option-loss/isolation preflight passes. Checks4/8/12;protect
H=,W=,M= and exact original activity/standing behavior. No automatic training,
new calls,acquisition,settings change or revival of old36update/rejected branches.
Await user review of PROPOSED_SETTINGS and semantic preflight before execution.

Bounded context/delivery parent-v2 remains passed;larger personal-trainer objective
open. Posture first,speed deferred. This readiness work is data/baseline evidence,
not better posture coaching. See docs/NEXT_INCREMENT.md for the review gate.

This file and `docs/TRAINING_HANDOFF.md` supersede historical next-action notes.
Read the handoff, `docs/TRAINING_PROTOCOL.md`, and the latest committed cycle
results before changing the project. Jose resumed bounded development after the
archive on3November. The latest repaired-task run completed and was rejected.
Read its results before declaring another run; no automatic budget extension,
new acquisition or restart of rejected weights follows.

Latest continuation: Jose approved repaired-task-v1 settings and conditional
training. Runner implemented/tested; actual input/mask and baseline preflight
passed. Run stopped at47of94maximum updates when same old correct activity cases
fell6/6to5/6(zawXRtyOTuA-2-6:squat to insufficient_view).12/24checks passed.
Candidate branch199is rejected;152remains incumbent. No post-regression fit or
exposed diagnostic inference ran; terminal posture improvement is unmeasured.
Read benchmarks/training-runs/2026-11-03/repaired-task-run-v1/RESULTS.md first,
then the unchanged repaired-task-v1/CONTRACT.md,EVALUATION_LOCK.json and settings.
No automatic extension or restart. Preserve exposed roles and historical scores.

Latest planning: retention-isolation-proposal-v1 analyzes saved traces and proposes
an immutable152activity route plus an independent posture adapter. Read its
ANALYSIS.md and PROPOSED_SETTINGS.md before further work. Proposed9posture rows,
fresh Adam with bias correction/full-completion loss,36update ceiling,checks0/6/12/24/36; no new model
calls, implementation or training occurred in that planning cycle. Await the
user's settings review; never reinterpret the prior94update approval as approval
of this different architecture/objective. Historical criteria and199rejection stay.

## Product and learning contract

Build an offline-tested personal trainer for standard bodyweight squats, eventually
using the reflected wearer seen through Meta glasses. Movement coaching is the
priority; repetition counts, tempo and set tracking are additional requirements.
Camera streaming and simultaneous speech were previously demonstrated, but a
reliable integrated form coach has not been demonstrated. Live integration is
currently deferred.

Learn positive, recommended movement patterns and source-grounded trainer
instructions. A catalogue of bad form, a separate human judge, or more manual
user timestamps is not a prerequisite for development. Keep multiple acceptable
patterns and exercise contexts. Frequency is descriptive, not proof of correctness,
safety or injury probability; no single Gaussian or universal torso angle is assumed.

Use trainer transcripts to choose relevant teaching themes. Link instructions to
actual visible execution, intended person, phase, exercise variation, load, support,
view and visibility. Narration can precede demonstration. A prescribed ideal does
not prove an observed defect. Separate positive reference, setup instruction,
maintenance, rest/transition and insufficient-view examples. Preserve raw source
language and ASR uncertainty; new student instructions and outputs are English only.
Do not manufacture spinal curvature, bracing, foot pressure, pain or injury labels.

Earlier experiment: field-balanced-v1 (same full-body control inputs, equal mean
activity/cue value loss) stopped after12updates at branch164: same old correct
cases6/6→3/6,positive fit instructions0/4. Development inference skipped at failed
fit gate. Read benchmarks/training-runs/2026-11-03/field-balanced-v1/RESULTS.md.
Earlier torso48-update branches also rejected. Step152 remains the narrow
incumbent, not a validated coach. Do not resume rejected164,188,199,200,206,255,264
or304 branches by step number; verify lineage and hashes.

## Architecture and ownership

- Pi: source collection, registry, captions/ASR preparation, reviewed source ranges,
  synchronized crops/frames, and verified backups. Pi assets are not in Git.
- Mac: MLX neural fine-tuning, evaluation and consumption of checked Pi packets.
  Do not duplicate source preprocessing or transfer entire new videos when reviewed
  sections/frames suffice.
- University Qwen: optional cached text preparation using the existing authorized
  endpoint. It is not a remote optimizer, mandatory judge, or permanent dependency.
  No local teacher-Qwen comparison is requested. Credentials stay out of files,
  command arguments, reports and Git. Do not modify the retail app or VPN.
- No credentials, raw source media, tensor weights, optimizer tensors, signing
  assets or private workout databases belong in Git. Store hashes, locations and
  recovery instructions. No permanent deletion is authorized by this handoff.

The user owns the Mac and Pi. Use their existing authorized connections. Do not
create keys, accounts, services, tunnels, access policies or security exceptions.
Tailscale reauthentication must use the normal user approval flow. Reverse
Pi-to-Mac access must be described as tested, failed or unverified; never inferred
from working Mac-to-Pi SSH.

## Dataset, evaluation and retention

The authoritative source split is
`benchmarks/training-runs/2026-11-03/family-split-v4.json`: 100 unique source
recordings, 70 training-pool, 6 exposed diagnostic, 9 validation and 15 sealed final
sources. The intended 70/15/15 grouping includes the six exposed sources in the
monitoring allocation; they are not fresh validation. Group related publishers,
people, reposts and derivatives together. Publisher labels do not prove independent
people. Windows, task responses, paired views and optimizer updates are not videos.
Do not train or teacher-label final sources. Local pilot holdouts within the
training pool do not change official roles or become untouched final tests.

Evaluate source-supported cue precision, applicable opportunity coverage,
standing/hold/visibility behavior, language and exact previous capabilities.
Unit tests and declining training loss are not coaching accuracy. Preserve the same
previously correct cases, not an aggregate count that hides swapped regressions.
A null correction field does not make an unsupported cue acceptable.

The user requested best checkpoint plus one validated rollback and a temporary
candidate. That cleanup was not implemented: the audited Mac workspace contains
24 checkpoint directories with 48 adapter/optimizer files. No checkpoint has
passed general coaching validation, and there is no established validated coaching
rollback. Preserve the actual inventory; do not claim the requested retention
count or delete checkpoints without exact authorization. A new field-balanced
candidate and the rejected repaired199candidate are retained separately in ignored Mac storage; no new Pi backup or
validated rollback is claimed.

## Work and reporting protocol

Prefer the smallest useful increment: one observable behavior, one explicit
question and one planned change. Set effort/data/model-call/compute caps, an early
behavioral check, success/stop criteria and protected capabilities before execution.
Reuse verified assets; expand only after a demonstrated useful result on the
current scope. Separate perception evidence from coaching quality and generalization.
Negative results are bounded learning, not positive product progress; do not repeat
failed work without a distinct evidence-backed hypothesis. Minimize expected loss
of effort while keeping sufficient evidence and honest uncertainty. Avoid both
unbounded execution and repeated speculative planning. Read the smallest-increment
section of docs/TRAINING_PROTOCOL.md and docs/NEXT_INCREMENT.md.

The narrow observation probe in docs/NEXT_INCREMENT.md ran after user approval.
It stopped after one invalid echoed-choice answer; three cases were not run.
Read benchmarks/training-runs/2026-11-03/knee-pair-probe-v1/RESULTS.md. No training
or checkpoint change. No visual-capability conclusion or automatic rerun follows.
Subsequent user-authorized landmark inspection used the same two images and the
existing Full pose model, two detections only. Model-left23/25/27selected inAand
locked forB; overlays support pair consistency and greater bend inB(160.6to92.0
projected degrees). Read knee-landmark-inspection-v1/RESULTS.md under the same
training-runs date directory. No anatomical calibration, continuous tracking or
coaching validation claimed; no training or automatic next source follows.
User then approved one different existing recording under the same two-detection/
30-minute cap. Athletic side-view squat transfer attempt failed in the Pose
constructor (NSOpenGLPixelFormat/kGpuService), before any detector.process call.
No retry or stageB; zero detections and no accuracy verdict. Read
knee-landmark-transfer-v1/RESULTS.md under the same date. Original positive
Healthfx result unchanged. Runtime initialization must be checked before a future
separately authorized inference attempt; no training or new acquisition follows.
Subsequent user-authorized runtime repair passed constructor-only preflight in
the approved unsandboxed context (zero images/process calls), unchanged assets.
Same Athletic pair then processed exactly twice: A plausible foreground leg,
166.3projected degrees,min visibility0.960; B returned no pose. No retry/training;
comparison inconclusive, not passing. Read knee-landmark-transfer-v2/RESULTS.md.
Next proposed single change is identical side-padding removal retaining the
whole person in both images; unexecuted and not automatically authorized.
That single padding change was subsequently user-authorized and passed locally.
Same pair,crop[136,0,248,192],only pure-black columns removed, retained pixels
losslessly preserved. Exactly two detections,model-left23/25/27plausible in both:
161.8to72.3projected degrees,min visibility0.948/0.961. Baseline Bno-pose becomes
usable; no generalization,calibration,continuous tracking or coaching claim.
Read knee-padding-probe-v1/RESULTS.md. No training or retries. Proposed next is a
small fixed sequence to check temporal consistency/timing,not an authorized run.
That sequence was user-authorized and completed with four fixed existing samples,
two exact cached results and two new detections. Same crop/chain plausible at all
four; angles161.8/88.9/72.3/170.4support sampled bend/unbend ordering. Read
knee-sequence-probe-v1/RESULTS.md. Precise tempo and continuous tracking unmeasured;
2.367s is only sample-window span. Proposed next is a denser Pi-prepared same-section
packet and bounded timing check; unexecuted,no automatic training/acquisition.
That dense same-section test was then user-authorized and passed locally:
31Pi-prepared native10Hzframes,1.2MBpacket,unchanged crop/model/leg,31usable poses,
min visibility0.9196. Frozen reference-band crossings bracketed within0.1s.
Band-to-band lower0.6–0.8s,lower-region0.9–1.1s,rise0.4–0.6s are operational
intervals,not full phases,stationary pause or independently verified timing error.
Read knee-dense-timing-v1/RESULTS.md.31detections,no retries/training. Next proposed
reference/known-tempo-change check before speed advice is not automatically authorized.
That reference/tempo-response probe was user-authorized and passed5/5synthetic
phase-clock replays plus10/10protected contract controls,zero new model calls or
training. Specific slower/quicker phase wording and silence are tested offline.
Read tempo-feedback-probe-v1/RESULTS.md. Legacy Marine cache is smoothed world-space,
Athletic uses static2D; do not mix their timing calibrations. Proposed next is a
compatible static2DMarine reference extraction,not an automatically authorized run.
That extraction was user-authorized and completed45/45poses,minimum visibility
0.991,but reference suitability failed dense review:near-bottom projected hip–knee
span6–8pixels and132→150→131degree jumps. Shared2Dextractor/bands alone do not
establish reliable cross-view tempo advice. Read marine-static2d-reference-v1/
RESULTS.md. No advice/training/retries/deletion;user resolved storage personally.
Proposed next:cached pelvis-to-ankle vertical motion timing with existing reviewed
events/clock controls,zero new pose calls. Not automatically authorized.
The36update isolation proposal and broader model-comparison/coaching plans are
on hold. This protocol edit authorizes no model call, training or new acquisition.

Before a future authorized training run, provide 6–10 numeric settings with
previous versus proposed values and reasons. Wait until the parent confirms that
settings were relayed when working through a parent thread. This is a reporting
requirement, not a new approval request for each routine step. Read the complete
checklist in `docs/TRAINING_PROTOCOL.md`.

At each cycle start, inspect status, branch and remote; fetch safely and read current
versioned guidance. Preserve unrelated dirty work; never reset, blindly pull,
force-push or start duplicate jobs. The user requests a scoped commit and push at
every completed cycle to the existing private repository. Verify destination and
privacy, scan the staged scope, exclude secrets/media/weights and verify the remote
commit afterward. Git history and compact reproducibility records are durable
project memory. Never claim an unverified push succeeded.

Run `.venv/bin/python -m pytest -q` after meaningful Python changes. Integration
tests require loopback permission. Latest development suite:422tests plus four
subtests and two optional Pillow tests skipped there but passed in the existing
image environment (archival348), with one pre-existing configuration warning. These are engineering
tests, not a neural quality benchmark. Do not install new dependencies, incur
compute costs, upload media, change production defaults or alter security settings
without the relevant authorization. The latest pilot used only existing local assets.

Historical guidance is retained in `docs/history/` and Git history. Its old pending
runs, bilingual objectives, reviewer gates and setup instructions are historical,
not current instructions. User instructions received later take precedence.


Network follow-through ended without direct Pi university authentication.
OpenConnect 9.12 remains installed, but no client/tunnel is running and routes/DNS/
Tailscale are unchanged. Do not restart credential attempts. Pi-to-Mac SSH and
university transport through Mac work; authenticated inference was not re-proven
in this network task. Read `docs/CONNECTIONS.md` before any new access work.

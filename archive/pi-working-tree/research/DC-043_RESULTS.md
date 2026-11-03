# DC-043 — transcript-led teaching priorities

## Finding and corrected next objective

Standing-return was selected because it was tractable, not because this teaching corpus made it central. The user corrected that selection. Preserve DC-042 as an existing opt-in component; do not make it the main coaching objective.

Audited all **171 raw ASR segments across7 videos**:the5 Nunzi clips plus2 previously licensed/public-domain-notice instruction sources. Annotated **32 squat-teaching episodes and4 excluded warm-up episodes**. Five Nunzi videos are **one instructor/style group**, not five independent votes. Gates and the BOST instruction team add2 distinct source groups; credentials/diarization are not newly verified.

The next implementation target should be **a stance-conditioned, phase-aligned positive descent-and-bottom-range reference for the selected standard bodyweight squat**, keeping knee/foot coordination and torso control as core coverage objectives. Do not substitute another easy minor observable when a core theme has a measurement gap. No model/runtime code or new benchmark was added in this audit.

## Ranked evidence matrix

A is the primary teaching bundle, with no internal injury/safety ranking. B applies only to a selected drill. C retains an existing feature without making it the default focus. Counts describe tagged episodes; one episode can support several themes, so totals must not be added. Exact episode windows, raw segment indices and all supporting passage IDs are in runs/DC-043/teaching-evidence.json.

| Tier / theme | Episodes / clips / source groups | Representative faithful paraphrase and source time | Observable coverage and gap |
|---|---|---|---|
| A:stance and foot orientation |12 /6 /2; 11 episodes from Nunzi|Nunzi `DfAkTgjPGXK` 0–4.84s:wide/toes-out for sumo; 4.84–10.32s:shoulder-width for standard. Gates 29.14–35.16s:shoulder-width/slightly outward in barbell demo.|Width/spans and foot-axis proxies exist; variation/view must define the goal. No universal toes-forward/outward target.|
| A:knee direction |10 /5 /3; 6 Nunzi|`DbbqBZzyE84` 18.32–24.7s and `DaqSbicsxFn` 22.02–29.98s:emphatic outward-direction teaching for wide stance. BOST 229.8–246.04s:avoid inward folding during demonstrated ascent; 259.22–265.14s repeats it.|Central teaching theme. DC-041 proxy is uncertified; retain this priority and seek a valid view-specific observation instead of demoting it. No automatic3Dvalgus/fault label.|
| A:hip/knee lowering |5 /4 /3; 2 Nunzi|`DaqSbicsxFn` 4.04–16.5s explicitly stresses hips-back setup. Gates 36.08–39.48s describes hips/knees bending together. BOST 212.96–229.8s and259.22–265.14s teach hips-back/lowering and repeat it during motion.|Phase trajectories/hip-thigh features exist; missing grounded descent feedback. Hip-led versus simultaneous wording must remain contextual, not a rigid universal sequence.|
| A:range/depth intent |3 explicit episodes /2 clips /2 groups; 0 Nunzi explicit full-depth targets|Gates 42.74–51.88s specifies a low barbell target; BOST 166.38–206.62s works on depth in heel-elevated goblet warm-up. Nunzi `DYsLoK2sfNe` 12.8–20.88s and `DbbqBZzyE84` 28.56–33.82s explicitly limit ascent; `DfAkTgjPGXK` 28.6–34.2s selects a hold.|Learn matched positive lowering/bottom range; do not transfer barbell hip-crease targets to all bodyweight users or confuse intentional pulses/holds with deviation. Hip landmark is not measured hip crease.|
| A:foot support |9 /6 /3; 6 Nunzi|BOST 246.66–258.76s dedicates a passage to whole-foot support. Gates 40.24–42.18s discusses mid-foot balance. Nunzi uses heel drive in several wide variations, but `DahHSgWsqeB` 25.76–35s describes forefoot drive for narrow stance.|Visible foot configuration/support evidence only. Existing skeleton cannot measure tripod pressure, centre of pressure or muscular engagement. Preserve differing contexts.|
| A:trunk control |5 /4 /3; 3 Nunzi|`DbbqBZzyE84` 12.14–18.06s and25.04–26.52s emphasize torso/core setup; `DaqSbicsxFn` 16.7–21.74s directs attention to torso/shoulders. BOST 212.96–229.8s allows natural lean.|Torso-axis/coordination features exist; no spine-curvature/core-force diagnosis. Avoid making all forward lean an error or requiring universal vertical torso.|
| B:slow lowering, pause, hold |4 /3 /2; 3 Nunzi|`DbbqBZzyE84` 18.32–24.7s and33.82–39.56s repeat slow/pause instructions; `DfAkTgjPGXK` 28.6–34.2s requests a hold; BOST 166.38–206.62s is a specific warm-up.|Selected-drill timing already exists. Edited examples and differing spoken hold durations are not universal tempo targets.|
| C:explicit full-standing completion |**0 explicit target passages**|General ascent language occurs in3 episodes across2 groups; this is not an instruction to finish fully standing. Two Nunzi passages explicitly avoid full rise.|DC-042 remains opt-in/offline. Its synthetic nonreturn cue is not the teaching-led main focus or a validated general correction.|

These are **pedagogic attention tiers, not clinical importance or injury probabilities**. Explicit emphasis matters alongside independent repetition:Nunzi stresses hip setup and repeats knee-direction avoidance; BOST dedicates sections to knee direction and foot support; stance is often presented first. A first step, personal preference or marketing repetition is not proof of a safety hierarchy.

## Visual grounding and uncertainty

Reinspected5existing Nunzi triplets (15 frames) plus the2 DVIDS context sheets (12 frames). Other links retain the prior51-frame DC-031 review records rather than claim fresh continuous motion review.

- `DfAkTgjPGXK` 2.82s wide standing setup→5.34s lowered; stance instruction visibly matches the drill.
- `DbbqBZzyE84` 21.51/25.20s:low hip/knee positions and coach gestures; not measured anatomical knee rotation.
- `DaqSbicsxFn` 19.22/22.24s:oblique lowered posture with feet and knees visible; torso/hip context observable, but no spinal or pressure assessment.
- `DYsLoK2sfNe` 11.80→15.61→18.92s:weighted low position→partial rise→still bent. This supports intentional low-pulse context and counters a universal stand-up prescription.
- `DahHSgWsqeB` 23.85s:shoe/leg close-up interrupts full-body observation; bar/rack load/support remains unknown. Do not pool this with unloaded standard demonstrations.
- Gates 32/37/43/49s:barbell setup and front/side squat views, including depth graphic.69s is speaking-to-camera issue listing, not evidence that listed faults occur.
- BOST 40/106/184s are band walk, single-leg drill and heel-elevated warm-up; 219/237/251s are bodyweight/low knee teaching/foot-pointing contexts.

All wording in the matrix is a **paraphrase of machine ASR**, not a verified quotation. No subjective audio listening or new ASR was performed. Raw transcripts and DC031correction ledger remain unchanged. Ambiguous dumbbell-handling words, glute-tension wording/catchphrases and varying BOSThold durations were not silently repaired or used as precise action targets. Segment clocks have unmeasured ASR alignment uncertainty. Source/speaker assignments and technique labels remain proposals unless previously reviewed separately.

## Conflicts are useful context, not labels to average

- Standard toes-forward in one Nunzi demonstration differs from slightly outward in Gates; wide/sumo/ballerina are distinct named contexts.
- Heel-directed versus forefoot-directed versus whole-foot language must not become a single force target.
- Hip-led initiation and simultaneous hip/knee bending are not interchangeable strict sequencing rules.
- A wide bodyweight tension drill and weighted pulses intentionally restrict ascent; this does not contradict another task's full-cycle goal.
- Upright-torso wording and natural lean must be interpreted with task/view/body proportions; no universal posture verdict follows.
- Warm-up/step-down instructions are not ordinary two-leg squat targets. G06is an issue list, not observed bad-form truth.
- Nunzi repetition is one teaching style, with training rights unresolved. Private analysis does not admit those clips to model fitting or dataset release.

## Concrete next development priority

Build **positive descent/bottom-phase reference learning**, conditioned on selected stance/loading/range/view. First instructional anchors:BOST 212.96–229.8s and259.22–265.14s for bodyweight hips/knees lowering; use Gates 36.08–51.88s for contextual language comparison, not automatic barbell-depth transfer. Nunzi setup/lowering passages clarify semantic themes and separate variations; keep their rights quarantine.

Use existing accepted licensed bodyweight movement references for trajectories; retain provisional quality/view status of additional MMFit records. Require explicit theme/evidence IDs and an expected coverage gain before choosing another objective. Foot setup, foot/knee direction, descent/range and torso control remain the primary bundle even where measurement is not yet sufficient. Emit movement advice only when its particular observation and action mapping are supported; otherwise record the core gap rather than switch attention to standing-return.

This audit selects the next target; it does not implement new movement coaching or claim the current coach is ready. No new code, benchmarks, training, installation, download, cost, upload, live/default/push/deletion change.

Deliverables:runs/DC-043/teaching-evidence.json (36 episodes, 171 raw segments indexed), priority-matrix.json (8themes with examples/features/gaps/confidence), closure-receipt.json and this report. Canonical guidance points here; historical DC040–042artifacts remain preserved.

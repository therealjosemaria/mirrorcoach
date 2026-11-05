# Source provenance for the contextual squat replay

This is a read-only audit of existing corpus/source records for `CONTRACT.json` in this directory. No new video, transcription, source label, pose call, reference fit or model prediction was made. The earlier StageB failure and scores remain unchanged. Source wording supports familiar squat teaching; the frozen fitted bank and current measurements determine whether this replay matches or needs the supported directional suggestion.

## Torso: chest-lifted practice

**Primary source:** Healthfx — *Body Squat, a physiotherapy perspective*, source `t_QsjDtqHN4`, [source video](https://www.youtube.com/watch?v=t_QsjDtqHN4). Existing cached ASR segment54.52–60.20s includes **“keeping my chest up.”** The instruction precedes the side demonstration; it is not a time-aligned label of a current fault. Its preserved metadata identifies the raw transcript at:

`/home/jmos0905/meta_pt_migrations/2026-11-01T145729Z/workspace/meta_pt/runs/pi-preprocessing-b-2026-11-02/training-transcripts-v2/t_QsjDtqHN4/raw-asr.json`

Recorded raw-ASR SHA256: `b548579fe0c6a01b5a67942f8c74dc0daed7831209b4487e1a9d5ece54865fc7`.

The existing torso contract explicitly maps that teaching to our short English paraphrases:

- **Affirmation:** “Good. Keep your chest lifted.”
- **Supported direction:** “Lift your chest a little.”

These are product paraphrases, not verbatim trainer quotations. They concern the demonstrated chest/torso inclination practice in a compatible squat context. They do not mean make the torso vertical, straighten spinal curvature, or diagnose a harmful back position. In this replay the accepted regions come from the unchanged fitted bank, not the old single Healthfx27.02degree target. Healthfx's own publisher family must be excluded from bank retrieval, as required by the replay contract.

**Corroborating corpus instruction:** Emily — green top bottom squat hold, source `AjS8ibRzTiU`, [source video](https://www.youtube.com/watch?v=AjS8ibRzTiU). Existing ASR segment123.98–131.58s includes **“your torso is maintaining that upright position”**; recorded word span125.56–128.84s. Its view is side-oblique and its visibly inclined torso is not vertical. This supports the qualitative teaching theme, not a transferable exact sagittal angle.

Existing provenance records:

- `benchmarks/training-runs/2026-11-04/torso-inclination-feedback-v1/CONTRACT.json`, `source_cue` and `criterion`.
- `benchmarks/training-runs/2026-11-04/torso-inclination-v1/source/SOURCE_EVIDENCE.md` and `.json`.
- `benchmarks/training-runs/2026-11-04/posture-priority-reset-v1/SOURCE_REVIEW.json`, Healthfx source/transcript identity.

## Stance: match the selected visible setup

**Primary teaching trail:** Royal Navy — *2. Air Squat*, source `9jzO-mRvLok`, [source video](https://www.youtube.com/watch?v=9jzO-mRvLok). Existing ASR13.18–14.559s includes **“shoulder-width apart”**. The archived source audit also records institutional written corroboration from [Royal Navy squat guidance](https://www.royalnavy.mod.uk/careers/joining-process/get-fit-to-join/exercises/squats), checked3November2026; this audit has not refreshed that page.

The previously tested policy paraphrases are:

- **Suggestion:** “Move your feet a little farther apart.”
- **Affirmation:** “Good. Keep your feet at that width.”

For this Healthfx replay, the numeric target is its selected front-view setup width ratio1.4268941849 with the preserved10% reference-relative tolerance. The Royal Navy teaching establishes a stance-width cue theme; it does not establish this specific ratio as calibrated anatomical shoulder width or a population rule. The Healthfx49–50s setup supplies the existing visible narrower-than-selected-target opportunity. The policy retains an established stance through an unchanged placement context rather than interpreting ankle-coordinate jitter as moving feet.

Existing provenance records:

- `benchmarks/training-runs/2026-11-03/stance-reference-task-v1/SOURCE_EVIDENCE.json`.
- `benchmarks/training-runs/2026-11-04/stance-affirmation-v1/CONTRACT.json` and `RESULTS.md`.
- `benchmarks/training-runs/2026-11-04/four-component-measurement-v2/CONTRACT.json`, stance reference and source-review admission.
- `benchmarks/training-runs/2026-11-05/measurement-driven-coach-v1/RESULTS.md`, current preserved measurement-driven words and timings.

## Hip start: backward movement with knee bending

Healthfx's same54.52–60.20s cached ASR includes **“reaching back with my bum as I come down.”** Washington Park Chiropractic — *How to Perform a Squat / Part3: The Air Squat*, source `MdUaeVJGyR0`, [source video](https://www.youtube.com/watch?v=MdUaeVJGyR0), supplies the second retained source: ASR21.08–24.56s includes **“push our hips down and back.”** These are lowering/start movement instructions, not a requirement to stay behind the starting hip coordinate at every depth.

The preserved replay affirmation is **“Good. You moved your hips back.”** Earlier policies used “Good. Your hips are moving back as you lower” and a start-specific wording. The short current sentence is a paraphrase of the observed start movement, not a judgement of every subsequent hip position. Its evidence must still show the preserved backward displacement and knee-bending support; it is not inferred merely from holding a squat.

Existing provenance records:

- `benchmarks/training-runs/2026-11-04/hip-position-plan-v2/PLAN.json`, `criterion.source_support`.
- `benchmarks/training-runs/2026-11-04/hip-practice-baseline-v1/CONTRACT.json` and `RESULTS.md`.
- `benchmarks/training-runs/2026-11-05/hip-start-repair-v1/CONTRACT.json` and `RESULTS.md`.
- `benchmarks/training-runs/2026-11-05/measurement-driven-coach-v1/RESULTS.md`, existing actual phrase and causal event.

## Evidence limits retained

The source records are cached ASR and historical source/frame reviews. This audit did not independently listen to the audio, rehash remote transcripts or verify individual presenter qualifications. Those limits remain explicit; this is source-attributed trainer-corpus guidance, not a newly verified certification claim. A teaching sentence supports a direction/theme; the current observation and compatible reference regions must support its use. Neither source popularity nor conformity proves clinical safety, muscle outcomes or a universal ideal squat.

The scoped replay uses a known exercise and supplied camera context under the newly authorized Approximate Reference Coaching Principle. Exact endpoint recognition is informational here; the failed earlier endpoint test is not relabelled as passed. Stance, hip-start and torso remain separate measured components. Foot direction, spinal rounding, tempo, counts and live glasses are outside this replay.

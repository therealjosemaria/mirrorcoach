# DC-031 — five-video coaching-corpus pilot results

Direction update: the later explicit positive-reference reaffirmation in AGENTS.md and REFERENCE_LEARNING.md supersedes this document's corrective-label-centric next-step gate as a learning prerequisite. Existing artifacts remain historical; positive-reference feasibility proceeds in DC032 without bad-form examples.

## Product outcome

The five selected Nunzi videos are now source-linked coaching-language material with raw word-timestamped ASR and15sampled visual-alignment proposals. This resolves media preparation and produces concrete evidence for the coaching-data restart. It does not improve or accept the squat model:0verified necessary-correction events,0training-ready examples,0model fits and0new inference/deployment claims.

The private dataset is `benchmarks/private/offline/dc031/`. Reproduce the inventory from `source-manifest.json`, cue/evidence references from `alignment-proposals.json`, uncertainties from `correction-ledger.json`, and integrity/resource checks from `validation.json`. MP4s are referenced at their existing local delivery paths, not copied into the repository. All private artifacts remain gitignored.

## Reconciled evidence

| Source | Context | Segments | Timestamped words |
| --- | --- | ---: | ---: |
| DfAkTgjPGXK | Partner bodyweight stance/challenge demonstration |7|106|
| DYsLoK2sfNe | Coach/trainee weighted low-loaded dumbbell squat |19|145|
| DbbqBZzyE84 | Coach/trainee bodyweight squat instruction |15|156|
| DaqSbicsxFn | Solo bodyweight squat explanation/demonstration |12|155|
| DahHSgWsqeB | Four stances with a bar at shoulder height; load/support unknown |12|213|

Totals:5sources,217.996playback seconds,65segments,775words,1instructor/style group. All five remain one conservative development group; no instructor- or person-independent evaluation claim. The restricted solo-challenge reel Dcw3LNavnpA was not retried or used; the distinct dumbbell lesson is its replacement.

Three teaching moments per source were compared against before/during/after sampled frames;6extra frames resolved a stance passage missed by the initial sparse samples.51frames total, within the72frame bound. All15spans are source-bounded and hash-linked to the exact delivered MP4, transcript and evidence image. There are no generated fault labels, continuous biomechanical phase labels or measured corrected-trainee outcomes.

## What the visual/transcript comparison changed

- Challenge narration prescribes50reps and a30s hold, but the short edited reel does not demonstrate those quantities in full. They are requested exercise targets, not observed counts or hold-duration truth.
- The dumbbell lesson deliberately uses low partial-range pulses. Its incomplete extension is instructional intent, not an automatic failed bodyweight repetition. Moving-camera crops and hands-on coaching limit transfer.
- The partner lesson's middle sample shows the trainee more upright while the instructor stays lower. Do not turn the narration's perfect-form claim into labels for every frame or assume a correction succeeded.
- The four-stance clip contains lower-leg cutaways and a visible shoulder-height bar. Its load/external support is unknown, so it is not admitted as unassisted-bodyweight reference motion. Extra frames confirm ballerina-stance lowering, which the initial triplet missed.
- Narrated heel/ball-of-foot pressure, internal muscle activation and spinal claims cannot be established by the sampled images. General stance differences are not diagnosed errors.

All five are excluded from physical tempo ground truth pending an independent edit/speed audit. Capture-time and physical phase boundaries were not inferred from narration. Rear/oblique views, low-resolution delivery derivatives and sparse visual sampling do not establish continuous contact or knee/spine safety.

## ASR and uncertainty

Reused `scripts/transcribe_instruction.py` unchanged, `/tmp/mirrorpt-asr-venv` and the existing locally pinned Whisper small.en MLX model. The model receipt and code hashes are in `validation.json`; model weights were checked by the existing runner. Config: English, temperature0, word timestamps, no previous-text conditioning, offline model lookup. Five jobs, no retries; reported transcription compute19.61s total. Existing runtime versions: mlx-whisper0.4.3, mlx0.32.4, NumPy2.5.4.

Each source retains `transcript.json` including raw ASR, `transcript.txt`, `captions.srt`, its audio derivative and provenance receipt. Source/audio hashes and ordered finite source-bounded segment/word clocks pass5/5;15/15alignment identity/bound checks pass. No subjective listening or human negation/anatomy verification occurred. Zero ASR warning flags is not correctness evidence.

Five separate correction/uncertainty proposals are preserved without changing raw text:3context-based spelling/phrase proposals and2ambiguous passages left uncorrected. One changes an apparent attention/tension substitution; it remains unverified against audio. Ambiguous dumbbell-handling words and a fragmented outro are excluded from instruction labels. Speaker assignments are contextual proposals, not diarization results.

## Use and resource gates

Public access and the user's acquisition authorization do not establish Instagram training/release rights. Private curation only; every record is quarantined from fitting and dataset publication. No media or model inputs were uploaded to a third-party provider. No new dependencies/weights, paid execution, phone/glasses trial or remote-access changes occurred. Source MP4s remain at the existing delivery paths; about10.45MB of new private derivatives/metadata were produced. The validation snapshot was captured about9.5minutes after creating the cycle card; total closure time is recorded separately in its final receipt.

Relevant unchanged-runner checks:10tests passed (`test_instruction_transcript.py` and `test_instruction_download.py`). Pytest reported the existing unknown `asyncio_default_fixture_loop_scope` option. Production scripts and models were not edited; corpus checks are data integrity checks, not model accuracy.

Read-only candidate audit: `research/DC-031_MODEL_AUDIT.md`. FitCoach's stock route recommends48GB GPU VRAM/32GB RAM and needs LLaMA2/Stream-VLM/EfficientNet preprocessing. BioCoach additionally needs body reconstructions/morphometrics/reference assets and its bio-specific weights remain marked coming soon. Candidate source/base/checkpoint/data permissions are distinct and unresolved for this product. No new model/provider selected or executed.

## Keep/change/stop retrospective

Keep exact source hashes, existing pinned ASR and original playback clocks. They yielded a reproducible217.996s pilot without redundant video copies or new dependencies. Fifteen limited visual comparisons exposed consequential context errors before training.

Change sparse-review practice: whenever a selected sheet misses the relevant motion or crosses a cut, add a bounded targeted sample instead of inventing the phase/response. Preserve partial-range intent and unknown bar load explicitly. Before scaling beyond one instructor, assess a few complete context-linked examples at a high level; do not ask Jose for more manual timestamp annotations. Improve subjective audio verification before accepting correction proposals; structural ASR checks cannot verify critical negation/anatomy words.

Stop treating video counts, generated transcripts, source claims or attractive phrasing as independent fault/tempo truth. Do not replace the rejected DC030 observer with more generic contact prose or fine-tune on these five clips by default.

Next smallest question: do3selected context-linked teaching/action examples express the style and specificity Jose wants, and can an appropriately permitted model choose when such an action is necessary on unfamiliar motion? Prepare a high-level3example review and a fixed action-necessity/abstention challenge with permitted, source-grouped evaluation material. Resolve source-use and candidate checkpoint/base/asset gates before any fit or expensive model run. The broader30video/10instructor proposal is not completed or automatically authorized as the next download batch.

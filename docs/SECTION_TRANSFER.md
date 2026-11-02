# Future section transfers and source split

The verified inventory remains 57 qualified preparation sources (34 full-body candidates plus 23 private lessons requiring passage alignment), not 87 training-ready videos. The frozen family split has 42 training-pool sources, six exposed diagnostics, four validation sources and five sealed final-test sources. Only 31 recordings historically supplied weight updates; the current best used 11.

The confirmed objective is 100 qualified unique sources allocated 70/15/15. A planning interpretation counts the six diagnostics once within monitoring/validation: 28 additional training, five additional validation and ten additional sealed-test sources are needed. This is a plan, not a mutation of frozen assignments. Reused monitoring is not clean validation. Family independence and exposure history take precedence over exact percentages.

## Implemented path

Full sources remain on Pi. Timestamped captions or cached ASR and the existing authorized university text-only Qwen selection produce source-coordinate instruction ranges. `pi_section_transfer.py` validates the cached teacher packet and support text, checks the authoritative frozen family split, pads and merges overlaps, and extracts compact H264/AAC sections with original audio. It verifies decoding and frame-level source timestamp mapping and links transcript/word timestamps. The cache is keyed by source SHA256, bounds and encoding recipe, with locks and atomic publication. `transfer_sections_to_mac.py` accepts only section-cache allowlist entries and checks SHA256, decode and audio. Source video paths cannot be transferred through it.

Training extraction refuses validation, diagnostics, final-test and unassigned sources. Future sources first require an explicit versioned family allocation; related sources inherit existing family restrictions. The authority is `runs/split-audit-2026-11-03/family-split-v1.json`, SHA256 `aeeaad02ae0bc560973c5de7662a75304bb13016a1e2381bee93a1db82d51cb8`. Policy pins that hash and fails closed if it changes. The current frozen training data and source originals were not modified.

## Verified result

The already-trained Paul Sandburg source `_cejdPlc4qw` reused an existing `Qwen/Qwen3.8-27B-FP8` transcript-selection result; no new university request or local Qwen call was made. Three selected ranges merged into two sections with 1.5 seconds context padding and seven transcript links. Payload fell from 2,506,013 to 1,295,215 bytes (48.3157% fewer). Both clips were actually transferred to Mac, decoded and hash-checked. A repeat transferred zero video bytes using two cache hits. Original measured SCP time was 0.559 seconds; no full-video speed baseline was measured, so a speedup is not claimed. AAC boundary uncertainty and ASR uncertainty remain recorded.

Ten section-transfer unit tests and 14 registry tests pass. Real frozen-role checks block all 15 non-training sources, including all five sealed finals. `section-transfer-verification-results.json` records this. The Pi trial is `runs/acquisition-100/section-transfer-trial-2026-11-02/`; Mac verification is `acquisition-100/section-transfer-verification/` in this task directory.

The reconciled `unexposed-family-candidates-v2.json` combines 94 audited artifact files with the frozen split and reports no family-role conflicts. Sixteen newly collected families were project-unexposed at audit time, plus previously sealed Lance. All 57 are now allocated; none is an unassigned clean reserve. Public footage's base-model pretraining exposure remains unknown. The five final families remain sealed.

## Remaining implementation boundary

Pi has FFmpeg but no installed ASR runtime and no university API credential in its process environment. Existing timed captions/cached ASR work without full-video transfer. For uncaptioned sources without timed ASR, an audio-only export to existing Mac ASR and text return is still needed; that fallback was not implemented or tested here. University calls should continue through the existing authorized text client, without copying credentials or uploading media. Spanish candidates must use multilingual transcription rather than an English-only model.

Batch 17 contains eight storyboard-preview candidates, no full-video download or admission. Continue actual standing/bottom feet-knees-trunk and support/loading checks before fetching; the registry now requires that structured evidence. Do not count preview candidates toward 100.

## Git integration handoff

The training/integration worker owns commits and pushes; this worker did not write Git. Suggested code deliverables from `runs/acquisition-100/`: `pi_section_transfer.py`, `transfer_sections_to_mac.py`, `test_pi_section_transfer.py`, `audit_family_exposure.py`, `acquisition_registry.py`, `acquire_registered_batch.py`, `test_acquisition_registry.py`, `preview_guarded_candidates.py`, `verify_registered_batch_content.py`. Review changed files against the existing repository before copying. Preserve unrelated edits. Track this handoff, policy schema and compact verification summaries as appropriate. Do not commit videos, preview images, model weights, credential files, large transcript/media caches or environment-specific secrets. Collection provenance and split manifests remain on Pi; retain durable code/documentation references in Git.

## Current authority and Pi preprocessing handoff — 100-source milestone

Authoritative accepted split:Pi project `runs/split-audit-2026-11-03/family-split-v4.json`,
SHA256 `d31481cabe32aaf6afad370d10ace4abb06341f305f2f56806a16aa4231c8915`.
There are70training-pool sources,6exposed diagnostics,9validation and15sealedfinal;
monitoring totals15,not15cleanvalidation.100actualfilehashes and489171089bytes
verified;95knownpublisher/relatedcomponents andzero cross-roleconflicts. Known
components are not independently verified people or absent-from-pretraining sources.
Source qualification is not automatic aligned training admission. Old authorities
remain immutable;currentAusedv1. Update thePi policy's pinnedauthority explicitly.

The acquisition/preparationworker owns all next preprocessing onPi. Use existing
captions/ASR/review packets first and original source audio,not platform overdubs.
Only70training-pool sources may enter new training preparation;do not ASR/teacher-
label/decodefor-tuning the15sealedfinals or mix reused diagnostics into fresh tests.
Do not duplicateMac preprocessing. Mac consumes hash-verified prepared data/sections
forMLXtraining,with explicit source-relative and clip-relative timestamp mapping.
Existing authorized universitytext assistance remains bounded and cached,no media
uploads or copyingcredentials. Report real missingPiruntime requirements accurately.

RunB requested packet:source-backed affirmative stance/feet,knee andtrunk instruction;
armbalance secondary,without syntheticpressure tasks. Every example needs intended
person,actual sourcebounds/phase,external support/load context,sourceinstruction
support and speech act (general constructive instruction/affirmation versus claim
ofobservederror). A normal demonstration neednot be defective to teach technique.
English/Spanish must preserve action,bodypart,side,phase anddegree;no inventedleft/
right or"more". Preserve topic/phase/support/language counts in sidecar,not token-heavy
trainingboilerplate. Fill genuine source gaps;do not manufacture category ratios.
A heldposition may support maintaining a position,not automatic"keep lowering".
Drop/recut unresolved ambiguity ratherthan making everyuncertainty an abstentionrow.
Assess visibility needed for the requested observablecomponent;visiblefootposition
is useful even when force is unmeasured. Never infer force/3Dmechanics/injury risk
from an unsupported view. Keep approved exercise/variation conditions explicit.

Trainingworker waits for the actual frozenBpacket and its counts/hash to issue B's
numericreport,then runsBsequentially afterA. A completed andwasrejected;its dataset
andhistoricalscores remain unchanged. No separateuserapproval is needed for already
authorizedB,butthe prereport and datapreparationchecks must actuallyoccur.

## Mac B input contract — section-only, source coordinates retained

Pi should send admitted flat JSONL records plus verified section receipts/allowlist,
not full originals. Canonical record `start`,`end`,`source_duration`,`source_sha256`
remain in ORIGINAL SOURCE coordinates;`source_path` is provenance and can remain a
Pi path that does not exist onMac. Do not overwrite source times with clip times.

Bind each selected section using
`mirrorcoach.clipped_training.attach_section_receipt(record, section, local_path)`.
It copies the existing producer's `section_sha256`,`source_start`,`source_end`,
`duration_seconds`,`source_time_mapping` into `record.section_media`;it does not
recut media or infer a zero offset. `local_path` comes from verified transfer.
Then load through `load_section_packet(jsonl, authority_path,
expected_authority_sha256=...)`,which requires exact registered training-pool
source/family/hash, rejects pressure-task rows, and hashes section files only.
Underlying `load_training_segments(...,require_sections=True)` refuses fallback
to full sources. No optimizer/model is initialized by this preflight.

The existing native-video `decode_segment` path now consumes section_media:seek
video PTS = canonical source time − measured `video_offset_seconds`. It uses
FFmpeg timestamp seeking,not container-start-relative seeking;requested context
`source_start` is NOT a substitute for the measured offset. Returned sampling
metadata contains both nominal source/media times and offset. Preserve these in
B's batch audit. Decode only the admitted selected range inside the padded clip.
There is no silent clamping,padding or replacement with arbitrary source frames.

Audio/ASR time uses `audio_offset_seconds` separately via
`source_time_to_section_time(...,stream='audio')`;never reuse video's offset for
AAC timing. Missing/mismatched/nonfinite mapping or source identity fails. Actual
Pi packet duration/ASR uncertainty and producer mapping error remain provenance;
nominal sampling bins are not verified movement-phase boundaries.

317repository tests including11newsection/preflightcases pass. They verify
nonzero/different requested versus measured offsets,source/clip time distinction,
separate audio offsets,actual clip hash checking,held-out split aliases,exact
sourceauthority,pressure-task exclusion and no access to absentPi originals.
The timestamp-seeking option is present in installedFFmpeg. Unit mapping checks
are software evidence;the actual B packet still requires its own hash/decode and
content/target review before numericreport/training. No B data invented or run.


## Recorded checked-packet recipes

`scripts/acquisition/pi_section_transfer_b.py` records the H264/FLAC Matroska
source-frame-aligned recipe used by the checked packets. The receiver accepts
only hashed cache .mp4/.mkv files under the existing Pi acquisition root,not
originals or traversal paths. `build_b_checked_packet.py`,
`prepare_b2_final_checks.py`, `publish_checked_b_v2.py`, `package_b2_frames.py`,
`build_back_only_pilot_v1.py`, and `build_foot_only_fallback_v1.py` preserve the
actual Pi packet construction/QA/packaging used for these cycles. They are frozen
Pi recipes with pinned input paths/hashes,not general discovery tools or imports.
Do not run them on the Mac or silently republish an immutable packet. Install the
recorded code into the corresponding Pi working layout only when intentionally
reproducing that packet with its source inputs. No automatic deployment occurred.

Student runs consume exact reviewed frames and source timing;current scripts and
compact manifests/results live in benchmarks/training-runs/2026-11-03. Fullmedia,
raw ASR caches and tensors remain external. A focused packet reuses existing
windows;its units are not newly acquired independent videos.

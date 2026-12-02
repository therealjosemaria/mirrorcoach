# Exercise-coaching research: experiment and storage inventory

Recorded 2 December 2026. This documents prior development investigations so they can be understood without retaining every local model or extracted video frame on the Mac. No research model below was incorporated into the current Pi live workout path. The live app uses MediaPipe Pose Landmarker Full, project geometry/counting and posture rules, and the stored Reference Posture Model for torso reference comparisons.

## BioCoach / FitCoach

**Purpose:** investigate research systems for exercise coaching, including video understanding, language generation and person-specific body features.

**What was tried:** downloaded the original BioCoach fusion checkpoint and examined nine finite tensors; tested its INT4 fusion components on the Mac and prepared real video features with its encoder. Also downloaded the released Stream-VLM core, preserved its six original compressed parts, converted it to quantized shards and performed a local core forward with visual cross-attention. These were component and feasibility tests, not training or full coaching.

**Outcome:** full BioCoach on real squat video did not run. Compatible matched body/reference inputs remained unavailable; integration, access and licensing also needed work. A component forward is not a coaching-quality or live-speed result. The bio-augmented fusion weights had been listed as forthcoming in the pinned source. Keep the original fusion and checkpoints privately until recoverability and permissions are verified; do not treat related compressed, original and quantized representations as byte-identical duplicates.

**Source:** VILab-Drexel/Biocoach pinned at `5ff175d9eb615637450867c849dfc101fd41ecba`. Local research records: `research/reuse-assessment-2026-11-10/RESULTS.md`, `research/biocoach-full-preparation-2026-11-11/RESULTS.md`, `research/biocoach-mac-loader-2026-11-11/RESULTS.md`. The named reports are retained in this private repository; some referenced raw artifacts and model assets remain outside Git.

## VideoChat3-4B

**Purpose:** test whether a video-language model could help identify squat activity, pauses and restarts, so coaching could be scheduled in context.

**What was tried:** original MCG-NJU/VideoChat3-4B revision `9f6107bdfee9686dfe493444022f5cf79a1a6acf`, FP16 on an M1 Pro Mac. A faster single-person image prompt returned upright/lowered observations; project-owned activity-history and person-selection logic converted them to activity states. Tests included FITTR and Tabata, followed by a Washington recorded coaching replay with MediaPipe Pose Full, the reference model and cached Michael speech. Earlier failed tests, matching/selection repairs and later checks are distinct experimental stages.

**Outcome:** useful bounded offline evidence, not proven live generalization. On Washington, 24 model calls produced upright/lowered labels; the activity system identified bouts and a pause, and the coaching replay delivered two affirmations. Person seed, exercise and view context were supplied; no correction was spoken and the clip was previously exposed. Activity model processing in that replay had 0.808 s median and 1.644 s maximum; model cold load was 25.935 s. These numbers exclude a complete concurrent camera/network/audio system. After cached repairs, Tabata 214/214 and FITTR 65/65 full-video gate checks were reproduced on exposed, annotated development recordings; these are not independent population accuracy or physical-phone results.

**Preservation:** retain weights and the test evidence for possible future sampled, asynchronous context experiments. VideoChat3 was not distilled into the Reference Posture Model. Local records include `research/complete-coaching-transfer-2026-11-13/RESULTS.md`, `research/activity-person-focus-2026-11-13/RESULTS.md`, and `research/activity-initial-start-repair-2026-11-13/RESULTS.md`.

## Stream-VLM

**Purpose:** test directly generated video-aware exercise commentary and whether the model could choose when to speak.

**Outcome:** a local original-weight FP16 test processed about 23.75 seconds of Healthfx footage in 1,544.88 seconds (about 65 times slower than real time), and generated generic or unsupported text, including an unrelated jumping instruction. One exposed source/configuration does not rule out every port. Quantized, mixed-precision and input-port investigations were also conducted; no configuration was promoted to live coaching. This model was not embedded into the Reference Posture Model.

**Local records:** `research/stream-vlm-context-test-2026-11-11/RESULTS.md`, `research/stream-vlm-input-port-diagnosis-2026-11-11/RESULTS.md`, `research/stream-vlm-mixed-precision-2026-11-11/RESULTS.md`, and `research/stream-vlm-fp16-batched-2026-11-12/RESULTS.md`.

## HMR2 / spine probe

**Purpose:** investigate additional model-estimated body/spine structure beyond MediaPipe shoulders and hips.

**Outcome:** two exposed Healthfx image forwards using the pretrained HMR2/4D-Humans head yielded finite local rig rotation estimates. They were not anatomical curvature measurements, observed intermediate spine landmarks, a rounded/straight classifier or validated coaching. No body-model rendering or advice was produced. CPU forwards took 8.97 and 6.37 seconds. The 2,709,521,501-byte checkpoint was recorded with SHA-256 `c9ea09c834161468638c9de7a782c614e300c622709bf52967274c543ec72fcf`. Source and body-asset licensing are separate.

**Record:** `benchmarks/training-runs/2026-11-04/spine-head-probe-v1/RESULTS.md`.

## Activity evaluation artifacts

**Purpose:** evaluate X-CLIP and VideoChat3 on squatting, pauses, restarts, person selection and sampled frames, plus simulated delayed results. The large local evaluation folder contains extracted frame arrays, outputs and a Swift cache; it is not a single trained model.

**Outcome:** exposed annotated panels supported iterative fixes but are not proof of error-free exercise recognition, water-break detection, live timing or generalization. One early full-panel failure and later revisions are preserved in the original records rather than retroactively re-scored. Do not commit source frames, private footage, model binaries, cached credentials or local device data to Git.

**Local records:** `research/activity-full-panel-2026-11-12/RESULTS.md`, `research/activity-posture-history-full-2026-11-13/RESULTS.md`, `research/activity-restart-repair-2026-11-13/RESULTS.md` and `research/activity-person-focus-2026-11-13/RESULTS.md`.

## Storage and live boundary

The five Mac research areas measured approximately 28, 8.4, 3.2, 2.5 and 2.1 GiB respectively. Sizes are snapshots, not proof of redundancy or recoverability. Archive and verify privately before removing any local assets. Preserve current live service, source, reference bank, model runtime, unrelated working-tree changes and all previously accepted evidence. Copies of Mac Python environments are backups, not guaranteed usable Pi environments. This inventory does not itself certify any file safe for deletion or imply a production deployment.

## Mac weight cleanup and recovery

The user authorized removing retired research weights from the Mac without copying them to the Pi. `removed-weight-inventory.json` records the relative paths, sizes and SHA-256 digests of the selected local binaries before removal. The file lists assets selected for cleanup; a separate cleanup receipt must confirm what was actually removed. No current live app dependencies are among these paths.

On 2 December 2026, metadata for the pinned [VideoChat3-4B revision](https://huggingface.co/MCG-NJU/VideoChat3-4B/tree/9f6107bdfee9686dfe493444022f5cf79a1a6acf) and HEAD requests for its three original weight shards returned HTTP 200; the pinned [HMR2 checkpoint mirror](https://huggingface.co/spaces/brjathu/HMR2.0/resolve/84ab028353ca7ab4c38a834657d4d7bd3fc81d65/logs/train/multiruns/hmr2/0/checkpoints/epoch%3D35-step%3D1000000.ckpt) returned HTTP 200. The [FitCoach v1.0 release](https://github.com/Qualcomm-AI-research/FitCoach/releases/tag/v1.0) API listed all six Stream-VLM compressed parts. Metadata and HEAD checks are not complete re-download tests or guarantees of future availability. Converted INT4 shards and merged FP16 outputs would require reconstructing the local conversion and dependencies; checksums allow verification but do not guarantee identical recreation. Licensing and access may change.

### Cleanup receipt

Following the user's explicit instruction, 453 files matching the recorded SHA-256 inventory were removed from the Mac after the test reports and inventory were pushed to the private branch. Logical sizes removed: BioCoach-related Stream-VLM original parts, extracted state and INT4 shards 27.48 GiB; VideoChat3 original model shards 8.33 GiB; merged Stream-VLM FP16 shards 3.24 GiB; HMR2 checkpoint 2.52 GiB. Total 41.58 GiB. The earlier isolated Swift build cache cleanup removed about 235 MiB. These model weights were not backed up to the Pi. Original/derived frames and other research metadata were retained; the live Pi service and its MediaPipe/reference assets were not modified. Exact local removals were verified against `removed-weight-inventory.json`; individual source URLs and their current availability are documented above. A future model evaluation requires re-download or reconstruction and may be affected by access, licensing or upstream changes.

### Follow-up: remaining research folders

At the user's direction, the remaining five Mac research directories (`biocoach`, `videochat3-test-2026-11-12`, `stream-vlm-fp16-sequence-2026-11-11`, `spine-head-probe-v1`, and `activity-full-panel-2026-11-12`) were subsequently removed after checking for open processes and external project symlinks. This included the previously retained derived frame arrays and isolated BioCoach runtime; the statement above that these remained is historical. Detailed text reports remain in Git. These files were not backed up to the Pi; reproducing the experiments would require reacquiring the relevant videos/models and rebuilding dependencies, subject to availability and licenses. Live Pi assets were not part of this cleanup.

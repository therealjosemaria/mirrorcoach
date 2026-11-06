# Third-party provenance

## Kokoro voice experiment — 7 November 2026

[Kokoro-82M v1.0](https://huggingface.co/hexgrad/Kokoro-82M) model weights are Apache-2.0. The [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) wrapper is MIT. The user selected American male voice `am_michael`; the experiment uses an 8-bit ONNX model in isolated temporary Mac/Pi environments. Model/voice files and standalone generated audio are not in Git. Runtime dependencies have their own retained package notices; no claim is made that all dependency licences are identical. Hashes, test conditions and source links are in `benchmarks/training-runs/2026-11-07/kokoro-voice-research-v1/RESULT.json` and `kokoro-michael-coaching-v1/PI_BENCHMARK.json`.


Audit date: 29 October 2026. Root project code has no distribution licence selected yet.

## HMR2 spine-head research probe — 4 November 2026

Goel et al., *Humans in 4D: Reconstructing and Tracking Humans with Transformers*,
ICCV 2023. [4D-Humans](https://github.com/shubham-goel/4D-Humans), revision
`efe18deff163b29dff87ddbd575fa29b716a356c`: MIT code; copyright and full licence
retained with eight pinned source files in ignored local storage. An original
experimental helper loads the upstream backbone/head definitions. Source URLs
and hashes are in spine-head-probe-v1/SOURCE_LOCK.json. No upstream code, model
weights, body assets or source images are redistributed in Git.

The authors' HMR2.0b public checkpoint was downloaded from the canonical release
and identical pinned coauthor [demo mirror](https://huggingface.co/spaces/brjathu/HMR2.0/tree/84ab028353ca7ab4c38a834657d4d7bd3fc81d65).
Published author LFS SHA256 verified:
`c9ea09c834161468638c9de7a782c614e300c622709bf52967274c543ec72fcf`.
Only learned backbone/head tensors are used for two local research forwards.
Ten bundled `smpl.*` buffers are excluded from computation. No separately
licensed neutral SMPL body asset was downloaded, no body model instantiated and
no account/terms accepted for the user. Code's MIT licence is not a grant for
separate body-model assets or a claim of commercial clearance for all weights.
The [SMPL model licence](https://smpl.is.tue.mpg.de/modellicense.html) and
[official access flow](https://smpl.is.tue.mpg.de/) apply to that separate asset;
attribution does not replace permission. Full coordinate inference remains
pending authorized access and technical/visible-shape validation.

Isolated temporary research dependencies retain their installed notices:
Torch2.11.0(BSD-style),NumPy2.3.4(BSD),einops0.8.1(MIT),PyYAML6.0.3(MIT),
opencv-python-headless4.11.0.86(package MIT;OpenCVApache-2.0 and bundled notices),
OmegaConf2.3.0(BSD-3-Clause),antlr4-python3-runtime4.9.3(BSD-3-Clause).
These are not new core dependencies. See the probe RESULTS.md for exact scope.

| Component | Inspected revision | Licence / terms | Incorporated here |
| --- | --- | --- | --- |
| [Exercise Form Correction](https://github.com/shahmir2004/exercise-form-correction) | `b1e56f009f4db193514216914ddb4b69c49c684a` | MIT; copyright 2026 Muhammad Shahmir Ahmed; see retained licence | `backend/pipeline/rep_counter.py` adapted as `mirrorcoach/vendor/rep_counter.py` |
| [AI Gym Coach](https://github.com/Feki-Tech/ai-gym-coach) | `6400cb23b1cf68be3d83f2eeadeab05984d6cfbe` | No licence file found in recursive tree; permission unresolved | None. Temporary audit/test checkout only, outside this repository |
| [Meta DAT iOS](https://github.com/meta/meta-wearables-dat-ios) | `bbae597cd1c748cd29b9375a1624a8d75b1c9e14` | Custom developer terms referenced by LICENSE; not MIT | None. Integration instructions point to upstream sample |
| Apple Vision / AVFoundation | System frameworks; actual iOS version must be recorded on hardware | Apple platform terms | Imported by experimental native bridge; no framework binaries vendored |
| Python standard library | Python >=3.11; tested 3.13.5 | Python Software Foundation licence | Runtime dependency |
| pytest | 9.2.0 | MIT | Development dependency only |
| [Qualcomm FitCoach](https://github.com/Qualcomm-AI-research/FitCoach) | `a573ee0b98938b81c1b3e19f94c5fab5d1856f26`, encoder release `v1.0` | Source `LICENSE.txt` is BSD-3-Clause-Clear; Sense files retain MIT notices; pretrained-asset/commercial terms need separate review | Separate gitignored research checkout only; no upstream source or weights tracked |
| [PoseRAC](https://github.com/MiracleDance/PoseRAC) | `469590b611bde3595eaf163b517263da634e2096` | Repository MIT, copyright 2023 Ziyu Yao; retained in separate checkout | Separate gitignored research checkout/checkpoint only; original replay tool imports its network and trigger |
| MediaPipe Pose | Python package 0.10.21, bundled pretrained full pose model | Apache-2.0 package; retain upstream/package notices; asset-use review before redistribution | Isolated research dependency, no package/model binaries tracked |
| scikit-learn | Installed 1.9.1 | BSD-3-Clause; upstream package notices retained in research environment | Research-only Ledoit-Wolf covariance fitting; no upstream source copied, core scoring uses standard library |

## Squat training experiment — 30 October 2026

DC-010 inspected David Strömbäck, Sangxia Huang and Valentin Radu,
[MM-Fit RGB videos, Zenodo v2](https://doi.org/10.5281/zenodo.7672767), whose
original API metadata specifies CC BY 4.0. Citation: *MM-Fit: Multimodal Deep
Learning for Automatic Exercise Logging Across Sensing Devices*, IMWUT 4(4),
2020, DOI 10.1145/3432701. A bounded-range excerpt from `w16_rgb.mp4` was fetched
for local research evaluation, not a full archive. DC-015 similarly fetched only
10.79MB from `w20_rgb.mp4` for a28s CC BY4.0 reserved evaluation excerpt; crop and
review derivatives retain the same attribution, source mapping and licence.
DC-020 acquired w05 derivatives6s squat/3s floor control under the same CC BY4.0
source terms; creator attribution and transformations retained. No technique
approval or training admission inferred. w00 failed decode before inference;
conservative transfer upper bound retained, then source abandoned.
Neither activity labels nor appearances establish technique quality. Companion factual activity
interval/count annotations were inspected through bounded ranges from the
authors' [published archive](https://mmfit.github.io/); separate archive-label
licensing is not independently established. No MM-Fit source code copied and no
form/phase truth inferred from the paper's activity labels. Original API metadata,
requested intervals, transfer counts, hashes and crop transforms stay with the
private sample. Retain creator attribution and CC BY 4.0 notice on derivatives;
no endorsement implied. A workout/source ID alone does not settle person split.

DC-006 reused the installed MediaPipe Pose 0.10.21 Full pretrained model's native
world landmarks on the already-licensed Marine reference; no new weights or
upstream source were copied. The model (6,440,512 bytes) and detector (2,959,046
bytes) are hashed in the tracked DC-006 cache contract. Original code derives
estimated 3D knee/hip angles and a diagnostic overlay; this is not a trained
exercise-quality classifier. Models remain in the isolated research installation,
not Git or the Pi review packet. See the upstream
[world-landmark documentation](https://chuoling.github.io/mediapipe/solutions/pose.html#pose_world_landmarks).
Public review derivatives retain the original DVIDS notices and source attribution;
the Pi address remains private to the tailnet. No Pr-VIPE assets acquired.

DC-003 acquired public playback renditions from DVIDS: Capt. Matthew Holfinger /
U.S. Marine Corps Training and Education Command,
[Body Weight Squat](https://www.dvidshub.net/video/548443/body-weight-squat), and
Cpl. Quinn Hurt / Marine Corps Base Quantico,
[7 Foundational Movements - Squat](https://www.dvidshub.net/video/737860/7-foundational-movements-squat).
Official pages designate these public domain; retain the
[DVIDS use limitations](https://www.dvidshub.net/about/copyright), including
publicity/privacy and trademark restrictions. Review pages display the required
non-endorsement notice. Two short derivatives preserve native 512x288 dimensions,
remove audio and resample to 16 fps without changing playback speed. Attribution,
hashes and source offsets accompany the private Pi review packet. Tutorial holds
and edits are not natural-tempo labels. No training admission or coaching verdict
is inferred from narration. Linked account-gated captions returned 403; no
transcript was obtained and no authentication gate was bypassed. Inspected BOST
Proper Squat Technique excerpts were discarded as outside the bodyweight scope;
their hashes and rejection reason remain in the private audit manifest.

DC-002 downloaded three Wikimedia Commons source videos for review: CDC's
[Half squat](https://commons.wikimedia.org/wiki/File:Muscle_Strengthening_at_Home_-_Half_squat.webm)
(public domain notice), FitnessScape's
[weighted squat](https://commons.wikimedia.org/wiki/File:Squat_-_exercise_demonstration_video.webm)
(CC BY 3.0), and CRiles23's
[Squats Wikipedia](https://commons.wikimedia.org/wiki/File:Squats_Wikipedia.webm)
(CC BY-SA 3.0). Retain attribution, source links and derivative/share-alike notices.
Clips/manifests identify trims, audio removal and resampling. Media stays ignored;
no training or redistribution occurred. Review decisions remain pending. Original
[REHAB24-6](https://zenodo.org/records/13305826) metadata specified CC BY-NC 4.0
plus research-only text; secondary CC0 claims were rejected and no media acquired.

DC-001 additionally inspected the [Qualcomm QEVD dataset research licence](https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/Dataset-Research-License-Feb-25-2025.pdf).
Dataset/result restrictions do not establish rights for our planned third-party
trials or mixed-source training. No QEVD data was acquired in that cycle; exclude
it from that training route absent separate suitable permission. FitCoach source
and downloaded checkpoint permissions require their own review; a source licence
does not settle dataset or trained-model rights. See `research/DC-001.md`.

Christopher Teng, [Squat Dataset](https://doi.org/10.5281/zenodo.17558630),
published 8 November 2025, CC BY 4.0 (verified via Zenodo record metadata).
144 labelled images were downloaded selectively for authorised local training.
Attribution, original member names, CRCs and SHA256s are retained in the ignored
`benchmarks/private/offline/squat-dataset/sample-manifest.json`. Dataset labels
were retained; they are not independently verified coaching ground truth.
An original small form head was trained on frozen MediaPipe pose features;
images and checkpoints are not tracked or redistributed. Details and limits
are in `research/SQUAT_TRAINING.md`. Existing influencer clips remain inference-only.

The upstream MIT licence is retained at `mirrorcoach/vendor/LICENSE`. Its original
counter has two focused changes: `update(..., timestamp=...)` accepts capture/replay
time and defaults to a monotonic clock; completed `RepData` carries that same time.
This avoids wall-clock replay timing and global clock patching. The wrapper narrows
the upstream counter's flex/extension zones to 60/150 degrees and resets motion
state after low confidence, identity changes or capture gaps. The wrapper's thresholds
are experimental, not trainer-validated measurements.

No third-party pose model weights, gym videos, training data, or proprietary
competitor code are tracked in Git. Authorised local offline research downloads
are stored in `benchmarks/private/offline/`, including two creator clips and
separate pinned upstream checkouts with their notices. Those two creator clips
are for local inference evaluation, not training or redistribution. The separately
licensed squat training sample is documented above. Curated provenance and
model-output summaries are tracked under `benchmarks/offline-results/`.
Recheck the exact revision and model-asset terms
before adding dependencies. The signed-in Meta terms were unavailable to this audit;
their commercial-use conditions remain unresolved.

## Multi-component visual prototype — DC-026

Qwen/Qwen3-VL-2B-Instruct official model card and
mlx-community/Qwen3-VL-2B-Instruct-4bit card both specify Apache-2.0. Quantized
revision9c4f5209e57b31f4b9dfba735de3fb983739c9cc; public weight/config/tokenizer
files downloaded only into ignored private model storage, with SHA256/size
manifest. No repository Python code or remote-code loader acquired. mlx-vlm0.7.11
(MIT, upstreamBlaizzy/mlx-vlm) installed in a separate temporary environment for
Mac-local offline visual observation, not a validated exercise/PT model or a
Pi/phone runtime commitment. Preserve model/package licences and notices. Generated
observations are proposals; no medical, safety or efficacy claims inferred.

## Instructor-language study — DC-029

Downloaded compressed public playback renditions of DVIDS737860 (Cpl.QuinnHurt,
Marine Corps Base Quantico; GySgtGates/Force Fitness Division instruction) and
DVIDS864563 (AndrewYoung,81stTrainingWing; BOST instruction). Original pages mark
both public domain, subject to DVIDS use limitations and no implied endorsement.
These sources were previously unsuitable for continuous-repetition evaluation;
the new use is explicitly instructional-language analysis. Store original clocks,
attribution, media hashes, transcript uncertainty and exercise/variation contexts.
Raw media/complete machine transcripts stay ignored/private; curated attributed
instruction excerpts and proposed normalized language are research records, not
automatically accepted form labels. No exercise-model checkpoint trained on them.

Local ASR: mlx-whisper0.4.3 from ml-explore/mlx-examples (MIT). Converted
mlx-community/whisper-small.en-mlx revision52a88bf6e98b114a210c21bb83e22d6e1505cb73,
weights481,306,200bytes, SHA256
1bb29b030aca711a035f7a084a0eefac6251ecc2bdd356fa748858fbad082f5a.
Base OpenAI Whisper repository states code and weights MIT; conversion card names
small.en origin but adds no separate licence. Base licence copied beside private
weights. No remote code loader. Temporary ASR environment links existing exact
Torch/MLX/NumPy libraries without modifying their environments. ASR text is machine
generated and may be wrong even without a low-confidence flag.

## New-recording coaching challenge — DC-030

Four12s excerpts from MM-Fit RGB v2 recordings01/02/17/19 use the same verified
CC BY4.0 Zenodo source as above. Retain David Stromback, Sangxia Huang, Valentin
Radu attribution, DOI10.5281/zenodo.7672767, offsets and transformations. Native
playback speed retained, CFR16/H264/audio removal; synthetic app voice added to
review derivatives. No endorsement, form-label admission or commercial release
inferred. Original activity annotations are not expert technique labels. Array
index inspection is not acquisition; no upstream code or new model weights copied.

## Reserved MM-Fit recording check — DC-036

RGB v2 original metadata was rechecked as CC BY4.0 for w12, by David
Stromback, Sangxia Huang and Valentin Radu, DOI10.5281/zenodo.7672767. Only
source192.75–200.75seconds was acquired through bounded byte ranges:10,244,973
upstream video payload bytes,1,167,306byte CFR16fps960x540 H264 excerpt, audio
removed without speed change. Local private overlay/evidence/pose derivatives
retain source hashes and clocks. No full3.09GB recording downloaded.

The official authors' EDA notebook provides workout-to-participant IDs; its
metadata was read only, never executed. w12participant3 is distinct from prior
MM-Fit development people and bank IDs1/5/8. Marine's external performer identity
is not linked, so no all-corpus identity guarantee. Original S3 activity CSV is
used only for factual interval navigation; no label-specific redistribution or
technique-training licence inferred from RGB terms. No new technique approval
or correctness/safety verdict follows from an activity interval.

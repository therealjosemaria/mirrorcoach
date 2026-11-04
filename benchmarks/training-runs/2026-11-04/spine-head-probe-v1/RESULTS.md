# HMR2 head-only spine probe: executable, coaching unmeasured

The user authorized downloading and testing the proposed back measurement.
The previous ordinary pose estimator supplies shoulders and hips but no reliable
intermediate spine landmarks. Adding interpolated points would add no observed
curvature information. This cycle tested an existing pretrained alternative.

**Actual result:** two image-conditioned forwards passed the frozen head-only
smoke test. No training occurred. This is a working rotation-estimation mechanism,
not a completed back-posture coaching component or a pass of the earlier proposed
spine-point/visible-curvature test.

## Exact input and actual outputs

**Video: Healthfx — Body Squat, a physiotherapy perspective — side-view prisoner
squat**, source `t_QsjDtqHN4`. Existing exposed training-pool frames at 64.600 and
65.666667 seconds, each 384×192. Same frozen person box `[145,5,209,166]`.
Both are positive demonstration positions, not a straight-versus-rounded contrast
or fresh holdout. Inverse-normalized model crops were inspected and retain the
intended woman's full body. Each image was processed alone; no target trainer
image was supplied at runtime. Exact hashes are in CONTRACT.json.

| Input | spine1 | spine2 | spine3 | CPU forward |
| --- | ---: | ---: | ---: | ---: |
| Higher, 64.600 s | 18.7953° | 7.7474° | 1.4000° | 8.971 s |
| Lowered, 65.666667 s | 41.4897° | 13.6826° | 3.6033° | 6.370 s |

**These are predicted local SMPL rig rotation magnitudes relative to identity.**
They are not measured lumbar flexion, anatomical curvature, visible rib/waist
coordinates, thresholds for straight/rounded posture, or proof that the second
image needs correction. Magnitudes discard rotation direction; their difference
must not be turned into a coaching rule. HF0-ACTUAL.json and HF1-ACTUAL.json retain
the full local matrices and separate root orientation. No spoken advice emitted.

## Reused pretrained path and setup

HMR2.0b / 4D-Humans code pinned to
`efe18deff163b29dff87ddbd575fa29b716a356c`. Its official forward computes the image
backbone and pose head before constructing body-model outputs. This probe loads
only those complete partitions: 389 backbone and 114 head state tensors, strict
loading, zero remaining meta tensors and zero trainable parameters. It selects
body-pose indices 2/5/8, corresponding to global spine joint indices 3/6/9.
No SMPL body model, skinning, renderer, detector or invented joint positions.
The original architecture/preprocessing definitions are loaded from eight pinned
MIT source/licence files retained in ignored storage; SOURCE_LOCK.json records
their hashes and URLs. Constructor/meta and eval-only dependency shims are
explicit in head_only.py. All instantiated parameters are replaced by checkpoint
state before inference; no random initialization is used for the prediction.

The 2,709,521,501-byte author checkpoint SHA256 is
`c9ea09c834161468638c9de7a782c614e300c622709bf52967274c543ec72fcf`.
The slow canonical transfer was resumed from the README-linked coauthor's pinned
Hugging Face Space mirror. Whole-file author LFS SHA, ZIP CRC, shared prefix and
config identity were verified. SETUP.json records canonical/mirror provenance and
reused partial downloads. No new video acquisition or Pi preprocessing.

An isolated temporary venv reuses system Torch 2.11.0 and NumPy 2.3.4; adds only
einops 0.8.1, PyYAML 6.0.3, OpenCV-headless 4.11.0.86, OmegaConf 2.3.0 and its
antlr runtime 4.9.3. No production dependency/default changed. The checkpoint's
saved OmegaConf/defaultdict metadata required a zero-image loader repair.
weights_only=True remains enabled; scoped known config classes and a pure unused
metadata-to-dict adapter are tested, unknown globals rejected. No unrestricted
pickle load. Initial/V2 helpers and receipts retain the failed setup history.
The external safe-loaded YAML is authoritative, not the saved config metadata.

CPU float32, batch one, four threads. Exactly two forwards, no image retries,
no additional model/detector calls, no optimizer/backward/update. The head's
init buffers come exactly from checkpoint state, not invented zeros.
Checkpoint bytes and in-memory state fingerprint match before/after inference.
Peak process RSS 2,821,095,424 bytes, final system free memory 32%.
Model-run elapsed 27.412 s; frozen inference envelope elapsed 96.638 s including
preflight. Setup began 08:30:04 UTC; inference freeze 09:02:25 UTC. The 30-minute
inference cap does not include that roughly 32-minute download/setup period.
Closure/report/publication time is additional and not measured as active effort.

## Licence and remaining measurement gap

MIT code notices are retained; no upstream code/weights/media redistributed.
The public checkpoint contains ten `smpl.*` buffers; the loader excludes them
from computation. No separately licensed neutral SMPL body asset was acquired,
no body model instantiated and no account/terms accepted for the user. The
head-only technical success does not establish commercial rights to all assets.

The [official SMPL terms](https://smpl.is.tue.mpg.de/modellicense.html) and
[registration/download page](https://smpl.is.tue.mpg.de/) govern the separate body
asset needed for the proposed full joint-coordinate path. Credit is not a
substitute for permission. User review/access is required before that gated
asset is used. Even with it, internal rig points are inferred body-model joints,
not observed vertebrae: visible back-shape usefulness still needs a bounded test.
The current two positive images cannot score that distinction.

## Verification and keep/change/stop

Seven isolated helper mechanism tests pass, including exact buffer preservation,
proper rotations, scoped safe-load behavior and unknown-class rejection. The actual
two-image run verifies the runner path. Repository suite: 494 tests plus four
subtests passed, two optional skips, one existing pytest configuration warning.
The upstream torch.cross deprecation warning was retained. VERIFICATION.json
checks all 63 protected files, five code locks, eight source files, call counts
and unchanged Git index. Earlier stance/hip/foot results and model assets remain
unchanged. Engineering tests do not establish coaching accuracy.

Keep: a reproducible pretrained, image-conditioned spine-rotation path with
known CPU/memory cost; minimal isolated setup and hash-verified download recovery.
Change: distinguish rotation feasibility from point localization and useful
back coaching before spending more inference. No claim of a new complete coaching
event this cycle. Stance remains the completed narrow offline component; hip/foot
have partial real affirmation evidence, not measured real adjustment accuracy.
Stop: two-forward budget consumed. No extra image calls, training, automatic
licence acceptance, body-asset download or threshold-to-cue mapping follows.
Next decision is whether to obtain authorized body-model access for the intended
point test or define a supported rotation-specific evaluation; neither is run here.

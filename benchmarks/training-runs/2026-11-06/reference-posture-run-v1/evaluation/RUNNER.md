# Frozen evaluation adapter and scorer

`INFERENCE_PACKET.json` adapts the original source panel to the existing root `infer_packet.py` schema:46 admitted inputs, official `source_role=validation`, `fit_role=evaluation`, explicit per-frame facing and native crop transforms. Source panel, facing file, official split and individual images are hash-bound. It is preparation only; constructing it made no model calls.

`score_candidate.py` is ready for **root execution after the candidate and StageB implementation are frozen**. It checks the supplied frozen model SHA, features-to-packet binding, raw pose ledger hash and contract binding; it refuses an existing output. It does not perform pose estimation, fitting, calibration or retries.

Example command from the repository root, substituting the exact completed feature report and fresh output paths:

```sh
PYTHONPATH=. .venv/bin/python benchmarks/training-runs/2026-11-06/reference-posture-run-v1/evaluation/score_candidate.py \
  --packet benchmarks/training-runs/2026-11-06/reference-posture-run-v1/evaluation/INFERENCE_PACKET.json \
  --features PATH_TO_ROOT_COMPLETED_STAGE_B_FEATURES.json \
  --model benchmarks/private/reference-posture-run-v1/candidate/model.json \
  --frozen-model-sha256 FROZEN_MODEL_SHA256 \
  --contract benchmarks/training-runs/2026-11-06/reference-posture-run-v1/evaluation/EVALUATION_CONTRACT.json \
  --output FRESH_EVALUATION_OUTPUT.json
```

The command runs the frozen lookup candidate against already extracted features. No source position labels enter `predict_position`; pipeline posture is assessed only for a predicted admitted bottom. A distinct known-bottom route measures posture on all24 source-positive bottom inputs. Missing, unusable, rejected and out-of-profile inputs remain misses in their predeclared denominators. A posture-range exception does not discard a separately measured position result.

The frozen90% position and90% known-bottom affirmation criteria are separate. Actual pipeline affirmation/coverage is reported without inventing another90% gate. Per-family known-bottom affirmation, unsupported outputs and neutral silence retain their frozen criteria. The four selected direction pairs are scored independently; an additional oracle reconstructs compatible intervals from the frozen model snapshot without reading the candidate's outcome/interval fields. A necessary global correction is counted only where a direction query is above all compatible accepted intervals. Lack of four such inputs across two families is a coverage gap, never converted into a successful correction result.

`panel_passed` is a panel-level result. `cycle_passed` remains false in this runner because protected-regression verification and complete fitted-model WebM delivery have not been established by it. Root owns those completion steps.

Seventeen synthetic/unit tests pass. They include tampered roles/facing, missing features, pipeline/known-bottom separation, always-affirm controls, source-admitted negative-angle handling, independent union membership and missing real-guidance coverage. No actual candidate prediction was executed by this worker. See `ADAPTER_VERIFICATION.json`.

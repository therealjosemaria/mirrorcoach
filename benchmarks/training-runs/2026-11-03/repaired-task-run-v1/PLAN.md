# Approved repaired-task execution

Jose approved the frozen repaired-task-v1 settings, requested implementation/tests,
preflight and training only if preflight passes, with a stop on any regression.
This cycle changes no frozen prompt, target, split, rubric, order or threshold.

Parent: exact step152 adapters and Adam; base Qwen3-VL2BInstruct4bit. Adam2e-5,
betas0.9/0.999,epsilon1e-8,bias correction false,no clipping/schedule. LoRA rank8,
scale2,dropout0,q/v layers24–27; base/vision frozen. Batch1,accumulation1.47rows:
9new/context+38English coach replay; two passes/94maximum updates. Four/6/8actual
instants in a single384x192sequence; expected144/216/288merged visual tokens.
Original legacy replay preprocessing and baseline prompts remain unchanged.
Loss:0.5mean activity-value CE+0.5mean cue-value CE; other/prompt weight0.

The approved settings report and exact hashes are in ../repaired-task-v1/.
The runner verifies all locks and external assets before model loading, then actual
postprocessed grids, pixel reconstruction, source-time groups, target decoding and
completion/value masks. Baseline must reproduce the same six correct activity cases
and both standing silences. No updates before every preflight gate passes.

Retention at12/24/47/94; stop immediately at a failed gate. Fit checks0/47/94.
Require7/7specific positive cues and2/2nulls, all old preservation checks, then
one exposed coaching diagnostic evaluation only. No automatic budget extension,
post-hoc phrase changes or checkpoint selection. No sealed/official-validation
media, new teacher/ASR/source/dependency request or paid compute. Focus is useful
posture; no fabricated tempo supervision or live deployment.

Private output: benchmarks/private/repaired-task-2026-11-03/run-01. Save candidate
and optimizer only there, verify frozen base/parent unchanged and exact reload.
Publish compact text evidence, code/tests and actual outcome after the run.

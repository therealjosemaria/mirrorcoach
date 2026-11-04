# Healthfx and historical evidence preservation

PASS, cached measurements only. The new `LockedHipLeg` wrapper selects historical
model-left23/25/27/29/31 on existing Healthfx64.6s setup. Its setup measurement and
65.666667s endpoint dictionary compare exactly with the unchanged original
`hip_back_guidance.measure` outputs, not approximately. The subsequent hip-practice
and historical hip-back-description outputs are canonically identical.

- Original Healthfx cue: **Good. Your hips are moving back as you lower.**
- Knee-bend change:59.15922383575307degrees.
- Hip-back change:9.78240966796875deliveredpixels.
- Original setup/endpoint minimum visibility:0.9607888460159302/0.9375994205474854.
- Original stance49/50adjustments and54.4/55.2affirmations unchanged.
- Original foot-direction55.2affirmation and torso67.3affirmation unchanged.
- All five original scheduled raw coaching events unchanged.

Twenty protected code/configuration/result/cache hashes and the local staging
index fingerprint are unchanged. The earlier failed PureGym0/4 and passing
FITTR17/17result remains frozen. Its cached ledger still contains71reservations
and71poses:20PureGym,51FITTR. The other six selected test IDs appear neither in
that ledger nor this batch's private test artifact paths; they remain unopened
by this worker. No new source access, video decode, model call, training, download,
dependency or network work occurred in this preservation task.

`HEALTHFX_BASELINE.json` preserves exact expected values and input paths;
`PRESERVATION_LOCK.json` preserves hashes and historical ledger counts;
`VERIFICATION.json` records the successful after-integration assertion checks.
The initial snapshot assertion compared JSON-loaded lists against runtime tuples
in foot-vector evidence and failed after writing the snapshot. Canonical JSON
comparison resolves that representation mismatch without rewriting the frozen
baseline or altering numeric values. This was a check-mechanism repair, not an
image/model retry or a result change.

This preservation pass does not itself establish PureGym leg identity or coaching
success. Those are independently evaluated in the parent visible-leg-lock cycle.

# Cached preservation gate: preflight PASS

Before new-source image inference, this worker froze38protected file hashes,
five canonical expected-output hashes and the existing staging-index fingerprint.
The expected outputs come from completed historical records, not predictions on
the six new recordings. This worker read no six-source content and ran no new
model calls, training, source acquisition, dependency or network work.

## Actual retained behavior

- **Healthfx, all four components:** default model-left hip setup/endpoint
  measurements match both the unchanged original function and prior baseline
  dictionaries exactly. The original hip-practice affirmation and historical
  hip-back teaching outputs match. Four stance checks, original foot affirmation,
  original inverse-transform torso angle and torso affirmation match exactly.
- **Healthfx speech:** all five raw events and the recomputed scheduled/discarded
  sequence match the historical schedule, including exact words, timing and gaps.
  Historical video/audio file hashes remain protected. No speech was regenerated.
- **PureGym locked leg:** the entire cached replay matches, including four supported
  endpoint affirmations and17post-setup samples locked to the same model-right leg.
- **Original PureGym failure:** the old fixed-left path still returns0/4usable;
  its failed historical result is not replaced or promoted.
- **FITTR feet:** all17original foot predictions and their evidence match exactly.
- **Stance continuity:** the entire prior replay matches, including all eight flag
  checks, retained/reacquiring/reset states and two original coaching events.

All38protected file hashes and the existing staging index match before/after the
cached checks. The original pose ledger remains unchanged. The checker compares
canonical values, preserving exact numbers while treating JSON lists/runtime
vector tuples as the same representation. It does not use an aggregate pass count
that could conceal swapped regressions.

Three small guard tests pass: changed wording is rejected, a changed protected
file is rejected, and nonfinite values cannot be silently serialized. The existing
pytest configuration warning remains. The actual complete cached preflight also
passes; see `preflight-VERIFICATION.json`. These are engineering retention checks,
not accuracy measurements on any new source.

## Reuse after a root stage

Run the same checker with a new stage label, for example:

```sh
.venv/bin/python benchmarks/training-runs/2026-11-05/squat-six-transfer-v1/preservation/check_preservation.py --stage post-first-source
```

This command recomputes only the preserved cached behaviors and hashes. It neither
loads images nor calls a pose model. Distinct stage labels preserve earlier
verification records; an existing output is never overwritten. Any mismatch raises
and must stop further scored work. Preflight PASS alone does not authorize a
new-source continuation after an early coaching gate fails; root's frozen contract
still controls that decision. No historical rule, score or source role changed.

## After XHIT stop: preservation PASS

The unchanged checker ran again under the distinct `after-xhit-stop` stage. All
protected semantic results exactly equal preflight; only the check timestamp
differs. Healthfx all four components and five speech events, PureGym locked4/4
and17states, FITTR17/17, stance continuity eight checks/two events, original
PureGym0/4,38protected hashes and staging index remain unchanged. Preflight was
not overwritten. See `after-xhit-stop-VERIFICATION.json` and
`FINAL_VERIFICATION.json`.

No regression was detected in these protected calculations or outputs. Root's
reported XHIT new-source failure remains a separate failed transfer result;
retention does not make its unsupported corrections acceptable or authorize the
remaining five recordings. This worker did not view XHIT or those other source
contents, run new inference or change any measurement or coaching rule.

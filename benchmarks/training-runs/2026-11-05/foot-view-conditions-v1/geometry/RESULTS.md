# Conditional plane-rectified yaw: synthetic results

**PASS of conditional arithmetic and rejection tests.** Six fixed known-geometry
scenes combine frontal/30degreeoblique cameras with paired0/+15/−15degreefoot yaw.
All12left/right recovered outward angles match their known values within1e-8degrees.
Neither parallel-foot scene is falsely classified outward. This includes perspective
views where a positive image fan alone would be ambiguous.

All12missing/mismatched condition checks reject without reporting a yaw angle.
They cover absent or unvalidated calibration, unknown endpoint plane, body frame,
identity, context, lens mapping, error validation, degenerate axis, transform mismatch,
nonfinite matrix and excessive uncertainty. The uncertainty example reuses the
frontal+15degree scene with explicitly assumed synthetic bounds:0.002m per endpoint
and1degree body-axis error. Its bound follows `asin(2e/axis_length)+body_error` only
when `2e<axis_length`. These are known toy assumptions, not measured video errors.

Nineteen helper tests pass with the existing pytest configuration warning. Contract,
code and theory hashes were frozen before execution and remain unchanged. The six
unique scenes are reused for deterministic test/report verification; no extra camera
or yaw setting was introduced. Exact scalar results are in RESULTS.json.

## What this does and does not establish

The helper is isolated from coaching and accepts independently validated metric
plane geometry, endpoint-plane evidence, body frame, identity, matching image/lens
context and conservative error bounds. It checks supplied metadata's presence and
consistency; it cannot authenticate the referenced evidence or create calibration
by accepting a flag. It supports planar endpoints only and does not implement a
height model.

The old synthetic parallel-feet counterexample remains positive in image fan and
unchanged. The new controls show why validated rectification and body orientation
can resolve the ambiguity when their premises are truly known. They do not supply
those missing premises for XHIT/FITTR. Root audits actual cached evidence separately.

No real cached foot yaw was evaluated, camera calibrated, coaching policy changed,
model called, source added or training run. The other five recordings remain closed.
The official geometry/landmark sources and full conditions are in THEORY_AND_API.md.

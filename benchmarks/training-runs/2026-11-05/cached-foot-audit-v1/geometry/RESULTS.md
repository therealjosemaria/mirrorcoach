# Cached feature decomposition and geometric counterexample

The frozen diagnostic completed with zero model calls, training, source acquisition
or changed coaching rules. Six helper tests pass with the existing pytest warning.
All input hashes remain unchanged. Exact source vectors remain private; compact
scalar results and recovery hashes are in RESULTS.json.

## Old score reproduced

The unchanged old left/right outputs reproduce at both fixed XHIT records within
the frozen1e-12 absolute tolerance. The all-baseline and all-contrast hybrids also
reproduce the corresponding old model-left component.

| Raw foot from frame | Raw up from frame | Raw lateral from frame | Model-left component |
| --- | --- | --- | ---: |
|0|0|0|−0.0593804|
|0|0|6|−0.0444146|
|0|6|0|−0.0583559|
|0|6|6|−0.0433279|
|6|0|0|+0.0346650|
|6|0|6|+0.0496377|
|6|6|0|+0.0354631|
|6|6|6|+0.0504967|

For these eight predeclared combinations, the estimated raw model-left foot vector
determines which side of zero the result lands on. Changing that factor alone is
sufficient to flip the baseline sign. Changing only up or lateral is not. Up and
lateral still alter the scalar value. This is an algebraic dependency finding for
one exposed pair; it does not identify true foot rotation, isolate detector error,
or make the hybrid vectors physically observed body poses.

## Parallel feet can produce positive projected fan

One fixed synthetic pinhole example uses identical parallel3Dfoot directions, with
toes closer to the camera than heels. Projected heel span is166.6667pixels and toe
span181.8182pixels: gap+15.1515pixels and normalized gap+0.090909. No actual source
camera or physical toe angle was fitted. This is a constructive counterexample
to treating positive gap alone as proof of outward yaw or correct posture.

The root's single39-frame projected-fan descriptor experiment is separate. Even
a39/39positive corner-stability result would be descriptive evidence only. It would
not authorize replacing foot_practice, establish individual-foot yaw or real
correction accuracy, or rescue the original XHIT failure. No second descriptor,
threshold retuning, extra source or policy promotion was attempted here.

Official landmark/coordinate definitions and projection limits are documented in
[THEORY_REVIEW.md](THEORY_REVIEW.md). The precise pre-run factor definitions,
tolerance and input hashes are frozen in PLAN.json and DECOMPOSITION_PLAN.md.

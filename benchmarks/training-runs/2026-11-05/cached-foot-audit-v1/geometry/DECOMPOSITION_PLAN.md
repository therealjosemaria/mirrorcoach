# Cached three-factor feature decomposition: freeze before execution

Question: which changes in the estimated vectors algebraically contribute to the
old model-left outward-sign difference between XHIT frame0 and frame6? These
frames and their old outputs were already exposed. This is a diagnostic of the
existing formula, not a blind trial or proof of physical causation.

Use only cached world landmarks for frame0 baseline and frame6 contrast. Keep
the same source IDs, raw records and old code. No new pose call or image decoding.

The three factors must be the **raw** vectors, not already-normalized dependent
outputs:

1. Model-left foot vector: foot-index31 minus heel29.
2. Up vector: shoulder midpoint minus ankle midpoint.
3. Lateral vector: mean of left-minus-right shoulder and hip vectors.

For each of the eight combinations, independently choose the baseline or contrast
record for each factor. Normalize the chosen up vector. Reproject the chosen raw
lateral and raw model-left foot vectors into the plane orthogonal to that up vector, then
normalize them. Compute the same signed dot products as the original policy.
Using raw vectors is essential: selecting already-projected axes would hide the
up-vector dependence or create inconsistent factor semantics.

Before interpreting hybrids, all-baseline and all-contrast results must reproduce
the existing original formula to a frozen floating-point tolerance. Stop on a
reproduction failure. Report all eight combinations, not only a favourable clamp.
The originals' sign rule remains unchanged; no hybrid becomes a coaching input.

Describe changes as algebraic contributions and interactions of estimated
features, not as measured foot rotation or detector error attribution. A clamp
can show sensitivity in this formula; it cannot identify true body orientation,
validate one monocular depth estimate, or justify retuning a threshold.

The original left/right outputs are reproduced separately as baseline receipts;
the eight hybrids concern only the predeclared model-left sign. Right-foot vectors
are not introduced as another factor or candidate. Root authorized this diagnostic
after freezing CONTRACT.json. PLAN.json records exact input hashes, tolerance and
the single synthetic parallel-feet perspective control before execution.

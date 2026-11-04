# Hip-only English check complete; stop before another experiment

The [hip-only result](../benchmarks/training-runs/2026-11-04/hip-only-english-v1/RESULTS.md)
is **0/2direction passes**. Exactly two English responses,unchanged step152,same
Healthfx64.600/65.667s images,both orders. First confuses height and front/back;
reverse gives wrong direction and repeats to80-token cap. No training,retry,new
images or checkpoint. Model/files unchanged.465tests+4subtests pass,two optional
skips,existing warning. One exposed pair is not general validation or a coaching gain.

Keep existing positive landmark/stance/context evidence. Proposed next decision:
can already-working landmark observations support a specific source-grounded
hip-back instruction with lower risk/effort than VLM adaptation? This is a proposal,
not authority for another test,policy change or training.

The [readiness baseline](../benchmarks/training-runs/2026-11-04/hip-pattern-readiness-v1/RESULTS.md)
and [proposed12-update settings](../benchmarks/training-runs/2026-11-04/hip-pattern-readiness-v1/PROPOSED_SETTINGS.md)
remain unchanged. The older joint hip/knee semantic preflight is UNRUN;do not mark
it passed/failed using this narrower question. No automatic optimizer,training,
threshold retuning,acquisition,scope expansion or revival of36-update/rejected branches.
Posture first;speed deferred.

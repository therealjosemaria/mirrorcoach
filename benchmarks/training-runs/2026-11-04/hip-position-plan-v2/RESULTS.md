# Hip-position criterion v2: ready for a cache-only baseline

Planning only;no model calls or implementation. v1 is preserved. The user's
correction removes its unnecessary same-person paired-target prerequisite.

**Practice:** move your hips back as you lower. Existing Healthfx ASR54.52–60.20s
and Washington ASR21.08–24.56s support this practice. Source identities/receipt
hashes are in v1 and PLAN.json. ASR was not independently heard;presenter
qualifications are unverified. The current person is assessed against this
explicit practice,not against another image or a universal hip offset.

**Two outputs:**

- Following: “Good. Your hips are moving back as you lower.”
- Not following: “As you lower, move your hips back.”

Current temporal observations establish movement. They may contain several
frames;these are not runtime reference/current correctness pairs. A single still
image cannot establish hip movement. Known squat context is supplied. Still,
preparation,ascent and bottom hold must not become not-following labels. There is
no third coaching response. Observation admission is separate from message delivery:
a supported message may be delivered within the known ongoing squat exercise,
including between sets;no hard instantaneous descent cue gate is needed.

## Existing baseline evidence

| Current observation | Saved hip-back / knee-bend | New criterion expectation |
| --- | --- | --- |
| Healthfx64.600→65.666667s |9.7824px /59.1592degrees|Following;affirmation|
| Washington37.245125→39.665125s |14.5688px /31.0802degrees|Following;affirmation|

Both use cached raw poses and source-admitted lowering windows. Washington has
sparse endpoints;continuous lowering is not independently established. Its old
3pixel-down gate failure remains a failure in the historical task. The new task
versions criterion evidence separately from that unnecessary delivery gate;it
does not retune old code or retroactively rescue the score. Healthfx4/4,Washington
W1FAIL/W3PASS/W2UNRUN and stance results remain frozen.

**Ready now:** reuse cached hip-to-ankle displacement evidence to implement an
isolated two-message policy and run those2real following windows. A clearly
synthetic lowering-with-zero-backward-motion control can test the adjustment
branch mechanically. Report its result separately;it is not a real-video success.

**Remaining evaluation limit:** no actual not-following lowering window was
established in the inspected Healthfx/Washington/Hawkes material. That does not
require a paired trainer image,a bad-form catalogue,manual timestamps or a separate
reviewer. It limits the claim that both coaching branches are validated on real
current footage. Ordinary early descent,ascent or held positions cannot fill it.

**Future proposed bounds:**25minutes,at most3new pose calls,cache-only first
baseline recommended(0new calls),0generative calls/training/new video/retries.
Before execution freeze exact code/settings;no new measurement threshold is chosen
here. Stop on failure without retuning or expanding. Any later actual adjustment
window is admitted individually against the criterion and source context.

PLAN.json preserves verified local frame/cache/code/v1 hashes. No shared edits,
Git actions,training or automatic next experiment occurred in this planning work.

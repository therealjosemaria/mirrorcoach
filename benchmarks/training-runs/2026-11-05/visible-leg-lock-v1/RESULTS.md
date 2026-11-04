# Visible leg selected at setup and locked: cached PureGym PASS

User authorized this bounded cached-only task after the twenty-source cycle's
early hip-coverage failure. Three workers separated implementation, independent
source/answer review and Healthfx preservation. Root froze the task, ran the replay
and integrated verification. No new pose calls, training, source access or downloads.

## Actual output and measurement change

**PureGym — Leg exercise - How to bodyweight squat**, black-clad woman, near-side
view facing image-right, existing source3.0–6.8s. At the unchanged3.6s setup/anchor,
the wrapper first tests the historical left chain using the unchanged measure.
That chain is unobservable. The right chain24/26/28/30/32is usable, so it is selected
once and retained through all17post-setup samples, through descent and ascent.
The3earlier samples remain preselection; the code does not use future setup
evidence to assess them retrospectively. Independent cached-pixel review found
the same projected foreground leg plausible in all17samples, not anatomical truth.

All four frozen lowering endpoints produce the unchanged, source-supported text:

> Good. Your hips are moving back as you lower.

| Source endpoint | Knee bend from3.6s anchor, projected degrees | Hip-back displacement, pixels | Actual outcome |
| --- | ---: | ---: | --- |
|4.0s|55.0022|34.7997|affirmation|
|4.2s|74.5477|43.4127|affirmation|
|4.4s|90.0684|51.8571|affirmation|
|4.6s|92.6187|55.2899|affirmation|

**4/4 usable and expected responses**, yielding one unique proposed affirmation
for the known exercise, not four repetitions, spoken messages or clinical
correctness observations. No new audio was generated or delivered. These projected
measurements support the declared hip-back task; they are not calibrated joint
angles, universal technique targets or proof of injury prevention.

## Why this is a measured improvement

The old fixed-leg path had0/4usable observations despite visible hip-back movement.
The new wrapper uses setup observability, not the desired cue, to choose one leg.
The coaching function, known facing, anchor, endpoints, words and10degree bend gate
are unchanged. Visibility0.8, image margin2pixels and minimum segment10pixels are
unchanged. The existing hip measurement/policy modules were not edited; right-leg
coordinates are copied into the existing measurement slots only inside the wrapper.
Input points are never modified. Later loss of visibility returns an unobservable
measurement without switching legs or inventing a fresh affirmation. A changed
image size requires a new setup instance.

Original PureGym0/4and FITTR17/17remain exactly preserved in their original cycle.
This separately versioned cached replay passes; it does not retroactively promote
that failed cycle or establish transfer to another recording.

## Preservation and engineering checks

Healthfx selects its historical left chain. Both original hip measurement
dictionaries are exactly equal, and original hip policy/teaching outputs match.
The four stance checks, original foot and torso affirmations, and all five earlier
spoken events remain unchanged. Independent preservation checks pass. All578prior
protected files, ten replay-input/code hashes and the pre-existing staging index
are unchanged. The old ledger remains71reservations and71pose results; this task
adds zero. Raw poses, images and diagnostic overlays remain private and out of Git.

Ten new wrapper tests and two cached replay tests pass; the default full suite is
557tests+4subtests, two optional skips and the pre-existing configuration warning.
The preceding cycle's565count included20separate benchmark-helper tests; those
unchanged helpers were not rerun here. Unit checks cover default preservation,
right fallback, later occlusion without switching, no outcome-dependent selection,
input/rule immutability, no usable setup, and unchanged margin/segment gates.
The independent final audit confirms the four responses and causal selection.

## Reassessment and boundary

Keep setup-based, default-preserving selection and one-leg consistency; do not
train a model to compensate for a fixed-limb integration assumption. Selecting a
usable leg once is more useful here than lowering confidence or alternating legs
per frame. Confidence alone does not establish correct geometry; retain the visual
identity check and protected regression examples when extending this behavior.

The gain is useful hip feedback on one already-exposed cached recording. Broader
four-component coaching remains open, and no real corrective opportunity was
tested. Exercise, person, view and lowering context are supplied. Automatic
context recognition and live integration are not established. Remaining six
development recordings stay unopened/unrun; no automatic training, extra model
calls or expanded evaluation follows. Any next test needs its own bounded contract.

To check the cached replay without overwriting its frozen report:

```sh
.venv/bin/python -c 'from scripts.run_visible_leg_lock import replay; print(replay()["passed"])'
```

This command checks saved landmarks and hashes; it performs no model inference.

# Athletic squat — identical padding removal gives a local pair pass

**Named clip: Athletic side-view squat — grey top and maroon trousers.**
Same source WTaypN04omQ and frozen native images23.100s(A)/24.800s(B), still an
exposed training-pool diagnostic, not fresh validation. No source-role changes.

Question: can the unchanged Full pose model recover a supported fixed-leg knee
bend comparison when only the black side padding is removed?

**Pass at this narrow scope.** Exactly two detections, both usable. Model-left
23/25/27retained from the earlier test and visually inspected inA before B.
Overlays plausibly align the same foreground leg in both; physical anatomical
left is not independently verified. B has visibly greater knee bend, as frozen
before inference, and the projected internal angle is smaller.

| Input | Original padded baseline | Identically cropped input |
| --- | --- | --- |
| A —23.100s | Pose found;166.3projected degrees | Pose found;161.8degrees;min visibility0.948 |
| B —24.800s | No pose | Pose found;72.3degrees;min visibility0.961 |

The baseline used exactly two detections in transfer-v2. This cycle used exactly
two additional detections, zero retries. No failed original result was relabelled.
Coverage changed1/2to2/2on this one fixed pair; this is not a population accuracy
rate or a confidence interval. No order-control or same-image inference was added.

One rectangle [136,0,248,192] was frozen before inference and applied to both
384x192images, yielding112x192inputs. Removed columns have maximum RGB value0
in both; retained pixels match exactly after lossless PNG save/reload. No resize,
rotation, person-part crop or new source pixels. Both crops were inspected before
inference: whole head, arms, torso, hips, knees and shoes visible. Annotated plots
show the cropped full-person detector input plus an enlarged inspection view.
Original images remain unchanged. Derived PNGs/overlays/caches remain ignored.

Same installed MediaPipe0.10.21Full and detector hashes, static-image mode,
complexity1,smoothing/segmentation off,detection confidence0.5. One constructor-only
preflight passed in the approved unsandboxed context in0.270s with process()blocked,
zero process calls and no images loaded during preflight. No dependency/model
download, paid compute, VLM/teacher call, optimizer/training, checkpoint change or
security change. outcome.json records timing within the30-minute cap with two
minutes reserved for initial preparation. No next inference automatically follows.

The cropped-input mechanism and retained pixel identity were checked before
inference. Two new crop tests passed in the existing image-processing environment.
Main suite392tests plus four subtests passed, two Pillow-dependent tests skipped
there and actually run separately. Existing pytest configuration warning retained;
Pillow issued a getdata deprecation warning in a passing crop test. Initial main
collection failed on absent optional Pillow; resolved by separating environments,
without installing dependencies or changing the scientific model/settings.

Learned: input framing is consequential even without new information or training.
The one input change recovered B pose coverage in this pair. It also changed A's
estimated angle by about4.5degrees, so do not treat these as calibrated joint
angles or use a universal depth threshold. The runtime's NORM_RECT warning,
small source raster and qualitative overlay review remain precision limits.
Visibility scores are not probabilities of correct placement. No independent
3D accuracy, continuous leg tracking, correct form, timing or coaching measured.

Keep: deterministic full-person padding removal as a promising preprocessing step,
with explicit geometry and pixel checks. Change: evaluate a short preselected
sequence next to test leg consistency and descent/ascent timing. Stop: no more
still-pair retries, model changes or training in this cycle. That sequence test
requires its own small frame/effort budget and authorization; it has not run.

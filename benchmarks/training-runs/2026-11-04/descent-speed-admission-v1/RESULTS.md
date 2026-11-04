# Real-video speed task stops at evidence admission

User approved one recording,three complete comparable-view repetitions,a genuinely
faster descent and a matched descent relative to a selected reference,with frozen
criteria before inference. Budget60minutes,120pose calls,no training/acquisition
or retuning. If footage cannot support the comparisons,stop and report the gap.

**Actual result:no clearly faster case admitted. Zero pose/model calls.**
The reference/matched/faster experiment did not run;no model score exists. The
working stance/cue components,source roles,weights and historical results remain
unchanged. No tempo estimator was implemented. This is a bounded source-evidence
finding,not improved tempo coaching and not a failed pose model.

## Footage and admission method

**UCLA — BHIP How to: Air Squat — white UCLA shirt.** Existing source
zhGVm7IBPuY,hash77206d21...275bb7,training_pool,previously exposed preparation and
rejected-training lineage. One source only. No sealed/validation material inspected.

First reviewed the20–47ssquat portion using108small4Hzderived images. Early
execution includes a prolonged held/frozen low position;view changes to side and
back near38–41s. Those are unsuitable for treating the whole clip as one continuous
ordinary-paced comparable sequence. Excluded first held/frozen demonstration,
camera change and ending fade. No speed label is inferred across an edit.

Three later complete front-view repetitions around31.25–36.8slooked usable,and the
third appeared faster in the coarse preview. Before inference,prepared166native-
timestamp review images of that short range on Pi. Source PTS and source/image
hashes verified. Reduced427px-wide JPEGs and enlarged person crops were used only
for qualitative inspection;no model inputs were prepared or processed. Native
PTS,not nominal preview grid times,underlie the following review estimates.

The first of these three was retained as reference,second as matched candidate,
third as faster candidate. Did not swap reference after reviewing the result to
manufacture a speed contrast. No claim of exact physical movement onset:visible
start/bottom brackets retain review uncertainty and are not independent trainer
annotations. Completion was checked visually;no completion detector was tested.

## Actual reviewed timing intervals

| Candidate | Reviewed descent-duration range | Admission finding |
| --- | --- | --- |
|Reference,roughly31.25–33.55s|0.534–0.801s|Selected demonstration only|
|Matched candidate,roughly33.55–35.37s|0.501–0.767s|Compatible with conservative reference band|
|Faster candidate,roughly35.37–36.8s|0.434–0.667s|Does not establish a clearly faster example|

Reused the existing conservative_reference_band with its20%engineering tolerance:
reference band0.427–0.961s. A clear faster example requires the query's
ENTIRE duration uncertainty interval below the band's lower edge. The candidate's
upper bound0.667s is not below0.427s;
indeed its reviewed interval is compatible with the reference band. Do not call it
a necessary speed correction. It may be somewhat quicker;the evidence does not
meet the declared task distinction after uncertainty. Do not shrink uncertainty
or narrow the deadband simply to make a positive label.

The existing tolerance is not a universal ideal,Gaussian correctness band or
professionally validated numeric speed limit. This task would have been explicit
matching to the selected demonstration. Jose's earlier approval of other clips'
whole-clip tempo does not create event timing or numeric tolerance labels here.

ADMISSION.json preserves exact review brackets,source role,band and decision.
The admission record is hash-frozen after visual review and before any possible
model test. No original source label or older evaluation rubric was modified.
No speech such as “On your next rep,lower a little more slowly” was generated,
because this selected evidence did not justify the predeclared faster case.

## Scope,verification and lessons

Reviewed one existing recording;274derived review images,not274videos or model
examples. All assets remain on Pi/in ignored Mac storage;only compact provenance,
review estimates and hashes enter Git. No source downloads,ASR/teacher/pose calls,
package installs,training,runtime changes or production changes. Existing tempo
comparison arithmetic was reused,not rebuilt or reported as a new gain.
No application Python changed;the422-test/four-subtest suite result remains
historical. Verification here consists of source/frame identity,native timestamp
ordering,interval arithmetic and admission-rule checks. No new neural quality
or pose-accuracy result is claimed.

Keep the successful stance component and the reference/uncertainty discipline.
Change the next source choice:the short UCLA ordinary repetitions do not supply
this clear faster-versus-matched contrast. A coarse impression of faster motion
was insufficient. Admission before implementation prevented spending120pose calls
and building an estimator against unsupported expected answers.

Next proposed step only:review an existing eligible recording that explicitly
contains distinct descent paces with comparable view and context,or choose an
explicit measurable pace-following task. It must pass evidence admission before
implementation. Do not silently swap to timestamp-warped synthetic video,another
source,threshold tuning,or training in this stopped cycle. No automatic source
expansion or next experiment follows. This review establishes no training need;
training cannot manufacture trustworthy evaluation labels from this gap.

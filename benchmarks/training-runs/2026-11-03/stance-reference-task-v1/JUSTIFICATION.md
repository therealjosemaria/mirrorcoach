# One sourced posture relationship: reference-relative stance width

Status: source review and frozen task proposal only. No implementation, model/pose
inference, audio generation, transcription or training. This cycle does not claim
improved coaching. The user requested a verified source and justified criteria
before implementation or training.

## Selected evidence and why this relationship

**Video: Royal Navy — 2. Air Squat — green shirt/camouflage trousers.**
Existing source ID9jzO-mRvLok, official training_pool/prepared_only. The same
front-facing person changes stance during setup. At13.20s the feet are closer
together;at14.76s they are farther apart. Native640x360frames show both shoulders
and both feet;the framing is stable across this pair. The later16.80s camera zoom
is excluded. These are visible relative differences,not calibrated anatomical
shoulder width or a3Dmeasurement. The initial setup stage is not labelled faulty.

The cached source narration describes shoulder-width foot placement,then outward
toes. We select WIDTH ONLY. The Royal Navy's official written squat guide
independently instructs shoulder-width foot placement:
https://www.royalnavy.mod.uk/careers/joining-process/get-fit-to-join/exercises/squats

This is institutional exercise guidance;we have not verified the presenter's
individual credentials. The exact YouTube page could not be fetched live. Its
Royal Navy attribution/title/channel ID are retained from the existing source
registry/split,not newly authenticated by a successful video-page response.
The written guidance is verified directly from the official domain. That resolves
instruction corroboration without pretending to have independently heard the audio
or established the presenter's qualification.

Pi video hash a54a5313...085443 and raw cached ASR hash7f1f8606...59884 were freshly
read and matched against versioned identities. Source-frame bundle and three
chosen image hashes were checked,then native images visually inspected. Raw ASR
has adjusted segment boundaries alongside original_timing;retain both and infer no
precise movement timing from them. No ASR rerun or teacher inference. An old Mac
acquisition registry did not contain this later source;it was not used to invent
missing metadata. Current split/audit and exact Pi assets supply identity.
SOURCE_EVIDENCE.json records paths,hashes,spans and uncertainty.

## The proposed task

The application explicitly selects the demonstrated wider setup as a positive
reference. Given that reference and a current image,assess visible lateral foot
separation and choose the appropriate width action. This is assistance with
matching a selected setup,not diagnosis that an uncommon stance is unsafe.

| Case | Actual image | Expected observation | Final coaching |
| --- | --- | --- | --- |
|S1|Royal Navy13.20s,relative to14.76sreference|Feet visibly closer together than reference|Move your feet a little farther apart to match this stance.|
|S2|Royal Navy14.76s,same reference|Reference matched|No width instruction|
|S3|Scott shirtless outro,feet outside frame,same reference|Cannot observe stance width|Cannot assess;no adjustment instruction|

The spoken sentence is OUR concise action paraphrase,not a verbatim quotation.
The selected reference supplies the setup target. It does not supply the current
state;that must come from the actual current image. Reference/current identities,
source titles,timestamps,transcript,expected answer and target sentence do not
enter the detector request. The final action policy may use the approved sentence;
that delivery mechanism cannot count as perception evidence.

TASK.json freezes exact source-bound images,meaning,pass/stop criteria and proposed
future caps. The old corrective panel,its unresolved labels and every previous
score remain unchanged. This is an explicit task change,not a rescue of the
failed knee benchmark. It reuses the old stance source but adds a reference-relative
observation/action requirement,which the old generic instruction target did not
measure. No claim of a new capability follows from drafting this requirement.

## Why this is a defensible increment

- A visible relationship drives an actionable direction,and that direction stops
  once the selected reference is matched. Descent/standing classification alone
  cannot solve the two same-person,same-exercise standing cases.
- The instructional theme has primary institutional written support and aligned
  source narration. We need no manufactured bad-form labels or new recording.
- We can separately reject wrong perception and poor instruction. A correct
  sentence without the right observation fails;an accurate observation without
  the right action also fails.
- Static setup deliberately removes unverified timing/calibration requirements.
  This is a useful bounded setup skill,not the complete eventual squat trainer.

A raw current/reference stance observation plus action is required,with visually
plausible supporting evidence. All3cases must pass with zero unsupported additions.
Always-widen,always-silent and always-uncertain strategies each fail at least two
of the three expected relation/action pairs. Unknown is appropriate only onS3.
S2is an exact-reference identity control;passing it does not establish tolerance
of natural variation or cross-person generalization. S1/S2have one recording and
person;S3adds only a visibility contrast,not independent posture validation.

## Protected scope and stops

No knee tracking,toe orientation,heel contact,foot pressure,spinal posture,tempo,
repetitions,pain,safety or injury claims. The professional guide's safety language
is not adopted as a measured outcome. The selected setup is not a universal
ideal. No source median or Gaussian establishes correctness.

No detector/model selected by this planning cycle. A later authorized implementation
must consume the frozen whole images and check actual delivered visibility before
scoring. No automatic cropping,scaling change,extra frames or model sweep. Future
first attempt is proposed at3cases,maximum6model/pose calls,60active minutes,one
prompt variant,zero retries/training/new sources/paid compute. These caps do not
authorize execution. Stop on missing required visibility,ambiguity,invalid or
unsupported output,or resource/runtime failure;record unrun cases as unmeasured.
No threshold tuning,extra source or training automatically follows failure.

A pass would justify only a separately proposed different-recording test. It
would not establish a general trainer,live glasses performance or fine-tuned
posture accuracy. There is no automatic return to the rejected36-update proposal.

## Preparation verification

Checked official source instruction,existing split eligibility,Pi video/ASR
identity,bundle/image identities and native visual contrast. Freeze hashes and
case/action consistency are verified mechanically. No application code changed;
the existing412-test result is historical and was not rerun or claimed as a new
coaching result. Raw media remains ignored;only compact records enter Git.

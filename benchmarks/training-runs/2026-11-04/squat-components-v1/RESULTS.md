# Four squat components: stance preserved; hip/foot partial baselines; spine feasibility

User authorized3workers for foot direction,hip positioning and separate spine
landmarks. Later clarification replaced feet/hip paired-reference gating with
sourced good-practice criteria on CURRENT images/movement. User conditionally
authorized applying the stance approach where ready. No tempo/glasses/count or
exercise-recognition expansion;two English coaching outcomes only.

| Component | Actual current status | Next specific gap |
| --- | --- | --- |
| Stance width | Prior selected offline milestone preserved | No new stance work in this cycle |
| Hip positioning |2/2real following windows receive specific affirmation;2synthetic controls select sourced reminder | Real not-following correction remains unmeasured |
| Foot direction |1real following image affirmed;second stops on wrong person;third unrun | Intended-person selection,then remaining frozen-case evaluation |
| Back posture | One pretrained intermediate-spine candidate investigated;no execution | Suitable back-shape evidence,model assets/deps and separate terms |

**Progress remains1/4completed narrow components.** Hip and foot gained partial
working behavior,not full correction validation. No source-held-out or general gym
personal-trainer claim. Complete-video coordination is a later separate test after
four components meet their criteria;individual passes do not automatically pass it.

## Actual outputs and work

Hip:Healthfx64.600–65.667s and Washington37.245–39.665s both yield
**"Good. Your hips are moving back as you lower."** Existing raw pose coordinates
are exactly reused;new criterion observes knee bending and hip-back direction,
without trainer target image or extra downward-hip speech gate. Synthetic zero/
forward hip controls yield **"As you lower, move your hips back."** Real reminder
accuracy is unmeasured. New-task affirmation0/2baseline→2/2 is not a rescore of old
Healthfxteaching/Washingtonphase tasks;their results remain untouched.

Foot:Form Firstblack-shirt demonstrator30.709s yields **"Good. Keep your toes
slightly turned outward."** Existing MediaPipeworld coordinates supply heel/toe
vectors in a body-relative plane;outward components0.409/0.538agree qualitatively
with the visible shoes. Runna16.76s detector selected the male trainer instead of
the foreground woman;the frozen intended-person check stopped BEFORE foot advice.
No imaginary wrong foot message was scored. Royal Navy14.76s remains UNRUN.
Exactly2of3allowed image calls,no retries/crop changes/rule tuning/training.

Spine:worker found official HMR2.0b/4D-Humans candidate pinned to
[efe18de](https://github.com/shubham-goel/4D-Humans/tree/efe18deff163b29dff87ddbd575fa29b716a356c).
It estimates local rotations for intermediate SMPL spine joints;stock output
remapping hides them. These are inferred parametric joints,not observed vertebrae
or validated curvature. No model/dependency installed,no assets downloaded,no
terms accepted. Separate SMPL body asset and a justified visible back-shape test
remain unresolved. CPU fallback documented;local memory/speed unverified.

## Records and verification

- [Hip actual baseline](../hip-practice-baseline-v1/RESULTS.md)
- [Foot actual baseline](../foot-practice-baseline-v1/RESULTS.md)
- [Foot criterion plan](../foot-direction-plan-v2/RESULTS.md)
- [Hip criterion plan](../hip-position-plan-v2/RESULTS.md)
- [Spine feasibility](../spine-landmark-plan-v1/README.md)

19new mechanism tests;full suite**494tests+4subtests passed**,2optional skips,
existing pytest config warning. Actual hipcached replay and2foot detections are
separate from tests. Zero generative calls,training,source/video downloads,cloud
compute,production-default or access/security changes. Model assets/frozen records
verified;private images/full raw pose records/weights remain out of Git.

## Methodology review

Keep the source→observable criterion→current-person assessment→specific message
structure. Runtime reference images are optional task inputs,not a universal
prerequisite;the earlier paired-admission assumption was unnecessary for feet/hips.
A current temporal window for movement is not a separate trainer comparison image.

Keep affirmation and correction evaluation separate:positive current images are
useful for a partial baseline,while synthetic branch checks cannot certify actual
correction decisions. Do not require a catalogue of wrong movements or manufacture
labels to complete a panel. Old v1planning gaps are preserved,not current paired
requirements. No additional manual user labels/timestamps were requested.

The foot person-selection failure was avoidable:we included a multi-person image
before person selection existed. Improve the NEXT increment by a fixed intended-
person input or clearly single-person case,not by training advice wording. Preserve
this stopped result;no automatic crop/retry or spending the unused third call.

Stance stays protected. No training is indicated by a missing output branch or
wrong target selection. Future training must address an identified learnable gap
with source-separated data and settings review;old12/36update proposals stay on
hold. No further experiment automatically runs after this record.

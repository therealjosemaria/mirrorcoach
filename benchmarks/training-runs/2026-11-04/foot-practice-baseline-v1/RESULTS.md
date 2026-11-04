# Current-image foot-direction probe: first affirmation passes; second selects wrong person

The user replaced the runtime paired-reference requirement with source-conditioned
practice assessment. Input is one current image of the intended person;two outputs
are specific affirmation or a sourced turn-out suggestion. No trainer target image.

A frozen hypothesis uses existing MediaPipe0.10.21Full pose_world_landmarks to
reduce the pure2Dperspective ambiguity. Upper/ankle body-up and shoulder/hip lateral
axes define an estimated body plane. Projected normalized heel-to-toe world vectors
have outward components;both positive select affirmation,otherwise the practice
suggestion. This is not calibrated floor/gravity orientation,exact toe yaw or a
validated degree-of-slightness rule. See CONTRACT.json and foot_practice.py.

## Actual results

| Frozen case | Result | Actual feedback |
| --- | --- | --- |
| FD1 Form First — black-shirt squat demonstrator;30.708667s |Positive example passes;outward components0.4090/0.5381;overlay reviewed|Good. Keep your toes slightly turned outward.|
| FD2 Runna — woman in black with trainer beside her;16.76s |STOP:detector selected male trainer,not intended woman|None;no foot-practice prediction evaluated|
| FD3 Royal Navy — green shirt/camouflage trousers;14.76s |UNRUN after stop|None|

Exactly2new detections of3allowed,zero retries/generative calls/training/new
videos/dependencies/crop or model changes. Constructor-only preflight processed
zero images. FD1landmarks plausibly follow the intended person;world vectors are
finite/noncollapsed. FD2overlay clearly follows the trainer;frozen person-box
check catches that before advice selection. Wrong-person selection is not evidence
of a foot-direction classification failure. No hypothetical FD2foot message ran.

## Interpretation and method review

One real following-practice example supports affirmation feasibility. The planned
three-case baseline is INCOMPLETE;do not call it a component pass or general3D
foot-yaw validation. Real correction accuracy remains UNMEASURED. Ten synthetic
geometry/policy tests cover outward/parallel/inward directions,one-foot contrast,
coordinate rotation/translation/scale and degenerate inputs. They are not real
coaching-quality evidence. Full-suite result is in the consolidated receipt.

The body-relative rule addresses a specific perspective construction under exact
estimated3Dgeometry;the model's estimates still require actual validation. Body
lean can change the plane,clothes/footwear affect estimates and visibility scores
are not accuracy probabilities. Current target is selected slight-outward practice,
not universal correct foot orientation or whole-squat assessment.

Including a multi-person image before a target-selection method existed was an
avoidable case-admission risk. The corrective next step is a separately frozen
single-person case or explicit intended-person selection,not language-model
fine-tuning. Existing source metadata can identify a single-person source;no need
to expand into a large video collection. Preserve FD1,FD2failure and FD3unrun.
Do not silently crop/retry or spend the remaining call after this frozen stop.

Source support/evidence roles remain in foot-direction-plan-v2/PLAN.json;ASR was
not independently heard and presenter credentials remain unverified. The output
is a concise sourced-practice paraphrase,not a trainer quotation or diagnosis.
Full image/world point records and overlays remain ignored;Git contains hashes,
measurements and compact records only. Stance remains unchanged.

# Reference guided posture planning cycle

Status:planning complete; proposed settings await review. No implementation,
reference fitting,neural updates,posecalls,new acquisition or sealed-media review.

The requested approach is positive-reference learning with target-directed
trainer guidance. First proposal is torso inclination at a comparable bottom
unloaded squat,with standing/neutral position admission. Existing stance and
hip-start remain unchanged. Full plan:docs/REFERENCE_GUIDED_POSTURE_PLAN.md.

Metadata audit:100unique registry IDs match100official split IDs;roles remain
70trainingpool,6exposeddiagnostic,9validation,15sealedfinal. One cached native
packet has45frames from11trainingpool sources;these are not a new labelled set.
Exact evidence and hashes are in READINESS.json.

Recommended first model is a family-balanced context-filtered nearest-neighbour
reference model. This is fitting,not neuralfine-tuning;optimizer,learning rate
and epochs are not applicable. Proposal includes accepted variants,pose/context
matching,source-grounded cue directions,calibration,independent validation,
resourcecaps,regression stops and a combined video deliverable. No broad bad-form
catalogue,separate judge or new manualtimestamps are prerequisites for fitting.

Important unresolved inputs:exact comparable sources and frame labels,sufficient
validation-family coverage,and at least a small real guidance panel. Those cannot
be claimed from source counts or generated perturbations. Positive fitting may
complete with corrective validation still incomplete;report that distinction.

Retained:latest measurement-driven combined coach,historical results and root
staging index. Planning verification records hashes and proposal consistency.
No positive product-performance increment is claimed from writing this plan.

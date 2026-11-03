# DC-042 results — projected personal-target completion and depth inspection

## Actual capability

Added an isolated, opt-in **return-to-personal-standing-target** observable for explicitly selected continuous standard bodyweight squats. It uses a prior positive standing endpoint, current visible 2D motion, a fixed personal pixel scale and causal phase reversals. It does not infer 3D knee direction, require knee locking, prescribe depth or estimate injury probability. It is not connected to live/production behavior.

**Real development replay:**1,184input frames;3sources established supported personal baselines;496subsequent frames eligible;12observed later turnarounds, all returned to the personal projected target;0nonreturn candidates and0spoken completion cues. This is a positive-motion sanity check, not demonstrated detection accuracy on real incomplete returns.

| Source | Baseline availability | Eligible later frames | Turnarounds | Completion cues |
|---|---:|---:|---:|---:|
| Marine bodyweight |2.4375s|184|3|0|
| MMFit w02 |2.0s|159|4|0|
| MMFit w19 |2.375s|153|5|0|
| MMFit w16 |rejected:foot visibility|0|0|0|
| MMFit w01 |no admitted prior positive endpoint|0|0|0|

Examples:Marine6.4375s,w02at4.8125s,w19at4.75s:each completed the personal projected return before the next detected lowering;no cue. These source clocks identify replay decisions, not independent expert boundary truth. Existing generated endpoint proposals supply assisted baseline context; no claim of automatic standing calibration or person tracking.

## Mechanism and limits

At least3visible baseline frames in a<=0.25s prior positive endpoint window establish a personal coordinate envelope. The observed lower-body image points are centered on ankles and divided by a **fixed baseline pixel leg scale**. Current heel/toe movement budget is0.05baselineleglength; fixed source view must also be declared. Visibility/in-frame/finite/source/current-clock gates apply.

A causal3frame smoother follows lowering→rising→new lowering. Both direction excursions must exceed the fixed0.05image-coordinate margin;new lowering must persist3supported frames. If the personal target was not revisited,propose the target-completion instruction. Two distinct such events are required for voice;onecue,event cooldown8s and existing speech-occupancy rules apply.

Proposed text:**“Return to your starting standing position before the next squat.”** This is a next-repetition task goal,not a universal anatomical correction. Intentional pulses,holds,partialrange,weighted or unknown tasks are excluded by explicit selected context. There is no validated automatic drill recognizer. View declaration and endpoint provenance remain assisted;no pressure,balance,spine or 3D knee mechanics inferred. The0.05margins are provisional image-measurement engineering choices,not accepted biomechanics tolerances.

## Initial failure preserved and representation correction

The preregistered initial policy retained only266eligible frames and detected0turnarounds. It incorrectly treated variation in current projected leg length as camera instability and normalized current motion by that varying length. Frontal projection can shorten with real flexion while actual bones and camera stay fixed;an ankle joint can also move above a stationary foot.

Recorded amendment before corrected replay:use fixed personal scale,retain projected-length change as diagnostic only,and apply the SAME0.05motion budget to foot endpoints. No cue threshold,persistence or cooldown widened. Exact synthetic rigid3D→2D projection confirms the representation issue. Initial code/tests/script remain in runs/DC-042/initial-policy and initial results in completion-replay. No further parameter adjustment on the development outcomes.

## Synthetic mechanics versus real evidence

17new tests cover positive full returns,repeated nonreturns,missing/occluded/clipped points,wrong task/drill,unknown view,source/clock/gaps,noise,invariance,prefix behavior,speech occupancy and the projection confound. In the separately recorded synthetic140frame repeated-nonreturn case,6turnarounds produced1cue at3.0s,after two distinct events;the matched full-return synthetic case produced6events and0cues. These are stress tests,not videos of a human or model accuracy labels. No mistake catalogue used for training.

109selected portable tests pass,existing unknown pytest-config warning only. Corrected real frame results exactly repeat after save/load and9prefix checks. DC04032saved decisions remain identical (1framingcue,0movementcorrections). DC039/DC040/DC041code/results and frozen DC036inputs are preserved;no w12outcomes loaded/tuned. No new inference,optimizer,installation,cloudcost,upload,live/default/push/deletion change.

## Independent depth branch — stop with exact missing information

Acquired only the authorized official CC BY4.0 w19_depth.mp4 from [MMFit Zenodo v1](https://zenodo.org/records/7607736),attribution David Stromback,Sangxia Huang,Valentin Radu.19014084bytes,official MD5 4bede86c563a77b3256dccc2e39590f6 verified;SHA256 8d6a13f703b8729888fa227c52b17943b7efb0b2b985d16b6d82d5a85cc45711. Provenance retains complete file metadata,license and ffprobe.

Delivered stream:H264,yuv420p,8bits,640x480,30fps,1752.033333s. The existing RGB development excerpt covers original33–45s. A small paired contact at33/36/39s shows qualitatively corresponding standing/lowering/standing states;this is not a quantitative synchronization or pixel-registration calibration.

The [official paper §3.1](https://vradu.uk/UbiComp2021.pdf) distinguishes actual structured-light depth capture from supplied3D skeletons lifted from monocular RGB. The downloaded depth channel is independent sensor-origin data,but no inspected official documentation supplies a recoverable metric pixel mapping/quantization contract,RGB-depth calibration/registration or joint-position accuracy reference for the delivered MP4. Codec bit depth alone does not prove metric recovery impossible;it simply supplies no metric-unit guarantee. We will not guess a pixel→metre mapping or substitute another RGB estimator as ground truth. Stop this branch pending that exact encoding/registration information. No full extra RGB/video/dataset download or reverse engineering.

## Readiness and next useful review

This target-completion observable is ready for **offline technical/usefulness review**,not deployment as a reliable general form coach. Existing positive clips demonstrate no unsolicited completion cues on12supported turnarounds. Real nonreturn cue appropriateness/measurement calibration is untested. A3Derror certificate is NOT a prerequisite for all monocular coaching:validate this task-specific image-space observable against independently reviewed visible return events and abstention cases. No manual timestamps from Jose or deliberately bad-form training recordings required.

For3Ddirection,obtain depth encoding/registration documentation or a suitable independent measurement source before continuing that branch. For completion,the next gate is small independent video review of actual task transitions and false cues,with automatic timestamps provided—not more synthetic test counts or another generic distance sweep. Do not manufacture a real cue just to show output.

## Deliverables and rerun

- mirrorcoach/standing_return.py
- tests/test_standing_return.py
- scripts/standing_return_replay.py
- runs/DC-042/verified-completion-replay/{summary,frame-results}.json
- runs/DC-042/synthetic-mechanics.json
- runs/DC-042/depth/{provenance.json,paired-contact.jpg,w19_depth.mp4}
- runs/DC-042/closure-receipt.json

From isolated Pi workspace:
```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. /home/jmos0905/meta_pt/.venv/bin/python -m scripts.standing_return_replay --root . --output-dir runs/DC-042/new-replay
```

Keep:fixed personal projection scale,context/causal gates,positive target-completion scope and preservation of failed evidence. Stop:projected-length constancy as a camera test,metric-depth claims from undocumented MP4 and attempts to force coaching cues. No full-coach readiness claim.

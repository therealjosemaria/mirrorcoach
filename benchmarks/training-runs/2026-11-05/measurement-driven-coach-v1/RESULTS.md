# Measurement-driven three-component coach: bounded pass

## Product change

The previous Healthfx video used selected evidence moments and manually encoded stance cue times. OfflineSquatCoach now consumes chronological measurements and supplied contexts, generating evidence times itself. The source adapter never passes old predictions/messages, desired outcomes or cue timestamps to the engine. Full original Healthfx video is displayed with the resulting cue queue, American male voice and mathematical overlays. No neural training or new pose inference.

This is automation of evidence-based cue selection on an exposed baseline recording, not evidence of increased general coaching accuracy. It is a reusable decision engine plus a Healthfx-specific cached-perception/context adapter, not an arbitrary-video fully autonomous trainer.

## Actual generated decisions

| Evidence time | Decision | Actual words |
| --- | --- | --- |
|49.400s|stance / adjustment|Move your feet a little farther apart.|
|54.400s|stance / affirmation|Good. Keep your feet at that width.|
|64.600s|hips / affirmation|Good. You moved your hips back.|
|66.600s|torso / affirmation|Good. Keep your chest lifted.|
|68.800s|hips / affirmation|Good. You moved your hips back.|

Both side hip-start observations remain in the record. The second identical hip utterance is deduplicated in delivery, not removed from the evidence.

| Spoken interval | Actual words |
| --- | --- |
|49.400–51.958s|Move your feet a little farther apart.|
|54.400–57.165s|Good. Keep your feet at that width.|
|64.600–67.333s|Good. You moved your hips back.|
|69.333–72.003s|Good. Keep your chest lifted.|

Four utterances, minimum2s pauses, no overlap. Evidence is consumed in time order: the initial stance instruction waits for three measurements rather than using the old fixed49.0s event. Synthetic clock translation shifts all5generated event times equally; changing old cache messages/outcomes/match fields leaves them unchanged. An unfavourable first admitted hip/torso input cannot be replaced with a later favourable one. Missing evidence is not an accusation or affirmation.

## What is still supplied

Known bodyweight-squat context, front/side view and placement reset, side-repetition setup/identities, comparable torso low-position admission and exercise end are supplied from the existing reviewed metadata. No automatic exercise/person/view/rep recognition or shoe-reposition detection is claimed. Full109.69s original is decoded through EOF, but cached measurement coverage is49–72.8s. Intro,turn and later loaded variation remain unassessed and labelled.

Stance uses three stable observations, retained match within the supplied unchanged placement context, and explicit context reset. Hip start is one first-admitted bending observation per supplied squat bout; later hip position is not a new start verdict. Torso selects one first-admitted low-position cue per exercise. This is not continuous detection/correction of later posture changes. All7raw torso comparisons are logged, including3nonmatches after the first affirmation. Do not interpret single-cue delivery as proof every subsequent pose was correct.

## Reference bands and preserved results

Unchanged stance reference1.426894±10%; raw F1matches22/28,F2matches18/20. Unchanged torso low-position band23.55278–30.63817degrees around27.02464; raw S1matches1/4,S2matches3/3. Both side hip starts have positive back displacement with≥10degrees bending. These are selected experimental criterion matches, not an empirical population bell curve, accuracy percentages, universal posture targets or safety scores. No feet-direction,spinal-rounding,tempo or count coaching added.

The old Healthfx/PureGym results, old We Lift You3/4failure and prior video/report remain unchanged. All686older protected file hashes,43selected input/index hashes match.

## Delivery and checks

Final video: docs/review-videos/healthfx-measurement-driven-three-components.webm,2,582,778bytes,109.609s,VP9video+Vorbis48kHzmono. Voice Reed (English (US)),175wpm. Existing private utterance files are hash-verified and reused; no new TTS or separate audio upload. All four speech windows have normal measured levels and full strict decode is clean. The initial Opus export showed a parser warning also seen on the old WebM; it is preserved privately. Copying the video stream and replacing audio with Vorbis removed the warning. No coaching rule changed to resolve media encoding.

588tests plus4subtests pass,two optional skips and the existing configuration warning. Frozen45minute budget honored. No new sources,deps,paid compute,pose calls or training. Renderer and source-adapter remain experimental; production defaults unchanged.

## Cycle review

**Keep:** source-grounded words,unchanged geometry/references,locked hip leg,evidence continuity,raw diagnostics and speech queue.

**Improved:** decision selection is a reusable causal component; no hand-authored cue times. Timestamp-shift and old-prediction mutation checks verify that boundary. Displayed placement confirmation now comes from the engine trace rather than a hardcoded time.

**Corrected during implementation:** invalidating context changes clear hip state; missing torso measurements do not consume its first admitted opportunity. These changes reproduce the same saved source events.

**Remaining gap:** much of the scene/admission context is still supplied. Once-per-component guidance also leaves later genuine posture changes unhandled. A useful next increment should address one demonstrated gap within the combined coach, without reintroducing isolated-transfer gates or expanding exercises/training.

**Methodology:** freeze the source and supported claims first, test selection independently of presentation, then render. Keep media debugging separate from coaching evaluation. Reuse compatible assets and private utterances; publish one final embedded-audio video only. Do not mistake passing tests or another encoding for improved coaching accuracy.

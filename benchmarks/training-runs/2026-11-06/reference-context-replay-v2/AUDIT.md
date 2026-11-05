# Independent audit: contextual fitted-reference replay

**Code/trace result: conforms to this separately authorized contextual replay contract. No material code/trace mismatch found.** The current delivery trace is `benchmarks/private/reference-context-replay-v2/REPLAY_DELIVERY.json`, SHA256 `08a1a43b3e35fbe94fb0c8b4a8461e7996d0364ddfb11adc70bdce254f0ac286`. This audit reads the stored trace, implementation, frozen bank and existing source records. It does not execute a fitted-model prediction, pose inference, reference fit or training. Rendering, final media QA and Git publication remain root-owned and must be verified separately; this document does not claim those steps have already passed.

The delivery trace supersedes `REPLAY_FINAL.json` (SHA256 `704833a06a4a5184099d34c0c5f0da65bcdf523170be5fc4ae6814e27a22dac2`) for a display-only hip annotation repair. Direct comparison verifies all112position/posture predictions, all40side records, all raw/discarded events and all4scheduled cue records are exactly identical. Only20trace rows lose a misleading continuous hip-start display label. Hip-start text now appears at the two actual preserved start observations64.6s/68.8s; subsequent offsets are not labelled as new start evidence. No model output or speech timing was changed.

## What is actually assessed

The trace retains112chronological measurements:72native640×360front observations for the preserved stance component and40side observations from64.2–72.0s for fitted torso matching. The known unloaded-squat context is49–72.8s in the complete109.69s Healthfx original. Context/view are supplied; automatic exercise or exact phase recognition is not claimed.

`context_prediction()` calls the unchanged bank's `assess_bottom()` for reference-component matching. `predict_position()` remains a saved diagnostic; its three-vote endpoint result is not a veto under the new contract. Reference-context distance, frozen intervals, calibration and supported direction remain unchanged. This is the explicitly authorized approximate-context route, not a rescue or relabelling of the prior failed endpoint test.

## Actual fitted torso evidence

The delivered message is **“Good. Keep your chest lifted.”** It uses two successive current observations:

| Evidence time | Current inclination | Compatible fitted union | Result |
|---|---:|---|---|
|67.4s|27.244186degrees|18.592257–55.415443degrees|Affirmation |
|67.6s|21.139469degrees|18.752343–55.255357degrees|Affirmation |

The two samples are0.2s apart, within the frozen0.25s maximum. At67.6s the diagnostic endpoint classifier has mixed neutral/bottom votes, but the actual component measurement matches its compatible accepted region. That is permitted by this replay's known-exercise contract.

Both observations retrieve accepted bottoms from Washington Park Chiropractic (`MdUaeVJGyR0-targeted-07`), Athletic Expression (`WTaypN04omQ-targeted-02`) and PureGym (`l83R5PblSMA-5.2`). Their per-row sensitivity, current sensitivity and fixed calibration slack7.037909degrees produce the displayed union. These are empirical fitted regions with sensitivity guards, not a clinical correctness probability or Gaussian population band.

Bank SHA256 is unchanged: `6950ba79483915c595fdfe214e1b6e1afa794e8774febc16e18f7ccbd4764a74`. Healthfx's family `UC3_26FatDlv_e6CyFYn9QHg` is excluded from retrieval; no stored posture or position neighbour in this replay uses that family.

Independent arithmetic reproduced all40current torso angles from the stored shoulder/hip midpoints after undoing the declared21pixel horizontal pad and341×192delivered content scaling. All36nonnegative observations' compatible interval unions reproduce from frozen reference rows and calibration. This audit used no candidate classification calls to perform those checks.

## Complete raw evidence retained

All40side records remain present:21affirmations,15unvoiced `outside_supported_instruction_direction` records and4negative/upright-return measurements. The four negative values remain recorded at68.2s(−0.577530degrees),68.4s(−2.087030),68.6s(−0.300234) and72.0s(−1.765705). They receive no invented posture-fault claim. Zero samples failed the extraction visibility guards; that is not a claim of perfect landmark accuracy.

The21/40pattern-match count is a descriptive raw outcome count, not posture accuracy. Nonmatches are not removed or converted into affirmations. The wrapper does not choose a favourable manual torso timestamp: two-sample event generation produces17raw torso events, and the existing queue refreshes or deduplicates them causally.

## Actual queued speech

| Component | Evidence time | Spoken interval | Exact message |
|---|---:|---|---|
|Stance suggestion|49.4s|49.400000–51.958277s|Move your feet a little farther apart.|
|Stance affirmation|54.4s|54.400000–57.165488s|Good. Keep your feet at that width.|
|Hip-start affirmation|64.6s|64.600000–67.333469s|Good. You moved your hips back.|
|Fitted torso affirmation|67.6s|69.333469–72.002947s|Good. Keep your chest lifted.|

Quiet gaps are2.441723s,7.434512s and2.000000s. Every utterance begins at or after its evidence and finishes within the known exercise context72.8s. Torso delivery waits1.733469s after its latest supported evidence while the hip message finishes and the required pause elapses; no exact-phase speaking constraint is reintroduced.

Stance and hip events are preserved from the approved measurement-driven baseline; old torso events are excluded and replaced by actual frozen-bank outcomes. The queue records9refreshes and8duplicates, including the second identical hip affirmation; no discarded evidence is erased from raw events. American male Reed English(US) private utterance files are hash-bound. Only the final video with embedded speech is intended for publication; no separate audio upload.

## Source wording and preservation

`SOURCE_CUES.md` traces the chest-lift paraphrase to existing Healthfx/Emily instruction records, stance to Royal Navy and the prior selected Healthfx setup criterion, and hip-back to Healthfx/Washington source records. Words are source-grounded product paraphrases, not new verbatim quotes or fresh certification claims. The torso line measures inclination, not spinal rounding.

At audit time all13entries in the root `PROTECTED.json` match, including the prior measurement-driven implementation/results/media records and current Git index. The prior StageB score remains exactly `6599718e1d2af77e801a2db7118013aac53033aa25fbc8e7f0913a889f8acb97`; its23/38endpoint result,22/24known-bottom result and failed gates are untouched.

This replay demonstrates a known-context component-coaching route using the already fitted bank and existing measurements. It does not establish arbitrary-video recognition, independent generalization, whole-body correctness, live glasses readiness or a passed earlier evaluation. Full original playback, strict decode, embedded audible audio, visual overlays, regressions and verified private Git publication remain the final delivery checks.

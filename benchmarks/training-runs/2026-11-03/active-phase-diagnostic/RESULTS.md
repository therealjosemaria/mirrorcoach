# Frozen active-phase sampling diagnostic — no recovery

Five existing development windows from three publisher families; four moving windows and one standing control. Two frozen adapters × two sampling conditions =20 generations; zero training updates or teacher requests. Identical prompts, eight distinct frames, resolution and deterministic decoding. Crop ranges were selected from prior contact sheets before these outputs.

| Model | Full interval activity | Active subinterval activity | Standing/null |
|---|---:|---:|---:|
|step152|5/5|5/5|1/1 both|
|unweighted304|2/5|2/5|1/1 both|

| Source/window | Step152 full → active | Step304 full → active |
|---|---|---|
|MtCmspiA6Pc-2-6|squat; Bend at the hips and knees as you lower. → squat; Bend at the hips and knees as you lower.|squat; Bend at the hips and knees as you lower. → standing; no cue|
|xsjkOnpLuFg-3-7|standing; no cue → standing; no cue|standing; no cue → standing; no cue|
|xsjkOnpLuFg-28-32|squat; no cue → squat; no cue|standing; no cue → standing; no cue|
|zawXRtyOTuA-2-6|squat; Lower the hips into the squat. → squat; Lower the hips into the squat.|standing; no cue → squat; Bend at the hips and knees as you lower.|
|zawXRtyOTuA-12-16|squat; Lower the hips into the squat. → squat; Lower the hips into the squat.|standing; no cue → standing; no cue|

Step304 recovers David Kimmerle2–6 with the tighter moving range, but loses Fitnessyard2–6. OVR28–32 and Kimmerle12–16 remain wrongly standing. No net improvement; crop-only correction is rejected. Step152 remains the development incumbent, not a validated coach. Do not infer a broken vision tower or need for different LoRA rank from this.

Wall time39.98s,peakMLX2.604GB. Ten unique condition/input timestamp audits match the rendered four temporal-group timestamp strings to actual decoded selected-frame means. The first generation log used a tokenizer decode that omitted the timestamp text in its audit field; separate timestamp-audit.json corrects audit visibility only, with zero extra generations and unchanged model inputs. Source offset and <=one-original-frame section quantization remain explicit.

Freshly resampled full-interval inputs differ from the historical cache (actual selected-frame timing and original frame sampling); their results are not substitutes for the frozen32-response regression metrics. This check tests paired inference sensitivity, not training causation. No new final-test use and no weights changed.

Next decision: sampling-crop alone is not a justified corrective training factor. Before another run, isolate the remaining train/evaluation representation or phase-target mismatch with a matched development template×sampler check or visual-activity likelihood margins. Keep152; do not automatically run a lower-learning-rate third branch.

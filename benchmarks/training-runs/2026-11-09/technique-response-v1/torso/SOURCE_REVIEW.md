# Torso source and coverage audit

Primary demonstration: **Emily — How to do a Bodyweight Squat**, source
`AjS8ibRzTiU`, Get Strong with Emily. Existing exposed training-pool source;
not unseen validation. Full cached ASR transcript inspected, rather than only
the target sentence. No new download, inference or transcription.

Transcript: existing Pi preprocessing `training-transcripts-v2/AjS8ibRzTiU/raw-asr.json`,
SHA256 `fb71f1771a6a64f39af9fa76737272ebb393e06c7ea0a428bed9035bd5fde79d`.
Cached visual evidence inspected:
`benchmarks/private/pipeline-audit-v1/review-sheets/torso--back-only-emily-bottom-hold-trunk.jpg`.
Four shown source times are 124.4, 125.52, 127.24 and 128.36 seconds. Woman in
green top, patterned leggings, beside sofa, facing image-right in a side-oblique
bottom hold. Her accepted demonstrated torso is inclined, not vertical. No fresh
listening, identity/qualification verification or independent image-pose calls.
The historical contact-sheet header is not adopted as new cue wording.

Full instruction progression: setup 0–14.44s; hips backward, then knee bend
14.44–30.42s; comfortable depth/form-dependent range 30.42–44.26s; press back
up 44.26–61.32s; side demonstration 61.7–72.72s; mistakes and modifications
72.72–168.26s. Back-rounding, lumbar arch and knee-alignment passages are outside
this torso-inclination task and do not supply new measurements.

The relevant mistake segment is 104.88–118.08s: excessive forward hinging is
contrasted with an upright-relative torso. At 123.98–131.58s the speaker repeats
maintaining that upright position while pressing back. At 131.58–147.06s she
allows less depth if form cannot be maintained. None establishes a numeric angle,
vertical torso, or instruction to lean farther forward when more upright than
our selected reference. Do not infer a depth modification from inclination alone.

Corroboration is the already accepted Healthfx and Washington grounding in
`docs/COACHING_LANGUAGE.md` and `mirrorcoach/coaching_dictionary.py`; no additional
corroborating transcripts were newly screened by this worker. Product phrases
are paraphrases, not claims of verbatim trainer wording.

## Frozen numerical reference and responses

The single-band investigation below is historical coverage only. For the current
retained torso positives, `retained_context_replay.py` uses the unchanged fitted
bank's already selected compatible intervals instead; see RESULTS.md. Do not
substitute the historical narrow-band departures for current correction evidence.

The Healthfx selected near-side low-squat criterion remains
23.55277958610673–30.63816690985974 degrees from vertical (target
27.024640429944). This older experimental pixel-sensitivity band is not a fitted
population bell curve, calibrated pose uncertainty, or a universal safe range.
Emily's view is not substituted as side-view numeric calibration.

- Inside: `Good, keep your chest up.`
- Above: `Lift your chest a little.` — selected-pattern direction, not proof of
  harmful or universally incorrect form.
- Below: expose numeric relationship, no praise or reverse-direction cue. A
  more-upright variation is not automatically an error.
- Invalid, missing or incompatible context: internal unavailable; no spoken
  category or invented diagnosis.

## Real versus synthetic evidence

Real cached Healthfx 67.3s positive recomputes the native-pixel midpoint angle
from saved MediaPipe Pose Full landmarks and transform. Seven previously eligible
5Hz rows form two short low-position windows (66.6–67.2s and 70.6–71.0s).
They preserve four matches and three departures. These are neither full
descent/ascent tracking nor independent correction labels. The first low window
shows small 0.1335–1.1069 degree departures within an accepted demonstration;
therefore numerical adapter success must not be called real corrective accuracy.

Synthetic tests exercise approach, unchanged error, match, overshoot and recurrence
as values only; the root session owns chronological interpretation and speech.
No synthetic example is counted as a real trainee correction. Below-band numeric
coverage is implemented, reverse spoken guidance remains unsupported.

# Richer performance-conditioned squat vocabulary

Ten existing trainer-transcript recordings screened; eight supply relevant
instruction: Royal Navy, Healthfx, Washington Park Chiropractic, Emily, Wodstar,
We Lift You, Scott and Hawkes. Athletic/PureGym had no matching instructional
speech in this bounded screen. This is instruction provenance, not eight newly
measured people or verified professional certifications. Cached ASR excerpts,
timestamps, paths and hashes are retained in SOURCES.json/ADDITIONAL_SOURCES.json.
No new downloads, ASR, video edits, pose calls, refits or neural training occurred.

`mirrorcoach/coaching_dictionary.py` now holds 18 paraphrased phrases: three
alternatives for each of six conditions (stance match/narrower, hip-back match/
needs-back guidance, torso match/needs-lift guidance). Each group records the
applicability condition, affirmation/adjustment outcome and supporting sources.
The added sources corroborate supported practices rather than creating new
thresholds or universal stance/depth rules. Transcript instructions are not labels
that a visible person needs a correction.

`natural_squat_teaching.feedback` now selects these variants from caller-supplied
admitted observations. A supported adjustment has priority over praising a
different component. For example, matched stance plus a supported hip-back
adjustment yields hip guidance. Unknown evidence cannot become praise or a fault.
Default variant zero preserves the existing stance/hip words. Variant choice is
explicit; this adds no automatic chatter, per-frame rotation or repetition policy.
This is the presentation interface, not new autonomous video recognition; the
older measured coach, policies, numeric thresholds and video remain unchanged.

Gemini 3.8 Flash High reviewed the 18 candidates and source context. Initial
60-second attempt timed out with no review; a compact request completed in
67.4 seconds with a longer bound. Both records are preserved. It flagged two
torso alternatives: static-position wording and a corrective line using Keep.
The final alternatives use "Good, chest up" and "Raise your chest a little."
For the first flag we accepted its concern rather than its still-static proposed
rewrite. Final edited wording was locally reviewed/tested, not sent for another
model pass. Gemini's judgement does not establish trainer or clinical accuracy.

Verification: 619 full tests plus four subtests passed, two optional skips, with
the existing configuration warning. After the final two wording edits and one
additional regression test, 17 focused tests passed. Tests cover every group's
three variants, source metadata, adjustment priority, unsupported evidence and
invalid variant selection. Protected original stance/hip/torso policies, coach
and video match the prior publishing checkout byte-for-byte; hashes are recorded
in VERIFICATION.json. A richer vocabulary is not measured improvement in real
correction accuracy; hips/torso corrective transfer still requires real evidence.

Permanent guide: docs/COACHING_LANGUAGE.md. Next useful task is exercise replay
with admitted posture decisions and selected variants, followed by the proven
timestamped-frame/audio-transcript reviewer. Do not expand the phrase count again
before testing that the existing vocabulary is useful. Keep explicit component
conditions and source mapping; improve efficiency by giving Gemini compact
relevant excerpts instead of unrelated paths/metadata and duplicate instructions.

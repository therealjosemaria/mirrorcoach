# One-video sampled visual and audio-transcript review

Working route: extract timestamped frames locally, transcribe actual embedded
audio with Groq Whisper Large V3 Turbo, then send the images and transcript to
Gemini 3.8 Flash High through AGY's supported image interface. This pilot uses
one existing 26.8-second montage, not three separate review sessions. No new
coaching video, pose inference, model training or coaching-policy changes.

## Outcome

Gemini inspected 27 sampled frames in three chronological contact sheets. It
identified the three demonstrators and their environments from visual details
not supplied in the prompt: the first woman's grey trousers/gym equipment, the
second woman's ponytail and FEELING STRETCHED wall graphic, and the man's grey
shirt/burgundy trousers in a garage. Scene cuts were bracketed at 17–18 and
21–22 seconds, compatible with the actual 17.8/21.9-second cuts. Root inspected
all three sheets and found the broad scene descriptions and actions supported.
Minor descriptive details are not individually scored as anatomical truth.

Whisper recovered all five intended spoken lines. After punctuation/spacing
normalization, 5/5 match the render manifest; each segment's start/end estimates
are within 0.25 seconds of the recorded speech windows. This supports approximate
audio/script alignment, not sample-accurate timing or voice naturalness.

Gemini reviewed all five cues and now correctly places the hip affirmation in
the second demonstrator's descent rather than treating montage time as time
since the first person's squat. It accepts Good stance within the ongoing set,
and supports leaving the final, unassessed clip quiet. The transcript intervals
show no speech overlap. These are useful improvements over text-only reviews.

## Useful findings and proposed action

1. Around 7.8–12.5 seconds, the lowering instruction runs across much of the
   first repetition and bundles knee, hip and chest guidance. Proposed wording:
   "As you lower, move your hips back and keep your chest up." This is an
   editorial proposal, not an experimentally proven learning improvement.
2. Cuts to different people around 17.8 and 21.9 seconds make the montage unlike
   a continuous trainer–trainee conversation. The next rehearsal should use a
   separate session per continuous source, rather than imply one person produced
   all the component evidence.
3. Keep the opening, stance setup, short Good stance affirmation, and natural
   quiet intervals. The model treats the hip affirmation as visibly supported;
   detailed biomechanical/reference-match accuracy was not established here.

The reviewer also called silence an information-density imbalance while later
supporting that silence. Do not treat silence alone as a defect. Its remarks
about beginner overload are plausible stylistic advice, not validated facts.
No suggestions were applied automatically and no corrections were fabricated.

## Access failures and boundaries

AGY's native MP4 embedded-resource attempt did not deliver usable media. Its
structured interface advertises image support and no direct audio support.
Direct Gemini API attempts timed out; an older-model diagnostic returned an
unavailable-model error. AI Studio's MP4 upload failed browser frame extraction,
including a native-picker attempt. The user explicitly authorized accepting its
copyright acknowledgement, which was accepted. A private compatibility-only
WebM derivative was decoded locally but not successfully uploaded before native
Chrome input changed. These failures are not counted as successful video review.

The working fallback is sampled-video review: Gemini sees images and reads a
separate machine transcript. It cannot judge Michael's vocal tone, pronunciation,
cadence or sound quality. One-frame-per-second sampling supports coarse action
and cue relevance, not continuous motion or precise phase timing. This is an
additional model reviewer, not a qualified trainer or independent ground truth.

## Verification and preservation

The source video's SHA256 is unchanged. Three image sheets, all five cue reviews
and three scene entries were checked. AUDIO_CHECK.json records transcription
comparison; PARSED_REVIEW.json preserves actual recommendations; VERIFICATION.json
records image/source hashes. Raw images remain private, and no standalone audio
was saved or published. Credentials remain outside these records. Model response
thought updates were removed; only the final response and usage receipt remain.
The two executed helper scripts were compile-checked/ran with response assertions.

Recommended next step: apply the short-script revision in one continuous-session
rehearsal, then use this reviewer to return a timestamped exception list. Escalate
unclear visual findings and disputed coaching recommendations for targeted human
review instead of requiring the user to watch every full video.

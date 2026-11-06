# Squat teaching before coaching: first offline prototype

The user selects the bodyweight squat. The prototype introduces it once with four natural, spaced teaching messages, then the existing Healthfx squat coaching video continues with its original correction and affirmations. The instruction footage is explicitly paused, then the existing exercise video plays at normal speed.

**[▶ Watch the complete teaching-and-coaching video](http://100.64.230.61:8768/squat-teaching-v1/healthfx-squat-teaching-and-coaching.mp4)** (Tailscale required; existing private review service has a 24-hour runtime). [GitHub archive](../../../../docs/review-videos/healthfx-squat-teaching-and-coaching.mp4). Audio is embedded; no standalone audio is uploaded.

## Actual spoken sequence

1. Today we're going to learn how to do a squat.
2. Place your feet about shoulder-width apart, with your toes turned slightly out.
3. Bend your hips and knees, and move your hips back. Keep your chest lifted.
4. Lower as far as is comfortable, then stand back up.

The original video then says: “Move your feet a little farther apart,” “Good. Keep your feet at that width,” “Good. You moved your hips back,” and “Good. Keep your chest lifted.” The four earlier coaching messages are preserved, rather than regenerated or asserted to have improved.

The English American male voice uses at least1.2seconds of quiet between initial teaching messages, with3.8seconds before the first existing coaching message. Four teaching and four coaching speech windows were checked for nonempty audio. The final MP4 lasts51.75seconds, begins with the teaching, contains the full previously trimmed29-second demonstration, and passes a strict decode. Intro captions and the transition into the original video were visually inspected.

## Implementation and limits

`mirrorcoach/squat_teaching.py` provides a one-time lesson for an explicitly selected bodyweight squat. When a caller supplies a reliable standing state, it omits an unnecessary setup-standing instruction if already standing and can suggest standing if not. Unknown standing state is not asserted. The component does **not** itself detect standing. Its four default messages exactly match the video contract; it does not repeat the introduction in the same session.

The teaching is an authored, source-grounded sequence, not a newly trained model or automatically generated language. MediaPipe Pose Full, the fitted torso ReferencePostureModel, and existing stance and hip rules remain unchanged. The demonstration does not automatically check toe direction, standing state, spinal curvature, pain or individual safe depth. No 90-degree target is imposed. Those observations cannot be inferred from a spoken instruction. The user will review the wording and naturalness.

## Verification and cycle review

636 tests and four subtests passed; two optional tests skipped, with the existing pytest configuration warning. The intro component tests standing/unknown cases, single delivery and the exact video script. The video-build tests check natural timing and invalid inputs; all eight output speech windows, exact previous-video hash, H264/AAC streams and strict decode pass. Direct private HTTP playback, exact hosted hash and byte-range seeking pass. Zero new MediaPipe calls, reference refits, neural updates, new exercise recordings or paid compute.

**What improved:** the user hears how to start before receiving feedback, which directly addresses the onboarding gap. **What is not yet demonstrated:** adapting this sequence to live observed standing or foot direction and coaching reliability on new people. The next iteration should use the user's wording review and focus on one missing observation or interaction, while retaining the finished reference and coaching components.

Source details and citations: [SOURCES.md](SOURCES.md). Prior video, decisions, thresholds and historical evaluation results are preserved.

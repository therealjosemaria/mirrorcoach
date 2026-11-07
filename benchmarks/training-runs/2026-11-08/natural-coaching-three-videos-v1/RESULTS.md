# Natural squat teaching: three-source offline review

**[Watch the review with Michael's voice](http://100.64.230.61:8768/three-squat-examples-natural-michael-final.mp4)**
(private Tailscale service, time-limited). The 26.8-second MP4 contains embedded
audio and captions; it is 716,199 bytes. No standalone audio is published.

The Healthfx front-view excerpt first says: “Today we're going to learn how to
do a squat.” “Place your feet about shoulder-width apart, with your toes slightly
out.” “And as you lower, bend your knees, move your hips back, and keep your
chest lifted.” At 13.069 s it says “Good stance,” based on its earlier retained
matched stance observation. In the PureGym side view, at 19.3 s it says “Good,
your hips are moving back,” based on the existing hip-back observation at source
4.0 s. The Athletic side-view example remains silent: the cached trace shows
movement, but no comparable posture decision supports a personalized affirmation
or correction. No corrective cue is presented in this video.

The introduction is shared across the montage; this is not three independent
full teaching sessions. Healthfx source 47–64.8 s, PureGym 2.5–6.6 s, and
Athletic 21.5–26.4 s are exposed existing demonstrations. PureGym and Athletic
end shortly after the selected repetition rather than providing the preferred
3–5 seconds, because their next repetition begins; the excerpts do not establish
the end of a set. They are identified on screen. The unaltered historical
recordings and results remain available.

## Natural-language review

- Removed “bend your hips and knees,” and combined the three lowering cues in a
  conversational sentence. Removed “Let us begin, lower down” as redundant.
- Kept two short, component-specific affirmations supported by cached evidence.
  No toe-angle measurement or universal depth is claimed. The toe statement is
  a general teaching option, not a personalized finding.
- Removed a draft “And come back up” because the Athletic demonstrator was
  already returning when the cached motion signal arrived. Remaining quiet is a
  deliberate presentation choice, not evidence that posture was correct.
- Wording and timing were reviewed against the user's criteria and the prior
  trainer-source record in `squat-teaching-intro-v1/SOURCES.md`. The available
  university Qwen connection is documented as unauthenticated; no Qwen call or
  independent human naturalness rating was made. Jose's review is still needed.

## What this establishes

This is a small, manually selected offline presentation using existing cached
MediaPipe Pose Full observations and supplied video contexts. The source clips
were not passed anew through pose inference. The schedule uses recorded event
times and preselected evidence; it is not a demonstrated live system or a
prospective evaluation of posture on three new people. The Athletic clip tests
restraint, not three-source corrective-coaching accuracy. No neural training,
reference refit, new pose calls, or changes to prior coaching policies occurred.

Focused tests: 7 passed. The full suite on the immediately preceding draft passed
610 tests plus 4 subtests, 2 skips; after the final removal of the extra ascent
cue the focused tests were rerun. Full strict decode succeeded, every speech
window had audible measured signal, H.264 video and 48 kHz AAC audio were present.
An initial sandboxed full run could not bind localhost sockets; it passed when
rerun with socket access. The voice's naturalness remains a subjective review,
not a result that passing tests can establish.

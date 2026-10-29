# Architecture and decisions

The intended product runs capture, pose analysis, exercise state, speech and
workout memory on iPhone. This first engineering slice uses a local Python service
so the licensed counter can be exercised before selecting a pose model or porting
an engine. This is a prototype departure from the intended phone-only architecture.

```mermaid
flowchart LR
    A[Meta glasses] --> B[Official DAT CameraAccess sample]
    B --> C[Fresh decoded frame]
    C --> D[Experimental Apple Vision adapter]
    D --> E[Four selected-arm landmarks]
    E --> F[Local Python curl engine]
    F --> G[Structured observation and cue]
    G --> H[iPhone speech synthesis]
    H --> A
    F --> I[SQLite set summary]
```

The capture/pose/native portion is uncompiled and hardware-unverified. The
landmark-to-engine-to-cue-to-summary path is covered by replay and HTTP tests.

## Module boundaries

- Pose providers supply image-space landmarks with confidence, capture seconds
  and person identity. They own orientation, aspect ratio and subject selection.
- Exercise modules own deterministic movement state. The initial module is an
  explicitly selected, single-arm dumbbell curl. No exercise classifier is wired.
- Structured observations name what was measured. The current experimental rule
  detects an upper arm more than 25 degrees from the shoulder-to-hip vector for
  300 ms. It does not diagnose injury, shoulder motion, or 3D form.
- Coaching owns message wording and a six-second correction cooldown. Rep counting
  is independent of a language model. Final speech is emitted exactly once.
- Speech checks the configured Bluetooth output UID before speaking, interrupts
  previous speech instead of growing a queue, and discards responses taking over
  one second through the bridge. This is not an end-to-end latency measurement.
- Storage receives idempotent set summaries; there is no raw-video persistence.

## Tracking and reflection

A horizontal reflection preserves dot-product angles. Flipping x alone does not
require swapping anatomical labels. Pose models can nevertheless label a reflected
body inconsistently; per-arm counts and spoken left/right cues need labelled mirror
tests. This prototype uses a fixed model-labelled left arm and speaks no side names.

Always scale normalized coordinates by image width and height before angle
measurement. Non-square normalized coordinates distort joint angles. Apple Vision
uses bottom-left y; the adapter converts to top-left image coordinates.

The initial native adapter accepts exactly one detected person. No/ambiguous
detections become confidence-zero frames. The engine resets its incomplete cycle
after confidence below 0.6, identity changes or a capture gap over 500 ms. Completed
counts survive those resets. This is conservative, but **not wearer identification**:
another person replacing the wearer at the same image location remains unresolved.
Do not enable autonomous coaching in a shared gym until mirror ROI, calibration,
temporal identity and reacquisition have been validated.

## Next implementation work

1. Build and run the pinned official Meta sample on the actual Gen 1 glasses;
   verify firmware, iPhone support, stable foreground streaming and Bluetooth output.
2. Compile the native bridge and integrate fresh frames; prove an audible ten-rep
   demonstration in a controlled single-person mirror scene.
3. Run the same consented mirror clips through Vision, MediaPipe and MoveNet.
   Choose a model only from target-device evidence.
4. Add stable reflected-wearer selection and trainer-reviewed thresholds.
5. Port the reused counter to a tested Swift engine or obtain reuse permission for
   an existing Swift implementation; replace the LAN service with on-phone storage.
6. Add speech recognition, weight capture, rest timers and session continuity.
   Multimodal/LLM services receive structured observations later; no API keys exist now.

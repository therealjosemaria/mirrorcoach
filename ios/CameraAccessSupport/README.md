# CameraAccess speech test

Original MirrorCoach support for the camera-plus-speech hardware milestone.
This is not a standalone app or the pose-engine integration. Keep Meta's sample
in a separate checkout under its own terms; no Meta source is copied here.

## Integrating with a fresh sample checkout

1. Use the audited revision and Bluetooth/signing setup in
   `docs/MAC_HANDOFF.md` in the repository root.
2. Add `MirrorCoachSpeechTest.swift` to the **CameraAccess** application target
   using Xcode's Add Files action. In the local experiment it is appended to the
   existing CameraView source instead, so no project-file dependency is needed.
3. Add this modifier to the sample's `CameraView`:

   ```swift
   .overlay(alignment: .top) {
       MirrorCoachSpeechTestView(
           isStreaming: viewModel.isStreaming,
           isRecording: viewModel.isRecording
       )
   }
   ```

4. Add `MirrorCoachSpeechTests.swift` to the **CameraAccessTests** target. Run
   `CameraAccessTests/MirrorCoachSpeechTests` on a simulator with normal ad hoc
   simulator signing. The SDK fails to initialize when signing is disabled.
5. Build, sign, install and verify the app for the actual iPhone.

## Hardware check

Start the real glasses preview. In iPhone Control Centre select the glasses as
the audio output, then use **Select Bluetooth output** in the speech panel.
Confirm the displayed output name identifies the glasses. Press **Speak test**.
The utterance is “MirrorCoach connected.” Confirm it is heard through the
glasses and that the preview continues changing while it plays.

The panel checks an exact selected output UID and Bluetooth A2DP/HFP type before
speaking. It stops speech and clears selection when that route changes. It also
stops speech on audio interruption, app inactivity and stream shutdown. Recording
disables the test controls, since the sample's microphone recorder owns its audio
session during recording. This test uses playback plus ducking; it does not
capture microphone audio or send data to a service.

Passing route-policy tests does not prove physical audibility, simultaneous
stream stability, or capture-to-audio latency. Record those separately after the
actual hardware test.

## Five-curl development trial

Camera plus simultaneous app speech was confirmed on the actual Gen 1 glasses
on 30 October 2026. `MirrorCoachWorkout.swift` connects the existing bridge to a
five-curl panel. This trial uses experimental Apple Vision joints from the arm
selected before the set and
speaks counts only, suppressing the unvalidated correction heuristic.

In the separate sample target, compile the original bridge source and workout
support, retain `MirrorCoachWorkout` in the camera view model, and inject its
`submit(_:timestamp:)` through the decoder's successful CGImage path. Never
submit the decoder's held-last preview fallback. The displayed fresh-frame count
and dimensions help inspect this connection. Preview applies no rotation, so
the first trial uses `.up`; upright pose behavior still needs hardware checking.

Replace the speech overlay with `MirrorCoachWorkoutView(coach:isStreaming:isRecording:)`.
The support retains the open bridge after target completion so the final spoken
count can finish. Stop drains it and saves the summary; the service also saves
when the target is reached. Starting another set first finishes the previous one.
Stream shutdown, recording, interruption and app inactivity stop coaching.

`scripts/run_device_service.py` generates a temporary token into a new mode-0600
plist outside Git. Supply `--endpoint http://YOUR-MAC.local:8765` and `--config`
with a private temporary path. Add that file as a `MirrorCoachDevConfig.plist`
build resource only in the separate local sample. Its keys are `endpoint` and
`token`. Keep the app bundle private; it contains this process-scoped token.
Add the local-network usage description and ATS `NSAllowsLocalNetworking`.
Keep `NSBonjourServices` absent to retain the tested Bluetooth camera transport.
The Mac and iPhone must share a reachable LAN.

Run `MirrorCoachWorkoutTests` and `MirrorCoachSpeechTests` in CameraAccessTests
with normal simulator signing. These test timestamp rejection and count-only cue
selection, plus the existing output policy; they do not validate mirror accuracy.
The hardware diagnostic shows both model-labelled arms' shoulder/elbow/wrist/hip
confidence values. Count-only mode requires the selected shoulder, elbow and
wrist to reach 0.60, while ignoring the hip and suppressing correction computation
on the server. Default correction-enabled sessions still require all four joints.
Selecting another arm requires stopping first, so a rep cannot span arms.
The blank-image Vision check explicitly skips the simulator's Vision code-9
initialisation failure; run that check on the physical iPhone. Four other checks
passed in the 30 October simulator run.

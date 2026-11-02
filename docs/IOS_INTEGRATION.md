# iPhone and glasses integration runbook

The bridge source now compiles inside the separate local CameraAccess sample on
the Mac. Live Gen 1 glasses video and simultaneous app speech are hardware-confirmed;
five-curl counting is still being debugged. Read `MAC_HANDOFF.md` for the latest
evidence and `ios/CameraAccessSupport/README.md` for the applied development
support. The standalone package remains a library, not a complete iPhone app.

## 1. Establish the official camera baseline

Use the audited [Meta CameraAccess sample](https://github.com/meta/meta-wearables-dat-ios/tree/bbae597cd1c748cd29b9375a1624a8d75b1c9e14/samples/CameraAccess).
That revision's README specifies iOS 17.2+, Xcode 26.4+, Swift 6.3+. Record the
actual firmware and device versions; verify that Gen 1 is supported by the SDK
release and firmware available to your account before proceeding. Do not assume
motion/speech features are supported simply because the SDK exposes them.

Read the Meta developer terms in your signed-in account. Clone upstream on the
Mac, check out the audited commit, select your signing team and bundle identifier.
Enable Developer Mode in the Meta AI app, build CameraAccess, register the app,
start a device session and grant camera permission, then start the preview.
Developer Mode and release-channel credential requirements differ; follow that
revision's README. No developer account credentials were created in this task.

Verify a stable mirror feed before adding inference. Retain the sample's handling
of device state, interruptions, firmware requirements and background shutdown.

## 2. Add this package and the local service

Add the local `ios/` package to CameraAccess in Xcode, and link `MirrorCoachBridge`
to the sample app target. No Meta SDK dependency is added by our package: the
official sample owns DAT registration, sessions and decoding.

Start `python3 -m mirrorcoach.cli serve --host 0.0.0.0` on the development
computer. Use a trusted LAN; the server is plain HTTP with a temporary token.
Set `NSLocalNetworkUsageDescription` in the sample app and an ATS local-network
exception (`NSAppTransportSecurity` → `NSAllowsLocalNetworking`) for development.
Use a `.local` hostname; if using an IP address, check the selected iOS version's
ATS behaviour and configure only the necessary debug exception. Retain upstream
Bluetooth and Meta URL-scheme configuration. Never commit the pairing token.

Select the glasses in iPhone audio output settings. Read
`AVAudioSession.sharedInstance().currentRoute.outputs`; pass the glasses output's
actual `uid` into the bridge. The bridge checks both the UID and Bluetooth port
type before every utterance. Recheck after enabling `.playback`, since route
selection can change. DAT camera access is separate from Bluetooth TTS routing.

Create and retain a bridge on the main actor:

```swift
import MirrorCoachBridge

let coach = MirrorCoachBridge(
    baseURL: URL(string: "http://YOUR-COMPUTER.local:8765")!,
    pairingToken: "TOKEN-FROM-CURRENT-SERVER",
    glassesOutputUID: selectedGlassesUID
)
coach.onResult = { result in
    // Render result.reps/status in your debug interface.
}
coach.onError = { message in
    // Surface route, transport and late-cue errors in the debug interface.
}
try await coach.start(target: 10)
```

## 3. Connect genuine decoded frames

The audited `CameraViewModel.setupStreamListeners` listens to
`stream.videoFramePublisher`, then decodes `frame.sampleBuffer` using
`VideoFrameDecoder.decode`. The stream is compressed HEVC (`hvc1`), low resolution,
24 fps. Do not pass compressed sample buffers directly to Vision.

**Do not observe `currentVideoFrame` to run inference.** The official decoder
returns its previous good image on failure, which could look like a fresh pose.
Add an original callback in the sample's decoder at the successful decode point,
after `guard let pixelBuffer = outputPixelBuffer` and successful `cgImage`
creation. Only this path represents a newly decoded frame.

For example, add an immutable callback parameter to `VideoFrameDecoder.init`:

```swift
private let onFreshFrame: @Sendable (CGImage, Double) -> Void
// In init(onFreshFrame: @escaping @Sendable (CGImage, Double) -> Void):
// self.onFreshFrame = onFreshFrame
```

Immediately before creating the final UIImage in the successful decode path:

```swift
let captureSeconds = CMSampleBufferGetPresentationTimeStamp(sampleBuffer).seconds
if captureSeconds.isFinite {
    onFreshFrame(cgImage, captureSeconds)
}
```

Wire that callback through a weakly retained owner onto the main actor:

```swift
Task { @MainActor [weak coach] in
    coach?.submit(cgImage, timestamp: captureSeconds, orientation: .up)
}
```

The sample decoder's stored property/initialization must be adjusted to inject
this closure; snippets describe the connection and are not an applied upstream
patch. Confirm capture timestamp units, increasing order and pixel orientation
on hardware. Pass the correct `CGImagePropertyOrientation` when the decoded
image is rotated. The bridge scales coordinates by oriented image dimensions,
uses the model-labelled left arm, and allows only one in-flight frame/request.

## 4. Run the controlled mirror demonstration

Use a scene with one person and one mirror. Frame the reflected shoulder, elbow,
wrist and hip. Exactly one detected body is required; zero/multiple detections
produce low-confidence frames. This is a conservative benchmark adapter, not
reflected-wearer identity tracking or automatic mirror detection.

Start a ten-rep session before lifting; keep the app foregrounded. It should
announce counts through native TTS and save the completed set on the computer.
Capture logs and audio to verify the count and latency. Corrections are a single
experimental 2D arm-displacement heuristic. No speech recognition, conversational
model, automatic exercise recognition or 90-second timer is implemented; the final
cue announces a suggested rest interval.

Stop preview and call `try await coach.finish()` on session end/backgrounding.
Finish drains the bounded in-flight request and stops speech. If storage/network
fails, retry finish while the server remains running. Create a new session after
capture restarts because PTS may reset. Handle route loss/interruption visibly in
the app and do not silently continue through the phone speaker.

## 5. Checks still required

- Build the bridge and sample with the selected Xcode/Swift versions, resolving
  any Swift concurrency or platform API compatibility issues on the Mac.
- Confirm Gen 1 registration, permission flow, real frames and orientation.
- Confirm glasses UID selection, audible counts and interruption recovery.
- Prove a ten-rep recording with no phone interaction during the set.
- Measure the full path described in `benchmarks/README.md`.

The official sample owns the visible phone preview. This package adds result
callbacks but no skeletal overlay; a debug overlay remains new implementation.

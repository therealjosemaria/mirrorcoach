import AVFoundation
import Observation
import SwiftUI

/// Keeps SDK PTS separate from the preview's held-last images.
struct MirrorCoachFrameClock {
    private(set) var last = -Double.infinity
    mutating func accept(_ seconds: Double) -> Bool {
        guard seconds.isFinite, seconds > last else { return false }
        last = seconds
        return true
    }
}

@Observable @MainActor
final class MirrorCoachWorkout {
    var status = "Start preview, face the mirror, then start five curls."
    var reps = 0
    var elbow: Double?
    var active = false
    var working = false
    var freshFrames = 0
    var dimensions = ""
    var outputName = ""
    var arm = MirrorCoachArm.left
    var poseDiagnostic = ""
    @ObservationIgnored private var bridge: MirrorCoachBridge?
    @ObservationIgnored private var clock = MirrorCoachFrameClock()
    @ObservationIgnored private var stopRequested = false

    func start() async {
        guard !working, !active else { return }
        working = true
        stopRequested = false
        defer { working = false }
        do {
            if let bridge { try await bridge.finish(); self.bridge = nil }
            let audio = AVAudioSession.sharedInstance()
            try audio.setCategory(.playback, mode: .default, options: [.duckOthers])
            try audio.setActive(true)
            let outputs = audio.currentRoute.outputs
            guard outputs.count == 1, let output = outputs.first,
                  [.bluetoothA2DP, .bluetoothHFP].contains(output.portType) else {
                status = "Choose the glasses in iPhone Control Centre first."
                return
            }
            guard let url = Bundle.main.url(forResource: "MirrorCoachDevConfig", withExtension: "plist"),
                  let values = NSDictionary(contentsOf: url),
                  let endpoint = values["endpoint"] as? String, let baseURL = URL(string: endpoint),
                  let token = values["token"] as? String, !token.isEmpty else {
                status = "Missing private development service configuration."
                return
            }
            let coach = MirrorCoachBridge(baseURL: baseURL, pairingToken: token,
                                          glassesOutputUID: output.uid, countsOnly: true, arm: arm)
            coach.onResult = { [weak self] in self?.receive($0) }
            coach.onError = { [weak self] in self?.status = $0 }
            coach.onPoseDiagnostic = { [weak self] in self?.poseDiagnostic = $0 }
            status = "Connecting to the Mac…"
            try await coach.start(target: 5)
            if stopRequested {
                try await coach.finish()
                status = "Stopped before the set began."
                return
            }
            bridge = coach
            outputName = output.portName
            reps = 0
            elbow = nil
            active = true
            status = "Ready. Five slow curls; keep your whole arm and hip in view."
        } catch { status = error.localizedDescription }
    }

    func submit(_ image: CGImage, timestamp: Double) {
        guard clock.accept(timestamp) else { return }
        freshFrames += 1
        dimensions = "\(image.width)×\(image.height)"
        if active { bridge?.submit(image, timestamp: timestamp, orientation: .up) }
    }

    func receive(_ result: CoachResult) {
        reps = result.reps
        elbow = result.elbow_degrees
        if result.status == "complete" {
            active = false
            status = "Five counted. Confirm the audible counts matched your curls."
        } else {
            status = result.status == "tracking_lost"
                ? "Tracking lost. Frame one reflected person, shoulder to hip and wrist."
                : "\(result.phase) — slow, full-range curls"
        }
    }

    func stop() async {
        stopRequested = true
        active = false
        clock = MirrorCoachFrameClock()
        bridge?.stopSpeech()
        guard !working else { return }
        working = true
        defer { working = false }
        do {
            let hadBridge = bridge != nil
            try await bridge?.finish()
            bridge = nil
            status = hadBridge ? "Stopped. Summary saved on the Mac." : "Stopped."
        } catch { status = "Finish failed; tap Stop to retry. \(error.localizedDescription)" }
    }

    func routeChanged() { bridge?.checkAudioRoute() }
}

@MainActor
struct MirrorCoachWorkoutView: View {
    @Bindable var coach: MirrorCoachWorkout
    let isStreaming: Bool
    let isRecording: Bool
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        Group {
            if isStreaming {
                VStack(spacing: 8) {
                    Text("MirrorCoach · \(coach.reps) / 5").font(.title2.bold())
                    Text(coach.status).font(.caption).multilineTextAlignment(.center)
                    Text("Fresh frames: \(coach.freshFrames) · \(coach.dimensions)").font(.caption2)
                    if let angle = coach.elbow { Text("Elbow: \(angle, specifier: "%.0f")°").font(.caption) }
                    if !coach.outputName.isEmpty { Text("Audio: \(coach.outputName)").font(.caption2) }
                    Picker("Model arm", selection: $coach.arm) {
                        Text("Left arm").tag(MirrorCoachArm.left)
                        Text("Right arm").tag(MirrorCoachArm.right)
                    }.pickerStyle(.segmented).disabled(coach.active || coach.working)
                    if !coach.poseDiagnostic.isEmpty {
                        Text(coach.poseDiagnostic).font(.caption2.monospacedDigit())
                    }
                    HStack {
                        Button("Start 5 curls") { Task { await coach.start() } }
                            .disabled(coach.active || coach.working || isRecording)
                        Button("Stop") { Task { await coach.stop() } }.disabled(coach.working)
                    }.buttonStyle(.borderedProminent)
                }
                .padding(12).foregroundStyle(.white)
                .background(.black.opacity(0.85), in: RoundedRectangle(cornerRadius: 12))
                .padding(.horizontal, 12).padding(.top, 100)
            }
        }
        .onChange(of: isStreaming) { _, value in if !value { Task { await coach.stop() } } }
        .onChange(of: isRecording) { _, value in if value { Task { await coach.stop() } } }
        .onChange(of: scenePhase) { _, value in if value != .active { Task { await coach.stop() } } }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.routeChangeNotification)) { _ in coach.routeChanged() }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification)) { _ in Task { await coach.stop() } }
        .onDisappear { Task { await coach.stop() } }
    }
}

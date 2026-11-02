import AVFoundation
import Observation
import SwiftUI

/// Independent of Meta's SDK so the route checks can be exercised in unit tests.
enum MirrorCoachOutputPolicy {
    struct Output: Sendable {
        let uid: String
        let isBluetooth: Bool
    }

    static func permits(expectedUID: String?, outputs: [Output]) -> Bool {
        guard let expectedUID, !expectedUID.isEmpty, outputs.count == 1 else { return false }
        return outputs[0].uid == expectedUID && outputs[0].isBluetooth
    }
}

@Observable
@MainActor
final class MirrorCoachSpeechTest {
    var outputName = "No output selected"
    var status = "Choose the glasses in iPhone Control Centre, then select that output here."
    private var expectedUID: String?
    @ObservationIgnored private let speaker = AVSpeechSynthesizer()

    private var outputs: [MirrorCoachOutputPolicy.Output] {
        AVAudioSession.sharedInstance().currentRoute.outputs.map {
            .init(uid: $0.uid, isBluetooth: [.bluetoothA2DP, .bluetoothHFP].contains($0.portType))
        }
    }

    func refreshRoute() {
        outputName = AVAudioSession.sharedInstance().currentRoute.outputs
            .map(\.portName).joined(separator: ", ")
        if expectedUID != nil && !MirrorCoachOutputPolicy.permits(expectedUID: expectedUID, outputs: outputs) {
            speaker.stopSpeaking(at: .immediate)
            expectedUID = nil
            status = "Audio route changed. Select the glasses output again."
        }
    }

    func selectCurrentOutput() {
        do {
            let audio = AVAudioSession.sharedInstance()
            try audio.setCategory(.playback, mode: .default, options: [.duckOthers])
            try audio.setActive(true)
            refreshRoute()
            guard let output = audio.currentRoute.outputs.first,
                  MirrorCoachOutputPolicy.permits(expectedUID: output.uid, outputs: outputs) else {
                expectedUID = nil
                status = "Select the glasses as the iPhone audio output in Control Centre."
                return
            }
            expectedUID = output.uid
            status = "Selected \(output.portName). Tap Speak test."
        } catch {
            status = error.localizedDescription
        }
    }

    func speak() {
        guard MirrorCoachOutputPolicy.permits(expectedUID: expectedUID, outputs: outputs) else {
            status = "Select the glasses Bluetooth output first."
            return
        }
        speaker.usesApplicationAudioSession = true
        speaker.stopSpeaking(at: .immediate)
        let utterance = AVSpeechUtterance(string: "MirrorCoach connected.")
        utterance.voice = AVSpeechSynthesisVoice(language: "en-AU")
        speaker.speak(utterance)
        status = "Speech sent to \(outputName). Confirm where you hear it."
    }

    func stop() {
        speaker.stopSpeaking(at: .immediate)
    }
}

/// Add to the official sample's CameraView overlay. The sample owns streaming.
@MainActor
struct MirrorCoachSpeechTestView: View {
    let isStreaming: Bool
    let isRecording: Bool
    @State private var probe = MirrorCoachSpeechTest()
    @Environment(\.scenePhase) private var scenePhase

    var body: some View {
        Group {
            if isStreaming {
                VStack(spacing: 8) {
                    Text("MirrorCoach speech test").font(.headline)
                    Text("Output: \(probe.outputName)").font(.caption)
                    HStack {
                        Button("Select Bluetooth output") { probe.selectCurrentOutput() }
                        Button("Speak test") { probe.speak() }
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(isRecording)
                    Text(probe.status).font(.caption).multilineTextAlignment(.center)
                }
                .padding(12)
                .foregroundStyle(.white)
                .background(.black.opacity(0.8), in: RoundedRectangle(cornerRadius: 12))
                .padding(.horizontal, 12)
                .padding(.top, 100)
            }
        }
        .onAppear { probe.refreshRoute() }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.routeChangeNotification)) { _ in
            probe.refreshRoute()
        }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification)) { _ in
            probe.stop()
        }
        .onChange(of: isStreaming) { _, streaming in if !streaming { probe.stop() } }
        .onChange(of: scenePhase) { _, phase in if phase != .active { probe.stop() } }
        .onDisappear { probe.stop() }
    }
}

#if os(iOS)
import AVFoundation
import Combine
import ImageIO
import SwiftUI
import UniformTypeIdentifiers

@MainActor
public final class PiSquatWorkout: NSObject, ObservableObject, AVSpeechSynthesizerDelegate {
    @Published public private(set) var statusText = "Open the glasses preview."
    @Published public private(set) var status: PiSquatStatus?
    @Published public private(set) var plannedSkips = 0
    @Published public private(set) var pendingReplacements = 0
    @Published public private(set) var audioOutput: String?
    @Published public var speakCounts = false
    @Published var replyText = ""

    private let client: PiSquatClient
    private var readiness = PiSquatReadiness()
    private var speech = PiSquatSpeechQueue()
    private var registered = false
    private var captureGeneration: UUID?
    private var busy = false
    private var sending = false
    private var lastPTS = -Double.infinity
    private var lastSamplePTS = -Double.infinity
    private var sequence = 0
    private var pending: Sample?
    private var glassesUID: String?
    private var currentSpeech: ObjectIdentifier?
    private var listening = false
    private var voiceEpoch = 0
    private var speechEndedAt = -Double.infinity
    private let synthesizer = AVSpeechSynthesizer()

    private struct Sample {
        let image: CGImage
        let sourceTime: Double
        let capturedAt: TimeInterval
        let sequence: Int
    }

    public init(client: PiSquatClient) {
        self.client = client
        super.init()
        synthesizer.delegate = self
    }

    /// Register the same generation that the CameraAccess decoder keys its successful callbacks to.
    public func openPreview(generation: UUID) async {
        closePreview()
        captureGeneration = generation
        let registration = UUID()
        readiness.preview(registration)
        statusText = "Checking the Pi with an inert request…"
        do {
            try await client.checkInert()
            guard readiness.generation == registration else { return }
            let reply = try await client.control(.preview, generation: registration)
            guard readiness.generation == registration, reply.generation == registration else { return }
            registered = true
            status = reply
            statusText = "Waiting for fresh, framed glasses images."
        } catch {
            if readiness.generation == registration { statusText = error.localizedDescription }
        }
    }

    /// Call only for a new upright image from a successful decode. Never pass the held preview.
    public func submitFreshDecode(_ image: CGImage, sourceTime: Double, generation: UUID) {
        guard captureGeneration == generation, registered, status?.workout?.stage != "initialized",
              sourceTime.isFinite, sourceTime >= 0,
              sourceTime > lastPTS else { return }
        lastPTS = sourceTime
        guard sourceTime - lastSamplePTS >= 1.0 / 12.0 - 0.0001 else {
            plannedSkips += 1
            return
        }
        lastSamplePTS = sourceTime
        guard max(image.width, image.height) <= 640 else {
            readiness.invalidate()
            statusText = "Use an upright frame up to 640 pixels per side."
            return
        }
        sequence += 1
        if pending != nil { pendingReplacements += 1 }
        pending = Sample(image: image, sourceTime: sourceTime, capturedAt: Self.now, sequence: sequence)
        startSending()
    }

    public func closePreview() {
        readiness.preview(nil)
        captureGeneration = nil
        registered = false
        pending = nil
        lastPTS = -.infinity
        lastSamplePTS = -.infinity
        sequence = 0
        plannedSkips = 0
        pendingReplacements = 0
        status = nil
        replyText = ""
        statusText = "Open the glasses preview."
        clearAudio()
        speech = PiSquatSpeechQueue()
    }

    var canBegin: Bool { registered && !busy && readiness.fresh(Self.now) && status?.started == false }
    var canSelect: Bool { registered && !busy && status?.workout?.stage == "initialized" }
    var displayedStatus: String {
        status?.ready == true && !readiness.fresh(Self.now) ? "Waiting for fresh, framed glasses images." : statusText
    }
    var canFinish: Bool {
        !busy && readiness.fresh(Self.now) && status?.started == true &&
        status?.resting == false && (status?.currentReps ?? 0) > 0
    }

    func begin() async {
        guard canBegin else { return }
        await reply("yes")
    }

    func selectSquatting() async {
        guard canSelect else { return }
        await command(.squatting)
        await reportPhoneChecks()
    }

    func reply(_ text: String) async {
        guard let revision = status?.workout?.revision else { return }
        voiceEpoch += 1
        await perform { generation in try await client.reply(text, revision: revision, generation: generation) }
    }

    func refreshChecklist() async {
        if registered && !canSelect && !sending && pending == nil { await command(.tick) }
    }

    /// Development file entry point. Future microphone capture must use this same prompt gate.
    public func replyFromAudioFile(_ file: URL, using transcriber: any PiSquatTranscribing,
                                   interpreting interpreter: (any PiSquatIntentInterpreting)?) async {
        guard let interpreter else {
            statusText = "Voice reply unavailable. Use a typed reply."
            return
        }
        guard !listening, currentSpeech == nil, Self.now - speechEndedAt >= 0.35,
              let stage = status?.workout?.stage, ["waiting_consent", "active", "rest"].contains(stage),
              let generation = readiness.generation else { return }
        listening = true
        defer { listening = false; playNext() }
        let opened = Self.now
        let epoch = voiceEpoch
        await command(.prompt)
        guard let context = status?.workout, let promptId = context.promptId,
              context.stage == stage, readiness.generation == generation, voiceEpoch == epoch else { return }
        do {
            let result = try await transcriber.transcribe(file)
            guard result.confidence >= 0.65, !result.text.isEmpty, result.text.count <= 100,
                  readiness.generation == generation, voiceEpoch == epoch, status?.workout?.promptId == promptId,
                  Self.now - opened < 5 else { return }
            let intent = try await interpreter.interpret(result.text, stage: stage, sets: context.sets, reps: context.reps)
            guard readiness.generation == generation, voiceEpoch == epoch, status?.workout?.promptId == promptId,
                  Self.now - opened < 5, currentSpeech == nil else { return }
            await perform { id in
                guard voiceEpoch == epoch, status?.workout?.promptId == promptId else { throw CancellationError() }
                return try await client.reply(result.text, revision: context.revision, generation: id, source: "on_device",
                                              promptId: promptId, intent: intent)
            }
        } catch { statusText = "Voice reply unavailable. Use a typed reply." }
    }

    func endWorkout() async {
        guard let generation = readiness.generation, !busy, status?.workout?.stage != "initialized" else { return }
        await command(.end)
        if status?.generation == nil && readiness.generation == generation {
            closePreview()
            statusText = "Workout ended. Restart the preview for another workout."
        }
    }

    private static var now: TimeInterval { ProcessInfo.processInfo.systemUptime }

    private func startSending() {
        guard !sending, !busy, pending != nil, registered else { return }
        sending = true
        Task { await sendPending() }
    }

    private func sendPending() async {
        defer {
            sending = false
            startSending()
        }
        while registered && !busy, let generation = readiness.generation, let sample = pending {
            pending = nil
            guard Self.now - sample.capturedAt <= 0.25 else { continue }
            do {
                let jpeg = try jpegData(sample.image)
                let frame = PiSquatFrame(generation: generation, sequence: sample.sequence,
                                         seconds: sample.sourceTime, jpeg: jpeg)
                let reply = try await client.frame(frame)
                guard readiness.frame(reply, sequence: sample.sequence, capturedAt: sample.capturedAt, now: Self.now) else { continue }
                apply(reply)
            } catch {
                guard readiness.generation == generation else { continue }
                readiness.invalidate()
                cancelSpeech()
                statusText = error.localizedDescription
            }
        }
    }

    private func jpegData(_ image: CGImage) throws -> Data {
        let data = NSMutableData()
        if let target = CGImageDestinationCreateWithData(data, UTType.jpeg.identifier as CFString, 1, nil) {
            CGImageDestinationAddImage(target, image, [kCGImageDestinationLossyCompressionQuality: 0.65] as CFDictionary)
            if CGImageDestinationFinalize(target), data.length <= 140_000 {
                return data as Data
            }
        }
        throw PiSquatClient.Failure.configuration
    }

    private func command(_ action: PiSquatClient.Control) async {
        await perform { generation in try await client.control(action, generation: generation) }
    }

    private func perform(_ request: (UUID) async throws -> PiSquatStatus) async {
        guard let generation = readiness.generation, !busy else { return }
        busy = true
        defer { busy = false; startSending() }
        do {
            while sending && readiness.generation == generation {
                try await Task.sleep(for: .milliseconds(5))
            }
            guard readiness.generation == generation else { return }
            let reply = try await request(generation)
            guard readiness.generation == generation else { return }
            if reply.generation == nil {
                status = reply
                readiness.invalidate()
                cancelSpeech()
            } else {
                apply(reply)
            }
        } catch is CancellationError {
            return
        } catch {
            guard readiness.generation == generation else { return }
            statusText = error.localizedDescription
        }
    }

    private func apply(_ reply: PiSquatStatus) {
        status = reply
        statusText = reply.workout?.message ?? "Waiting for fresh, framed glasses images."
        let motionCue = speech.active.map { [.correction, .affirmation, .count].contains($0.kind) } ?? false
        if ["stopped", "refused"].contains(reply.workout?.stage ?? "") ||
            (!readiness.fresh(Self.now) && motionCue) {
            cancelSpeech()
        }
        if speech.update(reply, at: Self.now, counts: speakCounts) {
            if !synthesizer.stopSpeaking(at: .immediate) {
                currentSpeech = nil
                speech.finish()
                playNext()
            }
        } else {
            playNext()
        }
    }

    func selectGlassesOutput() {
        voiceEpoch += 1
        do {
            let audio = AVAudioSession.sharedInstance()
            try audio.setCategory(.playback, mode: .default, options: [.duckOthers])
            try audio.setActive(true)
            if let output = bluetoothOutput {
                glassesUID = output.uid
                audioOutput = output.portName
            } else {
                clearAudio()
                statusText = "Choose the glasses as your iPhone audio output."
            }
        } catch {
            clearAudio()
            statusText = error.localizedDescription
        }
        Task { await reportPhoneChecks(audioChecked: true) }
    }

    func checkAudioRoute() {
        voiceEpoch += 1
        if glassesUID != nil && glassesUID != bluetoothOutput?.uid {
            clearAudio()
            Task { await reportPhoneChecks(audioChecked: true) }
        }
    }

    private func reportPhoneChecks(audioChecked: Bool = false) async {
        var facts: [String: PiSquatClient.PhoneCheck] = [:]
        if let glassesUID, bluetoothOutput?.uid == glassesUID {
            facts["audio"] = .init(state: "green", reason: "The selected glasses are the active Bluetooth output.")
        } else {
            facts["audio"] = .init(state: audioChecked ? "red" : "unknown", reason: "Select the glasses as the audio output.")
        }
        let permission = AVAudioApplication.shared.recordPermission
        facts["microphone"] = permission == .denied
            ? .init(state: "red", reason: "Microphone permission was denied. Typed replies are available.")
            : .init(state: "unknown", reason: permission == .granted
                    ? "Permission is granted. Input has not been checked."
                    : "Microphone input has not been checked. Typed replies are available.")
        await perform { generation in try await client.phoneChecks(facts, generation: generation) }
    }

    private var bluetoothOutput: AVAudioSessionPortDescription? {
        let outputs = AVAudioSession.sharedInstance().currentRoute.outputs
        guard outputs.count == 1, let port = outputs.first,
              [.bluetoothA2DP, .bluetoothHFP].contains(port.portType) else { return nil }
        return port
    }

    private func playNext() {
        guard !listening, let glassesUID, bluetoothOutput?.uid == glassesUID else { return }
        guard let cue = speech.next(at: Self.now, counts: speakCounts) else { return }
        if [.correction, .affirmation, .count].contains(cue.kind) && !readiness.fresh(Self.now) {
            speech.finish()
            return
        }
        let utterance = AVSpeechUtterance(string: cue.text)
        utterance.voice = AVSpeechSynthesisVoice(language: "en-US")
        voiceEpoch += 1
        currentSpeech = ObjectIdentifier(utterance)
        synthesizer.speak(utterance)
    }

    private func cancelSpeech() {
        if currentSpeech != nil { speechEndedAt = Self.now }
        currentSpeech = nil
        speech.clear()
        synthesizer.stopSpeaking(at: .immediate)
    }

    private func clearAudio() {
        cancelSpeech()
        glassesUID = nil
        audioOutput = nil
    }

    private func speechEnded(_ id: ObjectIdentifier) {
        guard currentSpeech == id else { return }
        currentSpeech = nil
        speechEndedAt = Self.now
        speech.finish()
        playNext()
    }

    nonisolated public func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didFinish utterance: AVSpeechUtterance) {
        let id = ObjectIdentifier(utterance)
        Task { @MainActor [weak self] in self?.speechEnded(id) }
    }

    nonisolated public func speechSynthesizer(_ synthesizer: AVSpeechSynthesizer, didCancel utterance: AVSpeechUtterance) {
        let id = ObjectIdentifier(utterance)
        Task { @MainActor [weak self] in self?.speechEnded(id) }
    }
}

@MainActor
public struct PiSquatWorkoutView: View {
    @ObservedObject private var workout: PiSquatWorkout
    private let previewGeneration: UUID?
    private let recording: Bool
    @Environment(\.scenePhase) private var scenePhase

    public init(workout: PiSquatWorkout, previewGeneration: UUID?, recording: Bool) {
        self.workout = workout
        self.previewGeneration = previewGeneration
        self.recording = recording
    }

    public var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            if workout.canSelect {
                Button("Squatting") { Task { await workout.selectSquatting() } }.buttonStyle(.borderedProminent)
            }
            if let guided = workout.status?.workout, guided.stage != "initialized" {
                Text(guided.message).font(.headline)
                ForEach(["video", "body", "center", "landmarks", "blur", "light", "audio", "microphone"], id: \.self) { id in
                    if let row = guided.checks[id] {
                        Text("\(row.label) · \(row.state.capitalized). \(row.reason)")
                            .font(.caption)
                            .foregroundStyle(row.state == "green" ? Color.green : row.state == "red" ? Color.red : Color.secondary)
                    }
                }
                if guided.stage == "waiting_consent" || guided.stage == "rest" {
                    TextField("Reply or suggest sets and reps", text: $workout.replyText)
                        .textFieldStyle(.roundedBorder)
                    Button("Send reply") {
                        let value = workout.replyText
                        workout.replyText = ""
                        Task { await workout.reply(value) }
                    }.disabled(workout.replyText.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
                }
            }
            if let status = workout.status, status.started {
                Text("Set count: \(status.currentReps)").font(.headline)
                if let previous = status.completedSets.last { Text("Previous set: \(previous)") }
            }
            Toggle("Speak counts", isOn: $workout.speakCounts)
            Button(workout.audioOutput ?? "Select glasses audio") { workout.selectGlassesOutput() }
            TimelineView(.periodic(from: .now, by: 0.1)) { _ in
                Text(workout.displayedStatus)
                if workout.canBegin && workout.status?.workout?.stage == "waiting_consent" {
                    Button("Begin Squatting") { Task { await workout.begin() } }
                        .buttonStyle(.borderedProminent)
                }
                if let stage = workout.status?.workout?.stage, stage != "initialized" {
                    Button("End Workout") { Task { await workout.endWorkout() } }
                }
            }
        }
        .disabled(recording)
        .task(id: recording || scenePhase != .active ? nil : previewGeneration) {
            if !recording, scenePhase == .active, let previewGeneration {
                await workout.openPreview(generation: previewGeneration)
            } else {
                workout.closePreview()
            }
        }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.routeChangeNotification)) { _ in
            workout.checkAudioRoute()
        }
        .onReceive(NotificationCenter.default.publisher(for: AVAudioSession.interruptionNotification)) { _ in
            workout.closePreview()
        }
        .task(id: workout.status?.workout?.stage != "initialized" && previewGeneration != nil) {
            while !Task.isCancelled && workout.status?.workout?.stage != "initialized" && previewGeneration != nil {
                do { try await Task.sleep(for: .milliseconds(250)) } catch { break }
                await workout.refreshChecklist()
            }
        }
        .onDisappear { workout.closePreview() }
    }
}
#endif

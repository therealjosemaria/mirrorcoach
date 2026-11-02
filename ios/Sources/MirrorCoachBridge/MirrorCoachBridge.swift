import AVFoundation
import Foundation
import ImageIO
import Vision

struct JointPoint: Codable, Sendable {
    let x: Double
    let y: Double
    let confidence: Double
}

private struct PoseFrame: Encodable, Sendable {
    let timestamp: Double
    let person_id: String
    let points: [String: JointPoint]
}

public enum MirrorCoachArm: String, CaseIterable, Sendable { case left, right }

struct ExtractedPose: Sendable {
    let points: [String: JointPoint]
    let diagnostic: String
}

public struct CoachResult: Decodable {
    public let status: String
    public let phase: String
    public let reps: Int
    public let target: Int
    public let cue: String?
    public let elbow_degrees: Double?
}

private struct SessionID: Decodable { let session_id: String }
private struct Target: Encodable { let target: Int; let counts_only: Bool }
private struct Empty: Codable {}

/// Development adapter for Meta CameraAccess's decoded, upright camera frames.
/// Apple Vision is a benchmark candidate, not a selected production model.
/// Frames stay on the phone. Only four joints go to the paired local service.
@MainActor
public final class MirrorCoachBridge {
    public var onResult: ((CoachResult) -> Void)?
    public var onError: ((String) -> Void)?
    public var onPoseDiagnostic: ((String) -> Void)?
    private let baseURL: URL
    private let token: String
    private let glassesOutputUID: String
    private let countsOnly: Bool
    private let arm: MirrorCoachArm
    private let speaker = AVSpeechSynthesizer()
    private let network: URLSession
    private var sessionID: String?
    private var busy = false
    private var stopping = false
    private var generation = 0
    private var lastSubmitted = -Double.infinity
    private var personID = UUID().uuidString
    private var announcedReps = 0

    public init(baseURL: URL, pairingToken: String, glassesOutputUID: String,
                countsOnly: Bool = false, arm: MirrorCoachArm = .left) {
        self.baseURL = baseURL
        self.token = pairingToken
        self.glassesOutputUID = glassesOutputUID
        self.countsOnly = countsOnly
        self.arm = arm
        let config = URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest = 2
        config.timeoutIntervalForResource = 3
        self.network = URLSession(configuration: config)
    }

    /// Run after registering and starting Meta's camera session. The phone
    /// remains foregrounded; background capture is not implemented.
    public func start(target: Int = 10) async throws {
        guard sessionID == nil, !busy, !stopping else { throw BridgeError.alreadyRunning }
        try AVAudioSession.sharedInstance().setCategory(.playback, mode: .default, options: [.duckOthers])
        try AVAudioSession.sharedInstance().setActive(true)
        guard hasGlassesOutput else { throw BridgeError.audioRoute }
        busy = true
        defer { busy = false }
        let response: SessionID = try await post("sessions", Target(target: target, counts_only: countsOnly))
        sessionID = response.session_id
        generation += 1
        personID = UUID().uuidString
        lastSubmitted = -Double.infinity
        announcedReps = 0
        speaker.usesApplicationAudioSession = true
        if countsOnly { speak("Ready. Begin your \(target) slow curls.") }
    }

    /// Single in-flight inference + request: excess frames are dropped.
    /// Pass ORIGINAL decoded frames, never a held-last-image preview fallback.
    /// `timestamp` must be monotonically increasing capture seconds.
    public func submit(_ image: CGImage, timestamp: Double,
                       orientation: CGImagePropertyOrientation = .up) {
        guard let sid = sessionID, !busy, !stopping, timestamp.isFinite,
              timestamp > lastSubmitted, timestamp-lastSubmitted >= 0.05 else { return }
        busy = true
        lastSubmitted = timestamp
        let epoch = generation
        let identity = personID
        let selectedArm = arm
        Task {
            defer { busy = false }
            do {
                let began = ProcessInfo.processInfo.systemUptime
                let pose = try await Task.detached(priority: .userInitiated) {
                    try Self.extract(image, orientation: orientation, arm: selectedArm)
                }.value
                guard epoch == generation else { return }
                onPoseDiagnostic?(pose.diagnostic)
                let frame = PoseFrame(timestamp: timestamp, person_id: identity, points: pose.points)
                let result: CoachResult = try await post("sessions/\(sid)/frame", frame)
                guard epoch == generation else { return }
                onResult?(result)
                let cue = Self.spokenCue(result, countsOnly: countsOnly, previousReps: announcedReps)
                announcedReps = result.reps
                if let cue {
                    // Never let stale coaching accumulate behind capture/network.
                    guard ProcessInfo.processInfo.systemUptime-began < 1 else {
                        onError?("Late cue discarded; measure capture-to-audio latency.")
                        return
                    }
                    speak(cue)
                }
            } catch {
                onError?(error.localizedDescription)
            }
        }
    }

    /// Count-only mode deliberately suppresses the unvalidated form heuristic.
    nonisolated public static func spokenCue(_ result: CoachResult, countsOnly: Bool,
                                            previousReps: Int) -> String? {
        guard countsOnly else { return result.cue }
        guard result.reps > previousReps else { return nil }
        return result.status == "complete" ? "\(result.reps). Set complete." : "\(result.reps)."
    }

    public func stopSpeech() { speaker.stopSpeaking(at: .immediate) }

    public func checkAudioRoute() {
        if !hasGlassesOutput {
            stopSpeech()
            onError?("Glasses audio route disconnected. Stop and select the glasses again.")
        }
    }

    /// Stops accepting frames and drains the current request. Stop Meta preview on backgrounding;
    /// start a new coaching session on return, rather than spanning the pause.
    public func finish() async throws {
        guard !stopping else { throw BridgeError.busy }
        stopping = true
        defer { stopping = false }
        while busy {
            try await Task.sleep(nanoseconds: 20_000_000)
        }
        guard let sid = sessionID else { return }
        generation += 1
        speaker.stopSpeaking(at: .immediate)
        let _: FinishResult = try await post("sessions/\(sid)/finish", Empty())
        sessionID = nil
    }

    private var hasGlassesOutput: Bool {
        let outputs = AVAudioSession.sharedInstance().currentRoute.outputs
        return outputs.count == 1 && outputs[0].uid == glassesOutputUID &&
            [AVAudioSession.Port.bluetoothA2DP, .bluetoothHFP].contains(outputs[0].portType)
    }

    private func speak(_ text: String) {
        guard hasGlassesOutput else {
            onError?("Glasses audio route disconnected.")
            return
        }
        speaker.stopSpeaking(at: .immediate)
        let utterance = AVSpeechUtterance(string: text)
        utterance.voice = AVSpeechSynthesisVoice(language: "en-AU")
        speaker.speak(utterance)
    }

    nonisolated static func extract(_ image: CGImage,
        orientation: CGImagePropertyOrientation, arm: MirrorCoachArm) throws -> ExtractedPose {
        let request = VNDetectHumanBodyPoseRequest()
        try VNImageRequestHandler(cgImage: image, orientation: orientation).perform([request])
        let left: [(String, VNHumanBodyPoseObservation.JointName)] = [
            ("shoulder", .leftShoulder), ("elbow", .leftElbow),
            ("wrist", .leftWrist), ("hip", .leftHip)
        ]
        let right: [(String, VNHumanBodyPoseObservation.JointName)] = [
            ("shoulder", .rightShoulder), ("elbow", .rightElbow),
            ("wrist", .rightWrist), ("hip", .rightHip)
        ]
        let mapping = arm == .left ? left : right
        let missing = Dictionary(uniqueKeysWithValues: mapping.map {
            ($0.0, JointPoint(x: 0, y: 0, confidence: 0))
        })
        // Reject ambiguity; selecting the first detection can coach a bystander.
        guard let observations = request.results, observations.count == 1 else {
            return ExtractedPose(points: missing, diagnostic: "Detected bodies: \(request.results?.count ?? 0); exactly one required.")
        }
        let points = try observations[0].recognizedPoints(.all)
        let diagnostic = [("L", left), ("R", right)].map { label, joints in
            label + " S/E/W/H: " + joints.map { _, key in
                String(format: "%.2f", points[key]?.confidence ?? 0)
            }.joined(separator: "/")
        }.joined(separator: "\n")
        let rotated = [CGImagePropertyOrientation.left, .leftMirrored, .right, .rightMirrored].contains(orientation)
        let width = Double(rotated ? image.height : image.width)
        let height = Double(rotated ? image.width : image.height)
        let selected = Dictionary(uniqueKeysWithValues: mapping.map { name, key in
            guard let p = points[key] else { return (name, missing[name]!) }
            return (name, JointPoint(x: Double(p.location.x)*width, y: (1-Double(p.location.y))*height,
                                     confidence: Double(p.confidence)))
        })
        return ExtractedPose(points: selected, diagnostic: diagnostic)
    }

    private func post<Body: Encodable, Response: Decodable>(_ path: String, _ body: Body) async throws -> Response {
        var request = URLRequest(url: baseURL.appendingPathComponent(path))
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        request.httpBody = try JSONEncoder().encode(body)
        let (data, response) = try await network.data(for: request)
        guard let http = response as? HTTPURLResponse, http.statusCode == 200 else {
            throw BridgeError.service
        }
        return try JSONDecoder().decode(Response.self, from: data)
    }

    private struct FinishResult: Decodable { let completed: Bool }
    private enum BridgeError: LocalizedError {
        case audioRoute, service, busy, alreadyRunning
        var errorDescription: String? {
            switch self {
            case .audioRoute: return "Select the glasses as the iPhone audio output before starting."
            case .service: return "Landmark service rejected the request. Check pairing token and session."
            case .busy: return "Wait for the current frame request before finishing."
            case .alreadyRunning: return "A coaching session is already active."
            }
        }
    }
}

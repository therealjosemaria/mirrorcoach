import CryptoKit
import Foundation

public struct PiSquatStatus: Decodable, Sendable {
    public let generation: UUID?
    public let sequence: Int
    public let ready: Bool
    public let started: Bool
    public let resting: Bool
    public let currentReps: Int
    public let completedSets: [Int]
    public let candidatePause: Bool
    public let events: [PiSquatCue]
    public var workout: PiSquatGuidedStatus?
}

public struct PiSquatGuidedStatus: Decodable, Sendable {
    public let stage: String
    public let sets: Int
    public let reps: Int
    public let revision: Int
    public var promptId: String?
    public let message: String
    public let checks: [String: Row]
    public var acceptedPlan: [Int]?
    public var voiceEpoch: UUID?
    public var pendingPlayback: Playback?

    public struct Playback: Decodable, Sendable {
        public let cueId: Int
        public let revision: Int
        public let purpose: String
        public let text: String
    }

    public struct Row: Decodable, Sendable {
        public let label: String
        public let state: String
        public let reason: String
    }
}

public struct PiSquatIntent: Encodable, Sendable {
    public enum Kind: String, Encodable, Sendable {
        case propose, confirm, decline, `defer`, ready, stop, clarify
    }

    public let kind: Kind
    public let sets: Int?
    public let reps: Int?

    public init(kind: Kind, sets: Int? = nil, reps: Int? = nil) {
        self.kind = kind
        self.sets = sets
        self.reps = reps
    }
}

public protocol PiSquatIntentInterpreting: Sendable {
    /// Implementations must run locally or on the private workout processor.
    func interpret(_ text: String, stage: String, sets: Int, reps: Int) async throws -> PiSquatIntent
}

public struct PiSquatCue: Decodable, Equatable, Sendable {
    public enum Kind: String, Decodable, Sendable {
        case correction, affirmation, count, rest, setup, quality, completion

        var priority: Int {
            switch self {
            case .quality, .setup, .completion: return 5
            case .correction: return 4
            case .affirmation: return 3
            case .count: return 2
            case .rest: return 1
            }
        }
    }

    public let id: Int
    public let kind: Kind
    public let text: String
}

public struct PiSquatFrame: Encodable, Sendable {
    let generation: UUID
    let sequence: Int
    let seconds: Double
    let jpeg: Data?
    let angle: Double?
    let framed: Bool?
    let restConfirmed: Bool?
    let cue: String?
    let quality: [String: PiSquatClient.PhoneCheck]?

    init(generation: UUID, sequence: Int, seconds: Double, jpeg: Data) {
        self.init(generation: generation, sequence: sequence, seconds: seconds, jpeg: jpeg,
                  angle: nil, framed: nil, restConfirmed: nil, cue: nil, quality: nil)
    }

    init(generation: UUID, sequence: Int, seconds: Double,
         angle: Double?, framed: Bool, restConfirmed: Bool = false, cue: String? = nil,
         quality: [String: PiSquatClient.PhoneCheck]? = nil) {
        self.init(generation: generation, sequence: sequence, seconds: seconds, jpeg: nil,
                  angle: angle, framed: framed, restConfirmed: restConfirmed, cue: cue, quality: quality)
    }

    private init(generation: UUID, sequence: Int, seconds: Double, jpeg: Data?,
                 angle: Double?, framed: Bool?, restConfirmed: Bool?, cue: String?,
                 quality: [String: PiSquatClient.PhoneCheck]?) {
        self.generation = generation
        self.sequence = sequence
        self.seconds = seconds
        self.jpeg = jpeg
        self.angle = angle
        self.framed = framed
        self.restConfirmed = restConfirmed
        self.cue = cue
        self.quality = quality
    }
}

public struct PiSquatClient: Sendable {
    enum Failure: LocalizedError {
        case configuration, rejected(Int), invalidProbe

        var errorDescription: String? {
            switch self {
            case .configuration: return "Check the configured Pi endpoint and temporary token."
            case let .rejected(status): return "The Pi rejected the request (\(status))."
            case .invalidProbe: return "The Pi did not return the expected inert response."
            }
        }
    }

    enum Control: String { case preview, begin, finish, end, squatting, prompt, tick }
    private struct Generation: Encodable { let generation: UUID }
    struct PhoneCheck: Encodable, Sendable { let state: String; let reason: String }
    private struct PhoneChecks: Encodable { let generation: UUID; let checks: [String: PhoneCheck] }
    private struct Reply: Encodable {
        let generation: UUID
        let revision: Int
        let source: String
        let text: String
        let quality: String
        let final: Bool
        let promptId: String?
        let intent: PiSquatIntent?
    }
    private struct PlaybackReport: Encodable {
        let generation: UUID
        let voiceEpoch: String
        let cueId: Int
        let revision: Int
        let played: Bool
    }
    private struct Probe: Codable { let nonce: String; var sha256: String? }
    private let url: URL
    private let token: String
    private let session: URLSession

    public init(url: URL, token: String) throws {
        guard url.scheme == "http", url.host == "127.0.0.1", url.port != nil else {
            throw Failure.configuration
        }
        try self.init(endpoint: url, token: token)
    }

    /// Use the exact private Pi origin from trusted app configuration, never an incoming app link.
    public init(privateRelayURL url: URL, token: String) throws {
        guard url.scheme == "https",
              let host = url.host, host.range(of: #"^[a-z0-9-]+\.[a-z0-9-]+\.ts\.net$"#,
                                             options: .regularExpression) != nil,
              (1...65_535).contains(url.port ?? 443) else {
            throw Failure.configuration
        }
        try self.init(endpoint: url, token: token)
    }

    private init(endpoint url: URL, token: String) throws {
        guard ["", "/"].contains(url.path), url.query == nil, url.fragment == nil,
              url.user == nil, url.password == nil,
              token.range(of: "^[A-Za-z0-9_-]{32,128}$", options: .regularExpression) != nil else {
            throw Failure.configuration
        }
        self.url = url
        self.token = token
        let configuration = URLSessionConfiguration.ephemeral
        configuration.timeoutIntervalForRequest = 1
        configuration.timeoutIntervalForResource = 2
        configuration.httpShouldSetCookies = false
        self.session = URLSession(configuration: configuration, delegate: RejectRedirects(), delegateQueue: nil)
    }

    public func checkInert() async throws {
        let bytes = withUnsafeBytes(of: UUID().uuid) { Data($0) }
        let nonce = bytes.map { String(format: "%02x", $0) }.joined()
        let digest = SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined()
        let reply: Probe = try await post("probe", Probe(nonce: nonce))
        guard reply.nonce == nonce, reply.sha256 == digest else { throw Failure.invalidProbe }
    }

    func control(_ action: Control, generation: UUID) async throws -> PiSquatStatus {
        try await post(action.rawValue, Generation(generation: generation))
    }

    func frame(_ frame: PiSquatFrame) async throws -> PiSquatStatus {
        try await post("frame", frame)
    }

    func phoneChecks(_ checks: [String: PhoneCheck], generation: UUID) async throws -> PiSquatStatus {
        try await post("phone-checks", PhoneChecks(generation: generation, checks: checks))
    }

    /// Split-workout video relay. Exercise selection remains on the browser control.
    public func registerRelay(generation: UUID) async throws -> PiSquatStatus {
        try await control(.preview, generation: generation)
    }

    public func relayJPEG(_ jpeg: Data, generation: UUID, sequence: Int, sourceTime: Double) async throws -> PiSquatStatus {
        guard (1...140_000).contains(jpeg.count), sequence >= 0, sourceTime.isFinite, sourceTime >= 0 else {
            throw Failure.configuration
        }
        return try await frame(PiSquatFrame(generation: generation, sequence: sequence, seconds: sourceTime, jpeg: jpeg))
    }

    public func reportRelayAudio(available: Bool, generation: UUID) async throws -> PiSquatStatus {
        let state = available ? "green" : "red"
        let message = available ? "The selected glasses audio route is available." : "The selected glasses audio route is unavailable."
        return try await phoneChecks(["audio": .init(state: state, reason: message)], generation: generation)
    }

    /// Call only after the routed player finishes this exact cue.
    public func acknowledgeRelayPlayback(_ cue: PiSquatGuidedStatus.Playback, epoch: UUID, generation: UUID) async throws -> PiSquatStatus {
        try await post("voice-played", PlaybackReport(generation: generation, voiceEpoch: epoch.uuidString.lowercased(),
                                                      cueId: cue.cueId, revision: cue.revision, played: true))
    }

    func reply(_ text: String, revision: Int, generation: UUID, source: String = "typed",
               quality: String = "clean", final: Bool = true, promptId: String? = nil,
               intent: PiSquatIntent? = nil) async throws -> PiSquatStatus {
        try await post("reply", Reply(generation: generation, revision: revision, source: source,
                                      text: text, quality: quality, final: final, promptId: promptId, intent: intent))
    }

    private func post<Body: Encodable, Reply: Decodable>(_ path: String, _ body: Body) async throws -> Reply {
        var request = URLRequest(url: url.appendingPathComponent("v1").appendingPathComponent(path))
        request.httpMethod = "POST"
        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        request.httpBody = try encoder.encode(body)
        let (payload, response) = try await session.data(for: request)
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        guard status == 200 else { throw Failure.rejected(status) }
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try decoder.decode(Reply.self, from: payload)
    }
}

private final class RejectRedirects: NSObject, URLSessionTaskDelegate, Sendable {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse,
                    newRequest request: URLRequest, completionHandler: @escaping @Sendable (URLRequest?) -> Void) {
        completionHandler(nil)
    }
}

struct PiSquatReadiness {
    var generation: UUID?
    private var lastSequence = -1
    private var refreshed: TimeInterval?

    mutating func preview(_ generation: UUID?) {
        self.generation = generation
        lastSequence = -1
        refreshed = nil
    }

    mutating func frame(_ status: PiSquatStatus, sequence: Int, capturedAt: TimeInterval, now: TimeInterval) -> Bool {
        guard let generation, status.generation == generation,
              status.sequence == sequence, sequence > lastSequence else { return false }
        lastSequence = sequence
        refreshed = status.ready && now - capturedAt <= 0.5 ? now : nil
        return true
    }

    mutating func invalidate() { refreshed = nil }

    func fresh(_ now: TimeInterval) -> Bool {
        guard let refreshed else { return false }
        return now - refreshed <= 0.25
    }
}

struct PiSquatSpeechQueue {
    private struct Pending {
        let cue: PiSquatCue
        let expires: TimeInterval
    }

    private var pending: [PiSquatCue.Kind: Pending] = [:]
    private var newestID = 0
    private(set) var active: PiSquatCue?

    mutating func update(_ status: PiSquatStatus, at now: TimeInterval, counts: Bool) -> Bool {
        if !status.resting { pending[.rest] = nil }
        if status.resting {
            pending[.correction] = nil
            pending[.affirmation] = nil
            pending[.count] = nil
        }
        if !status.ready {
            for kind in [PiSquatCue.Kind.correction, .affirmation, .count] { pending[kind] = nil }
        }
        if let stage = status.workout?.stage, ["stopped", "refused", "complete"].contains(stage) {
            pending.removeAll()
        }
        if !counts { pending[.count] = nil }
        for cue in status.events.sorted(by: { $0.id < $1.id }) where cue.id > newestID {
            newestID = cue.id
            let compatible: Bool
            switch cue.kind {
            case .setup, .quality, .completion: compatible = true
            case .rest: compatible = status.resting
            case .correction, .affirmation, .count: compatible = status.ready && !status.resting
            }
            if compatible && (cue.kind != .count || counts) {
                pending[cue.kind] = Pending(cue: cue, expires: now + (cue.kind == .count ? 1 : 3))
            }
        }
        return active?.kind == .rest && !status.resting
    }

    mutating func next(at now: TimeInterval, counts: Bool) -> PiSquatCue? {
        guard active == nil else { return nil }
        pending = pending.filter { $0.value.expires >= now && (counts || $0.key != .count) }
        guard let best = pending.max(by: { $0.key.priority < $1.key.priority }) else { return nil }
        active = best.value.cue
        pending[best.key] = nil
        return active
    }

    mutating func finish() { active = nil }

    mutating func clear() {
        pending.removeAll()
        active = nil
    }
}

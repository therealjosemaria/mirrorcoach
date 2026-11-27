import Foundation

@main struct PiSquatWireSmoke {
    static func check(_ pass: Bool, _ message: String) throws {
        if !pass { throw Failure(message: message) }
    }

    struct Failure: Error { let message: String }

    static func main() async throws {
        let environment = ProcessInfo.processInfo.environment
        guard let value = environment["MIRROR_PT_TEST_URL"], let url = URL(string: value),
              let token = environment["MIRROR_PT_TEST_TOKEN"] else { throw Failure(message: "Missing loopback fixture") }
        let api = try PiSquatClient(url: url, token: token)
        try await api.checkInert()
        do {
            try await PiSquatClient(url: url, token: String(repeating: "x", count: 32)).checkInert()
            throw Failure(message: "Wrong token was accepted")
        } catch PiSquatClient.Failure.rejected(401) {}

        let preview = UUID()
        var readiness = PiSquatReadiness()
        readiness.preview(preview)
        let opened = try await api.control(.preview, generation: preview)
        try check(!opened.ready && !readiness.fresh(0), "Preview alone enabled readiness")
        do {
            _ = try await api.control(.begin, generation: preview)
            throw Failure(message: "Begin worked without frames")
        } catch PiSquatClient.Failure.rejected(400) {}

        for sequence in 1...3 {
            let time = Double(sequence) / 12
            let reply = try await api.frame(PiSquatFrame(generation: preview, sequence: sequence, seconds: time,
                                                       angle: 179, framed: true))
            try check(readiness.frame(reply, sequence: sequence, capturedAt: time, now: time), "Frame not acknowledged")
            try check(readiness.fresh(time) == (sequence == 3), "Readiness threshold differed from Pi")
        }
        try check(!readiness.fresh(0.501), "Stale frames left Begin enabled")
        let begun = try await api.control(.begin, generation: preview)
        try check(begun.started && begun.currentReps == 0, "Begin did not start the session")
        let stale = try await api.frame(PiSquatFrame(generation: preview, sequence: 4, seconds: 0.3333333,
                                                   angle: 179, framed: true, cue: "widen_stance"))
        try check(!readiness.frame(stale, sequence: 3, capturedAt: 0.3, now: 0.3), "Mismatched response admitted")
        try check(stale.events.first?.kind == .correction, "Pi correction did not decode")
        try check(readiness.frame(stale, sequence: 4, capturedAt: 0.3, now: 1.0) && !readiness.fresh(1.0),
                  "Late network acknowledgement reopened readiness")

        func state(resting: Bool, events: [PiSquatCue]) -> PiSquatStatus {
            PiSquatStatus(generation: preview, sequence: 5, ready: true, started: true, resting: resting,
                          currentReps: 0, completedSets: [8], candidatePause: false, events: events)
        }
        var speech = PiSquatSpeechQueue()
        let count = PiSquatCue(id: 1, kind: .count, text: "8")
        let praise = PiSquatCue(id: 2, kind: .affirmation, text: "Good stance.")
        let correction = PiSquatCue(id: 3, kind: .correction, text: "Move your feet a little farther apart.")
        let rest = PiSquatCue(id: 4, kind: .rest, text: "Take about 30 seconds.")
        _ = speech.update(state(resting: false, events: [count, praise, correction]), at: 2, counts: true)
        try check(speech.next(at: 2, counts: true) == correction, "Correction did not lead")
        try check(speech.next(at: 2, counts: true) == nil, "Started overlapping cues")
        speech.finish()
        try check(speech.next(at: 2, counts: true) == praise, "Affirmation did not precede count")
        speech.finish()
        try check(speech.next(at: 2, counts: false) == nil, "Disabled count was spoken")
        _ = speech.update(state(resting: true, events: [rest]), at: 2, counts: false)
        try check(speech.next(at: 2, counts: false) == rest, "Confirmed rest did not speak")
        try check(speech.update(state(resting: false, events: []), at: 2.1, counts: false), "Restart did not cancel rest")
        speech.finish()
        try check(speech.next(at: 2.1, counts: false) == nil, "Stale rest remained pending")
        _ = try await api.control(.end, generation: preview)
        try await exercise(api, withGap: false)
        try await exercise(api, withGap: true)
        try await guided(api)
        print("PASS: inert native client, readiness/Begin, uninterrupted and interrupted 8 + 5, guided consent, cue priority and cancellation")
    }

    static func guided(_ api: PiSquatClient) async throws {
        let generation = UUID()
        let preview = try await api.control(.preview, generation: generation)
        try check(preview.workout?.stage == "initialized" && preview.workout?.checks.values.allSatisfy { $0.state == "unknown" } == true,
                  "Unmeasured checks were shown as known")
        _ = try await api.control(.squatting, generation: generation)
        _ = try await api.phoneChecks(["audio": .init(state: "green", reason: "Injected test output")], generation: generation)
        let evidence: [String: PiSquatClient.PhoneCheck] = Dictionary(uniqueKeysWithValues:
            ["body", "center", "landmarks", "blur", "light"].map { ($0, .init(state: "green", reason: "Fixture")) })
        var status = preview
        for sequence in 1...4 {
            status = try await api.frame(PiSquatFrame(generation: generation, sequence: sequence,
                                                      seconds: Double(sequence) / 12, angle: 179, framed: true,
                                                      quality: evidence))
        }
        try check(status.workout?.stage == "waiting_consent" && status.workout?.sets == 4 && status.workout?.reps == 6,
                  "Default proposal differs")
        let revised = try await api.reply("two sets of five", revision: 1, generation: generation)
        try check(!revised.started && revised.workout?.revision == 2, "A counteroffer accepted itself")
        let stale = try await api.reply("yes", revision: 1, generation: generation)
        try check(!stale.started, "Stale consent crossed proposals")
        let prompted = try await api.control(.prompt, generation: generation)
        let prompt = prompted.workout?.promptId
        try check(prompt != nil, "Voice prompt missing its ID")
        let partial = try await api.reply("yes", revision: 2, generation: generation, source: "on_device", final: false,
                                          promptId: prompt, intent: .init(kind: .confirm))
        try check(!partial.started, "Partial speech started a workout")
        let denied = try await api.reply("Yes, wait, not yet", revision: 2, generation: generation)
        try check(!denied.started, "Ambiguous reply starting workout")
        let superseded = try await api.reply("yes", revision: 2, generation: generation, source: "on_device",
                                             promptId: prompt, intent: .init(kind: .confirm))
        try check(!superseded.started, "Typed override preserved an open voice prompt")
        let freshPrompt = try await api.control(.prompt, generation: generation).workout?.promptId
        let agreed = try await api.reply("Yes, two sets of five.", revision: 2, generation: generation,
                                         source: "on_device", promptId: freshPrompt, intent: .init(kind: .confirm))
        try check(agreed.started && agreed.workout?.sets == 2 && agreed.workout?.reps == 5,
                  "Explicit revised agreement failed")
        _ = try await api.control(.end, generation: generation)
    }

    static func exercise(_ api: PiSquatClient, withGap: Bool) async throws {
        let generation = UUID()
        var seconds = 0.0
        var sequence = 0
        var status = try await api.control(.preview, generation: generation)
        var restMessages = 0

        func frames(_ angle: Double?, _ length: Int, visible: Bool = true, rest: Bool = false) async throws {
            for _ in 0..<length {
                seconds += 1.0 / 12.0
                sequence += 1
                status = try await api.frame(PiSquatFrame(generation: generation, sequence: sequence, seconds: seconds,
                                                          angle: angle, framed: visible, restConfirmed: rest))
                restMessages += status.events.filter { $0.kind == .rest }.count
            }
        }

        func rep() async throws {
            try await frames(179, 8)
            try await frames(65, 17)
            try await frames(179, 12)
        }

        try await frames(179, 3)
        status = try await api.control(.begin, generation: generation)
        for _ in 0..<6 { try await rep() }
        try await frames(179, 36)
        try check(status.candidatePause && status.currentReps == 6 && status.completedSets.isEmpty,
                  "Upright pause ended a set")
        if withGap {
            seconds += 1.25
            try await frames(nil, 5, visible: false)
            try check(!status.ready && status.currentReps == 6 && status.completedSets.isEmpty,
                      "Video loss changed the open set")
        }
        try await rep()
        try await rep()
        try check(status.currentReps == 8, "Resumed first set had the wrong count")
        try await frames(179, 6, rest: true)
        try check(status.resting && status.completedSets == [8] && restMessages == 1, "Rest was not offered once")
        for _ in 0..<5 { try await rep() }
        try check(!status.resting && status.currentReps == 5, "Fresh descent failed to start a different-length set")
        status = try await api.control(.finish, generation: generation)
        try check(status.completedSets == [8, 5], "Final history did not contain 8 and 5")
        _ = try await api.control(.end, generation: generation)
    }
}

import Foundation

@main struct SplitSquatRelaySmoke {
    static func main() async throws {
        let env = ProcessInfo.processInfo.environment
        if CommandLine.arguments.contains("--private-probe") {
            let endpoint = URL(string: env["MIRROR_PT_TEST_URL"]!)!
            let token = env["MIRROR_PT_TEST_TOKEN"]!
            let client = try PiSquatClient(privateRelayURL: endpoint, token: token)
            for invalid in ["http://pi.example.ts.net", "https://localhost", "https://pi.example.ts.net.evil.org",
                            "https://user@pi.example.ts.net", "https://pi.example.ts.net/run",
                            "https://pi.example.ts.net?token=no", "https://pi.example.ts.net#run"] {
                do {
                    _ = try PiSquatClient(privateRelayURL: URL(string: invalid)!, token: token)
                    preconditionFailure("Unexpected accepted relay URL")
                } catch PiSquatClient.Failure.configuration {}
            }
            try await client.checkInert()
            print("PASS Swift: exact Pi HTTPS nonce and rejected invalid endpoint configurations")
            return
        }
        let client = try PiSquatClient(url: URL(string: env["MIRROR_PT_TEST_URL"]!)!, token: env["MIRROR_PT_TEST_TOKEN"]!)
        let generation = UUID(uuidString: env["MIRROR_PT_TEST_GENERATION"]!)!
        let session = try await client.registerRelay(generation: generation)
        let cue = session.workout!.pendingPlayback!
        precondition(cue.purpose == "offer" && session.workout?.acceptedPlan == nil && session.workout?.promptId == nil)
        precondition(!session.started)

        let jpeg = try Data(contentsOf: URL(fileURLWithPath: env["MIRROR_PT_TEST_IMAGE"]!))
        let frame = try await client.relayJPEG(jpeg, generation: generation, sequence: 0, sourceTime: 0)
        precondition(frame.sequence == 0 && !frame.started)
        let route = try await client.reportRelayAudio(available: true, generation: generation)
        precondition(route.workout?.checks["audio"]?.state == "green")
        let result = try await client.acknowledgeRelayPlayback(cue, epoch: session.workout!.voiceEpoch!, generation: generation)
        precondition(!result.started && result.workout?.promptId != nil && result.workout?.pendingPlayback == nil)
        print("PASS Swift: existing native client sent a JPEG and acknowledged the Pi's exact offer cue")
    }
}

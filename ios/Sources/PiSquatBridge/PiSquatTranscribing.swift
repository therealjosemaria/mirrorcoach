import Foundation

public struct PiSquatTranscript: Sendable {
    public let text: String
    public let confidence: Float

    public init(text: String, confidence: Float) {
        self.text = text
        self.confidence = confidence
    }
}

public protocol PiSquatTranscribing: Sendable {
    func transcribe(_ file: URL) async throws -> PiSquatTranscript
}

#if os(iOS)
import AVFoundation
import Speech

/// Reads a consented fixture file locally. It never opens a recording device or requests permission.
public struct PiSquatOnDeviceFileSpeech: PiSquatTranscribing {
    private enum Failure: Error { case unavailable, invalidDuration, unclear, timedOut }

    public init() {}

    public func transcribe(_ file: URL) async throws -> PiSquatTranscript {
        guard file.isFileURL, SFSpeechRecognizer.authorizationStatus() == .authorized,
              let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "en-US")),
              recognizer.isAvailable, recognizer.supportsOnDeviceRecognition else { throw Failure.unavailable }
        let audio = try AVAudioFile(forReading: file)
        let duration = Double(audio.length) / audio.fileFormat.sampleRate
        guard duration.isFinite, duration > 0, duration <= 5 else { throw Failure.invalidDuration }
        let request = SFSpeechURLRecognitionRequest(url: file)
        request.requiresOnDeviceRecognition = true
        request.shouldReportPartialResults = false
        return try await withCheckedThrowingContinuation { continuation in
            let job = Job(continuation)
            job.retain(recognizer.recognitionTask(with: request) { result, error in
                if let error { job.finish(.failure(error)); return }
                guard let result, result.isFinal else { return }
                let text = result.bestTranscription.formattedString
                guard let confidence = result.bestTranscription.segments.map(\.confidence).min(),
                      !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                    job.finish(.failure(Failure.unclear))
                    return
                }
                job.finish(.success(PiSquatTranscript(text: text, confidence: confidence)))
            })
            DispatchQueue.global().asyncAfter(deadline: .now() + 5) { job.finish(.failure(Failure.timedOut)) }
        }
    }

    private final class Job: @unchecked Sendable {
        private let lock = NSLock()
        private var continuation: CheckedContinuation<PiSquatTranscript, Error>?
        private var task: SFSpeechRecognitionTask?

        init(_ continuation: CheckedContinuation<PiSquatTranscript, Error>) {
            self.continuation = continuation
        }

        func retain(_ task: SFSpeechRecognitionTask) {
            lock.lock()
            let active = continuation != nil
            if active { self.task = task }
            lock.unlock()
            if !active { task.cancel() }
        }

        func finish(_ result: Result<PiSquatTranscript, Error>) {
            lock.lock()
            let completion = continuation
            let recognition = task
            continuation = nil
            task = nil
            lock.unlock()
            completion?.resume(with: result)
            recognition?.cancel()
        }
    }
}
#endif

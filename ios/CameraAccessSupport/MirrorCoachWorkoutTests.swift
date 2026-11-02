@testable import CameraAccess
import XCTest
import CoreGraphics
import ImageIO

final class MirrorCoachWorkoutTests: XCTestCase {
    func testBlankImageCannotCreateTrustedJoints() throws {
        let context = try XCTUnwrap(CGContext(data: nil, width: 64, height: 64,
            bitsPerComponent: 8, bytesPerRow: 256, space: CGColorSpaceCreateDeviceRGB(),
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
        context.setFillColor(CGColor(gray: 1, alpha: 1))
        context.fill(CGRect(x: 0, y: 0, width: 64, height: 64))
        let image = try XCTUnwrap(context.makeImage())
        let pose: ExtractedPose
        do {
            pose = try MirrorCoachBridge.extract(image, orientation: .up, arm: .right)
        } catch {
            #if targetEnvironment(simulator)
            let failure = error as NSError
            if failure.domain == "com.apple.Vision", failure.code == 9 {
                throw XCTSkip("This simulator cannot initialise Apple's body-pose request; run this check on a physical iPhone.")
            }
            #endif
            throw error
        }
        XCTAssertEqual(pose.points.count, 4)
        XCTAssertTrue(pose.points.values.allSatisfy { $0.confidence == 0 })
        XCTAssertTrue(pose.diagnostic.contains("Detected bodies: 0"))
    }

    @MainActor
    func testCompletionStopsSubmissionWithoutDroppingCount() throws {
        let coach = MirrorCoachWorkout()
        coach.active = true
        let result = try JSONDecoder().decode(CoachResult.self, from:
            Data(#"{"status":"complete","phase":"setup","reps":5,"target":5}"#.utf8))
        coach.receive(result)
        XCTAssertFalse(coach.active)
        XCTAssertEqual(coach.reps, 5)
    }

    func testFrameClockRejectsReplaysAndInvalidTimes() {
        var clock = MirrorCoachFrameClock()
        XCTAssertFalse(clock.accept(.nan))
        XCTAssertFalse(clock.accept(.infinity))
        XCTAssertTrue(clock.accept(10))
        XCTAssertFalse(clock.accept(10))
        XCTAssertFalse(clock.accept(9))
        XCTAssertTrue(clock.accept(10.04))
    }

    func testCountOnlyCueSuppressesExperimentalCorrections() throws {
        func result(_ reps: Int, _ status: String) throws -> CoachResult {
            let data = try JSONSerialization.data(withJSONObject: ["status": status,
                "phase": "lowering", "reps": reps, "target": 5,
                "cue": "Keep your upper arm close to your torso."])
            return try JSONDecoder().decode(CoachResult.self, from: data)
        }
        XCTAssertNil(MirrorCoachBridge.spokenCue(try result(0, "tracking"), countsOnly: true, previousReps: 0))
        XCTAssertEqual(MirrorCoachBridge.spokenCue(try result(1, "tracking"), countsOnly: true, previousReps: 0), "1.")
        XCTAssertNil(MirrorCoachBridge.spokenCue(try result(1, "tracking"), countsOnly: true, previousReps: 1))
        XCTAssertEqual(MirrorCoachBridge.spokenCue(try result(5, "complete"), countsOnly: true, previousReps: 4), "5. Set complete.")
    }
}

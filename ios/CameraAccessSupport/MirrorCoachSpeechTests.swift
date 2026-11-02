@testable import CameraAccess
import XCTest

final class MirrorCoachSpeechTests: XCTestCase {
    func testOnlySelectedBluetoothOutputIsPermitted() {
        let glasses = MirrorCoachOutputPolicy.Output(uid: "glasses", isBluetooth: true)
        let phone = MirrorCoachOutputPolicy.Output(uid: "phone", isBluetooth: false)
        XCTAssertTrue(MirrorCoachOutputPolicy.permits(expectedUID: "glasses", outputs: [glasses]))
        XCTAssertFalse(MirrorCoachOutputPolicy.permits(expectedUID: nil, outputs: [glasses]))
        XCTAssertFalse(MirrorCoachOutputPolicy.permits(expectedUID: "", outputs: [glasses]))
        XCTAssertFalse(MirrorCoachOutputPolicy.permits(expectedUID: "other-glasses", outputs: [glasses]))
        XCTAssertFalse(MirrorCoachOutputPolicy.permits(expectedUID: "phone", outputs: [phone]))
        XCTAssertFalse(MirrorCoachOutputPolicy.permits(expectedUID: "glasses", outputs: []))
        XCTAssertFalse(MirrorCoachOutputPolicy.permits(expectedUID: "glasses", outputs: [glasses, phone]))
    }
}

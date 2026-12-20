import XCTest
@testable import CourseraOffline

/// Conflict-resolution tests for phone ↔ NAS progress sync.
/// Policy: completion is preserved; newer updated_at wins; ties go to the larger
/// position. Port of android ProgressReconcilerTest.kt.
final class ProgressReconcilerTests: XCTestCase {

    private func state(_ completed: Bool, _ position: Double, _ updated: Int64?) ->
        ProgressReconciler.PlaybackState {
        ProgressReconciler.PlaybackState(completed: completed, positionSeconds: position,
                                         updatedAtMs: updated)
    }

    func testNoServerStatePushesLocal() {
        let local = state(true, 60.0, 100)
        let result = ProgressReconciler.reconcile(local: local, server: nil)
        XCTAssertTrue(result.pushLocal)
        XCTAssertEqual(result.finalLocal, local)
    }

    func testLocalCompletionIsPushedEvenWhenServerIsStaleAndUnfinished() {
        let result = ProgressReconciler.reconcile(
            local: state(true, 120.0, 2000), server: state(false, 30.0, 1000))
        XCTAssertTrue(result.pushLocal)
        XCTAssertTrue(result.finalLocal.completed)
        XCTAssertEqual(result.finalLocal.positionSeconds, 120.0, accuracy: 0.01)
    }

    func testServerCompletionIsPreservedWithoutPushing() {
        let result = ProgressReconciler.reconcile(
            local: state(false, 40.0, 900), server: state(true, 200.0, 500))
        XCTAssertFalse(result.pushLocal)
        XCTAssertTrue(result.finalLocal.completed)
        XCTAssertEqual(result.finalLocal.positionSeconds, 200.0, accuracy: 0.01)
    }

    func testNewerServerProgressWinsWhenBothInProgress() {
        let result = ProgressReconciler.reconcile(
            local: state(false, 10.0, 1000), server: state(false, 80.0, 5000))
        XCTAssertFalse(result.pushLocal)
        XCTAssertEqual(result.finalLocal.positionSeconds, 80.0, accuracy: 0.01)
    }

    func testNewerLocalProgressWinsAndIsPushed() {
        let result = ProgressReconciler.reconcile(
            local: state(false, 95.0, 9000), server: state(false, 30.0, 2000))
        XCTAssertTrue(result.pushLocal)
        XCTAssertEqual(result.finalLocal.positionSeconds, 95.0, accuracy: 0.01)
    }

    func testTimestampTieGoesToTheLargerPosition() {
        let result = ProgressReconciler.reconcile(
            local: state(false, 42.0, 1000), server: state(false, 17.0, 1000))
        XCTAssertTrue(result.pushLocal)
        XCTAssertEqual(result.finalLocal.positionSeconds, 42.0, accuracy: 0.01)
    }

    func testCompletionSurvivesRegardlessOfTimestamps() {
        // Phone completed long ago; desktop just started playing again.
        let result = ProgressReconciler.reconcile(
            local: state(true, 500.0, 100), server: state(false, 10.0, 99999))
        XCTAssertTrue(result.pushLocal)
        XCTAssertTrue(result.finalLocal.completed)
    }

    func testMissingTimestampsFallBackToPositionComparison() {
        let result = ProgressReconciler.reconcile(
            local: state(false, 5.0, nil), server: state(false, 70.0, nil))
        XCTAssertFalse(result.pushLocal)
        XCTAssertEqual(result.finalLocal.positionSeconds, 70.0, accuracy: 0.01)
    }
}

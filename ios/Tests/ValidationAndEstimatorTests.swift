import XCTest
@testable import CourseraOffline

/// Security guardrails for the user-editable server URL.
/// Port of android ServerUrlValidationTest.kt.
final class ServerUrlValidationTests: XCTestCase {

    func testPrivateLanAddressesAreAcceptedOverHttp() {
        XCTAssertTrue(ServerUrlValidation.isValid("http://10.86.12.88:8484"))
        XCTAssertTrue(ServerUrlValidation.isValid("http://192.168.1.50:8484"))
        XCTAssertTrue(ServerUrlValidation.isValid("http://172.16.5.4"))
        XCTAssertTrue(ServerUrlValidation.isValid("http://127.0.0.1:8484"))
        XCTAssertTrue(ServerUrlValidation.isValid("http://nas.local:8484"))
    }

    func testPublicHostsMustUseHttps() {
        XCTAssertFalse(ServerUrlValidation.isValid("http://my-nas.example.com:8484"))
        XCTAssertFalse(ServerUrlValidation.isValid("http://203.0.113.7:8484"))
        XCTAssertTrue(ServerUrlValidation.isValid("https://my-nas.example.com"))
    }

    func testCredentialsInTheUrlAreRejected() {
        XCTAssertFalse(ServerUrlValidation.isValid("http://user:pass@10.86.12.88:8484"))
    }

    func testGarbageUrlsAreRejected() {
        XCTAssertFalse(ServerUrlValidation.isValid("not a url"))
        XCTAssertFalse(ServerUrlValidation.isValid("ftp://10.86.12.88"))
        XCTAssertFalse(ServerUrlValidation.isValid(""))
    }
}

/// Port of android DownloadLanesTest.kt.
final class DownloadLanesTests: XCTestCase {

    func testUnmeteredWifiAlwaysRunsFullSpeed() {
        XCTAssertTrue(DownloadLanes.fullSpeed(serverUrl: "http://dgnas.pcguard.com:8484",
                                              unmeteredNetwork: true))
        XCTAssertTrue(DownloadLanes.fullSpeed(serverUrl: "https://example.org",
                                              unmeteredNetwork: true))
    }

    func testPrivateServerHostImpliesLanEvenOnMeteredNetwork() {
        XCTAssertTrue(DownloadLanes.fullSpeed(serverUrl: "http://10.86.12.88:8484",
                                              unmeteredNetwork: false))
        XCTAssertTrue(DownloadLanes.fullSpeed(serverUrl: "http://192.168.1.50:8000",
                                              unmeteredNetwork: false))
        XCTAssertTrue(DownloadLanes.fullSpeed(serverUrl: "http://172.20.3.4",
                                              unmeteredNetwork: false))
        XCTAssertTrue(DownloadLanes.fullSpeed(serverUrl: "http://nas.local:8484",
                                              unmeteredNetwork: false))
    }

    func testPublicHostOnMeteredNetworkKeepsTheConcurrencySetting() {
        XCTAssertFalse(DownloadLanes.fullSpeed(serverUrl: "https://dgnas.pcguard.com:8484",
                                               unmeteredNetwork: false))
        XCTAssertFalse(DownloadLanes.fullSpeed(serverUrl: "https://example.org",
                                               unmeteredNetwork: false))
    }

    func testMalformedUrlsNeverEnableFullSpeedOnMeteredNetworks() {
        XCTAssertFalse(DownloadLanes.fullSpeed(serverUrl: "not a url", unmeteredNetwork: false))
        XCTAssertFalse(DownloadLanes.fullSpeed(serverUrl: "", unmeteredNetwork: false))
    }

    func testPrivateHostParsingMirrorsTheServerUrlRules() {
        XCTAssertTrue(DownloadLanes.isPrivateHost(in: "http://127.0.0.1:8000"))
        XCTAssertFalse(DownloadLanes.isPrivateHost(in: "http://11.0.0.1"))
        XCTAssertFalse(DownloadLanes.isPrivateHost(in: "http://10.0.0"))
    }
}

/// Port of android SelectionEstimatorTest.kt.
final class SelectionEstimatorTests: XCTestCase {

    private func resource(_ id: Int, _ lessonId: Int, _ kind: String,
                          available: Bool = true) -> ResourceEntity {
        ResourceEntity(
            resourceId: id, lessonId: lessonId, courseId: 1, kind: kind, name: "r\(id)",
            language: "en", mime: "video/mp4", available: available,
            remotePath: "/api/library/resources/\(id)/file")
    }

    private var catalog: [Int: [ResourceEntity]] {
        [
            101: [resource(1, 101, "video"), resource(2, 101, "subtitle"),
                  resource(3, 101, "reading"), resource(9, 101, "reading", available: false)],
            102: [resource(4, 102, "video")],
            103: [resource(5, 103, "audio")],
        ]
    }

    func testVideoOnlySelectionPicksOnlyAvailableVideos() {
        let result = SelectionEstimator.select(resourcesByLesson: catalog,
                                               selectedLessonIds: [101, 102], videoOnly: true)
        XCTAssertEqual(result.resources.map(\.resourceId), [1, 4])
        XCTAssertEqual(result.fileCount, 2)
    }

    func testFullSelectionIncludesSubtitlesReadingsAndNarration() {
        let result = SelectionEstimator.select(resourcesByLesson: catalog,
                                               selectedLessonIds: [101, 103], videoOnly: false)
        XCTAssertEqual(result.resources.map(\.resourceId), [1, 2, 3, 5])
    }

    func testUnavailableResourcesAreNeverSelected() {
        let result = SelectionEstimator.select(resourcesByLesson: catalog,
                                               selectedLessonIds: [101], videoOnly: false)
        XCTAssertFalse(result.resources.contains { !$0.available })
    }

    func testUnselectedLessonsContributeNothing() {
        let result = SelectionEstimator.select(resourcesByLesson: catalog,
                                               selectedLessonIds: [102], videoOnly: false)
        XCTAssertEqual(result.resources.map(\.resourceId), [4])
    }

    func testByteEstimateIsIncompleteBecauseTheApiExposesNoSizes() {
        let result = SelectionEstimator.select(resourcesByLesson: catalog,
                                               selectedLessonIds: [101], videoOnly: true)
        XCTAssertNil(result.estimatedBytes)
        XCTAssertFalse(result.sizeEstimateKnown)
    }

    func testEmptySelectionYieldsEmptyResult() {
        let result = SelectionEstimator.select(resourcesByLesson: catalog,
                                               selectedLessonIds: [], videoOnly: false)
        XCTAssertTrue(result.resources.isEmpty)
        XCTAssertEqual(result.fileCount, 0)
    }
}

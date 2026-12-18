import XCTest
@testable import CourseraOffline

/// Subtitle parsing tests: WebVTT (server-converted) and SubRip/SRT (raw archive).
final class SubtitleParserTests: XCTestCase {

    func testParsesWebVttWithHeaderAndCueSettings() {
        let vtt = """
        WEBVTT

        1
        00:00:01.000 --> 00:00:03.500 position:50% align:center
        Hello <b>world</b>

        2
        00:00:04.000 --> 00:00:06.000
        Second cue
        """
        let cues = SubtitleParser.parse(vtt)
        XCTAssertEqual(cues.count, 2)
        XCTAssertEqual(cues.first?.startSeconds ?? -1, 1.0, accuracy: 0.001)
        XCTAssertEqual(cues.first?.endSeconds ?? -1, 3.5, accuracy: 0.001)
        XCTAssertEqual(cues.first?.text, "Hello world") // inline tags stripped
        XCTAssertEqual(cues.last?.text, "Second cue")
    }

    func testParsesSrtWithCommaMilliseconds() {
        let srt = """
        1
        00:00:01,000 --> 00:00:03,500
        Hallo Welt – Ünïcödé ✓

        2
        00:00:04,000 --> 00:00:06,000
        Zweite Zeile
        """
        let cues = SubtitleParser.parse(srt)
        XCTAssertEqual(cues.count, 2)
        XCTAssertEqual(cues.first?.startSeconds ?? -1, 1.0, accuracy: 0.001)
        XCTAssertEqual(cues.first?.text, "Hallo Welt – Ünïcödé ✓")
    }

    func testHandlesUtf8Bom() {
        let vtt = "\u{FEFF}WEBVTT\n\n00:00:01.000 --> 00:00:02.000\nBOM cue\n"
        let data = Data(vtt.utf8)
        let cues = SubtitleParser.parse(data: data)
        XCTAssertEqual(cues.count, 1)
        XCTAssertEqual(cues[0].text, "BOM cue")
    }

    func testMultiLineCueTextIsPreserved() {
        let srt = "1\n00:00:00,000 --> 00:00:02,000\nline one\nline two\n"
        let cues = SubtitleParser.parse(srt)
        XCTAssertEqual(cues.first?.text, "line one\nline two")
    }

    func testCueLookup() {
        let cues = [
            SubtitleCue(startSeconds: 1, endSeconds: 3, text: "a"),
            SubtitleCue(startSeconds: 5, endSeconds: 7, text: "b"),
        ]
        XCTAssertEqual(SubtitleParser.cue(at: 2, in: cues)?.text, "a")
        XCTAssertEqual(SubtitleParser.cue(at: 6, in: cues)?.text, "b")
        XCTAssertNil(SubtitleParser.cue(at: 4, in: cues))
    }

    func testNonSubtitleContentYieldsNoCues() {
        XCTAssertTrue(SubtitleParser.parse("<html><body>not a subtitle</body></html>").isEmpty)
    }
}

/// SQLite store roundtrips and merge-preservation semantics (Room parity).
final class DatabaseTests: XCTestCase {

    private var db: Database!
    private var dao: CourseDao!
    private var files: FileLayout!

    override func setUpWithError() throws {
        let tmp = FileManager.default.temporaryDirectory
            .appendingPathComponent("db-test-\(UUID().uuidString).db")
        db = try Database(path: tmp.path)
        dao = CourseDao(db: db)
        files = FileLayout(documentsDirectory: tmp.deletingLastPathComponent())
    }

    private func course(_ id: Int) -> CourseEntity {
        CourseEntity(id: id, slug: "c\(id)", title: "Course \(id)", description: "",
                     kind: "course", collectionSlug: "", collectionTitle: "",
                     artworkUrl: nil, artworkFile: nil, moduleCount: 1, lessonCount: 2,
                     completedCount: 0, progressPercent: 0, lastLessonId: nil,
                     lastAccessed: nil, updatedAt: 0)
    }

    private func lesson(_ id: Int, _ courseId: Int, position: Int) -> LessonEntity {
        LessonEntity(lessonId: id, courseId: courseId, moduleTitle: "M", title: "L\(id)",
                     lessonType: "Lecture", position: position, duration: 600,
                     hasSubtitles: true)
    }

    private func resource(_ id: Int, _ lessonId: Int, _ courseId: Int,
                          kind: String = "video") -> ResourceEntity {
        ResourceEntity(resourceId: id, lessonId: lessonId, courseId: courseId, kind: kind,
                       name: "r\(id)", language: "en", mime: "video/mp4", available: true,
                       remotePath: "/api/library/resources/\(id)/file")
    }

    func testEntitiesRoundtrip() throws {
        try dao.upsertCourses([course(1)])
        try dao.upsertLessons([lesson(10, 1, position: 0)])
        var r = resource(100, 10, 1)
        r.state = .done
        r.localPath = "/tmp/x.mp4"
        r.bytesTotal = 12345
        r.bytesDownloaded = 12345
        r.etag = "\"abc\""
        r.lastModified = "Mon, 01 Jan 2026 00:00:00 GMT"
        try dao.upsertResources([r])

        let stored = try XCTUnwrap(dao.resource(100))
        XCTAssertEqual(stored.state, .done)
        XCTAssertEqual(stored.localPath, "/tmp/x.mp4")
        XCTAssertEqual(stored.bytesTotal, 12345)
        XCTAssertEqual(stored.etag, "\"abc\"")
        XCTAssertEqual(stored.lastModified, "Mon, 01 Jan 2026 00:00:00 GMT")
    }

    func testContinueWatchingOrderingAndFiltering() throws {
        try dao.upsertCourses([course(1)])
        var started = lesson(10, 1, position: 0)
        started.localPositionSeconds = 100
        started.localUpdatedAt = 500
        var finished = lesson(11, 1, position: 1)
        finished.localPositionSeconds = 400
        finished.localCompleted = true
        finished.localUpdatedAt = 900
        var untouched = lesson(12, 1, position: 2)
        untouched.localPositionSeconds = 0
        untouched.localUpdatedAt = 1000
        try dao.upsertLessons([started, finished, untouched])

        let rows = try dao.continueWatching()
        XCTAssertEqual(rows.map(\.lessonId), [10])
    }

    func testDownloadsQueueQueries() throws {
        try dao.upsertCourses([course(1)])
        try dao.upsertLessons([lesson(10, 1, position: 0)])
        var queued = resource(100, 10, 1)
        queued.state = .queued
        queued.queuedAt = 1
        var done = resource(101, 10, 1)
        done.state = .done
        done.updatedAt = 5
        var failed = resource(102, 10, 1)
        failed.state = .failed
        failed.queuedAt = 2
        try dao.upsertResources([queued, done, failed])

        XCTAssertEqual(try dao.downloads().map(\.resourceId), [100, 102])
        XCTAssertEqual(try dao.downloaded().map(\.resourceId), [101])
    }

    func testPendingProgressQueue() throws {
        let pendingDao = PendingProgressDao(db: db)
        try pendingDao.insert(PendingProgressEntity(lessonId: 10, completed: false,
                                                    positionSeconds: 12, localUpdatedAt: 1))
        try pendingDao.insert(PendingProgressEntity(lessonId: 11, completed: true,
                                                    positionSeconds: 0, localUpdatedAt: 2))
        let all = try pendingDao.all()
        XCTAssertEqual(all.count, 2)
        XCTAssertEqual(all.map(\.lessonId), [10, 11])

        try pendingDao.recordFailure(id: all[0].id, error: "offline")
        let after = try pendingDao.all()
        XCTAssertEqual(after[0].attempts, 1)
        XCTAssertEqual(after[0].lastError, "offline")

        try pendingDao.delete(ids: [all[0].id, all[1].id])
        XCTAssertEqual(try pendingDao.count(), 0)
    }

    func testTimestampParsing() {
        // 2026-12-19T10:00:00Z → epoch millis
        XCTAssertEqual(parseTimestamp("2026-12-19T10:00:00Z"), 1_797_674_400_000)
        XCTAssertNil(parseTimestamp(nil))
        XCTAssertNil(parseTimestamp("garbage"))
    }
}

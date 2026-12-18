import XCTest
@testable import CourseraOffline

/// Parity tests for the port of the web dashboard model. Port of android
/// CourseCardModelTest.kt.
final class CourseCardModelTests: XCTestCase {

    private func enrolled(_ slug: String) -> EnrolledCourseOut {
        EnrolledCourseOut(id: "x", slug: slug, title: slug)
    }

    private func summary(_ slug: String, id: Int = 1, completed: Int = 0,
                         lessons: Int = 10, progress: Double = 0.0) -> CourseSummaryOut {
        CourseSummaryOut(id: id, slug: slug, title: slug,
                         lessonCount: lessons, completedCount: completed,
                         progressPercent: progress)
    }

    private func job(_ id: Int, _ slug: String, _ status: String,
                     progress: Double = 0.0) -> DownloadJobOut {
        DownloadJobOut(id: id, slug: slug, url: "", status: status, progress: progress)
    }

    func testEnrolledCourseInLibraryIsInProgressWhenPartiallyCompleted() {
        let cards = CourseCardModel.buildCourseCards(
            enrolled: [enrolled("a")],
            courses: [summary("a", completed: 3, lessons: 10, progress: 30.0)],
            jobs: [])
        XCTAssertEqual(cards.enrolledCards.first?.state, .inProgress)
        XCTAssertEqual(cards.enrolledCards.map { stateLabel($0.state) }, ["Downloaded"])
    }

    func testEnrolledCourseFullyCompletedMapsToCompleted() {
        let cards = CourseCardModel.buildCourseCards(
            enrolled: [enrolled("a")],
            courses: [summary("a", completed: 10, lessons: 10, progress: 100.0)], jobs: [])
        XCTAssertEqual(cards.enrolledCards.first?.state, .completed)
    }

    func testEnrolledCourseWithActiveJobIsDownloading() {
        let cards = CourseCardModel.buildCourseCards(
            enrolled: [enrolled("a")], courses: [],
            jobs: [job(1, "a", "running", progress: 42.0), job(2, "a", "failed")])
        let card = cards.enrolledCards.first
        XCTAssertEqual(card?.state, .downloading)
        XCTAssertEqual(card?.downloadProgress ?? -1, 42.0, accuracy: 0.001)
    }

    func testJobStatesImportingCompletedFailedCancelledMapLikeTheWeb() {
        let expectations: [(String, CourseCardState)] = [
            ("importing", .preparing), ("completed", .preparing),
            ("failed", .failed), ("cancelled", .failed),
        ]
        for (status, expected) in expectations {
            let cards = CourseCardModel.buildCourseCards(
                enrolled: [enrolled("a")], courses: [], jobs: [job(1, "a", status)])
            XCTAssertEqual(cards.enrolledCards.first?.state, expected, status)
        }
    }

    func testEnrolledCourseWithoutLibraryOrJobIsAvailable() {
        let cards = CourseCardModel.buildCourseCards(enrolled: [enrolled("a")], courses: [], jobs: [])
        XCTAssertEqual(cards.enrolledCards.first?.state, .available)
    }

    func testLocalOnlyCardsExcludeEnrolledCourses() {
        let cards = CourseCardModel.buildCourseCards(
            enrolled: [enrolled("a")],
            courses: [summary("a", id: 1), summary("b", id: 2)], jobs: [])
        XCTAssertEqual(cards.enrolledCards.first?.localCourseId, 1)
        XCTAssertEqual(cards.localOnlyCards.map(\.slug), ["b"])
    }

    // ---- ProgramModel ---------------------------------------------------------

    private func roomCourse(id: Int, slug: String,
                            collectionSlug: String, collectionTitle: String) -> CourseEntity {
        CourseEntity(id: id, slug: slug, title: slug, description: "", kind: "course",
                     collectionSlug: collectionSlug, collectionTitle: collectionTitle,
                     artworkUrl: nil, artworkFile: nil, moduleCount: 1, lessonCount: 10,
                     completedCount: 0, progressPercent: 0.0, lastLessonId: nil,
                     lastAccessed: nil, updatedAt: 0)
    }

    func testLocalProgramsComeFromTheServerListWhenReachable() {
        let server = [ProgramOut(collectionSlug: "spec", title: "The Spec",
                                 courses: [summary("c1"), summary("c2")])]
        let groups = ProgramModel.localPrograms(server, [])
        XCTAssertEqual(groups.count, 1)
        XCTAssertEqual(groups.first?.title, "The Spec")
        XCTAssertEqual(groups.first?.courseCount, 2)
    }

    func testOfflineFallbackGroupsCachedCoursesByCollectionSlug() {
        let room = [
            roomCourse(id: 1, slug: "c1", collectionSlug: "spec", collectionTitle: "The Spec"),
            roomCourse(id: 2, slug: "c2", collectionSlug: "spec", collectionTitle: "The Spec"),
            roomCourse(id: 3, slug: "solo", collectionSlug: "", collectionTitle: ""),
        ]
        let groups = ProgramModel.localPrograms(nil, room)
        XCTAssertEqual(groups.count, 1)
        XCTAssertEqual(groups.first?.courses.count, 2)
        XCTAssertEqual(groups.first?.title, "The Spec")
        XCTAssertEqual(ProgramModel.memberCourseSlugs(groups), ["c1", "c2"])
    }

    func testOnlineProgramsFilterAndDedupeExactlyLikeTheWeb() {
        let enrolledPrograms = [
            EnrolledProgramOut(slug: "not-enrolled-entry", title: "Other Program",
                               courseCount: 3, courses: [enrolled("zzz")]),
            EnrolledProgramOut(slug: "spec-a", title: "The Spec",
                               courseCount: 5, courses: [enrolled("c1")]),
            EnrolledProgramOut(slug: "spec-a-dup", title: "the spec",
                               courseCount: 4, courses: [enrolled("c1")]),
        ]
        let result = ProgramModel.onlinePrograms(
            enrolledPrograms,
            ["spec-a"], ["in library program"], ["c1"])
        // spec-a is in localProgramSlugs → excluded; "Other Program" entry course
        // not enrolled → excluded. spec-a-dup survives: the slug-excluded spec-a
        // never enters the title-dedupe chain.
        XCTAssertEqual(result.map(\.slug), ["spec-a-dup"])
    }

    func testOnlineProgramKeptWhenEntryCourseIsEnrolledAndNotLocal() {
        let result = ProgramModel.onlinePrograms(
            [EnrolledProgramOut(slug: "spec-b", title: "Brand New Spec", courseCount: 4,
                                inLibraryCourses: 1, courses: [enrolled("c1")])],
            [], [], ["c1"])
        XCTAssertEqual(result.map(\.slug), ["spec-b"])
    }
}

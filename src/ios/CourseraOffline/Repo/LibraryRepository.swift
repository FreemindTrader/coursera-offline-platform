import Foundation

/// Keeps the SQLite catalog in sync with the NAS catalog. The NAS is the master;
/// the local store is the offline replica. Server progress never overwrites newer
/// local state.
///
/// Port of `android/.../data/repo/LibraryRepository.kt`.
final class LibraryRepository: @unchecked Sendable {
    private let api: CourseraAPI
    private let dao: CourseDao
    private let syncState: SyncStateDao
    private let files: FileLayout

    init(api: CourseraAPI, dao: CourseDao, syncState: SyncStateDao, files: FileLayout) {
        self.api = api
        self.dao = dao
        self.syncState = syncState
        self.files = files
    }

    struct CatalogRows {
        var courses: [CourseEntity]
        var lessons: [LessonEntity]
        var resources: [ResourceEntity]
    }

    /// Groups a NAS course detail into flat rows (ported `toEntities`).
    func toEntities(detail: CourseDetailOut, now: Int64) -> CatalogRows {
        let courses = [Self.toEntity(detail: detail, now: now)]
        var lessons: [LessonEntity] = []
        var resources: [ResourceEntity] = []
        for module in detail.modules {
            for lesson in module.lessons {
                lessons.append(LessonEntity(
                    lessonId: lesson.id,
                    courseId: detail.id,
                    moduleTitle: module.title,
                    title: lesson.title,
                    lessonType: lesson.lessonType,
                    position: lesson.position,
                    duration: lesson.duration,
                    hasSubtitles: lesson.hasSubtitles,
                    serverPositionSeconds: lesson.progress.positionSeconds,
                    serverCompleted: lesson.progress.completed,
                    serverUpdatedAt: parseTimestamp(lesson.progress.updatedAt),
                ))
                for resource in lesson.resources where resource.available {
                    resources.append(ResourceEntity(
                        resourceId: resource.id,
                        lessonId: lesson.id,
                        courseId: detail.id,
                        kind: resource.kind,
                        name: resource.name,
                        language: resource.language,
                        mime: resource.mime,
                        available: true,
                        remotePath: "/api/library/resources/\(resource.id)/file",
                        // A resource already downloaded on the phone keeps its state.
                        state: .remote,
                        updatedAt: now,
                    ))
                }
            }
        }
        return CatalogRows(courses: courses, lessons: lessons, resources: resources)
    }

    /// Refresh the whole catalog and merge it with local download state.
    @discardableResult
    func refreshCatalog() async throws -> Int {
        let list = try await api.courses(limit: 500)
        let now = Int64(Date().timeIntervalSince1970 * 1000)
        var updated = 0
        for summary in list.courses {
            do {
                let detail = try await api.course(summary.id)
                try mergeCourse(detail, now: now)
                updated += 1
            } catch {
                // One unreachable course must not abort the whole sync.
            }
        }
        try? syncState.put(key: SyncKeys.lastContentSync, value: now)
        return updated
    }

    /// Refresh one course and merge with local state.
    @discardableResult
    func refreshCourse(_ courseId: Int) async -> Bool {
        do {
            let detail = try await api.course(courseId)
            try mergeCourse(detail, now: Int64(Date().timeIntervalSince1970 * 1000))
            return true
        } catch {
            return false
        }
    }

    private func mergeCourse(_ detail: CourseDetailOut, now: Int64) throws {
        let rows = toEntities(detail: detail, now: now)
        // Preserve local download state: keep localPath/state for resources already
        // on the phone.
        let existingLessonIds = rows.lessons.map(\.lessonId)
        let existing = try dao.resourcesForLessons(existingLessonIds)
        let byId = Dictionary(uniqueKeysWithValues: existing.map { ($0.resourceId, $0) })
        let merged = rows.resources.map { resource -> ResourceEntity in
            if let prior = byId[resource.resourceId], prior.state != .remote {
                var copy = resource
                copy.state = prior.state
                copy.localPath = prior.localPath
                copy.bytesTotal = prior.bytesTotal
                copy.bytesDownloaded = prior.bytesDownloaded
                copy.etag = prior.etag
                copy.lastModified = prior.lastModified
                copy.queuedAt = prior.queuedAt
                copy.error = prior.error
                return copy
            }
            return resource
        }
        // Preserve local playback state on lessons.
        let priorLessons = Dictionary(uniqueKeysWithValues:
            (try dao.lessonsForCourse(detail.id)).map { ($0.lessonId, $0) })
        let mergedLessons = rows.lessons.map { lesson -> LessonEntity in
            if let prior = priorLessons[lesson.lessonId] {
                var copy = lesson
                copy.localPositionSeconds = prior.localPositionSeconds
                copy.localCompleted = prior.localCompleted
                copy.localUpdatedAt = prior.localUpdatedAt
                return copy
            }
            return lesson
        }
        try dao.upsertCourses(rows.courses)
        try dao.upsertLessons(mergedLessons)
        try dao.upsertResources(merged)
    }

    func markArtworkDownloaded(courseId: Int, file: URL) throws {
        if var course = try dao.course(courseId) {
            course.artworkFile = file.path
            try dao.upsertCourses([course])
        }
    }

    /// Queue every downloadable resource of the given courses for phone sync
    /// (used by "Sync all courses to phone" on a program). Returns the number
    /// of resources queued.
    @discardableResult
    func enqueueWholeCourses(_ courseIds: [Int], videoOnly: Bool,
                             queue: DownloadQueue) async throws -> Int {
        var queued = 0
        for courseId in courseIds {
            // Refresh first so freshly downloaded NAS courses appear without a
            // manual sync.
            await refreshCourse(courseId)
            let lessons = try dao.lessonsForCourse(courseId)
            if lessons.isEmpty { continue }
            let resources = try dao.resourcesForLessons(lessons.map(\.lessonId))
            let byLesson = Dictionary(grouping: resources, by: \.lessonId)
            let selection = SelectionEstimator.select(
                resourcesByLesson: byLesson,
                selectedLessonIds: Set(lessons.map(\.lessonId)),
                videoOnly: videoOnly)
            if !selection.resources.isEmpty {
                try queue.enqueue(selection.resources)
                queued += selection.resources.count
            }
        }
        return queued
    }

    // MARK: - Mapping

    static func toEntity(summary: CourseSummaryOut, now: Int64) -> CourseEntity {
        CourseEntity(
            id: summary.id,
            slug: summary.slug,
            title: summary.title,
            description: summary.description,
            kind: summary.kind,
            collectionSlug: summary.collectionSlug,
            collectionTitle: summary.collectionTitle,
            artworkUrl: summary.artworkUrl,
            artworkFile: nil,
            moduleCount: summary.moduleCount,
            lessonCount: summary.lessonCount,
            completedCount: summary.completedCount,
            progressPercent: summary.progressPercent,
            lastLessonId: summary.lastLessonId,
            lastAccessed: parseTimestamp(summary.lastAccessed),
            updatedAt: now,
        )
    }

    static func toEntity(detail: CourseDetailOut, now: Int64) -> CourseEntity {
        toEntity(summary: CourseSummaryOut(
            id: detail.id, slug: detail.slug, title: detail.title,
            description: detail.description, kind: detail.kind,
            collectionSlug: detail.collectionSlug, collectionTitle: detail.collectionTitle,
            artworkUrl: detail.artworkUrl, sourceUrl: detail.sourceUrl,
            moduleCount: detail.moduleCount, lessonCount: detail.lessonCount,
            groupCount: detail.groupCount, completedCount: detail.completedCount,
            progressPercent: detail.progressPercent, lastLessonId: detail.lastLessonId,
            lastAccessed: detail.lastAccessed), now: now)
    }
}

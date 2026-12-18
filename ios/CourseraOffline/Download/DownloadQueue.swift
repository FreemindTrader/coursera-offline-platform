import Foundation

/// Enqueues and observes the phone-side download queue (SQLite is the source of
/// truth). Port of `android/.../download/DownloadQueue.kt`.
final class DownloadQueue: @unchecked Sendable {
    private let db: Database
    private let files: FileLayout
    private let settings: SettingsStore

    init(db: Database, files: FileLayout, settings: SettingsStore) {
        self.db = db
        self.files = files
        self.settings = settings
    }

    private var dao: CourseDao { CourseDao(db: db) }

    func downloads() throws -> [ResourceEntity] { try dao.downloads() }
    func downloaded() throws -> [ResourceEntity] { try dao.downloaded() }

    /// Mark resources as queued (the engine picks them up on its next run).
    func enqueue(_ resources: [ResourceEntity]) throws {
        let now = Int64(Date().timeIntervalSince1970 * 1000)
        for var r in resources {
            r.state = .queued
            r.queuedAt = now
            r.error = nil
            r.updatedAt = now
            try dao.upsertResource(r)
        }
    }

    /// Re-queue resources (Retry).
    func requeue(_ resources: [ResourceEntity]) throws {
        let now = Int64(Date().timeIntervalSince1970 * 1000)
        for var r in resources {
            r.state = .queued
            r.error = nil
            r.queuedAt = now
            r.updatedAt = now
            try dao.upsertResource(r)
        }
    }

    func cancel(resourceId: Int) throws {
        guard var resource = try dao.resource(resourceId) else { return }
        let wasRunning = resource.state == .running
        resource.state = wasRunning ? .cancelled : .remote
        if wasRunning { resource.error = nil }
        resource.updatedAt = Int64(Date().timeIntervalSince1970 * 1000)
        try dao.upsertResource(resource)
        if let path = resource.localPath {
            try? FileManager.default.removeItem(atPath: path)
            try? FileManager.default.removeItem(atPath: path + ".part")
        }
        if !wasRunning {
            // Fully removed from queue (was not running): reset to remote.
            resource.state = .remote
            resource.localPath = nil
            try dao.upsertResource(resource)
        }
    }

    func deleteDownloaded(resourceId: Int) throws {
        guard var resource = try dao.resource(resourceId) else { return }
        if let path = resource.localPath {
            try? FileManager.default.removeItem(atPath: path)
        }
        resource.state = .remote
        resource.localPath = nil
        resource.bytesTotal = 0
        resource.bytesDownloaded = 0
        resource.etag = nil
        resource.lastModified = nil
        resource.error = nil
        resource.updatedAt = Int64(Date().timeIntervalSince1970 * 1000)
        try dao.upsertResource(resource)
    }

    func deleteCourseDownloads(_ courseId: Int) throws {
        let lessons = try dao.lessonsForCourse(courseId)
        let resources = try dao.resourcesForLessons(lessons.map(\.lessonId))
        for resource in resources {
            try deleteDownloaded(resourceId: resource.resourceId)
        }
        try dao.deleteLessonsForCourse(courseId)
        try dao.deleteResourcesForCourse(courseId)
        try dao.deleteCourse(courseId)
        try? FileManager.default.removeItem(at: files.courseDir(courseId))
    }

    func freeStorageBytes() -> Int64 {
        let url = try? files.root.url(for: .documentDirectory, in: .userDomainMask,
                                      appropriateFor: nil, create: false)
        let target = url ?? files.root
        let values = try? target.resourceValues(forKeys: [.volumeAvailableCapacityForImportantUsageKey])
        return values?.volumeAvailableCapacityForImportantUsage ?? 0
    }

    func hasEnoughSpace(_ requiredBytes: Int64) -> Bool {
        freeStorageBytes() > requiredBytes + Self.minFreeHeadroom
    }

    static let minFreeHeadroom: Int64 = 100 * 1024 * 1024 // keep 100 MB free
}

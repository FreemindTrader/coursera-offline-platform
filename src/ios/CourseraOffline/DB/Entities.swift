import Foundation

/// Download state of a single resource on the phone. Port of `ResourceState`.
enum ResourceState: String {
    case remote = "REMOTE" // exists on the NAS only
    case queued = "QUEUED"
    case running = "RUNNING"
    case done = "DONE"
    case failed = "FAILED"
    case cancelled = "CANCELLED"
}

/// Entities mirroring `android/.../data/db/Entities.kt` (Room, version 1).
struct CourseEntity: Equatable, Identifiable {
    var id: Int
    var slug: String
    var title: String
    var description: String
    var kind: String
    var collectionSlug: String
    var collectionTitle: String
    var artworkUrl: String?
    var artworkFile: String?
    var moduleCount: Int
    var lessonCount: Int
    var completedCount: Int
    var progressPercent: Double
    var lastLessonId: Int?
    var lastAccessed: Int64?
    var updatedAt: Int64
}

struct LessonEntity: Equatable, Identifiable {
    var lessonId: Int
    var courseId: Int
    var moduleTitle: String
    var title: String
    var lessonType: String
    var position: Int
    var duration: Double?
    var hasSubtitles: Bool
    /// Server-side progress as of the last sync.
    var serverPositionSeconds: Double = 0.0
    var serverCompleted: Bool = false
    var serverUpdatedAt: Int64?
    /// Local playback state (source of truth while offline).
    var localPositionSeconds: Double = 0.0
    var localCompleted: Bool = false
    var localUpdatedAt: Int64?

    var id: Int { lessonId }
}

struct ResourceEntity: Equatable, Identifiable {
    var resourceId: Int
    var lessonId: Int
    var courseId: Int
    var kind: String // video / audio / subtitle / reading / asset
    var name: String
    var language: String
    var mime: String
    var available: Bool
    /// URL path on the NAS, e.g. /api/library/resources/123/file
    var remotePath: String
    var state: ResourceState = .remote
    var localPath: String?
    var bytesTotal: Int64 = 0
    var bytesDownloaded: Int64 = 0
    var etag: String?
    var lastModified: String?
    var queuedAt: Int64?
    var workId: String?
    var error: String?
    var updatedAt: Int64 = 0

    var id: Int { resourceId }
}

struct PendingProgressEntity: Equatable, Identifiable {
    var id: Int64 = 0
    var lessonId: Int
    var completed: Bool
    var positionSeconds: Double
    var localUpdatedAt: Int64
    /// Server updated_at captured when this change was made; nil when offline.
    var baseServerUpdatedAt: Int64?
    var attempts: Int = 0
    var lastError: String?
}

enum SyncKeys {
    static let lastContentSync = "last_content_sync"
    static let lastProgressSync = "last_progress_sync"
}

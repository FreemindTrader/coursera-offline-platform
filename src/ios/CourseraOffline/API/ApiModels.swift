import Foundation

/// DTOs mirroring the verified backend contract (android/docs/API-CONTRACT.md).
/// Field names use CodingKeys matching the FastAPI JSON exactly.
struct HealthOut: Codable {
    var status: String
    var version: String
    var database: Bool
    var libraryRoot: String
    var libraryRootExists: Bool
    var courses: Int
    var lessons: Int

    enum CodingKeys: String, CodingKey {
        case status, version, database, courses, lessons
        case libraryRoot = "library_root"
        case libraryRootExists = "library_root_exists"
    }
}

struct ProgressOut: Codable, Equatable {
    var completed: Bool = false
    var positionSeconds: Double = 0.0
    var updatedAt: String?

    enum CodingKeys: String, CodingKey {
        case completed
        case positionSeconds = "position_seconds"
        case updatedAt = "updated_at"
    }
}

struct ResourceOut: Codable {
    var id: Int
    var kind: String
    var name: String = ""
    var language: String = ""
    var mime: String = ""
    var available: Bool
}

struct LessonOut: Codable {
    var id: Int
    var moduleId: Int
    var title: String
    var groupTitle: String = ""
    var lessonType: String
    var position: Int
    var duration: Double?
    var available: Bool
    var hasSubtitles: Bool = false
    var progress: ProgressOut = ProgressOut()
    var resources: [ResourceOut] = []

    enum CodingKeys: String, CodingKey {
        case id, title, position, duration, available, progress, resources
        case moduleId = "module_id"
        case groupTitle = "group_title"
        case lessonType = "lesson_type"
        case hasSubtitles = "has_subtitles"
    }
}

struct ModuleOut: Codable {
    var title: String
    var description: String = ""
    var position: Int = 0
    var lessons: [LessonOut] = []
}

struct CourseSummaryOut: Codable {
    var id: Int
    var slug: String
    var title: String
    var description: String = ""
    var kind: String = "course"
    var collectionSlug: String = ""
    var collectionTitle: String = ""
    var artworkUrl: String?
    var sourceUrl: String = ""
    var moduleCount: Int = 0
    var lessonCount: Int = 0
    var groupCount: Int = 0
    var completedCount: Int = 0
    var progressPercent: Double = 0.0
    var lastLessonId: Int?
    var lastAccessed: String?

    enum CodingKeys: String, CodingKey {
        case id, slug, title, description, kind, artworkUrl, sourceUrl
        case moduleCount, lessonCount, groupCount, completedCount
        case progressPercent, lastLessonId, lastAccessed
        case collectionSlug = "collection_slug"
        case collectionTitle = "collection_title"
    }
}

struct CourseDetailOut: Codable {
    var id: Int
    var slug: String
    var title: String
    var description: String = ""
    var kind: String = "course"
    var collectionSlug: String = ""
    var collectionTitle: String = ""
    var artworkUrl: String?
    var sourceUrl: String = ""
    var moduleCount: Int = 0
    var lessonCount: Int = 0
    var groupCount: Int = 0
    var completedCount: Int = 0
    var progressPercent: Double = 0.0
    var lastLessonId: Int?
    var lastAccessed: String?
    var modules: [ModuleOut] = []

    enum CodingKeys: String, CodingKey {
        case id, slug, title, description, kind, artworkUrl, sourceUrl, modules
        case moduleCount, lessonCount, groupCount, completedCount
        case progressPercent, lastLessonId, lastAccessed
        case collectionSlug = "collection_slug"
        case collectionTitle = "collection_title"
    }
}

struct CourseListOut: Codable {
    var courses: [CourseSummaryOut]
    var total: Int
}

struct ProgressUpdate: Codable {
    var completed: Bool?
    var positionSeconds: Double?

    enum CodingKeys: String, CodingKey {
        case completed
        case positionSeconds = "position_seconds"
    }
}

struct CourseProgressOut: Codable {
    var courseId: Int
    var completedCount: Int
    var lessonCount: Int
    var progressPercent: Double
    var lastLessonId: Int?
    var lastAccessed: String?

    enum CodingKeys: String, CodingKey {
        case completedCount, lessonCount, progressPercent, lastLessonId, lastAccessed
        case courseId = "course_id"
    }
}

// ---- My Courses (mirrors the web MyCoursesPage data layer) --------------------

struct AuthStatusOut: Codable {
    var cookiesPath: String = ""
    var cookiesExists: Bool = false
    var authenticated: Bool = false
    var userId: String?
    var error: String?
    var loginInProgress: Bool = false
    var validatedAt: String?
    var expiresAt: Int?

    enum CodingKeys: String, CodingKey {
        case authenticated, error, userId, expiresAt
        case cookiesPath = "cookies_path"
        case cookiesExists = "cookies_exists"
        case loginInProgress = "login_in_progress"
        case validatedAt = "validated_at"
    }
}

struct EnrolledCourseOut: Codable {
    var id: String
    var slug: String
    var title: String
    var description: String = ""
    var partnerName: String?
    var inLibrary: Bool = false

    enum CodingKeys: String, CodingKey {
        case id, slug, title, description, partnerName
        case inLibrary = "in_library"
    }
}

struct EnrolledProgramOut: Codable {
    var slug: String
    var title: String
    var description: String = ""
    var photoUrl: String?
    var partnerName: String?
    var courseCount: Int = 0
    var inLibraryCourses: Int = 0
    var courses: [EnrolledCourseOut] = []

    enum CodingKeys: String, CodingKey {
        case slug, title, description, partnerName, courses
        case photoUrl = "photo_url"
        case courseCount = "course_count"
        case inLibraryCourses = "in_library_courses"
    }
}

struct EnrolledOut: Codable {
    var authenticated: Bool = false
    var error: String?
    var courses: [EnrolledCourseOut] = []
    var programs: [EnrolledProgramOut] = []
}

struct ProgramOut: Codable {
    var collectionSlug: String
    var title: String
    var courseCount: Int = 0
    var artworkUrl: String?
    var lessonCount: Int = 0
    var completedCount: Int = 0
    var progressPercent: Double = 0.0
    var lastAccessed: String?
    var courses: [CourseSummaryOut] = []

    enum CodingKeys: String, CodingKey {
        case title, artworkUrl, courses
        case collectionSlug = "collection_slug"
        case courseCount = "course_count"
        case lessonCount = "lesson_count"
        case completedCount = "completed_count"
        case progressPercent = "progress_percent"
        case lastAccessed = "last_accessed"
    }
}

struct ProgramListOut: Codable {
    var programs: [ProgramOut] = []
    var total: Int = 0
}

struct DownloadJobOut: Codable {
    var id: Int
    var slug: String
    var url: String
    var spec: Bool = false
    var status: String
    var progress: Double = 0.0
    var message: String = ""
    var error: String = ""
    var createdAt: String = ""
    var startedAt: String?
    var finishedAt: String?

    enum CodingKeys: String, CodingKey {
        case id, slug, url, spec, status, progress, message, error
        case createdAt = "created_at"
        case startedAt = "started_at"
        case finishedAt = "finished_at"
    }
}

struct DownloadOptionsIn: Codable {
    var quizzes: Bool = false
    var readingAudio: Bool = false
    var subtitles: String = "en"

    enum CodingKeys: String, CodingKey {
        case quizzes, subtitles
        case readingAudio = "reading_audio"
    }
}

struct DownloadCreateIn: Codable {
    var url: String
    var options: DownloadOptionsIn = DownloadOptionsIn()
}

struct SettingsOut: Codable {
    var libraryRoot: String = ""
    var mediaRoot: String = ""
    var cookiesPath: String = ""
    var cookiesExists: Bool = false
    var downloadDir: String = ""
    var downloaderPython: String = ""
    var subtitleLanguages: String = "en"
    var downloadQuizzes: String = "false"
    var downloadReadingAudio: String = "false"
    var playbackSpeed: String = "1"

    enum CodingKeys: String, CodingKey {
        case cookiesExists
        case libraryRoot = "library_root"
        case mediaRoot = "media_root"
        case cookiesPath = "cookies_path"
        case downloadDir = "download_dir"
        case downloaderPython = "downloader_python"
        case subtitleLanguages = "subtitle_languages"
        case downloadQuizzes = "download_quizzes"
        case downloadReadingAudio = "download_reading_audio"
        case playbackSpeed = "playback_speed"
    }
}

// ---- Device key authentication (pair once on LAN, sign challenges anywhere) ----

struct DevicePairIn: Codable {
    var name: String = ""
}

struct DevicePairOut: Codable {
    var deviceId: Int
    var name: String = ""
    var privateKeyPem: String
    var publicKeyPem: String = ""
    var createdAt: String = ""

    enum CodingKeys: String, CodingKey {
        case name, privateKeyPem, createdAt
        case deviceId = "device_id"
        case publicKeyPem = "public_key_pem"
    }
}

struct DeviceChallengeIn: Codable {
    var deviceId: Int

    enum CodingKeys: String, CodingKey {
        case deviceId = "device_id"
    }
}

struct DeviceChallengeOut: Codable {
    var nonce: String
    var expiresInSeconds: Int = 120

    enum CodingKeys: String, CodingKey {
        case nonce
        case expiresInSeconds = "expires_in_seconds"
    }
}

struct DeviceVerifyIn: Codable {
    var deviceId: Int
    var nonce: String
    var signatureB64: String

    enum CodingKeys: String, CodingKey {
        case nonce, signatureB64
        case deviceId = "device_id"
    }
}

struct DeviceVerifyOut: Codable {
    var deviceId: Int
    var token: String
    var expiresAt: String = ""

    enum CodingKeys: String, CodingKey {
        case token, expiresAt
        case deviceId = "device_id"
    }
}

/// ISO timestamp parsing (server emits RFC3339 strings). Returns nil on failure.
func parseTimestamp(_ value: String?) -> Int64? {
    guard let value, !value.isEmpty else { return nil }
    if let t = ISO8601Timestamp.parse(value) { return t }
    return nil
}

enum ISO8601Timestamp {
    private static let fractionFormatter: ISO8601DateFormatter = {
        let f = ISO8601DateFormatter()
        f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        return f
    }()

    private static let plainFormatter = ISO8601DateFormatter()

    static func parse(_ value: String) -> Int64? {
        if let date = fractionFormatter.date(from: value) {
            return Int64(date.timeIntervalSince1970 * 1000)
        }
        if let date = plainFormatter.date(from: value) {
            return Int64(date.timeIntervalSince1970 * 1000)
        }
        return nil
    }
}

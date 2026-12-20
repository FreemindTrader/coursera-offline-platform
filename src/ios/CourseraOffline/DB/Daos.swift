import Foundation

/// Port of `android/.../data/db/Daos.kt` (CourseDao / SyncStateDao /
/// PendingProgressDao) onto the SQLite wrapper. Queries mirror the Room SQL.
struct CourseDao {
    let db: Database

    // MARK: - Upserts

    func upsertCourses(_ courses: [CourseEntity]) throws {
        for c in courses {
            try db.run("""
            INSERT INTO courses (id, slug, title, description, kind, collectionSlug,
                collectionTitle, artworkUrl, artworkFile, moduleCount, lessonCount,
                completedCount, progressPercent, lastLessonId, lastAccessed, updatedAt)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
                slug=excluded.slug, title=excluded.title, description=excluded.description,
                kind=excluded.kind, collectionSlug=excluded.collectionSlug,
                collectionTitle=excluded.collectionTitle, artworkUrl=excluded.artworkUrl,
                artworkFile=excluded.artworkFile, moduleCount=excluded.moduleCount,
                lessonCount=excluded.lessonCount, completedCount=excluded.completedCount,
                progressPercent=excluded.progressPercent, lastLessonId=excluded.lastLessonId,
                lastAccessed=excluded.lastAccessed, updatedAt=excluded.updatedAt
            """, [
                .int(Int64(c.id)), .text(c.slug), .text(c.title), .text(c.description),
                .text(c.kind), .text(c.collectionSlug), .text(c.collectionTitle),
                c.artworkUrl.map(Database.Value.text) ?? .null,
                c.artworkFile.map(Database.Value.text) ?? .null,
                .int(Int64(c.moduleCount)), .int(Int64(c.lessonCount)),
                .int(Int64(c.completedCount)), .real(c.progressPercent),
                c.lastLessonId.map { Database.Value.int(Int64($0)) } ?? .null,
                c.lastAccessed.map(Database.Value.int) ?? .null,
                .int(c.updatedAt),
            ])
        }
    }

    func upsertLessons(_ lessons: [LessonEntity]) throws {
        for l in lessons {
            try db.run("""
            INSERT INTO lessons (lessonId, courseId, moduleTitle, title, lessonType,
                position, duration, hasSubtitles, serverPositionSeconds, serverCompleted,
                serverUpdatedAt, localPositionSeconds, localCompleted, localUpdatedAt)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(lessonId) DO UPDATE SET
                courseId=excluded.courseId, moduleTitle=excluded.moduleTitle,
                title=excluded.title, lessonType=excluded.lessonType,
                position=excluded.position, duration=excluded.duration,
                hasSubtitles=excluded.hasSubtitles,
                serverPositionSeconds=excluded.serverPositionSeconds,
                serverCompleted=excluded.serverCompleted,
                serverUpdatedAt=excluded.serverUpdatedAt,
                localPositionSeconds=excluded.localPositionSeconds,
                localCompleted=excluded.localCompleted,
                localUpdatedAt=excluded.localUpdatedAt
            """, [
                .int(Int64(l.lessonId)), .int(Int64(l.courseId)),
                .text(l.moduleTitle), .text(l.title), .text(l.lessonType),
                .int(Int64(l.position)),
                l.duration.map(Database.Value.real) ?? .null,
                .int(l.hasSubtitles ? 1 : 0),
                .real(l.serverPositionSeconds), .int(l.serverCompleted ? 1 : 0),
                l.serverUpdatedAt.map(Database.Value.int) ?? .null,
                .real(l.localPositionSeconds), .int(l.localCompleted ? 1 : 0),
                l.localUpdatedAt.map(Database.Value.int) ?? .null,
            ])
        }
    }

    func upsertResources(_ resources: [ResourceEntity]) throws {
        for r in resources {
            try upsertResource(r)
        }
    }

    func upsertResource(_ r: ResourceEntity) throws {
        try db.run("""
        INSERT INTO resources (resourceId, lessonId, courseId, kind, name, language, mime,
            available, remotePath, state, localPath, bytesTotal, bytesDownloaded, etag,
            lastModified, queuedAt, workId, error, updatedAt)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(resourceId) DO UPDATE SET
            lessonId=excluded.lessonId, courseId=excluded.courseId, kind=excluded.kind,
            name=excluded.name, language=excluded.language, mime=excluded.mime,
            available=excluded.available, remotePath=excluded.remotePath,
            state=excluded.state, localPath=excluded.localPath,
            bytesTotal=excluded.bytesTotal, bytesDownloaded=excluded.bytesDownloaded,
            etag=excluded.etag, lastModified=excluded.lastModified,
            queuedAt=excluded.queuedAt, workId=excluded.workId, error=excluded.error,
            updatedAt=excluded.updatedAt
        """, [
            .int(Int64(r.resourceId)), .int(Int64(r.lessonId)), .int(Int64(r.courseId)),
            .text(r.kind), .text(r.name), .text(r.language), .text(r.mime),
            .int(r.available ? 1 : 0), .text(r.remotePath), .text(r.state.rawValue),
            r.localPath.map(Database.Value.text) ?? .null,
            .int(r.bytesTotal), .int(r.bytesDownloaded),
            r.etag.map(Database.Value.text) ?? .null,
            r.lastModified.map(Database.Value.text) ?? .null,
            r.queuedAt.map(Database.Value.int) ?? .null,
            r.workId.map(Database.Value.text) ?? .null,
            r.error.map(Database.Value.text) ?? .null,
            .int(r.updatedAt),
        ])
    }

    // MARK: - Reads

    func courses() throws -> [CourseEntity] {
        try db.query("SELECT * FROM courses ORDER BY lastAccessed IS NOT NULL DESC, lastAccessed DESC, title")
            .map(Self.course(from:))
    }

    func course(_ courseId: Int) throws -> CourseEntity? {
        try db.query("SELECT * FROM courses WHERE id = ?", [.int(Int64(courseId))])
            .first.map(Self.course(from:))
    }

    func lessons(_ courseId: Int) throws -> [LessonEntity] {
        try db.query("SELECT * FROM lessons WHERE courseId = ? ORDER BY position",
                     [.int(Int64(courseId))])
            .map(Self.lesson(from:))
    }

    func lesson(_ lessonId: Int) throws -> LessonEntity? {
        try db.query("SELECT * FROM lessons WHERE lessonId = ?", [.int(Int64(lessonId))])
            .first.map(Self.lesson(from:))
    }

    func lessonsForCourse(_ courseId: Int) throws -> [LessonEntity] {
        try lessons(courseId)
    }

    func resourcesForLessons(_ lessonIds: [Int]) throws -> [ResourceEntity] {
        guard !lessonIds.isEmpty else { return [] }
        let placeholders = lessonIds.map { _ in "?" }.joined(separator: ",")
        let binds = lessonIds.map { Database.Value.int(Int64($0)) }
        return try db.query(
            "SELECT * FROM resources WHERE lessonId IN (\(placeholders))", binds)
            .map(Self.resource(from:))
    }

    func resourcesForLesson(_ lessonId: Int) throws -> [ResourceEntity] {
        try db.query("SELECT * FROM resources WHERE lessonId = ?", [.int(Int64(lessonId))])
            .map(Self.resource(from:))
    }

    func resource(_ resourceId: Int) throws -> ResourceEntity? {
        try db.query("SELECT * FROM resources WHERE resourceId = ?", [.int(Int64(resourceId))])
            .first.map(Self.resource(from:))
    }

    func resourcesByIds(_ ids: [Int]) throws -> [ResourceEntity] {
        try resourcesForLessons(ids)
    }

    /// Queued / running / failed / cancelled — the download queue view.
    func downloads() throws -> [ResourceEntity] {
        try db.query("""
            SELECT * FROM resources WHERE state IN ('QUEUED','RUNNING','FAILED','CANCELLED')
            ORDER BY COALESCE(queuedAt, 0), resourceId
            """)
            .map(Self.resource(from:))
    }

    func downloaded() throws -> [ResourceEntity] {
        try db.query("SELECT * FROM resources WHERE state = 'DONE' ORDER BY updatedAt DESC")
            .map(Self.resource(from:))
    }

    /// Continue watching: started but not finished, most recent first.
    func continueWatching() throws -> [LessonEntity] {
        try db.query("""
            SELECT * FROM lessons WHERE localPositionSeconds > 0 AND localCompleted = 0
            ORDER BY localUpdatedAt DESC LIMIT 20
            """)
            .map(Self.lesson(from:))
    }

    // MARK: - Deletes

    func deleteLessonResources(_ lessonId: Int, kind: String) throws {
        try db.run("DELETE FROM resources WHERE lessonId = ? AND kind = ?",
                   [.int(Int64(lessonId)), .text(kind)])
    }

    func deleteCourse(_ courseId: Int) throws {
        try db.run("DELETE FROM courses WHERE id = ?", [.int(Int64(courseId))])
    }

    func deleteLessonsForCourse(_ courseId: Int) throws {
        try db.run("DELETE FROM lessons WHERE courseId = ?", [.int(Int64(courseId))])
    }

    func deleteResourcesForCourse(_ courseId: Int) throws {
        try db.run("DELETE FROM resources WHERE courseId = ?", [.int(Int64(courseId))])
    }

    // MARK: - Row mapping

    static func course(from row: [Database.Value]) -> CourseEntity {
        CourseEntity(
            id: Int(row.int(0)),
            slug: row.string(1),
            title: row.string(2),
            description: row.string(3),
            kind: row.string(4),
            collectionSlug: row.string(5),
            collectionTitle: row.string(6),
            artworkUrl: row.stringOpt(7),
            artworkFile: row.stringOpt(8),
            moduleCount: Int(row.int(9)),
            lessonCount: Int(row.int(10)),
            completedCount: Int(row.int(11)),
            progressPercent: row.double(12),
            lastLessonId: row.intOpt(13).map { Int($0) },
            lastAccessed: row.intOpt(14),
            updatedAt: row.int(15),
        )
    }

    static func lesson(from row: [Database.Value]) -> LessonEntity {
        LessonEntity(
            lessonId: Int(row.int(0)),
            courseId: Int(row.int(1)),
            moduleTitle: row.string(2),
            title: row.string(3),
            lessonType: row.string(4),
            position: Int(row.int(5)),
            duration: row.doubleOpt(6),
            hasSubtitles: row.bool(7),
            serverPositionSeconds: row.double(8),
            serverCompleted: row.bool(9),
            serverUpdatedAt: row.intOpt(10),
            localPositionSeconds: row.double(11),
            localCompleted: row.bool(12),
            localUpdatedAt: row.intOpt(13),
        )
    }

    static func resource(from row: [Database.Value]) -> ResourceEntity {
        ResourceEntity(
            resourceId: Int(row.int(0)),
            lessonId: Int(row.int(1)),
            courseId: Int(row.int(2)),
            kind: row.string(3),
            name: row.string(4),
            language: row.string(5),
            mime: row.string(6),
            available: row.bool(7),
            remotePath: row.string(8),
            state: ResourceState(rawValue: row.string(9)) ?? .remote,
            localPath: row.stringOpt(10),
            bytesTotal: row.int(11),
            bytesDownloaded: row.int(12),
            etag: row.stringOpt(13),
            lastModified: row.stringOpt(14),
            queuedAt: row.intOpt(15),
            workId: row.stringOpt(16),
            error: row.stringOpt(17),
            updatedAt: row.int(18),
        )
    }
}

struct SyncStateDao {
    let db: Database

    func put(key: String, value: Int64) throws {
        try db.run("""
            INSERT INTO sync_state (key, value) VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value
            """, [.text(key), .int(value)])
    }

    func get(_ key: String) throws -> Int64? {
        try db.query("SELECT value FROM sync_state WHERE key = ?", [.text(key)])
            .first?.intOpt(0)
    }
}

struct PendingProgressDao {
    let db: Database

    func insert(_ entry: PendingProgressEntity) throws {
        try db.run("""
            INSERT INTO pending_progress (lessonId, completed, positionSeconds,
                localUpdatedAt, baseServerUpdatedAt, attempts, lastError)
            VALUES (?,?,?,?,?,?,?)
            """, [
                .int(Int64(entry.lessonId)), .int(entry.completed ? 1 : 0),
                .real(entry.positionSeconds), .int(entry.localUpdatedAt),
                entry.baseServerUpdatedAt.map(Database.Value.int) ?? .null,
                .int(Int64(entry.attempts)),
                entry.lastError.map(Database.Value.text) ?? .null,
            ])
    }

    func all() throws -> [PendingProgressEntity] {
        try db.query("SELECT * FROM pending_progress ORDER BY id").map(Self.entry(from:))
    }

    func delete(ids: [Int64]) throws {
        guard !ids.isEmpty else { return }
        let placeholders = ids.map { _ in "?" }.joined(separator: ",")
        try db.run("DELETE FROM pending_progress WHERE id IN (\(placeholders))",
                   ids.map(Database.Value.int))
    }

    func recordFailure(id: Int64, error: String) throws {
        try db.run("""
            UPDATE pending_progress SET attempts = attempts + 1, lastError = ? WHERE id = ?
            """, [.text(error), .int(id)])
    }

    func count() throws -> Int {
        let rows = try db.query("SELECT COUNT(*) FROM pending_progress")
        return Int(rows.first?.int(0) ?? 0)
    }

    static func entry(from row: [Database.Value]) -> PendingProgressEntity {
        PendingProgressEntity(
            id: row.int(0),
            lessonId: Int(row.int(1)),
            completed: row.bool(2),
            positionSeconds: row.double(3),
            localUpdatedAt: row.int(4),
            baseServerUpdatedAt: row.intOpt(5),
            attempts: Int(row.int(6)),
            lastError: row.stringOpt(7),
        )
    }
}

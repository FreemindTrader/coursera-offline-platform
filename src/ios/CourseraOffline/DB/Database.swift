import Foundation
import SQLite3

/// SQLite's SQLITE_TRANSIENT (destructor) is not exposed to Swift.
private let SQLITE_TRANSIENT = unsafeBitCast(-1, to: sqlite3_destructor_type.self)

/// Minimal thread-safe SQLite wrapper used in place of Room (no third-party
/// dependencies). Writes post `Database.changeNotification` so UI observers can
/// re-query, mirroring the reactive Room `Flow`s on Android.
final class Database: @unchecked Sendable {
    enum Value {
        case null
        case int(Int64)
        case real(Double)
        case text(String)
        case blob(Data)
    }

    static let changeNotification = Notification.Name("coursera.db.changed")

    private var handle: OpaquePointer?
    private let queue = DispatchQueue(label: "com.freemind.courseraoffline.db")
    private var notifyOnChange = true

    init(path: String) throws {
        let url = URL(fileURLWithPath: path)
        try? FileManager.default.createDirectory(at: url.deletingLastPathComponent(),
                                                 withIntermediateDirectories: true)
        var db: OpaquePointer?
        guard sqlite3_open_v2(path, &db,
                              SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE | SQLITE_OPEN_FULLMUTEX,
                              nil) == SQLITE_OK else {
            throw DatabaseError.open(String(cString: sqlite3_errmsg(db)))
        }
        handle = db
        try runRaw("PRAGMA journal_mode=WAL")
        try runRaw("PRAGMA foreign_keys=ON")
        try migrate()
    }

    deinit {
        if let handle { sqlite3_close_v2(handle) }
    }

    enum DatabaseError: LocalizedError {
        case open(String)
        case sql(String)
        var errorDescription: String? {
            switch self {
            case let .open(m): return "Cannot open database: \(m)"
            case let .sql(m): return "SQL error: \(m)"
            }
        }
    }

    /// Schema (version 1) mirroring the Room database in
    /// `android/.../data/db/Entities.kt`.
    private func migrate() throws {
        try runRaw("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY,
            slug TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL,
            kind TEXT NOT NULL,
            collectionSlug TEXT NOT NULL, collectionTitle TEXT NOT NULL,
            artworkUrl TEXT, artworkFile TEXT,
            moduleCount INTEGER NOT NULL, lessonCount INTEGER NOT NULL,
            completedCount INTEGER NOT NULL, progressPercent REAL NOT NULL,
            lastLessonId INTEGER, lastAccessed INTEGER, updatedAt INTEGER NOT NULL
        );
        """)
        try runRaw("""
        CREATE TABLE IF NOT EXISTS lessons (
            lessonId INTEGER PRIMARY KEY,
            courseId INTEGER NOT NULL, moduleTitle TEXT NOT NULL, title TEXT NOT NULL,
            lessonType TEXT NOT NULL, position INTEGER NOT NULL, duration REAL,
            hasSubtitles INTEGER NOT NULL,
            serverPositionSeconds REAL NOT NULL DEFAULT 0,
            serverCompleted INTEGER NOT NULL DEFAULT 0,
            serverUpdatedAt INTEGER,
            localPositionSeconds REAL NOT NULL DEFAULT 0,
            localCompleted INTEGER NOT NULL DEFAULT 0,
            localUpdatedAt INTEGER
        );
        """)
        try runRaw("CREATE INDEX IF NOT EXISTS index_lessons_courseId ON lessons(courseId)")
        try runRaw("""
        CREATE TABLE IF NOT EXISTS resources (
            resourceId INTEGER PRIMARY KEY,
            lessonId INTEGER NOT NULL, courseId INTEGER NOT NULL,
            kind TEXT NOT NULL, name TEXT NOT NULL, language TEXT NOT NULL,
            mime TEXT NOT NULL, available INTEGER NOT NULL, remotePath TEXT NOT NULL,
            state TEXT NOT NULL,
            localPath TEXT, bytesTotal INTEGER NOT NULL DEFAULT 0,
            bytesDownloaded INTEGER NOT NULL DEFAULT 0,
            etag TEXT, lastModified TEXT, queuedAt INTEGER, workId TEXT,
            error TEXT, updatedAt INTEGER NOT NULL DEFAULT 0
        );
        """)
        try runRaw("CREATE INDEX IF NOT EXISTS index_resources_lessonId ON resources(lessonId)")
        try runRaw("""
        CREATE INDEX IF NOT EXISTS index_resources_state_queuedAt
            ON resources(state, queuedAt)
        """)
        try runRaw("""
        CREATE TABLE IF NOT EXISTS pending_progress (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lessonId INTEGER NOT NULL, completed INTEGER NOT NULL,
            positionSeconds REAL NOT NULL, localUpdatedAt INTEGER NOT NULL,
            baseServerUpdatedAt INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
            lastError TEXT
        );
        """)
        try runRaw("CREATE INDEX IF NOT EXISTS index_pending_progress_lessonId ON pending_progress(lessonId)")
        try runRaw("CREATE TABLE IF NOT EXISTS sync_state (key TEXT PRIMARY KEY, value INTEGER NOT NULL)")
    }

    // MARK: - Execution

    /// SELECT → rows of values.
    func query(_ sql: String, _ binds: [Value] = []) throws -> [[Value]] {
        try queue.sync {
            var stmt: OpaquePointer?
            defer { sqlite3_finalize(stmt) }
            guard sqlite3_prepare_v2(handle, sql, -1, &stmt, nil) == SQLITE_OK else {
                throw DatabaseError.sql(String(cString: sqlite3_errmsg(handle)))
            }
            try bind(binds, to: stmt)
            var rows: [[Value]] = []
            while sqlite3_step(stmt) == SQLITE_ROW {
                var row: [Value] = []
                for i in 0..<sqlite3_column_count(stmt) {
                    row.append(readColumn(stmt, i))
                }
                rows.append(row)
            }
            return rows
        }
    }

    /// INSERT/UPDATE/DELETE/DDL. Posts the change notification on success.
    func run(_ sql: String, _ binds: [Value] = []) throws {
        try queue.sync {
            try runRaw(sql, binds)
            if notifyOnChange {
                DispatchQueue.main.async {
                    NotificationCenter.default.post(name: Self.changeNotification, object: nil)
                }
            }
        }
    }

    /// Multiple statements atomically; one change notification at the end.
    func transaction(_ statements: () throws -> Void) throws {
        try queue.sync {
            try runRaw("BEGIN IMMEDIATE TRANSACTION")
            notifyOnChange = false
            do {
                try statements()
                notifyOnChange = true
                try runRaw("COMMIT")
                DispatchQueue.main.async {
                    NotificationCenter.default.post(name: Self.changeNotification, object: nil)
                }
            } catch {
                notifyOnChange = true
                try? runRaw("ROLLBACK")
                throw error
            }
        }
    }

    private func runRaw(_ sql: String, _ binds: [Value] = []) throws {
        var stmt: OpaquePointer?
        defer { sqlite3_finalize(stmt) }
        guard sqlite3_prepare_v2(handle, sql, -1, &stmt, nil) == SQLITE_OK else {
            throw DatabaseError.sql(String(cString: sqlite3_errmsg(handle)))
        }
        try bind(binds, to: stmt)
        // Some statements (e.g. PRAGMA journal_mode=WAL) return rows; consume them.
        var rc = sqlite3_step(stmt)
        while rc == SQLITE_ROW {
            rc = sqlite3_step(stmt)
        }
        guard rc == SQLITE_DONE else {
            throw DatabaseError.sql(String(cString: sqlite3_errmsg(handle)))
        }
    }

    private func bind(_ binds: [Value], to stmt: OpaquePointer?) throws {
        for (i, value) in binds.enumerated() {
            let index = Int32(i + 1)
            switch value {
            case .null:
                sqlite3_bind_null(stmt, index)
            case let .int(v):
                sqlite3_bind_int64(stmt, index, v)
            case let .real(v):
                sqlite3_bind_double(stmt, index, v)
            case let .text(v):
                sqlite3_bind_text(stmt, index, v, -1, SQLITE_TRANSIENT)
            case let .blob(v):
                v.withUnsafeBytes { raw in
                    _ = sqlite3_bind_blob(stmt, index, raw.baseAddress, Int32(v.count), SQLITE_TRANSIENT)
                }
            }
        }
    }

    private func readColumn(_ stmt: OpaquePointer?, _ i: Int32) -> Value {
        switch sqlite3_column_type(stmt, i) {
        case SQLITE_INTEGER: return .int(sqlite3_column_int64(stmt, i))
        case SQLITE_FLOAT: return .real(sqlite3_column_double(stmt, i))
        case SQLITE_TEXT:
            return .text(String(cString: sqlite3_column_text(stmt, i)))
        case SQLITE_BLOB:
            if let bytes = sqlite3_column_blob(stmt, i) {
                return .blob(Data(bytes: bytes, count: Int(sqlite3_column_bytes(stmt, i))))
            }
            return .blob(Data())
        default: return .null
        }
    }
}

extension Database.Value: Equatable {}

// MARK: - Row decoding helpers

extension [Database.Value] {
    func int(_ i: Int) -> Int64 { decodeInt(self[i]) }
    func intOpt(_ i: Int) -> Int64? { decodeIntOpt(self[i]) }
    func double(_ i: Int) -> Double { decodeDouble(self[i]) ?? 0 }
    func doubleOpt(_ i: Int) -> Double? { decodeDouble(self[i]) }
    func string(_ i: Int) -> String { decodeString(self[i]) ?? "" }
    func stringOpt(_ i: Int) -> String? { decodeString(self[i]) }
    func bool(_ i: Int) -> Bool { decodeInt(self[i]) != 0 }
    func boolOpt(_ i: Int) -> Bool? { decodeIntOpt(self[i]).map { $0 != 0 } }

    private func decodeInt(_ v: Database.Value) -> Int64 {
        switch v {
        case let .int(n): return n
        case let .real(r): return Int64(r)
        case let .text(s): return Int64(s) ?? 0
        default: return 0
        }
    }

    private func decodeIntOpt(_ v: Database.Value) -> Int64? {
        switch v {
        case .null: return nil
        default: return decodeInt(v)
        }
    }

    private func decodeDouble(_ v: Database.Value) -> Double? {
        switch v {
        case .null: return nil
        case let .int(n): return Double(n)
        case let .real(r): return r
        case let .text(s): return Double(s)
        default: return nil
        }
    }

    private func decodeString(_ v: Database.Value) -> String? {
        switch v {
        case .null: return nil
        case let .text(s): return s
        case let .int(n): return String(n)
        case let .real(r): return String(r)
        case let .blob(b): return String(data: b, encoding: .utf8)
        }
    }
}

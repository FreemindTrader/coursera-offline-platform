import Foundation

/// Pure progress-reconciliation policy (unit tested). Runs on the phone when it
/// reconnects to the NAS.
///
/// Conflict policy (documented and tested):
///  1. Completion is preserved where safe: if either side completed the lesson,
///     the result is completed, and the position is the larger of the two.
///  2. If neither side completed, the NEWER `updated_at` wins; on a tie the larger
///     position wins (handles simultaneous playback where one side is ahead).
///  3. The phone pushes to the server only when the decision is `pushLocal`.
enum ProgressReconciler {
    struct PlaybackState: Equatable {
        var completed: Bool
        var positionSeconds: Double
        var updatedAtMs: Int64?
    }

    struct Reconciled: Equatable {
        var pushLocal: Bool
        var finalLocal: PlaybackState
    }

    static func reconcile(local: PlaybackState, server: PlaybackState?) -> Reconciled {
        guard let server else {
            return Reconciled(pushLocal: true, finalLocal: local)
        }

        let final: PlaybackState
        if local.completed || server.completed {
            // Case 1: either side completed → keep completed, max position.
            final = PlaybackState(
                completed: true,
                positionSeconds: max(local.positionSeconds, server.positionSeconds),
                updatedAtMs: newerOf(local.updatedAtMs, server.updatedAtMs))
        } else {
            // Case 2: both in progress → newer wins; tie → larger position wins.
            let localTime = local.updatedAtMs ?? 0
            let serverTime = server.updatedAtMs ?? 0
            let winner: PlaybackState
            if localTime > serverTime {
                winner = local
            } else if serverTime > localTime {
                winner = server
            } else {
                winner = local.positionSeconds >= server.positionSeconds ? local : server
            }
            final = PlaybackState(completed: winner.completed,
                                  positionSeconds: winner.positionSeconds,
                                  updatedAtMs: winner.updatedAtMs)
        }

        // Push only when the server's current state differs from the reconciled result.
        let push = server.completed != final.completed
            || abs(server.positionSeconds - final.positionSeconds) > 0.5
        return Reconciled(pushLocal: push, finalLocal: final)
    }

    private static func newerOf(_ a: Int64?, _ b: Int64?) -> Int64? {
        let m = max(a ?? 0, b ?? 0)
        return m > 0 ? m : nil
    }
}

/// Pushes offline progress changes to the NAS on reconnect and applies the
/// reconciliation policy. Each pending entry is one idempotent PUT.
///
/// Port of `android/.../progress/ProgressSyncer.kt`.
final class ProgressSyncer: @unchecked Sendable {
    private let api: CourseraAPI
    private let db: Database

    init(api: CourseraAPI, db: Database) {
        self.api = api
        self.db = db
    }

    private var dao: CourseDao { CourseDao(db: db) }
    private var pendingDao: PendingProgressDao { PendingProgressDao(db: db) }
    private var stateDao: SyncStateDao { SyncStateDao(db: db) }

    /// Queue a local playback change while offline (called by the player).
    func recordChange(lesson: LessonEntity, completed: Bool,
                      positionSeconds: Double) throws {
        let now = Int64(Date().timeIntervalSince1970 * 1000)
        var updated = lesson
        updated.localCompleted = completed
        updated.localPositionSeconds = positionSeconds
        updated.localUpdatedAt = now
        try dao.upsertLessons([updated])
        try pendingDao.insert(PendingProgressEntity(
            lessonId: lesson.lessonId,
            completed: completed,
            positionSeconds: positionSeconds,
            localUpdatedAt: now,
            baseServerUpdatedAt: lesson.serverUpdatedAt))
    }

    /// Flush pending changes. Returns the number of synced entries.
    /// Failures stay queued (attempts counter) for the next run.
    @discardableResult
    func syncPending() async -> Int {
        var synced = 0
        let pending = (try? pendingDao.all()) ?? []
        for entry in pending {
            do {
                let server = try? await api.lessonProgress(entry.lessonId)
                let serverState = server.map {
                    ProgressReconciler.PlaybackState(
                        completed: $0.completed,
                        positionSeconds: $0.positionSeconds,
                        updatedAtMs: parseTimestamp($0.updatedAt))
                }
                let decision = ProgressReconciler.reconcile(
                    local: ProgressReconciler.PlaybackState(
                        completed: entry.completed,
                        positionSeconds: entry.positionSeconds,
                        updatedAtMs: entry.localUpdatedAt),
                    server: serverState)
                if decision.pushLocal {
                    _ = try await api.putLessonProgress(
                        entry.lessonId,
                        payload: ProgressUpdate(
                            completed: decision.finalLocal.completed,
                            positionSeconds: decision.finalLocal.positionSeconds))
                }
                // Apply the reconciled state locally either way.
                if var lesson = try dao.lesson(entry.lessonId) {
                    lesson.localCompleted = decision.finalLocal.completed
                    lesson.localPositionSeconds = decision.finalLocal.positionSeconds
                    lesson.localUpdatedAt = decision.finalLocal.updatedAtMs ?? lesson.localUpdatedAt
                    lesson.serverCompleted = decision.finalLocal.completed
                    lesson.serverPositionSeconds = decision.finalLocal.positionSeconds
                    try dao.upsertLessons([lesson])
                }
                try pendingDao.delete(ids: [entry.id])
                synced += 1
            } catch {
                try? pendingDao.recordFailure(id: entry.id,
                                              error: error.localizedDescription)
            }
        }
        try? stateDao.put(key: SyncKeys.lastProgressSync,
                          value: Int64(Date().timeIntervalSince1970 * 1000))
        return synced
    }
}

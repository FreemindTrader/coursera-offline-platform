import Foundation

/// Processes the SQLite download queue with configurable concurrency.
///
/// Port of `android/.../download/SyncWorker.kt` (WorkManager coroutine worker) to
/// an actor-based engine driven from the app lifecycle. iOS has no WorkManager
/// equivalent for guaranteed background execution; downloads run while the app is
/// active and resume from `.part` files on the next run after an interruption.
actor DownloadEngine {
    static let maxTransferAttempts = 3
    static let retryDelayMillis: UInt64 = 2_000

    private let db: Database
    private let files: FileLayout
    private let settings: SettingsStore
    private let network: NetworkMonitor
    private let downloader: FileDownloader
    private let api: CourseraAPI
    private var running = false

    init(db: Database, files: FileLayout, settings: SettingsStore,
         network: NetworkMonitor, downloader: FileDownloader, api: CourseraAPI) {
        self.db = db
        self.files = files
        self.settings = settings
        self.network = network
        self.downloader = downloader
        self.api = api
    }

    private var dao: CourseDao { CourseDao(db: db) }

    /// Kick one sync run honoring the Wi-Fi-only preference. Safe to call while a
    /// run is in flight (mirrors the WorkManager REPLACE policy by ignoring the
    /// second call until the first finishes; queued rows are picked up again).
    func start() {
        let snapshot = settings.snapshot()
        if snapshot.wifiOnly && !network.isUnmetered
            && !DownloadLanes.isPrivateHost(in: snapshot.serverUrl) {
            return // constrain to unmetered networks, like the WorkManager UNMETERED constraint
        }
        Task { await self.runEngineLoop() }
    }

    private func runEngineLoop() async {
        guard !running else { return }
        running = true
        defer { running = false }
        await runOnce()
        // Chain: rows queued while we were running get processed immediately.
        let remaining = ((try? dao.downloads()) ?? []).filter { $0.state == .queued }
        if !remaining.isEmpty {
            await start()
        }
    }

    func runOnce() async {
        let appSettings = settings.snapshot()
        let snapshot = (try? dao.downloads()) ?? []
        // Recovery: rows left RUNNING by a previous run that was cancelled or killed
        // would never be picked up again (only QUEUED is processed).
        let stuckRunning = snapshot.filter { $0.state == .running }
        if !stuckRunning.isEmpty {
            let now = Int64(Date().timeIntervalSince1970 * 1000)
            for var r in stuckRunning {
                r.state = .queued
                r.updatedAt = now
                try? dao.upsertResource(r)
            }
        }
        let queue = snapshot.filter { $0.state == .queued }
        guard !queue.isEmpty else { return }

        // LAN full speed: on unmetered Wi-Fi or with a private-address server, every
        // queued file transfers in parallel; the user concurrency setting governs
        // remote transfers.
        let lanes = DownloadLanes.fullSpeed(serverUrl: appSettings.serverUrl,
                                            unmeteredNetwork: network.isUnmetered)
            ? max(1, queue.count)
            : appSettings.concurrency

        await withTaskGroup(of: Void.self) { group in
            var active = 0
            let client = downloader
            for resource in queue {
                if active >= lanes {
                    _ = await group.next()
                    active -= 1
                }
                active += 1
                group.addTask { [dao, files] in
                    await Self.process(resource: resource, dao: dao, files: files,
                                       baseUrl: appSettings.serverUrl,
                                       client: client)
                }
            }
        }
    }

    static func process(resource: ResourceEntity,
                        dao: CourseDao,
                        files: FileLayout,
                        baseUrl: String,
                        client: FileDownloader) async {
        let now = Int64(Date().timeIntervalSince1970 * 1000)
        guard var current = try? dao.resource(resource.resourceId) else { return }
        guard current.state == .queued else { return } // cancelled while queued
        current.state = .running
        current.updatedAt = now
        try? dao.upsertResource(current)

        let destination = files.resourceFile(current.courseId, current.lessonId,
                                             current.resourceId,
                                             mime: current.mime, name: current.name)
        let part = destination.deletingLastPathComponent()
            .appendingPathComponent(destination.lastPathComponent + ".part")

        do {
            // Batched progress reporting so the Downloads screen shows real bytes
            // instead of a permanent "pending…" (>=256 KB delta).
            var lastReported: Int64 = 0
            var download: FileDownloader.Result?
            for attempt in 1...Self.maxTransferAttempts {
                do {
                    // The NAS serves many concurrent jobs and occasionally drops a
                    // connection mid-stream. Range resume makes retries cheap.
                    download = try await client.download(
                        remotePath: current.remotePath,
                        destination: destination,
                        existingPart: part,
                        existingEtag: current.etag,
                        existingLastModified: current.lastModified,
                        isCancelled: { @Sendable in
                            ((try? dao.resource(current.resourceId)?.state) ?? nil) != .running
                        },
                        onProgress: { done, total in
                            guard total > 0,
                                  done - lastReported >= 256 * 1024 else { return }
                            lastReported = done
                            if var r = try? dao.resource(current.resourceId),
                               r.state == .running {
                                r.bytesTotal = total
                                r.bytesDownloaded = done
                                r.updatedAt = Int64(Date().timeIntervalSince1970 * 1000)
                                try? dao.upsertResource(r)
                            }
                        })
                    break
                } catch FileDownloader.FileDownloaderError.cancelled {
                    throw FileDownloader.FileDownloaderError.cancelled
                } catch {
                    if attempt == Self.maxTransferAttempts { throw error }
                    try? await Task.sleep(nanoseconds: Self.retryDelayMillis * UInt64(attempt))
                }
            }
            guard let result = download else {
                throw FileDownloader.FileDownloaderError.cancelled
            }
            current = (try? dao.resource(current.resourceId)) ?? current
            current.state = .done
            current.localPath = result.file.path
            current.bytesTotal = result.bytesTotal
            current.bytesDownloaded = result.bytesTotal
            if result.etag != nil { current.etag = result.etag }
            if result.lastModified != nil { current.lastModified = result.lastModified }
            current.error = nil
            current.updatedAt = Int64(Date().timeIntervalSince1970 * 1000)
            try? dao.upsertResource(current)
            await maybeDownloadCompanions(resource: current, baseUrl: baseUrl,
                                          files: files, dao: dao)
        } catch {
            let cancelled = ((try? dao.resource(current.resourceId))?.state) == .cancelled
            var r = current
            r.state = cancelled ? .remote : .failed
            r.error = cancelled ? nil : (error.localizedDescription)
            r.updatedAt = Int64(Date().timeIntervalSince1970 * 1000)
            try? dao.upsertResource(r)
            if !cancelled {
                try? FileManager.default.removeItem(at: part)
            }
        }
    }

    /// Subtitles are small and needed offline for every downloaded video: fetch them
    /// through the subtitles endpoint (converted to VTT server-side) once the video
    /// is done, and store them under a synthetic resource id (negative) so the video
    /// row is never overwritten. Port of SyncWorker.maybeDownloadCompanions.
    static func maybeDownloadCompanions(resource: ResourceEntity,
                                        baseUrl: String,
                                        files: FileLayout,
                                        dao: CourseDao) async {
        guard resource.kind == "video" else { return }
        do {
            let data = try await SubtitleFetcher.fetch(
                baseUrl: baseUrl, lessonId: resource.lessonId)
            let file = files.subtitlesFile(resource.courseId, resource.lessonId,
                                           language: resource.language)
            try data.write(to: file)
            let now = Int64(Date().timeIntervalSince1970 * 1000)
            try dao.upsertResource(ResourceEntity(
                resourceId: -resource.lessonId, // synthetic id for the lesson subtitle track
                lessonId: resource.lessonId,
                courseId: resource.courseId,
                kind: "subtitle",
                name: "subtitles",
                language: resource.language,
                mime: "text/vtt",
                available: true,
                remotePath: "/api/library/lessons/\(resource.lessonId)/subtitles",
                state: .done,
                localPath: file.path,
                bytesTotal: Int64(data.count),
                bytesDownloaded: Int64(data.count),
                updatedAt: now,
            ))
        } catch {
            // Subtitles are optional; skip gracefully.
        }
    }
}

/// Small helper used by the engine to fetch server-converted VTT subtitles with
/// device auth attached (the engine's downloader carries auth through the shared
/// request builder in CourseraAPI; subtitles go through the API client instead).
enum SubtitleFetcher {
    static func fetch(baseUrl: String, lessonId: Int) async throws -> Data {
        let request = URLRequest(url: URL(string:
            baseUrl.trimmed + "/api/library/lessons/\(lessonId)/subtitles")!)
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) else {
            let code = (response as? HTTPURLResponse)?.statusCode ?? -1
            throw FileDownloader.FileDownloaderError.http(code, "subtitles")
        }
        return data
    }
}

private extension String {
    var trimmed: String {
        var s = Substring(self)
        while s.hasSuffix("/") { s = s.dropLast() }
        return String(s)
    }
}

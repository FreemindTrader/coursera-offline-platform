import SwiftUI

/// Manual dependency container — no DI framework to keep the build simple.
/// Port of `android/.../CourseraOfflineApp.kt` (`AppContainer`).
@MainActor
final class AppContainer: ObservableObject {
    let settings: SettingsStore
    let db: Database
    let files: FileLayout
    let downloadQueue: DownloadQueue
    let deviceKeys: DeviceKeyStore
    let network: NetworkMonitor
    let deviceAuth: DeviceAuthClient
    let api: CourseraAPI
    let repository: LibraryRepository
    let progressSyncer: ProgressSyncer
    let engine: DownloadEngine
    /// Bumped on every DB change so snapshot-based views can re-query.
    @Published var dbVersion: Int = 0

    private var changeObserver: NSObjectProtocol?

    init(dbPath: String? = nil) {
        settings = SettingsStore()
        let path = dbPath ?? Self.defaultDbPath()
        let db = (try? Database(path: path)) ?? Database.fallback()
        self.db = db
        files = FileLayout()
        downloadQueue = DownloadQueue(db: db, files: files, settings: settings)
        deviceKeys = DeviceKeyStore()
        network = NetworkMonitor()
        let keys = deviceKeys
        let settingsRef = settings
        deviceAuth = DeviceAuthClient(keyStore: keys) {
            await MainActor.run { settingsRef.serverUrl }
        }
        api = CourseraAPI(settings: settings, auth: deviceAuth)
        repository = LibraryRepository(api: api, dao: CourseDao(db: db),
                                       syncState: SyncStateDao(db: db), files: files)
        progressSyncer = ProgressSyncer(api: api, db: db)
        engine = DownloadEngine(db: db, files: files, settings: settings,
                                network: network,
                                downloader: FileDownloader(baseUrlProvider: {
                                    UserDefaults.standard.string(forKey: "server_url")
                                        ?? SettingsStore.defaultSettings.serverUrl
                                }),
                                api: api)
        changeObserver = NotificationCenter.default.addObserver(
            forName: Database.changeNotification, object: nil, queue: .main
        ) { [weak self] _ in
            self?.dbVersion += 1
        }
    }

    deinit {
        if let changeObserver {
            NotificationCenter.default.removeObserver(changeObserver)
        }
    }

    nonisolated static func defaultDbPath() -> String {
        let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        return docs.appendingPathComponent("coursera-offline.db").path
    }

    /// Kick a content sync run honoring the Wi-Fi-only preference.
    func startSync() {
        Task { await engine.start() }
    }

    /// Used by tests to construct a throwaway database.
    nonisolated static func inMemoryDatabase() -> Database {
        let tmp = FileManager.default.temporaryDirectory
            .appendingPathComponent("coursera-test-\(UUID().uuidString).db").path
        return (try? Database(path: tmp)) ?? Database.fallback()
    }
}

extension Database {
    /// Throwaway on-disk database for tests and fallbacks.
    static func fallback(path: String? = nil) -> Database {
        let target = path ?? NSTemporaryDirectory() + "coursera-\(UUID().uuidString).db"
        return try! Database(path: target)
    }
}

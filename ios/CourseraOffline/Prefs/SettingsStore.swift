import Foundation

/// App settings, ported from `android/.../data/prefs/SettingsStore.kt`.
/// Defaults match the Android app exactly (server URL, Wi-Fi-only downloads,
/// concurrency 2, auto sync progress, videos-only default).
@MainActor
final class SettingsStore: ObservableObject {
    struct AppSettings: Equatable {
        var serverUrl: String
        var wifiOnly: Bool
        var concurrency: Int
        var autoSyncProgress: Bool
        var videoOnlyDefault: Bool
    }

    static let defaultSettings = AppSettings(
        serverUrl: "http://10.86.12.88:8484",
        wifiOnly: true,
        concurrency: 2,
        autoSyncProgress: true,
        videoOnlyDefault: true,
    )

    @Published private(set) var settings: AppSettings

    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
        settings = Self.load(from: defaults)
    }

    /// Nonisolated snapshot for background callers (download engine, API client);
    /// reads UserDefaults directly so it is callable from any context.
    nonisolated func snapshot() -> AppSettings {
        Self.load(from: defaults)
    }

    nonisolated static func load(from defaults: UserDefaults) -> AppSettings {
        var s = defaultSettings
        if let url = defaults.string(forKey: "server_url") { s.serverUrl = url }
        if defaults.object(forKey: "wifi_only") != nil { s.wifiOnly = defaults.bool(forKey: "wifi_only") }
        if defaults.object(forKey: "concurrency") != nil { s.concurrency = defaults.integer(forKey: "concurrency") }
        if defaults.object(forKey: "auto_sync_progress") != nil {
            s.autoSyncProgress = defaults.bool(forKey: "auto_sync_progress")
        }
        if defaults.object(forKey: "video_only_default") != nil {
            s.videoOnlyDefault = defaults.bool(forKey: "video_only_default")
        }
        return s
    }

    /// Nonisolated current server URL for the API client and downloader.
    nonisolated var serverUrl: String {
        snapshot().serverUrl
    }

    func setServerUrl(_ url: String) {
        let trimmed = url.trimmingCharacters(in: .whitespaces)
        settings.serverUrl = trimmed
        defaults.set(trimmed, forKey: "server_url")
    }

    func setWifiOnly(_ enabled: Bool) {
        settings.wifiOnly = enabled
        defaults.set(enabled, forKey: "wifi_only")
    }

    func setConcurrency(_ value: Int) {
        let coerced = min(max(value, 1), 4)
        settings.concurrency = coerced
        defaults.set(coerced, forKey: "concurrency")
    }

    func setAutoSyncProgress(_ enabled: Bool) {
        settings.autoSyncProgress = enabled
        defaults.set(enabled, forKey: "auto_sync_progress")
    }

    func setVideoOnlyDefault(_ enabled: Bool) {
        settings.videoOnlyDefault = enabled
        defaults.set(enabled, forKey: "video_only_default")
    }
}

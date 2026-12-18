import Foundation

/// Decides how many parallel download lanes the sync engine uses.
///
/// Ported 1:1 from `android/.../download/DownloadLanes.kt`.
/// LAN (same Wi-Fi as the server): the whole queue runs in parallel.
/// Remote/cellular: the user-configured concurrency applies.
enum DownloadLanes {
    static func fullSpeed(serverUrl: String, unmeteredNetwork: Bool) -> Bool {
        if unmeteredNetwork { return true }
        return isPrivateHost(in: serverUrl)
    }

    /// IPv4 private/loopback hosts and bare local names, mirroring the server rules.
    static func isPrivateHost(in serverUrl: String) -> Bool {
        guard let url = URL(string: serverUrl.trimmingCharacters(in: .whitespaces)),
              let host = url.host else { return false }
        if host == "localhost" || host.hasSuffix(".local") || !host.contains(".") { return true }
        return ServerUrlValidation.isPrivateHost(host)
    }
}

import Foundation
import Network

/// Network reachability/metering monitor backing the download-lane policy and the
/// Wi-Fi-only download preference (replaces the Android ConnectivityManager check).
final class NetworkMonitor: @unchecked Sendable, ObservableObject {
    @Published private(set) var isOnline = false
    @Published private(set) var isUnmetered = false

    private let monitor = NWPathMonitor()
    private let lock = NSLock()

    init() {
        monitor.pathUpdateHandler = { [weak self] path in
            let online = path.status == .satisfied
            // Treat Wi-Fi/wired as unmetered unless the OS marks the path expensive
            // (cellular hotspots etc.); constrained (low-data mode) stays unmetered
            // per the Android NOT_METERED analogue.
            let unmetered = online && !path.isExpensive
            DispatchQueue.main.async {
                guard let self else { return }
                self.isOnline = online
                self.isUnmetered = unmetered
            }
        }
        monitor.start(queue: DispatchQueue(label: "com.freemind.courseraoffline.network"))
    }

    deinit { monitor.cancel() }
}

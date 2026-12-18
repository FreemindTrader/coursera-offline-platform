import SwiftUI

/// Port of `android/.../ui/downloads/DownloadsScreen.kt`.
struct DownloadsScreen: View {
    @EnvironmentObject var container: AppContainer
    @State private var downloads: [ResourceEntity] = []
    @State private var downloaded: [ResourceEntity] = []
    @State private var error = ""
    @State private var usageBytes: Int64 = 0
    @State private var freeBytes: Int64 = 0

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 10) {
                    Text("Downloads")
                        .font(.largeTitle.weight(.bold))
                    Text("Storage: \(usageBytes / (1024 * 1024)) MB used · "
                        + "\(freeBytes / (1024 * 1024 * 1024)) GB free on device")
                        .font(.caption)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                    ErrorBanner(message: error)

                    let queue = downloads.filter { $0.state == .queued || $0.state == .running }
                    let failed = downloads.filter { $0.state == .failed }

                    if !queue.isEmpty {
                        Text("Active queue").font(.title3.weight(.semibold))
                        ForEach(queue) { resource in
                            queueRow(resource)
                        }
                    }

                    if !failed.isEmpty {
                        Text("Failed")
                            .font(.title3.weight(.semibold))
                            .foregroundColor(AppTheme.error)
                        ForEach(failed) { resource in
                            failedRow(resource)
                        }
                    }

                    Text("Completed").font(.title3.weight(.semibold))
                    if downloaded.isEmpty {
                        Text("No completed downloads yet.")
                            .font(.body)
                            .foregroundColor(AppTheme.onSurfaceVariant)
                    }
                    ForEach(downloaded) { resource in
                        completedRow(resource)
                    }
                }
                .padding(16)
            }
        }
        .background(AppTheme.background)
        .foregroundStyle(AppTheme.onBackground)
        .onAppear(perform: reload)
        .onChange(of: container.dbVersion) { _ in reload() }
    }

    private func reload() {
        downloads = (try? container.downloadQueue.downloads()) ?? []
        downloaded = (try? container.downloadQueue.downloaded()) ?? []
        usageBytes = container.files.usageBytes()
        freeBytes = container.downloadQueue.freeStorageBytes()
    }

    private func queueRow(_ resource: ResourceEntity) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("\(resource.kind): \(resource.name.isEmpty ? resource.remotePath : resource.name)")
                .lineLimit(1)
            ProgressView(value: resource.bytesTotal > 0
                ? Double(resource.bytesDownloaded) / Double(resource.bytesTotal) : 0)
                .tint(AppTheme.progressGreen)
            HStack {
                Text(resource.bytesTotal > 0
                    ? "\(resource.bytesDownloaded / 1024) / \(resource.bytesTotal / 1024) KB"
                    : (resource.state == .queued ? "queued…" : "starting…"))
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                Spacer()
                Button("Cancel") {
                    Task {
                        do { try container.downloadQueue.cancel(resourceId: resource.resourceId) }
                        catch { self.error = error.localizedDescription }
                    }
                }
                .buttonStyle(.borderless)
            }
        }
    }

    private func failedRow(_ resource: ResourceEntity) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(resource.name.isEmpty ? resource.remotePath : resource.name).lineLimit(1)
            Text(resource.error ?? "failed")
                .font(.caption)
                .foregroundColor(AppTheme.error)
            HStack {
                Button("Retry") {
                    Task {
                        try? container.downloadQueue.requeue([resource])
                        container.startSync()
                    }
                }
                .buttonStyle(.borderless)
                Button("Remove") {
                    Task { try? container.downloadQueue.cancel(resourceId: resource.resourceId) }
                }
                .buttonStyle(.borderless)
            }
        }
    }

    private func completedRow(_ resource: ResourceEntity) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("\(resource.kind): \(resource.name.isEmpty ? "lesson \(resource.lessonId)" : resource.name)")
                .lineLimit(1)
            HStack {
                Text(Self.formatBytes(resource.bytesTotal))
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                Spacer()
                Button("Delete") {
                    Task { try? container.downloadQueue.deleteDownloaded(resourceId: resource.resourceId) }
                }
                .buttonStyle(.borderless)
            }
        }
    }

    static func formatBytes(_ bytes: Int64) -> String {
        switch bytes {
        case let b where b >= 1024 * 1024 * 1024: return "\(b / (1024 * 1024 * 1024)) GB"
        case let b where b >= 1024 * 1024: return "\(b / (1024 * 1024)) MB"
        case let b where b > 0: return "\(b / 1024) KB"
        default: return "—"
        }
    }
}

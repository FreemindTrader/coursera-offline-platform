import SwiftUI
import UIKit

/// Port of `android/.../ui/settings/SettingsScreen.kt`.
struct SettingsScreen: View {
    @EnvironmentObject var container: AppContainer

    @State private var serverUrl: String = ""
    @State private var result = ""
    @State private var error = ""
    @State private var deviceStatus = "…"
    @State private var pairingError = ""

    var body: some View {
        Form {
            Section("Settings") {
                VStack(alignment: .leading, spacing: 4) {
                    TextField("Server URL (NAS)", text: $serverUrl)
                        .keyboardType(.URL)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                    Text("LAN: http://10.86.12.88:8484 · HTTPS recommended for any non-LAN host. "
                        + "Cleartext HTTP is allowed only for local-network hosts.")
                        .font(.caption)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                }
                HStack(spacing: 12) {
                    Button("Test Connection") { testConnection() }
                        .buttonStyle(.borderedProminent)
                    Button("Sync Progress Now") { syncProgress() }
                        .buttonStyle(.bordered)
                }
                ErrorBanner(message: error)
                if !result.isEmpty {
                    Text(result).foregroundColor(AppTheme.secondary)
                }
            }

            Section {
                Toggle("Wi-Fi only downloads (recommended)",
                       isOn: Binding(get: { container.settings.settings.wifiOnly },
                                     set: { container.settings.setWifiOnly($0) }))
                Toggle("Auto-sync learning progress on reconnect",
                       isOn: Binding(get: { container.settings.settings.autoSyncProgress },
                                     set: { container.settings.setAutoSyncProgress($0) }))
                Toggle("Default to videos only when selecting lessons",
                       isOn: Binding(get: { container.settings.settings.videoOnlyDefault },
                                     set: { container.settings.setVideoOnlyDefault($0) }))
            }

            Section("Download concurrency (cellular/remote)") {
                Text("On the same Wi-Fi/LAN as the server all files download in parallel at full speed.")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                HStack(spacing: 8) {
                    ForEach(1...4, id: \.self) { value in
                        Button {
                            container.settings.setConcurrency(value)
                        } label: {
                            Text("\(value)\(value == container.settings.settings.concurrency ? " ✓" : "")")
                                .padding(.horizontal, 12)
                                .padding(.vertical, 6)
                                .background(AppTheme.surfaceVariant)
                                .cornerRadius(8)
                        }
                        .buttonStyle(.plain)
                    }
                }
            }

            Section("Device key pairing") {
                Text(deviceStatus)
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                if !pairingError.isEmpty {
                    Text(pairingError)
                        .font(.caption)
                        .foregroundColor(AppTheme.error)
                }
                HStack(spacing: 12) {
                    Button("Pair with server") { pair() }
                        .buttonStyle(.borderedProminent)
                    Button("Remove key") {
                        container.deviceAuth.unpair()
                        deviceStatus = "Not paired"
                    }
                    .buttonStyle(.bordered)
                }
                Text("Pairing works on the same Wi-Fi/LAN only. The server transfers a private "
                    + "key to this phone once; afterwards this phone signs challenges "
                    + "automatically — no username or password is ever used.")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
            }

            Section {
                Text("Downloads are stored in app-private storage and survive restarts. "
                    + "Deleting content on the phone never deletes NAS content. "
                    + "Coursera cookies are never stored on this device.")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
            }
        }
        .scrollContentBackground(.hidden)
        .background(AppTheme.background)
        .foregroundStyle(AppTheme.onBackground)
        .onAppear {
            serverUrl = container.settings.settings.serverUrl
            let credentials = container.deviceKeys.credentials()
            deviceStatus = credentials.map {
                "Paired as \"\($0.deviceName)\" (device \($0.deviceId))"
            } ?? "Not paired"
        }
    }

    private func testConnection() {
        error = ""
        result = ""
        let url = serverUrl.trimmingCharacters(in: .whitespaces)
        guard ServerUrlValidation.isValid(url) else {
            error = "Enter a valid http(s) URL, e.g. http://10.86.12.88:8484"
            return
        }
        container.settings.setServerUrl(url)
        Task {
            do {
                let health = try await container.api.health()
                result = "Connected: \(health.courses) courses, \(health.lessons) lessons "
                    + "(v\(health.version))"
            } catch {
                self.error = "Connection failed: \(error.localizedDescription)"
            }
        }
    }

    private func syncProgress() {
        Task {
            let synced = await container.progressSyncer.syncPending()
            result = "Progress synced: \(synced) change(s)"
        }
    }

    private func pair() {
        pairingError = ""
        let deviceName = UIDevice.current.model
        Task {
            do {
                let deviceId = try await container.deviceAuth.pair(name: deviceName)
                deviceStatus = "Paired (device \(deviceId)) — private key stored on this phone"
            } catch {
                pairingError = "Pairing failed: \(error.localizedDescription) "
                    + "(pairing requires the same Wi-Fi/LAN as the server)"
            }
        }
    }
}

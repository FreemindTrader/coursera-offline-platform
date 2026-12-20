import Foundation

/// Server URL validation, ported from `android/.../ui/settings/SettingsScreen.kt`
/// (`isValidServerUrl`). Cleartext HTTP is allowed only for private/loopback
/// addresses and local names; public hosts must use HTTPS. URL credentials are
/// rejected.
enum ServerUrlValidation {
    static func isValid(_ url: String) -> Bool {
        guard let components = URLComponents(string: url.trimmingCharacters(in: .whitespaces)) else {
            return false
        }
        guard components.scheme == "http" || components.scheme == "https" else { return false }
        if let user = components.user, !user.isEmpty { return false }
        if let password = components.password, !password.isEmpty { return false }
        guard let host = components.host, !host.isEmpty else { return false }
        if components.scheme == "http" {
            return isPrivateHost(host) || host == "localhost" || host.hasSuffix(".local")
        }
        return true
    }

    /// IPv4 private/loopback and bare local names, mirroring the server rules.
    static func isPrivateHost(_ host: String) -> Bool {
        let parts = host.split(separator: ".").compactMap { Int($0) }
        guard parts.count == 4 else { return false }
        return parts[0] == 10
            || (parts[0] == 192 && parts[1] == 168)
            || (parts[0] == 172 && (16...31).contains(parts[1]))
            || parts[0] == 127
    }
}

import Foundation
import CryptoKit
import Security

/// Stores the paired-device credentials: the server-generated private key
/// (transferred exactly once during LAN pairing) and the current bearer session
/// token. The private key and token live in the iOS Keychain; the device id/name
/// live in UserDefaults — mirroring the Android DataStore-backed DeviceKeyStore.
final class DeviceKeyStore {
    struct Credentials {
        var deviceId: Int
        var deviceName: String
        var privateKeyPem: String
    }

    struct Session {
        var token: String
        var expiresAtEpochMillis: Int64
    }

    private let defaults: UserDefaults
    private let service: String

    init(defaults: UserDefaults = .standard, service: String = "com.freemind.courseraoffline.device") {
        self.defaults = defaults
        self.service = service
    }

    // MARK: - Credentials

    func credentials() -> Credentials? {
        guard let key = readKeychain("device_private_key_pem"),
              let idStr = defaults.string(forKey: "device_id"),
              let id = Int(idStr) else { return nil }
        return Credentials(deviceId: id,
                           deviceName: defaults.string(forKey: "device_name") ?? "",
                           privateKeyPem: key)
    }

    func hasPrivateKey() -> Bool { credentials() != nil }

    func storePairing(deviceId: Int, deviceName: String, privateKeyPem: String) {
        defaults.set(String(deviceId), forKey: "device_id")
        defaults.set(deviceName, forKey: "device_name")
        writeKeychain("device_private_key_pem", privateKeyPem)
        // A new pairing invalidates any previously stored session.
        deleteKeychain("device_token")
        defaults.removeObject(forKey: "device_token_expires_at")
    }

    // MARK: - Session

    func session() -> Session? {
        guard let token = readKeychain("device_token") else { return nil }
        let expires = Int64(defaults.double(forKey: "device_token_expires_at"))
        return Session(token: token, expiresAtEpochMillis: expires)
    }

    func isTokenFresh(now: Int64 = Int64(Date().timeIntervalSince1970 * 1000)) -> Bool {
        guard let s = session() else { return false }
        return s.expiresAtEpochMillis > now + Self.freshMarginMillis
    }

    func storeSession(token: String, expiresAtEpochMillis: Int64) {
        writeKeychain("device_token", token)
        defaults.set(Double(expiresAtEpochMillis), forKey: "device_token_expires_at")
    }

    func clear() {
        defaults.removeObject(forKey: "device_id")
        defaults.removeObject(forKey: "device_name")
        defaults.removeObject(forKey: "device_token_expires_at")
        deleteKeychain("device_private_key_pem")
        deleteKeychain("device_token")
    }

    static let freshMarginMillis: Int64 = 5 * 60 * 1000

    // MARK: - Keychain

    private func readKeychain(_ account: String) -> String? {
        var query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne,
        ]
        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        guard status == errSecSuccess, let data = item as? Data else { return nil }
        return String(data: data, encoding: .utf8)
    }

    private func writeKeychain(_ account: String, _ value: String) {
        deleteKeychain(account)
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
            kSecValueData as String: Data(value.utf8),
            kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlock,
        ]
        SecItemAdd(query as CFDictionary, nil)
    }

    private func deleteKeychain(_ account: String) {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
        ]
        SecItemDelete(query as CFDictionary)
    }
}

/// SSH-like device authentication against the NAS.
///
/// Port of `android/.../data/auth/DeviceAuthClient.kt`. Pairing (LAN only): the
/// server generates an ECDSA P-256 key pair and transfers the private key to this
/// device exactly once. Anywhere afterwards, this client proves its identity by
/// signing a server nonce — no username/password involved.
final class DeviceAuthClient: @unchecked Sendable {
    private let keyStore: DeviceKeyStore
    private let serverUrlProvider: @Sendable () async -> String
    private let session: URLSession

    init(keyStore: DeviceKeyStore,
         serverUrlProvider: @escaping @Sendable () async -> String,
         session: URLSession? = nil) {
        self.keyStore = keyStore
        self.serverUrlProvider = serverUrlProvider
        if let session {
            self.session = session
        } else {
            let config = URLSessionConfiguration.default
            config.timeoutIntervalForRequest = 15
            config.timeoutIntervalForResource = 60
            self.session = URLSession(configuration: config)
        }
    }

    enum DeviceAuthError: LocalizedError {
        case pairingFailed(Int, String)
        case challengeFailed(Int, String)
        case verifyFailed(Int, String)
        case notPaired

        var errorDescription: String? {
            switch self {
            case let .pairingFailed(code, body): return "Pairing failed: HTTP \(code) \(body)"
            case let .challengeFailed(code, body): return "Challenge failed: HTTP \(code) \(body)"
            case let .verifyFailed(code, body): return "Verify failed: HTTP \(code) \(body)"
            case .notPaired: return "Device is not paired"
            }
        }
    }

    /// Pair while on the same network as the server. Returns the device id.
    func pair(name: String) async throws -> Int {
        let base = try await base()
        var request = URLRequest(url: URL(string: base + "/api/device/pair")!)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(DevicePairIn(name: name))
        let (data, response) = try await session.data(for: request)
        let http = response as! HTTPURLResponse
        guard (200..<300).contains(http.statusCode) else {
            throw DeviceAuthError.pairingFailed(
                http.statusCode, String(data: data, encoding: .utf8) ?? "")
        }
        let paired = try JSONDecoder().decode(DevicePairOut.self, from: data)
        keyStore.storePairing(deviceId: paired.deviceId,
                              deviceName: paired.name,
                              privateKeyPem: paired.privateKeyPem)
        return paired.deviceId
    }

    /// Runs one challenge → sign → verify round and caches the session token.
    func authenticate() async throws -> String {
        guard let credentials = keyStore.credentials() else {
            throw DeviceAuthError.notPaired
        }
        let base = try await base()

        var challengeRequest = URLRequest(url: URL(string: base + "/api/device/challenge")!)
        challengeRequest.httpMethod = "POST"
        challengeRequest.setValue("application/json", forHTTPHeaderField: "Content-Type")
        challengeRequest.httpBody = try JSONEncoder().encode(DeviceChallengeIn(deviceId: credentials.deviceId))
        let (challengeData, challengeResponse) = try await session.data(for: challengeRequest)
        guard let challengeHttp = challengeResponse as? HTTPURLResponse,
              (200..<300).contains(challengeHttp.statusCode) else {
            let code = (challengeResponse as? HTTPURLResponse)?.statusCode ?? -1
            throw DeviceAuthError.challengeFailed(code, String(data: challengeData, encoding: .utf8) ?? "")
        }
        let nonce = try JSONDecoder().decode(DeviceChallengeOut.self, from: challengeData).nonce

        let signature = try DeviceAuthSigner.sign(privateKeyPem: credentials.privateKeyPem, nonce: nonce)
        var verifyRequest = URLRequest(url: URL(string: base + "/api/device/verify")!)
        verifyRequest.httpMethod = "POST"
        verifyRequest.setValue("application/json", forHTTPHeaderField: "Content-Type")
        verifyRequest.httpBody = try JSONEncoder().encode(
            DeviceVerifyIn(deviceId: credentials.deviceId, nonce: nonce, signatureB64: signature))
        let (verifyData, verifyResponse) = try await session.data(for: verifyRequest)
        guard let verifyHttp = verifyResponse as? HTTPURLResponse,
              (200..<300).contains(verifyHttp.statusCode) else {
            let code = (verifyResponse as? HTTPURLResponse)?.statusCode ?? -1
            throw DeviceAuthError.verifyFailed(code, String(data: verifyData, encoding: .utf8) ?? "")
        }
        let verified = try JSONDecoder().decode(DeviceVerifyOut.self, from: verifyData)
        let expiresAt = ISO8601Timestamp.parse(verified.expiresAt) ?? 0
        keyStore.storeSession(token: verified.token, expiresAtEpochMillis: expiresAt)
        return verified.token
    }

    func unpair() { keyStore.clear() }

    /// Fresh cached token, or nil when there is nothing usable (never blocks on network).
    func cachedToken() async -> String? {
        keyStore.isTokenFresh() ? keyStore.session()?.token : nil
    }

    func canAuthenticate() -> Bool { keyStore.hasPrivateKey() }

    private func base() async throws -> String {
        let url = await serverUrlProvider().trimmingCharacters(in: .whitespaces)
        guard URL(string: url) != nil else { throw APIError.invalidServerUrl(url) }
        return String(url.trimmedSuffix("/"))
    }
}

private extension String {
    func trimmedSuffix(_ suffix: String) -> Substring {
        var s = self[...]
        while s.hasSuffix(suffix) {
            s = s.dropLast(suffix.count)
        }
        return s
    }
}

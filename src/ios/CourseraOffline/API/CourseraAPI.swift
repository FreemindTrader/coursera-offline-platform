import Foundation

enum APIError: LocalizedError {
    case invalidServerUrl(String)
    case http(Int, String)
    case decoding(String)
    case cancelled

    var errorDescription: String? {
        switch self {
        case let .invalidServerUrl(url):
            return "Invalid server URL: \(url)"
        case let .http(code, body):
            return "HTTP \(code): \(body.prefix(200))"
        case let .decoding(message):
            return "Bad response: \(message)"
        case .cancelled:
            return "Cancelled"
        }
    }
}

/// Typed client for the verified NAS API, ported from `android/.../CourseraApi.kt`
/// (Retrofit) to async/await URLSession. Attaches the device session token and
/// transparently re-authenticates once on HTTP 401.
final class CourseraAPI: @unchecked Sendable {
    private let settings: SettingsStore
    private let auth: DeviceAuthClient
    private let session: URLSession

    init(settings: SettingsStore, auth: DeviceAuthClient, session: URLSession? = nil) {
        self.settings = settings
        self.auth = auth
        if let session {
            self.session = session
        } else {
            let config = URLSessionConfiguration.default
            config.timeoutIntervalForRequest = 30
            config.timeoutIntervalForResource = 120
            config.requestCachePolicy = .reloadIgnoringLocalCacheData
            self.session = URLSession(configuration: config)
        }
    }

    // MARK: - Request plumbing

    func buildRequest(path: String, query: [URLQueryItem] = [], method: String = "GET",
                      body: Data? = nil, token: String?) throws -> URLRequest {
        let base = settings.serverUrl.trimmingCharacters(in: .whitespaces)
        guard let components = URLComponents(string: base) else {
            throw APIError.invalidServerUrl(base)
        }
        var request = URLRequest(url: components.url!
            .appendingPathComponent(path, isDirectory: false))
        request.httpMethod = method
        request.httpBody = body
        if let body {
            request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        }
        if let token {
            request.setValue("Device \(token)", forHTTPHeaderField: "Authorization")
        }
        if !query.isEmpty {
            let comps = URLComponents(url: request.url!, resolvingAgainstBaseURL: false)!
            request.url = comps.url!.appending(queryItems: query)
        }
        return request
    }

    private func execute(_ request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        var request = request
        let token = await auth.cachedToken()
        if let token {
            request.setValue("Device \(token)", forHTTPHeaderField: "Authorization")
        }
        let (data, response) = try await session.data(for: request)
        let http = response as! HTTPURLResponse
        if http.statusCode == 401, await auth.canAuthenticate() {
            if let fresh = try? await auth.authenticate() {
                request.setValue("Device \(fresh)", forHTTPHeaderField: "Authorization")
                let (retryData, retryResponse) = try await session.data(for: request)
                let retryHttp = retryResponse as! HTTPURLResponse
                guard (200..<300).contains(retryHttp.statusCode) else {
                    throw APIError.http(retryHttp.statusCode,
                                        String(data: retryData, encoding: .utf8) ?? "")
                }
                return (retryData, retryHttp)
            }
        }
        guard (200..<300).contains(http.statusCode) else {
            throw APIError.http(http.statusCode, String(data: data, encoding: .utf8) ?? "")
        }
        return (data, http)
    }

    private static let decoder: JSONDecoder = {
        let d = JSONDecoder()
        return d
    }()

    private func decode<T: Decodable>(_ type: T.Type, from data: Data) throws -> T {
        do {
            return try Self.decoder.decode(type, from: data)
        } catch {
            throw APIError.decoding("\(T.self): \(error)")
        }
    }

    func get<T: Decodable>(_ path: String, query: [URLQueryItem] = []) async throws -> T {
        let request = try buildRequest(path: path, query: query, token: nil)
        let (data, _) = try await execute(request)
        return try decode(T.self, from: data)
    }

    func post<T: Decodable>(_ path: String, body: Data) async throws -> T {
        let request = try buildRequest(path: path, method: "POST", body: body, token: nil)
        let (data, _) = try await execute(request)
        return try decode(T.self, from: data)
    }

    func put<T: Decodable>(_ path: String, body: Data) async throws -> T {
        let request = try buildRequest(path: path, method: "PUT", body: body, token: nil)
        let (data, _) = try await execute(request)
        return try decode(T.self, from: data)
    }

    /// Raw bytes for non-JSON endpoints (subtitles, reading, artwork, poster).
    func getData(_ path: String, query: [URLQueryItem] = []) async throws -> Data {
        let request = try buildRequest(path: path, query: query, token: nil)
        let (data, _) = try await execute(request)
        return data
    }

    private func jsonBody(_ payload: some Encodable) throws -> Data {
        try JSONEncoder().encode(payload)
    }

    // MARK: - Endpoints (paths match CourseraApi.kt exactly)

    func health() async throws -> HealthOut { try await get("api/health") }

    func courses(limit: Int = 200, offset: Int = 0) async throws -> CourseListOut {
        try await get("api/library/courses", query: [
            URLQueryItem(name: "limit", value: String(limit)),
            URLQueryItem(name: "offset", value: String(offset)),
        ])
    }

    func course(_ courseId: Int) async throws -> CourseDetailOut {
        try await get("api/library/courses/\(courseId)")
    }

    func lessonResources(_ lessonId: Int) async throws -> [ResourceOut] {
        try await get("api/library/lessons/\(lessonId)/resources")
    }

    func subtitles(lessonId: Int, language: String?) async throws -> Data {
        var query: [URLQueryItem] = []
        if let language {
            query.append(URLQueryItem(name: "language", value: language))
        }
        return try await getData("api/library/lessons/\(lessonId)/subtitles", query: query)
    }

    func reading(lessonId: Int) async throws -> Data {
        try await getData("api/library/lessons/\(lessonId)/reading")
    }

    func transcript(lessonId: Int) async throws -> Data {
        try await getData("api/library/lessons/\(lessonId)/transcript")
    }

    func artwork(courseId: Int) async throws -> Data {
        try await getData("api/artwork/\(courseId)")
    }

    func lessonProgress(_ lessonId: Int) async throws -> ProgressOut {
        try await get("api/progress/lessons/\(lessonId)")
    }

    func putLessonProgress(_ lessonId: Int, payload: ProgressUpdate) async throws -> ProgressOut {
        try await put("api/progress/lessons/\(lessonId)", body: try jsonBody(payload))
    }

    func courseProgress(_ courseId: Int) async throws -> CourseProgressOut {
        try await get("api/progress/courses/\(courseId)")
    }

    func programs() async throws -> ProgramListOut { try await get("api/library/programs") }

    func enrolled(q: String? = nil, refresh: Int = 0) async throws -> EnrolledOut {
        var query = [URLQueryItem(name: "refresh", value: String(refresh))]
        if let q {
            query.append(URLQueryItem(name: "q", value: q))
        }
        return try await get("api/coursera/enrolled", query: query)
    }

    func authStatus(validate: Int = 0) async throws -> AuthStatusOut {
        try await get("api/auth/status",
                      query: [URLQueryItem(name: "validate", value: String(validate))])
    }

    func settings() async throws -> SettingsOut { try await get("api/settings") }

    func downloads() async throws -> [DownloadJobOut] { try await get("api/downloads") }

    func createDownload(_ payload: DownloadCreateIn) async throws -> DownloadJobOut {
        try await post("api/downloads", body: try jsonBody(payload))
    }

    func cancelDownload(_ jobId: Int) async throws -> DownloadJobOut {
        try await post("api/downloads/\(jobId)/cancel", body: Data("{}".utf8))
    }

    func retryDownload(_ jobId: Int) async throws -> DownloadJobOut {
        try await post("api/downloads/\(jobId)/retry", body: Data("{}".utf8))
    }

    /// Server-side poster cache (Coursera CDN is never hotlinked).
    func poster(slug: String, type: String = "course") async throws -> Data {
        try await getData("api/coursera/poster/\(slug)",
                          query: [URLQueryItem(name: "type", value: type)])
    }

    // ---- Device key authentication -------------------------------------------

    func pairDevice(_ payload: DevicePairIn) async throws -> DevicePairOut {
        try await post("api/device/pair", body: try jsonBody(payload))
    }

    func deviceChallenge(_ payload: DeviceChallengeIn) async throws -> DeviceChallengeOut {
        try await post("api/device/challenge", body: try jsonBody(payload))
    }

    func deviceVerify(_ payload: DeviceVerifyIn) async throws -> DeviceVerifyOut {
        try await post("api/device/verify", body: try jsonBody(payload))
    }
}

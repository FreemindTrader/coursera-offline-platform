import SwiftUI
import WebKit

/// Offline reading view. The document is cached from
/// `/api/library/lessons/{id}/reading` together with its referenced image/style
/// assets; asset references are rewritten to local `file://` paths. JavaScript is
/// disabled (CSP-equivalent, matching the hardened Android WebView).
/// Port of `android/.../ui/reading/ReadingScreen.kt`.
struct ReadingScreen: View {
    @EnvironmentObject var container: AppContainer
    @Environment(\.dismiss) private var dismiss
    let lessonId: Int

    @State private var state: ReadingState = .loading

    var body: some View {
        Group {
            switch state {
            case .loading:
                VStack { Spacer(); ProgressView(); Spacer() }
                    .background(AppTheme.background)
            case .ready(let html, let baseURL):
                VStack(spacing: 0) {
                    HStack {
                        Button("Back") { dismiss() }
                        Spacer()
                    }
                    .padding(8)
                    WebView(html: html, baseURL: baseURL)
                }
                .background(Color.white)
            case .unavailable(let message):
                VStack(alignment: .leading, spacing: 12) {
                    Text("Reading").font(.headline)
                    Text(message).foregroundColor(AppTheme.onSurfaceVariant)
                    Button("Back") { dismiss() }
                }
                .padding(24)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                .background(AppTheme.background)
            }
        }
        .onAppear(perform: load)
        .navigationBarTitleDisplayMode(.inline)
        .foregroundStyle(AppTheme.onBackground)
    }
}

enum ReadingState {
    case loading
    case ready(html: String, baseURL: URL?)
    case unavailable(message: String)
}

struct WebView: UIViewRepresentable {
    let html: String
    let baseURL: URL?

    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        // CSP-equivalent: no untrusted JS, no arbitrary file access.
        config.preferences.javaScriptEnabled = false
        let webView = WKWebView(frame: .zero, configuration: config)
        webView.backgroundColor = .white
        return webView
    }

    func updateUIView(_ webView: WKWebView, context: Context) {
        webView.loadHTMLString(html, baseURL: baseURL)
    }
}

extension ReadingScreen {
    private func load() {
        Task.detached(priority: .userInitiated) {
            let result = await Self.loadOrCacheReading(container: container, lessonId: lessonId)
            await MainActor.run { state = result }
        }
    }

    /// Cached-when-online: reuse the stored reading if present, else fetch and
    /// rewrite. Port of `loadOrCacheReading`.
    static func loadOrCacheReading(container: AppContainer,
                                   lessonId: Int) async -> ReadingState {
        let dao = CourseDao(db: container.db)
        guard let lesson = try? dao.lesson(lessonId) else {
            return .unavailable(message: "Lesson not cached on this phone.")
        }
        let courseId = lesson.courseId
        let file = container.files.readingFile(courseId, lessonId)
        if let cached = try? String(contentsOf: file, encoding: .utf8) {
            return .ready(html: cached,
                          baseURL: container.files.assetsDir(courseId, lessonId))
        }
        let serverUrl = container.settings.settings.serverUrl
        do {
            let html = try await container.api.reading(lessonId: lessonId)
            let assetsDir = container.files.assetsDir(courseId, lessonId)
            let rewritten = try await Self.rewriteAndCacheAssets(
                html: String(decoding: html, as: UTF8.self),
                courseId: courseId,
                assetsDir: assetsDir,
                serverUrl: serverUrl,
                fetch: { path in
                    // API paths are relative (no leading slash) — see CourseraAPI.
                    try await container.api.getData(String(path.dropFirst()))
                })
            try rewritten.write(to: file, atomically: true, encoding: .utf8)
            return .ready(html: rewritten, baseURL: assetsDir)
        } catch {
            let message: String
            if let apiError = error as? APIError, case let .http(code, _) = apiError {
                message = code == 404
                    ? "This lesson has no reading content." : "Server error \(code)."
            } else {
                message = "Offline: this reading has not been downloaded yet."
            }
            return .unavailable(message: message)
        }
    }

    /// Rewrite /api/library/courses/{id}/asset/... references to local files,
    /// caching each asset. Port of `rewriteAndCacheAssets`.
    static func rewriteAndCacheAssets(html: String,
                                      courseId: Int,
                                      assetsDir: URL,
                                      serverUrl: String,
                                      fetch: @escaping (String) async throws -> Data) async throws -> String {
        try FileManager.default.createDirectory(at: assetsDir,
                                                withIntermediateDirectories: true)
        let pattern = "(src|href)\\s*=\\s*([\"'])([^\"']*(?:%2F|/))?(api/library/courses/\\d+/asset/[^\"']*)\\2"
        let regex = try NSRegularExpression(pattern: pattern)
        let ns = html as NSString
        let matches = regex.matches(in: html, range: NSRange(location: 0, length: ns.length))
        var rewritten = html

        // Collect replacements first (await inside match replacement is awkward).
        struct Replacement {
            var range: NSRange
            var text: String
        }
        var replacements: [Replacement] = []
        for match in matches.reversed() {
            let attribute = ns.substring(with: match.range(at: 1))
            let quote = ns.substring(with: match.range(at: 2))
            let relative = ns.substring(with: match.range(at: 4))
            let decoded = relative.replacingOccurrences(of: "+", with: "%20")
                .removingPercentEncoding ?? relative
            let prefix = "api/library/courses/\(courseId)/asset/"
            let assetPath = decoded.hasPrefix(prefix)
                ? String(decoded.dropFirst(prefix.count)) : decoded
            let target = assetsDir.appendingPathComponent(
                assetPath.replacingOccurrences(of: "/", with: "_"))
            do {
                let size = (try? target.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0
                if !FileManager.default.fileExists(atPath: target.path) || size == 0 {
                    let path = "/api/library/courses/\(courseId)/asset/\(assetPath)"
                    let data = try await fetch(path)
                    try data.write(to: target)
                }
                if FileManager.default.fileExists(atPath: target.path) {
                    replacements.append(Replacement(
                        range: match.range,
                        text: "\(attribute)=\(quote)\(target.absoluteString)\(quote)"))
                }
            } catch {
                // Asset unavailable: keep the original reference.
            }
        }
        for replacement in replacements {
            rewritten = (rewritten as NSString).replacingCharacters(
                in: replacement.range, with: replacement.text)
        }
        return rewritten
    }
}

private extension String {
    var trimmedSlash: String {
        var s = Substring(self)
        while s.hasSuffix("/") { s = s.dropLast() }
        return String(s)
    }
}

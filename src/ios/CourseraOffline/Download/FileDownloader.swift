import Foundation

/// Streams a resource from the NAS to app-private storage with HTTP Range resume.
///
/// Port of `android/.../download/FileDownloader.kt`. Resume protocol (verified
/// against the live backend):
///  1. If a `.part` file exists with prior validators (ETag / Last-Modified), send
///     `Range: bytes=<len>-` and require `206` + a matching `Content-Range` start
///     before appending.
///  2. Any mismatch → delete the `.part` file and restart from byte 0 (never corrupt).
///  3. On success, validate the final size against `Content-Length`, then atomically
///     rename `.part` to the final file.
final class FileDownloader: @unchecked Sendable {
    struct Result {
        var file: URL
        var bytesTotal: Int64
        var etag: String?
        var lastModified: String?
    }

    private let session: URLSession
    private let baseUrlProvider: @Sendable () -> String

    init(session: URLSession? = nil, baseUrlProvider: @escaping @Sendable () -> String) {
        if let session {
            self.session = session
        } else {
            let config = URLSessionConfiguration.default
            config.timeoutIntervalForRequest = 15
            config.timeoutIntervalForResource = 300
            config.requestCachePolicy = .reloadIgnoringLocalCacheData
            self.session = URLSession(configuration: config)
        }
        self.baseUrlProvider = baseUrlProvider
    }

    func download(remotePath: String,
                  destination: URL,
                  existingPart: URL?,
                  existingEtag: String?,
                  existingLastModified: String?,
                  isCancelled: @escaping @Sendable () -> Bool,
                  onProgress: @escaping @Sendable (Int64, Int64) -> Void) async throws -> Result {
        let part = destination.deletingLastPathComponent()
            .appendingPathComponent(destination.lastPathComponent + ".part")
        var resumeFrom: Int64 = 0
        if let existingPart,
           FileManager.default.fileExists(atPath: existingPart.path),
           existingEtag != nil || existingLastModified != nil {
            let attrs = try? FileManager.default.attributesOfItem(atPath: existingPart.path)
            resumeFrom = (attrs?[.size] as? NSNumber)?.int64Value ?? 0
        }

        var request = URLRequest(url: URL(string: baseUrlProvider().trimmedSlash + remotePath)!)
        request.httpMethod = "GET"
        if resumeFrom > 0 {
            request.setValue("bytes=\(resumeFrom)-", forHTTPHeaderField: "Range")
            // Validators from the prior request prove the file identity.
            if let existingEtag {
                request.setValue(existingEtag, forHTTPHeaderField: "If-Range")
            } else if let existingLastModified {
                request.setValue(existingLastModified, forHTTPHeaderField: "If-Range")
            }
        }

        let (bytes, response) = try await session.bytes(for: request)
        let http = response as! HTTPURLResponse
        guard (200..<300).contains(http.statusCode) else {
            throw FileDownloaderError.http(http.statusCode, remotePath)
        }
        let etag = http.value(forHTTPHeaderField: "ETag")
        let lastModified = http.value(forHTTPHeaderField: "Last-Modified")

        var effectiveResume = resumeFrom
        let resuming = resumeFrom > 0
        if resuming {
            if http.statusCode != 206 {
                // Server ignored the range or the file changed — restart safely.
                try? FileManager.default.removeItem(at: part)
                effectiveResume = 0
            } else {
                guard let contentRange = http.value(forHTTPHeaderField: "Content-Range") else {
                    throw FileDownloaderError.noContentRange(remotePath)
                }
                // Accept both "bytes=N-..." and the space form "bytes N-M/total"
                // (Starlette/uvicorn emit the space form).
                let rangeStart = Self.parseContentRangeStart(contentRange)
                if rangeStart != resumeFrom {
                    try? FileManager.default.removeItem(at: part)
                    effectiveResume = 0
                }
            }
        }

        var contentLength: Int64 = -1
        if http.statusCode == 206 {
            contentLength = Self.parseContentRangeTotal(http.value(forHTTPHeaderField: "Content-Range"))
                ?? (effectiveResume + (http.expectedContentLength))
        } else {
            contentLength = Int64(http.expectedContentLength)
        }

        // Append when a valid resume is in flight; overwrite otherwise.
        var bytesDone = effectiveResume
        if !FileManager.default.fileExists(atPath: part.path) {
            FileManager.default.createFile(atPath: part.path, contents: nil)
        }
        let fileHandle = try FileHandle(forWritingTo: part)
        defer { try? fileHandle.close() }
        if effectiveResume > 0 {
            try? fileHandle.seek(toOffset: UInt64(effectiveResume))
        } else {
            try? fileHandle.truncate(atOffset: 0)
        }
        let chunkSize = 64 * 1024
        var buffer = Data()
        buffer.reserveCapacity(chunkSize)
        for try await byte in bytes {
            if isCancelled() { throw FileDownloaderError.cancelled }
            buffer.append(byte)
            if buffer.count >= chunkSize {
                try fileHandle.write(contentsOf: buffer)
                bytesDone += Int64(buffer.count)
                if contentLength > 0 {
                    onProgress(bytesDone, contentLength)
                }
                buffer.removeAll(keepingCapacity: true)
            }
        }
        if !buffer.isEmpty {
            try fileHandle.write(contentsOf: buffer)
            bytesDone += Int64(buffer.count)
            if contentLength > 0 {
                onProgress(bytesDone, contentLength)
            }
        }

        if contentLength > 0 && bytesDone != contentLength {
            throw FileDownloaderError.sizeMismatch(remotePath, bytesDone, contentLength)
        }
        try FileManager.default.removeItem(at: destination)
        try FileManager.default.moveItem(at: part, to: destination)
        return Result(file: destination, bytesTotal: bytesDone, etag: etag,
                      lastModified: lastModified)
    }

    enum FileDownloaderError: LocalizedError {
        case http(Int, String)
        case noContentRange(String)
        case sizeMismatch(String, Int64, Int64)
        case cancelled

        var errorDescription: String? {
            switch self {
            case let .http(code, path): return "HTTP \(code) for \(path)"
            case let .noContentRange(path): return "206 without Content-Range for \(path)"
            case let .sizeMismatch(path, got, want):
                return "Size mismatch for \(path): got \(got) of \(want)"
            case .cancelled: return "cancelled"
            }
        }
    }

    static func parseContentRangeTotal(_ value: String?) -> Int64? {
        guard let value, let total = value.split(separator: "/").last,
              let n = Int64(total.trimmingCharacters(in: .whitespaces)), n > 0 else { return nil }
        return n
    }

    static func parseContentRangeStart(_ value: String) -> Int64? {
        guard let match = value.range(of: "bytes[=\\s]+(\\d+)-",
                                      options: .regularExpression) else { return nil }
        let part = value[match]
            .replacingOccurrences(of: "bytes", with: "")
            .trimmingCharacters(in: CharacterSet(charactersIn: "= \t"))
        return Int64(part.split(separator: "-").first ?? "")
    }
}

private extension String {
    var trimmedSlash: String {
        var s = Substring(self)
        while s.hasSuffix("/") { s = s.dropLast() }
        return String(s)
    }
}

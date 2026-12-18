import Foundation

/// File layout for downloaded content in app-private storage.
///
/// Ported 1:1 from `android/.../data/repo/LibraryRepository.kt` (`FileLayout`):
/// `library/{courseId}/{lessonId}/{resourceId}{ext}` plus per-course artwork and
/// per-lesson subtitle/reading caches. Files live in the app's Documents
/// directory (excluded from iCloud backups — media is re-downloadable).
final class FileLayout: @unchecked Sendable {
    let root: URL

    init(documentsDirectory: URL? = nil) {
        let base = documentsDirectory
            ?? FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        root = base.appendingPathComponent("library", isDirectory: true)
        try? FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
        excludeFromBackup(root)
    }

    private func excludeFromBackup(_ url: URL) {
        var resource = URLResourceValues()
        resource.isExcludedFromBackup = true
        var mutable = url
        try? mutable.setResourceValues(resource)
    }

    func courseDir(_ courseId: Int) -> URL {
        let dir = root.appendingPathComponent(String(courseId), isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir
    }

    func lessonDir(_ courseId: Int, _ lessonId: Int) -> URL {
        let dir = courseDir(courseId).appendingPathComponent(String(lessonId), isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir
    }

    func resourceFile(_ courseId: Int, _ lessonId: Int, _ resourceId: Int,
                      mime: String, name: String) -> URL {
        let ext = Self.extensionFor(mime: mime, name: name)
        return lessonDir(courseId, lessonId)
            .appendingPathComponent("\(resourceId)\(ext)")
    }

    func artworkFile(_ courseId: Int) -> URL {
        courseDir(courseId).appendingPathComponent("artwork.jpg")
    }

    func subtitlesFile(_ courseId: Int, _ lessonId: Int, language: String) -> URL {
        let lang = language.isEmpty ? "en" : language
        return lessonDir(courseId, lessonId)
            .appendingPathComponent("subtitles-\(lang).vtt")
    }

    func readingFile(_ courseId: Int, _ lessonId: Int) -> URL {
        lessonDir(courseId, lessonId).appendingPathComponent("reading.html")
    }

    func transcriptFile(_ courseId: Int, _ lessonId: Int) -> URL {
        lessonDir(courseId, lessonId).appendingPathComponent("transcript.txt")
    }

    func assetsDir(_ courseId: Int, _ lessonId: Int) -> URL {
        let dir = lessonDir(courseId, lessonId).appendingPathComponent("assets", isDirectory: true)
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir
    }

    func usageBytes() -> Int64 {
        guard let enumerator = FileManager.default.enumerator(at: root,
                                                               includingPropertiesForKeys: [.fileSizeKey]) else {
            return 0
        }
        var total: Int64 = 0
        for case let url as URL in enumerator {
            if let size = try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize {
                total += Int64(size)
            }
        }
        return total
    }

    /// Port of `extensionFor` in the Kotlin FileLayout.
    static func extensionFor(mime: String, name: String) -> String {
        let ext = (name as NSString).pathExtension
        if ext.count >= 2 && ext.count <= 5 { return ".\(ext)" }
        if mime.hasPrefix("video/") { return ".mp4" }
        if mime.hasPrefix("audio/") { return ".mp3" }
        if mime.contains("vtt") { return ".vtt" }
        if mime.contains("html") { return ".html" }
        return ""
    }
}

import Foundation

/// Parses external subtitle files (WebVTT and SubRip/SRT — the two formats the
/// repository's downloader produces) into timed cues for the player overlay.
/// Handles UTF-8 including BOM and international characters.
struct SubtitleCue: Equatable {
    var startSeconds: Double
    var endSeconds: Double
    var text: String
}

enum SubtitleParser {
    static func parse(_ content: String) -> [SubtitleCue] {
        if content.contains("-->") {
            let cues = parseCueBlocks(content)
            // WEBVTT files start with the WEBVTT header; SRT blocks use comma
            // milliseconds. Both share the same block structure.
            return cues
        }
        return []
    }

    static func parse(data: Data) -> [SubtitleCue] {
        var text = String(data: data, encoding: .utf8) ?? ""
        if text.hasPrefix("\u{FEFF}") {
            text.removeFirst()
        }
        return parse(text)
    }

    static func parseCueBlocks(_ content: String) -> [SubtitleCue] {
        var cues: [SubtitleCue] = []
        let blocks = content
            .replacingOccurrences(of: "\r\n", with: "\n")
            .components(separatedBy: "\n\n")
        for block in blocks {
            var lines = block.split(separator: "\n", omittingEmptySubsequences: false)
                .map(String.init)
            // Skip cue identifiers (VTT numeric ids / SRT numbering): every leading
            // line until the timing line.
            while let first = lines.first,
                  !first.contains("-->"),
                  !first.trimmingCharacters(in: .whitespaces).isEmpty {
                lines.removeFirst()
            }
            guard lines.first?.contains("-->") == true else { continue }
            let timingLine = lines.removeFirst()
            let times = timingLine.components(separatedBy: "-->")
            guard times.count == 2 else { continue }
            guard let start = parseTimestamp(times[0]) else { continue }
            // VTT cue settings follow the end timestamp; SRT may not.
            let endPart = times[1].split(separator: " ").first.map(String.init) ?? times[1]
            guard let end = parseTimestamp(endPart) else { continue }
            let text = lines.joined(separator: "\n")
                .replacingOccurrences(of: "<[^>]+>", with: "", options: .regularExpression)
                .trimmingCharacters(in: .whitespacesAndNewlines)
            if !text.isEmpty {
                cues.append(SubtitleCue(startSeconds: start, endSeconds: end, text: text))
            }
        }
        return cues.sorted { $0.startSeconds < $1.startSeconds }
    }

    /// "00:00:01.500" (VTT) or "00:00:01,500" (SRT) or "01:02.5" (VTT short).
    static func parseTimestamp(_ value: String) -> Double? {
        let v = value.trimmingCharacters(in: .whitespaces)
            .replacingOccurrences(of: ",", with: ".")
        let parts = v.split(separator: ":").reversed()
        guard !parts.isEmpty else { return nil }
        var seconds = 0.0
        for (i, part) in parts.enumerated() {
            guard let n = Double(part) else { return nil }
            seconds += n * pow(60.0, Double(i))
        }
        return seconds
    }

    /// The cue visible at the given playback time (nil when none).
    static func cue(at seconds: Double, in cues: [SubtitleCue]) -> SubtitleCue? {
        // Linear scan is fine: cue counts are small (hundreds per lesson).
        cues.first { seconds >= $0.startSeconds && seconds <= $0.endSeconds }
    }
}

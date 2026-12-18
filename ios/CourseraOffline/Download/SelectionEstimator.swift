import Foundation

/// Pure selection logic — testable without the app runtime.
/// Port of `android/.../download/SelectionEstimator.kt`.
enum SelectionEstimator {
    struct EstimatedSelection {
        var resources: [ResourceEntity]
        var fileCount: Int
        /// nil when the server metadata does not carry sizes.
        var estimatedBytes: Int64?
        var sizeEstimateKnown: Bool { estimatedBytes != nil }
    }

    /// Pick downloadable resources for the selected lessons.
    /// - videoOnly: true → download videos only; false → videos, subtitles,
    ///   readings (as audio narration "audio" kind too) and transcripts are
    ///   included when present.
    static func select(resourcesByLesson: [Int: [ResourceEntity]],
                       selectedLessonIds: Set<Int>,
                       videoOnly: Bool) -> EstimatedSelection {
        let wantedKinds: Set<String> = videoOnly
            ? ["video"]
            : ["video", "subtitle", "reading", "audio"]
        var chosen: [ResourceEntity] = []
        for lessonId in selectedLessonIds.sorted() {
            let items = resourcesByLesson[lessonId] ?? []
            chosen += items.filter { wantedKinds.contains($0.kind) && $0.available }
        }
        // ResourceOut carries no size; Content-Length is only known during download.
        return EstimatedSelection(resources: chosen, fileCount: chosen.count,
                                  estimatedBytes: nil)
    }
}

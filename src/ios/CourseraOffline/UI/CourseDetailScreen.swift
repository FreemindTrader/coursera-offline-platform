import SwiftUI

/// Course detail: module/lesson hierarchy with per-lesson selection for phone sync.
/// Selection is explicit — nothing downloads unless the user taps "Sync Selected".
/// Port of `android/.../ui/courses/CourseDetailScreen.kt`.
struct CourseDetailScreen: View {
    @EnvironmentObject var container: AppContainer
    let courseId: Int

    @State private var course: CourseEntity?
    @State private var lessons: [LessonEntity] = []
    @State private var allResources: [Int: [ResourceEntity]] = [:]
    @State private var selected: Set<Int> = []
    @State private var videoOnly = true
    @State private var error = ""
    @State private var syncing = false

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(course?.title ?? "Course")
                .font(.title.weight(.semibold))
            if let course {
                Text("\(course.completedCount)/\(course.lessonCount) lessons · "
                    + formatPercent(course.progressPercent))
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
            }
            ErrorBanner(message: error)

            HStack(spacing: 8) {
                Toggle("", isOn: $videoOnly)
                    .labelsHidden()
                Text("Videos only (uncheck to include subtitles, readings and narration)")
                    .font(.caption)
            }
            .padding(.vertical, 4)

            let estimate = SelectionEstimator.select(
                resourcesByLesson: allResources, selectedLessonIds: selected,
                videoOnly: videoOnly)
            Text("Selected: \(estimate.fileCount) file(s)"
                + (!estimate.sizeEstimateKnown && estimate.fileCount > 0
                    ? " · size estimate unavailable (NAS does not expose file sizes)" : ""))
                .font(.caption)
                .foregroundColor(AppTheme.onSurfaceVariant)

            Button {
                syncSelection()
            } label: {
                Text(syncing ? "Queuing…" : "Sync Selected to Phone")
                    .frame(maxWidth: .infinity)
            }
            .buttonStyle(.borderedProminent)
            .disabled(selected.isEmpty || syncing)
            .padding(.vertical, 8)

            ScrollView {
                LazyVStack(alignment: .leading, spacing: 8) {
                    let grouped = Dictionary(grouping: lessons, by: \.moduleTitle)
                    // Preserve the lesson order inside modules like the Kotlin groupBy.
                    let moduleOrder = grouped.keys
                    ForEach(Array(moduleOrder), id: \.self) { moduleTitle in
                        let moduleLessons = grouped[moduleTitle] ?? []
                        moduleHeader(moduleTitle, moduleLessons)
                        ForEach(moduleLessons) { lesson in
                            LessonRowView(
                                lesson: lesson,
                                resources: allResources[lesson.lessonId] ?? [],
                                selected: selected.contains(lesson.lessonId),
                                onSelect: {
                                    if selected.contains(lesson.lessonId) {
                                        selected.remove(lesson.lessonId)
                                    } else {
                                        selected.insert(lesson.lessonId)
                                    }
                                })
                        }
                    }
                }
            }
        }
        .padding(16)
        .background(AppTheme.background)
        .foregroundStyle(AppTheme.onBackground)
        .navigationBarTitleDisplayMode(.inline)
        .onAppear(perform: load)
        .onChange(of: container.dbVersion) { _ in load() }
    }

    private func load() {
        course = try? CourseDao(db: container.db).course(courseId)
        lessons = (try? CourseDao(db: container.db).lessonsForCourse(courseId)) ?? []
        for lesson in lessons {
            allResources[lesson.lessonId] =
                (try? CourseDao(db: container.db).resourcesForLesson(lesson.lessonId)) ?? []
        }
        videoOnly = container.settings.settings.videoOnlyDefault
        Task {
            // Offline: the cached rows above are still fully usable.
            let refreshed = await container.repository.refreshCourse(courseId)
            if refreshed {
                await MainActor.run {
                    course = try? CourseDao(db: container.db).course(courseId)
                    lessons = (try? CourseDao(db: container.db).lessonsForCourse(courseId)) ?? []
                }
            }
        }
    }

    private func syncSelection() {
        syncing = true
        error = ""
        Task {
            defer { syncing = false }
            do {
                let chosen = SelectionEstimator.select(
                    resourcesByLesson: allResources, selectedLessonIds: selected,
                    videoOnly: videoOnly)
                try container.downloadQueue.enqueue(chosen.resources)
                container.startSync()
            } catch {
                self.error = error.localizedDescription
            }
        }
    }

    private func moduleHeader(_ moduleTitle: String, _ moduleLessons: [LessonEntity]) -> some View {
        Button {
            let ids = Set(moduleLessons.map(\.lessonId))
            if ids.isSubset(of: selected) {
                selected.subtract(ids)
            } else {
                selected.formUnion(ids)
            }
        } label: {
            HStack {
                Image(systemName: idsSelected(moduleLessons) ? "checkmark.square.fill" : "square")
                    .foregroundColor(AppTheme.primary)
                Text(moduleTitle)
                    .font(.title3.weight(.semibold))
                    .frame(maxWidth: .infinity, alignment: .leading)
                Text("(\(moduleLessons.count) lessons)")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
            }
        }
        .buttonStyle(.plain)
    }

    private func idsSelected(_ moduleLessons: [LessonEntity]) -> Bool {
        Set(moduleLessons.map(\.lessonId)).isSubset(of: selected)
    }
}

/// Per-lesson row: Play (local video) / Read badges, CC flag, selection checkbox.
private struct LessonRowView: View {
    let lesson: LessonEntity
    let resources: [ResourceEntity]
    let selected: Bool
    let onSelect: () -> Void

    private var hasVideo: Bool {
        resources.contains { $0.kind == "video" && $0.state == .done }
    }

    private var downloading: Bool {
        resources.contains { $0.state == .queued || $0.state == .running }
    }

    var body: some View {
        HStack(spacing: 8) {
            Button(action: onSelect) {
                Image(systemName: selected ? "checkmark.square.fill" : "square")
                    .foregroundColor(AppTheme.primary)
            }
            .buttonStyle(.borderless)
            NavigationLink {
                hasVideo
                    ? AnyView(PlayerScreen(lessonId: lesson.lessonId))
                    : AnyView(ReadingScreen(lessonId: lesson.lessonId))
            } label: {
                VStack(alignment: .leading, spacing: 2) {
                    Text(lesson.title)
                        .font(.body)
                        .lineLimit(2)
                        .multilineTextAlignment(.leading)
                        .frame(maxWidth: .infinity, alignment: .leading)
                    Text(subtitle)
                        .font(.caption)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                }
            }
            .buttonStyle(.plain)
            if lesson.hasSubtitles {
                Text("CC")
                    .font(.caption2.weight(.bold))
                    .foregroundColor(AppTheme.secondary)
            }
            NavigationLink {
                ReadingScreen(lessonId: lesson.lessonId)
            } label: {
                Text("Read").font(.callout)
            }
            .buttonStyle(.borderless)
            NavigationLink {
                PlayerScreen(lessonId: lesson.lessonId)
            } label: {
                Text(hasVideo ? "Play" : "Offline").font(.callout)
            }
            .buttonStyle(.borderless)
            .disabled(!hasVideo)
        }
    }

    private var subtitle: String {
        var s = lesson.lessonType
        if let duration = lesson.duration {
            s += " · \(Int(duration) / 60) min"
        }
        if hasVideo { s += " · downloaded" } else if downloading { s += " · downloading…" }
        return s
    }
}

import SwiftUI

/// Offline-first Home: cached content renders instantly without any server call.
/// Port of `android/.../ui/home/HomeScreen.kt`.
struct HomeScreen: View {
    @EnvironmentObject var container: AppContainer
    let onOpenCourse: (Int) -> Void

    @State private var courses: [CourseEntity] = []
    @State private var continueWatching: [LessonEntity] = []
    @State private var pendingCount = 0
    @State private var downloads: [ResourceEntity] = []

    var body: some View {
        ScrollView {
            LazyVStack(alignment: .leading, spacing: 12) {
                Text("Home")
                    .font(.system(.largeTitle, design: .default))
                    .fontWeight(.bold)

                statusLine

                if !continueWatching.isEmpty {
                    Text("Continue Watching")
                        .font(.title3.weight(.semibold))
                    ForEach(continueWatching) { lesson in
                        ContinueRow(lesson: lesson) { onOpenCourse(lesson.courseId) }
                    }
                }

                Text("Offline Courses")
                    .font(.title3.weight(.semibold))

                if courses.isEmpty {
                    Text("Nothing downloaded yet. Open Courses to browse the NAS catalog "
                        + "(available when connected to your home network).")
                        .font(.body)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                } else {
                    ForEach(courses) { course in
                        Button {
                            onOpenCourse(course.id)
                        } label: {
                            card(course)
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
            .padding(16)
        }
        .background(AppTheme.background)
        .foregroundStyle(AppTheme.onBackground)
        .onAppear(perform: reload)
        .onChange(of: container.dbVersion) { _ in reload() }
    }

    private var statusLine: some View {
        let active = downloads.filter { $0.state == .queued || $0.state == .running }.count
        let text: String = {
            if active > 0 { return "Syncing: \(active) file(s) in progress" }
            if pendingCount > 0 {
                return "Offline: \(pendingCount) progress change(s) waiting to sync"
            }
            return "Offline library: \(courses.count) course(s) cached"
        }()
        return Text(text)
            .font(.body)
            .foregroundColor(AppTheme.onSurfaceVariant)
    }

    private func card(_ course: CourseEntity) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(course.title)
                .font(.headline)
            Text("\(course.completedCount)/\(course.lessonCount) lessons · "
                + formatPercent(course.progressPercent))
                .font(.caption)
                .foregroundColor(AppTheme.onSurfaceVariant)
            ProgressView(value: min(max(course.progressPercent, 0), 100), total: 100)
                .tint(AppTheme.progressGreen)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(AppTheme.surface)
        .cornerRadius(12)
    }

    private func reload() {
        courses = (try? container.db.queryDao().courses()) ?? []
        continueWatching = (try? container.db.queryDao().continueWatching()) ?? []
        pendingCount = (try? PendingProgressDao(db: container.db).count()) ?? 0
        downloads = (try? container.downloadQueue.downloads()) ?? []
    }
}

private struct ContinueRow: View {
    let lesson: LessonEntity
    let onTap: () -> Void

    private var fraction: Double {
        guard let duration = lesson.duration, duration > 0 else { return 0 }
        return min(max(lesson.localPositionSeconds / duration, 0), 1)
    }

    var body: some View {
        Button(action: onTap) {
            VStack(alignment: .leading, spacing: 6) {
                Text(lesson.title)
                    .font(.headline)
                    .lineLimit(1)
                Text(lesson.moduleTitle)
                    .font(.caption)
                    .lineLimit(1)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                ProgressView(value: fraction)
                    .tint(AppTheme.progressGreen)
            }
            .padding(14)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(AppTheme.surface)
            .cornerRadius(12)
        }
        .buttonStyle(.plain)
        .foregroundStyle(AppTheme.onSurface)
    }
}

extension Database {
    func queryDao() -> CourseDao { CourseDao(db: self) }
}

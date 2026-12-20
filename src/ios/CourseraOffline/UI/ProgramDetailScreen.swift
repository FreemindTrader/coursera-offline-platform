import SwiftUI

/// Program detail (web: /programs/{slug}): the specialization/certificate header
/// with its learning progress, member courses as cards, and the phone-side bulk
/// sync action. Port of `android/.../ui/courses/ProgramDetailScreen.kt`.
struct ProgramDetailScreen: View {
    @EnvironmentObject var container: AppContainer
    let collectionSlug: String
    var onOpenCourse: ((Int) -> Void)?

    @State private var program: ProgramOut?
    @State private var cached: [CourseEntity] = []
    @State private var loading = true
    @State private var serverError = ""
    @State private var syncing = false
    @State private var syncMessage = ""
    @State private var videoOnly = true

    var body: some View {
        Group {
            if loading {
                VStack { Spacer(); ProgressView(); Spacer() }
            } else if let group = resolveGroup() {
                content(group)
            } else {
                VStack(alignment: .leading, spacing: 8) {
                    Text("Program not found in your library.")
                    Button("Back") { }
                }
                .padding(16)
            }
        }
        .background(AppTheme.background)
        .foregroundStyle(AppTheme.onBackground)
        .navigationBarTitleDisplayMode(.inline)
        .onAppear(perform: load)
    }

    private func resolveGroup() -> ProgramGroup? {
        if let program {
            return ProgramGroup(collectionSlug: program.collectionSlug,
                                title: program.title, courses: program.courses)
        }
        return ProgramModel.localPrograms(nil, cached)
            .first { $0.collectionSlug == collectionSlug }
    }

    @ViewBuilder
    private func content(_ group: ProgramGroup) -> some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 8) {
                Text(group.title).font(.title.weight(.semibold))
                Text("Specialization · \(group.courseCount) courses · "
                    + "\(group.lessonCount) lessons")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                Text("Learning Progress: \(formatPercent(group.progressPercent))")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                    .padding(.top, 4)
                ProgressView(value: min(max(group.progressPercent, 0), 100), total: 100)
                    .tint(AppTheme.progressGreen)
                ErrorBanner(message: serverError)

                HStack(spacing: 8) {
                    Toggle("", isOn: $videoOnly).labelsHidden()
                    Text("Videos only (uncheck to include subtitles, readings and narration)")
                        .font(.caption)
                }
                .padding(.vertical, 4)

                Button {
                    syncAll(group)
                } label: {
                    Text(syncing ? "Queuing…"
                        : "Sync all \(group.courseCount) courses to phone")
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .disabled(syncing || group.courses.isEmpty)
                .padding(.vertical, 8)

                if !syncMessage.isEmpty {
                    Text(syncMessage).font(.caption).foregroundColor(AppTheme.primary)
                }

                Text("Courses").font(.title3.weight(.semibold)).padding(.top, 8)
                let cards = CourseCardModel.buildCourseCards(
                    enrolled: [], courses: group.courses, jobs: []).localOnlyCards
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())],
                          spacing: 12) {
                    ForEach(cards) { card in
                        CourseCardView(card: card,
                                       onOpen: { if let id = card.localCourseId {
                                           onOpenCourse?(id)
                                       } },
                                       onDownload: { _ in }, onCancel: { _ in }, onRetry: { _ in })
                    }
                }
                .padding(.vertical, 8)
            }
            .padding(16)
        }
    }

    private func load() {
        videoOnly = container.settings.settings.videoOnlyDefault
        cached = (try? CourseDao(db: container.db).courses()) ?? []
        Task {
            defer { loading = false }
            do {
                let list = try await container.api.programs()
                await MainActor.run {
                    program = list.programs.first { $0.collectionSlug == collectionSlug }
                }
            } catch {
                // Offline: fall back to the cached grouping below.
            }
        }
    }

    private func syncAll(_ group: ProgramGroup) {
        syncing = true
        syncMessage = ""
        Task {
            defer { syncing = false }
            do {
                let count = try await container.repository.enqueueWholeCourses(
                    group.courses.map(\.id), videoOnly: videoOnly,
                    queue: container.downloadQueue)
                container.startSync()
                syncMessage = "Queued \(count) file(s) — see the Downloads tab."
            } catch {
                serverError = "Sync failed: \(error.localizedDescription)"
            }
        }
    }
}

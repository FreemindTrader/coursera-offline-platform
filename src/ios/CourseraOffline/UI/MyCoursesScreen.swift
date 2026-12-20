import SwiftUI
import UIKit

/// SwiftUI port of `android/.../ui/courses/MyCoursesScreen.kt` (itself a port of
/// the web MyCoursesPage): identical sections ("Specializations & Certificates",
/// "Enrolled courses", "Downloaded courses"), identical card states and actions,
/// laid out as a 2-column grid because of the smaller phone screen.
struct MyCoursesScreen: View {
    @EnvironmentObject var container: AppContainer
    let onOpenCourse: (Int) -> Void
    let onOpenProgram: (String) -> Void

    @State private var cached: [CourseEntity] = []
    @State private var query = ""
    @State private var online = false
    @State private var loading = true
    @State private var serverError = ""
    @State private var refreshing = false
    @State private var pending = false // NAS download request in flight

    @State private var programs: [ProgramOut]?
    @State private var enrolled: EnrolledOut?
    @State private var settingsOut: SettingsOut?
    @State private var jobs: [DownloadJobOut] = []
    @State private var pollTask: Task<Void, Never>?

    var body: some View {
        Group {
            if loading {
                VStack { Spacer(); ProgressView(); Spacer() }
            } else {
                grid
            }
        }
        .background(AppTheme.background)
        .foregroundStyle(AppTheme.onBackground)
        .onAppear(perform: onAppearActions)
        .onDisappear { pollTask?.cancel() }
        .onChange(of: container.dbVersion) { _ in cached = reloadCached() }
    }

    // MARK: - Data

    private func reloadCached() -> [CourseEntity] {
        (try? CourseDao(db: container.db).courses()) ?? []
    }

    private func onAppearActions() {
        cached = reloadCached()
        serverUrlField = container.settings.settings.serverUrl
        Task {
            await refreshSnapshot(refreshEnrolled: false)
            loading = false
            pollTask = Task {
                // Same 4 s job polling cadence as the web dashboard.
                while !Task.isCancelled {
                    try? await Task.sleep(nanoseconds: 4_000_000_000)
                    if online {
                        do { let j = try await container.api.downloads()
                             await MainActor.run { jobs = j } }
                        catch { /* transient poll failure: keep the last snapshot */ }
                    }
                }
            }
        }
    }

    @State private var serverUrlField: String = ""

    private func refreshSnapshot(refreshEnrolled: Bool) async {
        do {
            let api = container.api
            settingsOut = try await api.settings()
            let prog = try await api.programs()
            let auth = try? await api.authStatus(validate: 0)
            let enr = try await api.enrolled(refresh: refreshEnrolled ? 1 : 0)
            let j = try await api.downloads()
            await MainActor.run {
                programs = prog.programs
                enrolled = enr
                _ = auth
                jobs = j
                online = true
                serverError = ""
            }
        } catch {
            await MainActor.run {
                online = false
                serverError = "Could not reach the NAS — showing your downloaded library only."
            }
        }
    }

    private func refreshAll() {
        refreshing = true
        Task {
            defer { refreshing = false }
            _ = try? await container.repository.refreshCatalog()
            await refreshSnapshot(refreshEnrolled: true)
            cached = reloadCached()
        }
    }

    private var downloadOptions: DownloadOptionsIn {
        if let s = settingsOut {
            return DownloadOptionsIn(
                quizzes: s.downloadQuizzes == "true",
                readingAudio: s.downloadReadingAudio == "true",
                subtitles: s.subtitleLanguages.isEmpty ? "en" : s.subtitleLanguages)
        }
        return DownloadOptionsIn()
    }

    private func startDownload(slug: String, program: Bool) {
        pending = true
        Task {
            defer { pending = false }
            do {
                let url = program
                    ? "https://www.coursera.org/specializations/\(slug)"
                    : "https://www.coursera.org/learn/\(slug)"
                _ = try await container.api.createDownload(
                    DownloadCreateIn(url: url, options: downloadOptions))
            } catch {
                serverError = "Download request failed: \(error.localizedDescription)"
            }
            await refreshSnapshot(refreshEnrolled: false)
        }
    }

    private func cancelJob(_ jobId: Int) {
        Task {
            _ = try? await container.api.cancelDownload(jobId)
            await refreshSnapshot(refreshEnrolled: false)
        }
    }

    private func retryJob(_ jobId: Int) {
        Task {
            _ = try? await container.api.retryDownload(jobId)
            await refreshSnapshot(refreshEnrolled: false)
        }
    }

    // MARK: - Model (same logic as the web app)

    private var summaries: [CourseSummaryOut] { cached.map(courseSummaryFromEntity) }
    private var cards: CourseCardModel.Cards {
        CourseCardModel.buildCourseCards(enrolled: enrolled?.courses ?? [],
                                         courses: summaries, jobs: jobs)
    }
    private var programGroups: [ProgramGroup] {
        ProgramModel.localPrograms(programs, cached)
    }
    private var programMemberSlugs: Set<String> {
        ProgramModel.memberCourseSlugs(programGroups)
    }
    private var standalone: [CourseCard] {
        cards.localOnlyCards.filter { !programMemberSlugs.contains($0.slug) }
    }
    private var onlinePrograms: [EnrolledProgramOut] {
        guard online, let enrolled else { return [] }
        return ProgramModel.onlinePrograms(
            enrolled.programs,
            Set(programGroups.map(\.collectionSlug)),
            Set(programGroups.map { $0.title.trimmingCharacters(in: .whitespaces).lowercased() }),
            Set(enrolled.courses.map(\.slug)))
    }
    private var latestJobBySlug: [String: DownloadJobOut] {
        Dictionary(grouping: jobs, by: \.slug)
            .mapValues { $0.max { $0.id < $1.id } }
            .compactMapValues { $0 }
    }

    // MARK: - View

    private var grid: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("My Courses").font(.largeTitle.weight(.bold))
                Spacer()
                Button {
                    refreshAll()
                } label: {
                    Text(refreshing ? "Refreshing…" : "Refresh")
                }
                .buttonStyle(.borderless)
                .disabled(refreshing)
            }
            Text("Your learning programs, enrolled courses and downloads — continue learning offline.")
                .font(.caption)
                .foregroundColor(AppTheme.onSurfaceVariant)
            TextField("Search courses and programs", text: $query)
                .textFieldStyle(.roundedBorder)
                .padding(.top, 8)
            ErrorBanner(message: serverError)

            ScrollView {
                LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())],
                          spacing: 12) {
                    if !online && cached.isEmpty {
                        Text("Nothing here yet. Connect to your home network and tap "
                            + "Refresh to see your enrolled courses and download new ones.")
                            .font(.body)
                            .foregroundColor(AppTheme.onSurfaceVariant)
                            .gridCellColumns(2)
                    }

                    if !filteredProgramGroups.isEmpty || !filteredOnlinePrograms.isEmpty {
                        SectionHeader(title: "Specializations & Certificates")
                            .gridCellColumns(2)
                        ForEach(filteredProgramGroups) { group in
                            ProgramCardView(group: group) {
                                onOpenProgram(group.collectionSlug)
                            }
                        }
                        ForEach(filteredOnlinePrograms, id: \.slug) { program in
                            OnlineProgramCardView(
                                program: program,
                                job: latestJobBySlug[program.slug],
                                pending: pending,
                                onDownloadAll: { startDownload(slug: $0, program: true) },
                                onRetry: { retryJob($0) })
                        }
                    }

                    if !filteredEnrolled.isEmpty {
                        SectionHeader(title: "Enrolled courses").gridCellColumns(2)
                        ForEach(filteredEnrolled) { card in
                            CourseCardView(
                                card: card,
                                onOpen: { if let id = card.localCourseId { onOpenCourse(id) } },
                                onDownload: { startDownload(slug: $0, program: false) },
                                onCancel: { cancelJob($0) },
                                onRetry: { retryJob($0) },
                                onOpenDownloads: nil)
                        }
                    }

                    if !filteredStandalone.isEmpty {
                        VStack(alignment: .leading, spacing: 2) {
                            SectionHeader(title: "Downloaded courses")
                            Text("Courses in your local library. They stay fully accessible "
                                + "without a connection.")
                                .font(.caption)
                                .foregroundColor(AppTheme.onSurfaceVariant)
                        }
                        .gridCellColumns(2)
                        ForEach(filteredStandalone) { card in
                            CourseCardView(
                                card: card,
                                onOpen: { if let id = card.localCourseId { onOpenCourse(id) } },
                                onDownload: { startDownload(slug: $0, program: false) },
                                onCancel: { cancelJob($0) },
                                onRetry: { retryJob($0) },
                                onOpenDownloads: nil)
                        }
                    }

                    if filteredEnrolled.isEmpty && filteredStandalone.isEmpty
                        && filteredProgramGroups.isEmpty && filteredOnlinePrograms.isEmpty {
                        Text(query.trimmingCharacters(in: .whitespaces).isEmpty
                            ? "Nothing here yet."
                            : "No matches for \"\(needle)\".")
                            .font(.body)
                            .foregroundColor(AppTheme.onSurfaceVariant)
                            .padding(.vertical, 24)
                            .gridCellColumns(2)
                    }
                }
                .padding(.vertical, 8)
                .padding(.horizontal, 16)
            }
        }
    }

    private var needle: String {
        query.trimmingCharacters(in: .whitespaces).lowercased()
    }

    private func matches(_ text: String) -> Bool {
        needle.isEmpty || text.lowercased().contains(needle)
    }

    private var filteredEnrolled: [CourseCard] {
        cards.enrolledCards.filter { matches("\($0.title) \($0.slug) \($0.partnerName ?? "")") }
    }
    private var filteredStandalone: [CourseCard] {
        standalone.filter { matches("\($0.title) \($0.slug) \($0.partnerName ?? "")") }
    }
    private var filteredProgramGroups: [ProgramGroup] {
        programGroups.filter { matches($0.title) }
    }
    private var filteredOnlinePrograms: [EnrolledProgramOut] {
        onlinePrograms.filter { matches("\($0.title) \($0.slug) \($0.partnerName ?? "")") }
    }
}

private struct SectionHeader: View {
    let title: String
    var body: some View {
        Text(title)
            .font(.headline)
            .fontWeight(.semibold)
            .padding(.top, 8)
            .frame(maxWidth: .infinity, alignment: .leading)
    }
}

// ---- Card building blocks (DashboardCard.tsx / ProgramCard.tsx parity) -------

/// Tiny in-memory poster cache shared across re-renders (port of PosterCache).
final class PosterCache {
    struct Entry {
        let image: UIImage
    }
    static let shared = PosterCache()
    private var map: [String: Entry] = [:]
    private let lock = NSLock()
    private let maxEntries = 64

    func get(slug: String, type: String) -> Entry? {
        lock.lock(); defer { lock.unlock() }
        return map["\(type):\(slug)"]
    }

    func put(slug: String, type: String, image: UIImage) -> Entry {
        lock.lock(); defer { lock.unlock() }
        let entry = Entry(image: image)
        map["\(type):\(slug)"] = entry
        if map.count > maxEntries {
            map.removeValue(forKey: map.keys.first ?? "")
        }
        return entry
    }
}

struct PosterThumb: View {
    @EnvironmentObject var container: AppContainer
    let slug: String
    let type: String
    let initials: String

    @State private var entry: PosterCache.Entry?

    var body: some View {
        ZStack {
            LinearGradient(colors: [
                Color(red: 0x00 / 255.0, green: 0x56 / 255.0, blue: 0xD2 / 255.0), // brand-800
                Color(red: 0x2E / 255.0, green: 0x7E / 255.0, blue: 0xE5 / 255.0), // brand-500
            ], startPoint: .topLeading, endPoint: .bottomTrailing)
            Text(initials)
                .font(.title2)
                .foregroundColor(.white.opacity(0.9))
            if let entry {
                Image(uiImage: entry.image)
                    .resizable()
                    .scaledToFill()
            }
        }
        .aspectRatio(16 / 9, contentMode: .fit)
        .clipped()
        .onAppear {
            if entry == nil {
                entry = PosterCache.shared.get(slug: slug, type: type)
            }
            if entry == nil {
                Task {
                    guard let data = try? await container.api.poster(slug: slug, type: type),
                          let image = UIImage(data: data) else { return }
                    let e = PosterCache.shared.put(slug: slug, type: type, image: image)
                    await MainActor.run { entry = e }
                }
            }
        }
    }
}

private struct StateBadge: View {
    let state: CourseCardState

    private var colors: (Color, Color) {
        switch state {
        case .available: return (AppTheme.surfaceVariant, AppTheme.onSurfaceVariant)
        case .downloading: return (AppTheme.primary.opacity(0.25), .white)
        case .preparing: return (AppTheme.secondary.opacity(0.3), .white)
        case .failed: return (AppTheme.error.opacity(0.3), .white)
        case .notStarted, .inProgress, .completed: return (AppTheme.progressGreen.opacity(0.25), .white)
        }
    }

    var body: some View {
        Text(stateLabel(state))
            .font(.caption2.weight(.semibold))
            .padding(.horizontal, 8)
            .padding(.vertical, 2)
            .background(colors.0)
            .foregroundColor(colors.1)
            .cornerRadius(4)
            .padding(.top, 8)
    }
}

private struct MeterBar: View {
    let progress: Double
    let color: Color

    var body: some View {
        HStack {
            ProgressView(value: min(max(progress, 0), 1))
                .tint(color)
            Text("\(Int(progress))%")
                .font(.caption2)
                .foregroundColor(AppTheme.onSurfaceVariant)
        }
    }
}

struct CardScaffold<Content: View>: View {
    let onClick: (() -> Void)?
    @ViewBuilder let content: () -> Content

    var body: some View {
        Button(action: { onClick?() }) {
            VStack(alignment: .leading, spacing: 0) {
                content()
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(AppTheme.surface)
            .cornerRadius(12)
        }
        .buttonStyle(.plain)
        .disabled(onClick == nil)
    }
}

private func initialsOf(_ title: String) -> String {
    let parts = title.trimmingCharacters(in: .whitespaces)
        .components(separatedBy: .whitespacesAndNewlines).prefix(3)
    let initials = parts.compactMap { $0.first }.map { String($0).uppercased() }.joined()
    return initials.isEmpty ? "C" : initials
}

struct ProgramCardView: View {
    let group: ProgramGroup
    let onClick: () -> Void

    var body: some View {
        CardScaffold(onClick: onClick) {
            PosterThumb(slug: group.collectionSlug, type: "program",
                        initials: initialsOf(group.title))
            VStack(alignment: .leading, spacing: 4) {
                Text("Specialization · \(group.courseCount) courses")
                    .font(.caption2.weight(.medium))
                    .foregroundColor(AppTheme.primary)
                Text(group.title)
                    .font(.headline)
                    .lineLimit(2)
                Text("Learning Progress: \(formatPercent(group.progressPercent))")
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                    .padding(.top, 8)
                MeterBar(progress: group.progressPercent / 100.0,
                         color: AppTheme.progressGreen)
                Button("View Courses") {}
                    .buttonStyle(.bordered)
                    .frame(maxWidth: .infinity)
                    .padding(.top, 12)
            }
            .padding(12)
        }
    }
}

struct OnlineProgramCardView: View {
    let program: EnrolledProgramOut
    let job: DownloadJobOut?
    let pending: Bool
    let onDownloadAll: (String) -> Void
    let onRetry: (Int) -> Void

    var body: some View {
        CardScaffold(onClick: nil) {
            PosterThumb(slug: program.slug, type: "program",
                        initials: initialsOf(program.title))
            VStack(alignment: .leading, spacing: 4) {
                if let partner = program.partnerName {
                    Text(partner.uppercased())
                        .font(.caption2)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                }
                Text(program.title).font(.headline).lineLimit(2)
                if !program.description.isEmpty {
                    Text(program.description)
                        .font(.caption)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                        .lineLimit(2)
                        .padding(.top, 4)
                }
                Text("Specialization · \(program.courseCount) courses"
                    + (program.inLibraryCourses > 0
                        ? " · \(program.inLibraryCourses) of \(program.courseCount) in your library"
                        : ""))
                    .font(.caption)
                    .foregroundColor(AppTheme.onSurfaceVariant)
                    .padding(.top, 8)
                if active {
                    MeterBar(progress: (job?.progress ?? 0.0) / 100.0,
                             color: AppTheme.primary)
                    if job?.status == "importing" {
                        Text("Preparing course…")
                            .font(.caption)
                            .foregroundColor(AppTheme.secondary)
                    }
                }
                Button {
                    onDownloadAll(program.slug)
                } label: {
                    Text(allInLibrary ? "All courses in your library"
                        : (program.inLibraryCourses > 0 ? "Download remaining courses"
                            : "Download all courses"))
                        .frame(maxWidth: .infinity)
                }
                .buttonStyle(.borderedProminent)
                .disabled(pending || active || allInLibrary || failed)
                .padding(.top, 12)
                if failed, let job {
                    Button("Retry download") { onRetry(job.id) }
                        .buttonStyle(.bordered)
                        .frame(maxWidth: .infinity)
                        .padding(.top, 8)
                    if !job.error.isEmpty {
                        Text(job.error)
                            .font(.caption)
                            .foregroundColor(AppTheme.error)
                            .lineLimit(1)
                    }
                }
            }
            .padding(12)
        }
    }

    private var active: Bool {
        ["queued", "running", "importing"].contains(job?.status ?? "")
    }
    private var failed: Bool { job?.status == "failed" }
    private var allInLibrary: Bool {
        program.courseCount > 0 && program.inLibraryCourses >= program.courseCount
    }
}

struct CourseCardView: View {
    let card: CourseCard
    let onOpen: () -> Void
    let onDownload: (String) -> Void
    let onCancel: (Int) -> Void
    let onRetry: (Int) -> Void
    var onOpenDownloads: (() -> Void)?

    var body: some View {
        CardScaffold(onClick: card.localCourseId != nil ? onOpen : nil) {
            PosterThumb(slug: card.slug, type: "course", initials: initialsOf(card.title))
            VStack(alignment: .leading, spacing: 4) {
                if let partner = card.partnerName {
                    Text(partner.uppercased())
                        .font(.caption2)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                        .lineLimit(1)
                }
                Text(card.title).font(.headline).lineLimit(2)
                if !card.description.isEmpty {
                    Text(card.description)
                        .font(.caption)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                        .lineLimit(2)
                        .padding(.top, 4)
                }
                StateBadge(state: card.state)

                if card.state == .downloading || card.state == .preparing {
                    MeterBar(progress: card.downloadProgress / 100.0,
                             color: AppTheme.primary)
                        .padding(.top, 8)
                    if let message = card.jobMessage {
                        Text(message).font(.caption)
                            .foregroundColor(AppTheme.onSurfaceVariant).lineLimit(1)
                    }
                }
                if [CourseCardState.notStarted, .inProgress, .completed].contains(card.state) {
                    Text("Learning Progress: \(formatPercent(card.learningProgress))")
                        .font(.caption)
                        .foregroundColor(AppTheme.onSurfaceVariant)
                        .padding(.top, 8)
                    MeterBar(progress: card.learningProgress / 100.0,
                             color: AppTheme.progressGreen)
                }
                if card.state == .failed, let message = card.jobMessage {
                    Text(message)
                        .font(.caption)
                        .foregroundColor(AppTheme.error)
                        .lineLimit(2)
                        .padding(.top, 8)
                }

                VStack(alignment: .leading, spacing: 6) {
                    if card.state == .preparing {
                        Button("View import status") { onOpenDownloads?() }
                            .buttonStyle(.borderless)
                            .frame(maxWidth: .infinity)
                    }
                    switch card.state {
                    case .available:
                        Button("Download") { onDownload(card.slug) }
                            .buttonStyle(.borderedProminent)
                            .frame(maxWidth: .infinity)
                    case .downloading:
                        Button("Cancel download") { if let id = card.jobId { onCancel(id) } }
                            .buttonStyle(.bordered)
                            .frame(maxWidth: .infinity)
                    case .failed:
                        Button("Retry download") { if let id = card.jobId { onRetry(id) } }
                            .buttonStyle(.borderedProminent)
                            .frame(maxWidth: .infinity)
                    case .notStarted:
                        Button("Start Learning") { onOpen() }
                            .buttonStyle(.borderedProminent)
                            .frame(maxWidth: .infinity)
                            .disabled(card.localCourseId == nil)
                    case .inProgress:
                        Button("Continue Learning") { onOpen() }
                            .buttonStyle(.borderedProminent)
                            .frame(maxWidth: .infinity)
                            .disabled(card.localCourseId == nil)
                    case .completed:
                        Button("Review Course") { onOpen() }
                            .buttonStyle(.borderedProminent)
                            .frame(maxWidth: .infinity)
                            .disabled(card.localCourseId == nil)
                    case .preparing:
                        EmptyView()
                    }
                }
                .padding(.top, 12)
            }
            .padding(12)
        }
    }
}

import Foundation

/// Pure port of the web dashboard model from
/// `android/.../ui/courses/CourseCardModel.kt` (itself a port of
/// offline_platform/frontend courseStates.ts + MyCoursesPage.tsx) so the iOS app
/// renders exactly the same sections, states and actions as Android and web.
enum CourseCardState: Equatable {
    case available
    case downloading
    case preparing
    case failed
    case notStarted
    case inProgress
    case completed
}

func stateLabel(_ state: CourseCardState) -> String {
    switch state {
    case .available: return "Available to download"
    case .downloading: return "Downloading"
    case .preparing: return "Preparing course…"
    case .failed: return "Download failed"
    case .notStarted, .inProgress: return "Downloaded"
    case .completed: return "Completed"
    }
}

struct CourseCard: Equatable, Identifiable {
    var slug: String
    var title: String
    var description: String
    var partnerName: String?
    var state: CourseCardState
    var downloadProgress: Double
    var learningProgress: Double
    var localCourseId: Int?
    var lastLessonId: Int?
    var jobId: Int?
    var jobStatus: String?
    var jobMessage: String?
    var enrolled: Bool

    var id: String { slug }
}

/// Maps a cached course row to the server summary shape used by the web model.
func courseSummaryFromEntity(_ course: CourseEntity) -> CourseSummaryOut {
    CourseSummaryOut(
        id: course.id, slug: course.slug, title: course.title,
        description: course.description, kind: course.kind,
        collectionSlug: course.collectionSlug, collectionTitle: course.collectionTitle,
        artworkUrl: course.artworkUrl, sourceUrl: "",
        moduleCount: course.moduleCount, lessonCount: course.lessonCount,
        groupCount: 0, completedCount: course.completedCount,
        progressPercent: course.progressPercent, lastLessonId: course.lastLessonId,
        lastAccessed: nil)
}

private func cardFromEnrolled(_ enrolled: EnrolledCourseOut,
                              _ courses: [CourseSummaryOut],
                              _ jobs: [DownloadJobOut]) -> CourseCard {
    let local = courses.first { $0.slug == enrolled.slug }
    // Web matches the FIRST job with this slug (jobs are listed newest-first).
    let job = jobs.first { $0.slug == enrolled.slug }
    let learning = local?.progressPercent ?? 0.0

    let state: CourseCardState
    if let local {
        if learning >= 100.0 {
            state = .completed
        } else if local.completedCount > 0 {
            state = .inProgress
        } else {
            state = .notStarted
        }
    } else if let job, ["queued", "running"].contains(job.status) {
        state = .downloading
    } else if let job, ["importing", "completed"].contains(job.status) {
        state = .preparing
    } else if let job, ["failed", "cancelled"].contains(job.status) {
        state = .failed
    } else {
        state = .available
    }

    return CourseCard(
        slug: enrolled.slug, title: enrolled.title, description: enrolled.description,
        partnerName: enrolled.partnerName, state: state,
        downloadProgress: job?.progress ?? 0.0, learningProgress: learning,
        localCourseId: local?.id, lastLessonId: local?.lastLessonId,
        jobId: job?.id, jobStatus: job?.status, jobMessage: job?.message,
        enrolled: true)
}

private func cardFromLocal(_ course: CourseSummaryOut) -> CourseCard {
    CourseCard(
        slug: course.slug, title: course.title, description: course.description,
        partnerName: course.collectionTitle.isEmpty ? nil : course.collectionTitle,
        state: course.progressPercent >= 100.0 ? .completed
            : (course.completedCount > 0 ? .inProgress : .notStarted),
        downloadProgress: 100.0, learningProgress: course.progressPercent,
        localCourseId: course.id, lastLessonId: course.lastLessonId,
        jobId: nil, jobStatus: nil, jobMessage: nil, enrolled: false)
}

enum CourseCardModel {
    struct Cards: Equatable {
        var enrolledCards: [CourseCard]
        var localOnlyCards: [CourseCard]
    }

    static func buildCourseCards(enrolled: [EnrolledCourseOut],
                                 courses: [CourseSummaryOut],
                                 jobs: [DownloadJobOut]) -> Cards {
        let enrolledSlugs = Set(enrolled.map(\.slug))
        return Cards(
            enrolledCards: enrolled.map { cardFromEnrolled($0, courses, jobs) },
            localOnlyCards: courses.filter { !enrolledSlugs.contains($0.slug) }
                .map(cardFromLocal))
    }
}

struct ProgramGroup: Identifiable {
    var collectionSlug: String
    var title: String
    var courses: [CourseSummaryOut]

    var id: String { collectionSlug }

    var courseCount: Int { courses.count }
    var lessonCount: Int { courses.reduce(0) { $0 + $1.lessonCount } }
    var completedCount: Int { courses.reduce(0) { $0 + $1.completedCount } }
    var progressPercent: Double {
        lessonCount > 0 ? Double(completedCount) * 100.0 / Double(lessonCount) : 0.0
    }
}

enum ProgramModel {
    /// Programs in the local library. Uses the NAS program list when reachable;
    /// otherwise falls back to grouping the cached courses by collection so the
    /// section still renders offline.
    static func localPrograms(_ serverPrograms: [ProgramOut]?,
                              _ cachedCourses: [CourseEntity]) -> [ProgramGroup] {
        if let serverPrograms {
            return serverPrograms.map {
                ProgramGroup(collectionSlug: $0.collectionSlug, title: $0.title,
                             courses: $0.courses)
            }
        }
        let bySlug = Dictionary(grouping: cachedCourses.filter { !$0.collectionSlug.isEmpty },
                                by: \.collectionSlug)
        return bySlug.map { slug, courses in
            ProgramGroup(
                collectionSlug: slug,
                title: courses.first?.collectionTitle ?? slug,
                courses: courses.sorted { $0.id < $1.id }.map(courseSummaryFromEntity))
        }
        .sorted { $0.title < $1.title }
    }

    /// Port of the web `onlinePrograms` selection: enrolled specializations/
    /// certificates that are not in the local library yet.
    static func onlinePrograms(_ enrolledPrograms: [EnrolledProgramOut],
                               _ localProgramSlugs: Set<String>,
                               _ localProgramTitles: Set<String>,
                               _ enrolledSlugs: Set<String>) -> [EnrolledProgramOut] {
        let candidates = enrolledPrograms
            .filter { !localProgramSlugs.contains($0.slug) }
            .filter { $0.inLibraryCourses < $0.courseCount }
            .filter { !$0.courses.isEmpty && enrolledSlugs.contains($0.courses[0].slug) }
            .sorted { a, b in
                if a.inLibraryCourses != b.inLibraryCourses {
                    return a.inLibraryCourses > b.inLibraryCourses
                }
                return a.courseCount > b.courseCount
            }
        var seenTitles = localProgramTitles
        return candidates.filter { program in
            let title = program.title.trimmingCharacters(in: .whitespaces).lowercased()
            if seenTitles.contains(title) { return false }
            seenTitles.insert(title)
            return true
        }
    }

    /// Slugs of the member courses of the local programs (web `programSlugs`).
    static func memberCourseSlugs(_ programs: [ProgramGroup]) -> Set<String> {
        Set(programs.flatMap { $0.courses.map(\.slug) })
    }
}

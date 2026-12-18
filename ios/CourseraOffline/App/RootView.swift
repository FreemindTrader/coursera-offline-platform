import SwiftUI

/// Bottom-tab scaffold, ported from `android/.../MainActivity.kt` `AppScaffold`.
struct AppScaffold: View {
    @EnvironmentObject var container: AppContainer
    @State private var homePath = NavigationPath()
    @State private var coursesPath = NavigationPath()

    var body: some View {
        TabView {
            NavigationStack(path: $homePath) {
                HomeScreen { courseId in
                    homePath.append(CourseRoute(courseId: courseId))
                }
                .navigationDestination(for: CourseRoute.self) { route in
                    CourseDetailScreen(courseId: route.courseId)
                }
                .navigationDestination(for: ProgramRoute.self) { route in
                    ProgramDetailScreen(collectionSlug: route.collectionSlug,
                                        onOpenCourse: { id in
                                            homePath.append(CourseRoute(courseId: id))
                                        })
                }
                .navigationDestination(for: LessonRoute.self) { route in
                    if route.isReading {
                        ReadingScreen(lessonId: route.lessonId)
                    } else {
                        PlayerScreen(lessonId: route.lessonId)
                    }
                }
            }
            .tabItem { Label("Home", systemImage: "house.fill") }
            .tag(Routes.home)

            NavigationStack(path: $coursesPath) {
                MyCoursesScreen(
                    onOpenCourse: { courseId in
                        coursesPath.append(CourseRoute(courseId: courseId))
                    },
                    onOpenProgram: { slug in
                        coursesPath.append(ProgramRoute(collectionSlug: slug))
                    })
                .navigationDestination(for: CourseRoute.self) { route in
                    CourseDetailScreen(courseId: route.courseId)
                }
                .navigationDestination(for: ProgramRoute.self) { route in
                    ProgramDetailScreen(collectionSlug: route.collectionSlug,
                                        onOpenCourse: { id in
                                            coursesPath.append(CourseRoute(courseId: id))
                                        })
                }
                .navigationDestination(for: LessonRoute.self) { route in
                    if route.isReading {
                        ReadingScreen(lessonId: route.lessonId)
                    } else {
                        PlayerScreen(lessonId: route.lessonId)
                    }
                }
            }
            .tabItem { Label("My Courses", systemImage: "square.grid.2x2.fill") }
            .tag(Routes.myCourses)

            NavigationStack {
                DownloadsScreen()
            }
            .tabItem { Label("Downloads", systemImage: "arrow.down.circle.fill") }
            .tag(Routes.downloads)

            NavigationStack {
                SettingsScreen()
            }
            .tabItem { Label("Settings", systemImage: "gearshape.fill") }
            .tag(Routes.settings)
        }
        .tint(AppTheme.primary)
    }
}

/// Cross-tab navigation payloads (players/reading are pushed from course detail
/// inside the same stack on each tab, matching the Android NavHost routes).
struct CourseRoute: Hashable {
    let courseId: Int
}

struct ProgramRoute: Hashable {
    let collectionSlug: String
}

struct LessonRoute: Hashable {
    let lessonId: Int
    let isReading: Bool
}

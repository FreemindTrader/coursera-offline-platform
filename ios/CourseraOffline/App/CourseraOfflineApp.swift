import SwiftUI

/// App entry point — port of `android/.../CourseraOfflineApp.kt` + `MainActivity.kt`.
/// Single-window SwiftUI app with a four-tab bottom navigation identical to the
/// Android scaffold (Home / My Courses / Downloads / Settings), plus stacked
/// routes for program detail, course detail, player and reading (player/reading
/// hide the bottom bar, like the Android app).
@main
struct CourseraOfflineApp: App {
    @UIApplicationDelegateAdaptor(OrientationAppDelegate.self) private var appDelegate
    @StateObject private var container: AppContainer

    init() {
        _container = StateObject(wrappedValue: AppContainer())
    }

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(container)
                .preferredColorScheme(.dark)
        }
    }
}

enum Routes {
    static let home = "home"
    static let myCourses = "my-courses"
    static let downloads = "downloads"
    static let settings = "settings"
}

struct RootView: View {
    @EnvironmentObject var container: AppContainer

    var body: some View {
        AppScaffold(container: container)
    }
}

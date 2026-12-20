import SwiftUI
import AVKit
import UIKit

/// Orientation lock shared with the AppDelegate; the player switches it to
/// landscape while fullscreen is active (Android: requestedOrientation).
enum OrientationLock {
    static var mask: UIInterfaceOrientationMask = .portrait
}

/// AVPlayer playback. Source priority mirrors the Android PlayerScreen:
///  1. verified local file  2. "Not downloaded" state.
/// Progress is saved locally every 5 s while playing and queued for NAS sync.
/// External VTT/SRT subtitles render through a synchronized overlay (AVPlayer
/// cannot attach sidecar subtitle files natively, unlike ExoPlayer).
struct PlayerScreen: View {
    @EnvironmentObject var container: AppContainer
    @Environment(\.dismiss) private var dismiss
    let lessonId: Int

    @State private var lesson: LessonEntity?
    @State private var resources: [ResourceEntity] = []
    @State private var player: AVPlayer?
    @State private var cues: [SubtitleCue] = []
    @State private var currentCue: SubtitleCue?
    @State private var subtitlesVisible = true
    @State private var isFullscreen = false
    @State private var speed: Float = 1.0
    @State private var saveTimer: Timer?

    var body: some View {
        Group {
            if let lesson {
                if let video = videoResource {
                    playerBody(lesson: lesson, video: video)
                } else {
                    Placeholder(message: "Not downloaded. Connect to your NAS and sync "
                        + "this lesson from the course page.")
                }
            } else {
                Placeholder(message: "Lesson not found in the offline library.")
            }
        }
        .background(Color.black)
        .onAppear(perform: load)
        .onDisappear(perform: teardown)
    }

    private var videoResource: ResourceEntity? {
        resources.first {
            $0.kind == "video" && $0.state == .done && $0.localPath != nil
        }
    }

    /// Prefer the server-converted VTT companion (synthetic negative id, .vtt on
    /// disk) over raw "subtitle" resources that may be plain SubRip files.
    private var subtitleResource: ResourceEntity? {
        resources
            .filter { $0.kind == "subtitle" && $0.state == .done && $0.localPath != nil }
            .sorted { a, b in
                if (a.resourceId < 0) != (b.resourceId < 0) { return a.resourceId < 0 }
                let avtt = a.localPath?.lowercased().hasSuffix(".vtt") == true
                let bvtt = b.localPath?.lowercased().hasSuffix(".vtt") == true
                return avtt && !bvtt
            }
            .first
    }

    private func load() {
        let dao = CourseDao(db: container.db)
        lesson = try? dao.lesson(lessonId)
        resources = (try? dao.resourcesForLesson(lessonId)) ?? []
        guard let video = videoResource, let path = video.localPath else { return }

        let player = AVPlayer(url: URL(fileURLWithPath: path))
        player.currentItem?.audioTimePitchAlgorithm = .timeDomain
        self.player = player

        if let subtitle = subtitleResource, let subPath = subtitle.localPath,
           let data = FileManager.default.contents(atPath: subPath) {
            cues = SubtitleParser.parse(data: data)
        }

        // Resume from the saved local position (Android: seekTo local position).
        let resume = lesson?.localPositionSeconds ?? 0
        if resume > 1 {
            player.seek(to: CMTime(seconds: resume, preferredTimescale: 600))
        }
        player.play()

        // Periodic cue updates + 5 s progress save loop.
        let interval = CMTime(seconds: 0.25, preferredTimescale: 600)
        player.addPeriodicTimeObserver(forInterval: interval, queue: .main) { time in
            let seconds = time.seconds
            currentCue = subtitlesVisible
                ? SubtitleParser.cue(at: seconds, in: cues) : nil
        }
        saveTimer = Timer.scheduledTimer(withTimeInterval: 5.0, repeats: true) { _ in
            saveProgress(final: false)
        }
    }

    private func teardown() {
        saveProgress(final: true)
        saveTimer?.invalidate()
        player?.pause()
        player = nil
        restorePortrait()
    }

    private func saveProgress(final: Bool) {
        guard let player, let lesson else { return }
        let position = player.currentTime().seconds
        let duration = player.currentItem.flatMap { $0.duration.seconds.isFinite ? $0.duration.seconds : nil }
            ?? lesson.duration
        // Completion heuristic matches Android: >= 95% of duration.
        let completed = duration.map { position >= $0 * 0.95 } ?? false
        guard abs(position - lastSaved) > 5 || final || completed else { return }
        lastSaved = position
        try? container.progressSyncer.recordChange(
            lesson: lesson, completed: completed, positionSeconds: position)
    }

    @State private var lastSaved: Double = -1

    private func playerBody(lesson: LessonEntity, video: ResourceEntity) -> some View {
        VStack(spacing: 0) {
            ZStack {
                Group {
                    if isFullscreen {
                        PlayerContainerView(player: player, gravity: .resizeAspectFill)
                            .ignoresSafeArea()
                    } else {
                        PlayerContainerView(player: player, gravity: .resizeAspect)
                    }
                }
                if let cue = currentCue {
                    SubtitleOverlay(text: cue.text)
                }
                VStack {
                    HStack {
                        Spacer()
                        Button {
                            toggleFullscreen()
                        } label: {
                            Text(isFullscreen ? "Exit full screen" : "Full screen")
                                .foregroundColor(.white)
                                .padding(8)
                        }
                    }
                    Spacer()
                }
            }
            .frame(maxWidth: .infinity)
            .frame(maxHeight: isFullscreen ? .infinity : 260)

            if !isFullscreen {
                HStack {
                    Text(lesson.title)
                        .font(.subheadline)
                        .foregroundColor(.white)
                        .lineLimit(1)
                    Spacer()
                    Menu {
                        ForEach([0.5, 0.75, 1.0, 1.25, 1.5, 2.0], id: \.self) { value in
                            Button("\(String(format: "%.2g", value))×") {
                                speed = Float(value)
                                player?.rate = Float(value)
                            }
                        }
                    } label: {
                        Text("\(String(format: "%.2g", Double(speed)))×")
                            .foregroundColor(.white)
                    }
                    Button("CC") {
                        subtitlesVisible.toggle()
                        if !subtitlesVisible { currentCue = nil }
                    }
                    .foregroundColor(subtitlesVisible ? AppTheme.primary : .gray)
                    Button("Done") { dismiss() }
                        .foregroundColor(.white)
                }
                .padding(8)
            }
        }
    }

    /// True fullscreen: rotate to landscape and hide the status bar while active.
    private func toggleFullscreen() {
        isFullscreen.toggle()
        if isFullscreen {
            OrientationLock.mask = [.landscapeLeft, .landscapeRight]
            forceOrientation(.landscapeRight)
            UIApplication.shared.isIdleTimerDisabled = true
        } else {
            restorePortrait()
        }
    }

    private func restorePortrait() {
        OrientationLock.mask = .portrait
        forceOrientation(.portrait)
        UIApplication.shared.isIdleTimerDisabled = false
    }

    private func forceOrientation(_ orientation: UIInterfaceOrientation) {
        guard let scene = UIApplication.shared.connectedScenes
            .compactMap({ $0 as? UIWindowScene }).first else { return }
        let mask: UIInterfaceOrientationMask = orientation == .portrait ? .portrait
            : [.landscapeLeft, .landscapeRight]
        scene.requestGeometryUpdate(.iOS(interfaceOrientations: mask)) { _ in }
        UIViewController.attemptRotationToDeviceOrientation()
    }
}

/// AVPlayerViewController wrapper giving the standard iOS playback controls
/// (scrubbing, seek, PiP, audio routes).
struct PlayerContainerView: UIViewControllerRepresentable {
    let player: AVPlayer?
    let gravity: AVLayerVideoGravity

    func makeUIViewController(context: Context) -> AVPlayerViewController {
        let controller = AVPlayerViewController()
        controller.player = player
        controller.videoGravity = gravity
        controller.showsPlaybackControls = true
        controller.updatesNowPlayingInfoCenter = true
        return controller
    }

    func updateUIViewController(_ controller: AVPlayerViewController, context: Context) {
        if controller.player !== player { controller.player = player }
        controller.videoGravity = gravity
    }
}

struct SubtitleOverlay: View {
    let text: String

    var body: some View {
        VStack {
            Spacer()
            Text(text)
                .font(.system(size: 16, weight: .medium))
                .multilineTextAlignment(.center)
                .foregroundColor(.white)
                .padding(.horizontal, 16)
                .padding(.vertical, 6)
                .background(Color.black.opacity(0.55))
                .cornerRadius(6)
                .padding(.bottom, 44)
        }
        .allowsHitTesting(false)
    }
}

private struct Placeholder: View {
    @Environment(\.dismiss) private var dismiss
    let message: String

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Playback").font(.headline)
            Text(message)
                .foregroundColor(AppTheme.onSurfaceVariant)
            Button("Back") { dismiss() }
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .background(AppTheme.background)
    }
}

/// AppDelegate for the orientation lock (portrait app, landscape video).
final class OrientationAppDelegate: NSObject, UIApplicationDelegate {
    static var shared = OrientationAppDelegate()

    func application(_ application: UIApplication,
                     supportedInterfaceOrientationsFor window: UIWindow?)
        -> UIInterfaceOrientationMask {
        OrientationLock.mask
    }
}

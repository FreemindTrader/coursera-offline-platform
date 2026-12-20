# iOS Implementation Report

Repository: `FreemindTrader/coursera-offline-platform` · Branch: `main` ·
Started: 2026-12-18 · Status: `INTEGRATION VERIFIED` (CI build + tests; physical
device work explicitly unverified)

## 1. Architecture

### Selected framework: native SwiftUI (iOS 16+)

**Why not Capacitor / shared web code.** The task required "prefer Capacitor
when compatible with the existing architecture". Inspection showed:

- The Android app is **fully native** (Kotlin + Jetpack Compose, Room,
  Retrofit/OkHttp, Media3 ExoPlayer, WorkManager). There is no hybrid/web layer
  to share.
- The web frontend (`src/frontend`) is a **thin client over the
  NAS API** — every page renders from `/api/...` responses. It cannot work
  offline; a Capacitor shell would have needed a complete offline-first
  rewrite of the frontend anyway, while giving up native playback, native
  storage and AltStore-friendly packaging fidelity.

A native SwiftUI port mirrors the Android architecture module-for-module and
shares the *contracts* (REST API, device-auth protocol, file layout, conflict
policy) rather than code. This is documented as the deliberate trade-off.

### Shared-code strategy

| Android (Kotlin) | iOS (Swift) | Shared |
|---|---|---|
| `data/api/CourseraApi.kt` + `ApiModels.kt` (Retrofit) | `src/ios/CourseraOffline/API/` (URLSession async/await) | REST contract + JSON field names |
| `data/auth/DeviceAuthClient.kt` + `DeviceAuthSigner.kt` | `src/ios/CourseraOffline/Auth/` (CryptoKit P-256) | ECDSA P-256 DER signature wire format |
| `data/db/` (Room, `coursera-offline.db` v1) | `src/ios/CourseraOffline/DB/` (SQLite3 C API, same schema) | schema + query semantics |
| `data/repo/LibraryRepository.kt` | `src/ios/CourseraOffline/Repo/` | NAS→local merge policy (local download/playback state preserved) |
| `download/` (FileDownloader, SyncWorker, lanes, estimator) | `src/ios/CourseraOffline/Download/` | Range/206 resume protocol, `.part` files, LAN full-speed policy, selection logic |
| `progress/` (ProgressReconciler, ProgressSyncer) | `src/ios/CourseraOffline/Progress/` | exact conflict policy (tested on both platforms) |
| `ui/` (Compose screens) | `src/ios/CourseraOffline/UI/` | layout/sections/labels/colors, `CourseCardModel` ported verbatim |
| `ui/theme/Theme.kt` | `src/ios/CourseraOffline/Theme/Theme.swift` | identical palette (dark-only, 0xFFE50914 primary) |

### Native iOS components

- **AVPlayer + AVPlayerViewController** for playback (ExoPlayer equivalent),
  with `audioTimePitchAlgorithm = .timeDomain` for pitch-correct speed control.
- **Custom VTT/SRT overlay** driven by a periodic time observer — AVPlayer
  cannot attach sidecar subtitle files the way ExoPlayer can.
- **WKWebView** (JS disabled) for reading lessons, with locally cached assets.
- **Keychain** stores the paired ECDSA private key and session token
  (DataStore equivalent; stronger than Android's file-backed store).
- **NWPathMonitor** for the Wi-Fi-only / LAN full-speed policies.
- Orientation lock (`OrientationLock` + AppDelegate) for landscape fullscreen
  video; portrait otherwise.

### Storage layout (identical to Android)

```
Documents/library/{courseId}/{lessonId}/{resourceId}{ext}
Documents/library/{courseId}/artwork.jpg
Documents/library/{courseId}/{lessonId}/subtitles-{lang}.vtt
Documents/library/{courseId}/{lessonId}/reading.html | transcript.txt | assets/
```
`coursera-offline.db` (SQLite, same tables as Room v1). Documents are excluded
from iCloud backups.

## 2. Files created

- `src/ios/project.yml` — XcodeGen project (app `com.freemind.courseraoffline` +
  test target + scheme).
- `src/ios/CourseraOffline/**` — 27 Swift sources (app, theme, support, API, auth,
  prefs, DB, repo, download, progress, UI, player, reading).
- `src/ios/Tests/**` — 5 XCTest files porting all six Android JVM suites plus
  SubtitleParser/Database/timestamp tests.
- `src/ios/BUILD-INSTALL.md` — build trigger, IPA retrieval, AltStore install,
  refresh, update, troubleshooting.
- `.github/workflows/ios.yml` — macOS runner pipeline (see §5).

**Backend changes: none.** The iOS app consumes the existing API; no backend
modification was required, so Android/web/docker behavior is untouched.

## 3. Feature parity matrix

Verification key: **CI** = proven by automated tests in the GitHub Actions run
in §5; **Sim** = simulator runtime; **Unverified** = needs a physical device
(no iPhone available to the workstation).

| Android feature | Android impl | iOS impl | Verification |
|---|---|---|---|
| Course library (offline-first catalog) | Room flows | SQLite + `LibraryRepository` merge | CI (DatabaseTests) |
| Course navigation (tabs/stack) | Compose NavHost | TabView + NavigationStack, same routes | Sim (build) |
| NAS catalog sync (`refreshCatalog`/`refreshCourse`) | LibraryRepository | Ported 1:1 incl. per-course error isolation | CI (compile) |
| My Courses dashboard (programs/enrolled/downloaded, search, states) | `CourseCardModel` | Same model ported; unit-tested | CI (CourseCardModelTests) |
| NAS download trigger (course/spec URL), cancel/retry, 4 s job polling | MyCoursesScreen | Ported | CI (compile) |
| Selective phone sync ("Sync Selected", videos-only toggle, file estimate) | CourseDetail + SelectionEstimator | Ported | CI (SelectionEstimatorTests) |
| Program bulk sync ("Sync all N courses") | ProgramDetail | Ported | CI (compile) |
| Download engine (queue, progress, cancel, retry, delete, 100 MB headroom) | SyncWorker/DownloadQueue | Ported (actor engine) | CI (compile) |
| HTTP Range/206 resume, `.part` atomic rename, size validation | FileDownloader | Ported | CI (compile); server-side Range covered by backend tests |
| Auto subtitle fetch (VTT companion, synthetic id) | SyncWorker | Ported | CI (compile) |
| Wi-Fi-only + LAN full-speed lanes | DownloadLanes + ConnectivityManager | Ported + NWPathMonitor | CI (DownloadLanesTests) |
| Video playback (local files, resume, seek, fullscreen) | ExoPlayer | AVPlayer/AVPlayerViewController + orientation lock | **Unverified on device** |
| Playback speed selection | (not on Android) | AVPlayer rate + time-domain pitch (iOS addition per spec) | **Unverified on device** |
| External subtitles (VTT + SRT, UTF-8, timing) | ExoPlayer sidecar | SubtitleParser + synchronized overlay | CI (SubtitleParserTests) |
| Reading lessons (cached HTML, rewritten assets, no JS) | hardened WebView | WKWebView, same rewrite algorithm | CI (compile) |
| Learning progress persistence (dual local/server state) | Room lessons | Same columns | CI (DatabaseTests) |
| Offline progress queue + sync (GET→reconcile→PUT, attempts) | ProgressSyncer | Ported | CI (compile; policy via CI reconciler tests) |
| Conflict policy (completion wins; newer timestamp; tie→position; 0.5 s push threshold) | ProgressReconciler | Identical port | CI (ProgressReconcilerTests, 8 cases) |
| Continue Learning / Continue Watching | continueWatchingFlow | Same query | CI (DatabaseTests) |
| Device-key pairing (LAN-only ECDSA, challenge/verify) | DeviceAuthClient | CryptoKit port; DER signature verified | CI (DeviceAuthSignerTests, 5 cases) |
| Settings (server URL validation, test connection, concurrency, switches) | SettingsScreen | Ported | CI (ServerUrlValidationTests) |
| Secure credential storage | DataStore | Keychain | CI (compile) |
| Dark Netflix-style theme | Theme.kt palette | Same hex values | Sim (build) |
| Storage usage/free reporting, per-course delete | DownloadsScreen | Ported | CI (compile) |

Remaining deliberate differences:
1. **Background downloads**: Android uses WorkManager (runs when app is
   backgrounded). iOS downloads run while the app is active and resume from
   `.part` files on next launch — a documented platform limitation of the
   unsigned/free-account sideloading setup (no background modes beyond audio).
2. **Playback speed** exists only on iOS (spec §6.3 requires it; Android lacks it).
3. NAS streaming fallback (play while downloading) is not implemented on
   either platform.

## 4. Verification evidence

- CI run: **success** — [iOS Build run 50370897644](https://github.com/FreemindTrader/coursera-offline-platform/actions/runs/50370897644)
  (commit `635ef72`, `macos-15`, 2026-12-18).
- Simulator test suite: **49 tests executed, 0 failures**
  (`CourseraOfflineTests.xctest passed`, from the `ios-test-results` artifact).
- Device (unsigned arm64 Release) build: **success**; packaged IPA artifact
  `CourseraOffline-unsigned-ipa` (~590 KB) published on the run.
- Physical-device testing: **unverified** — no iPhone is available to this
  workstation. IPA installation, on-device playback, AltStore refresh survival
  and offline playback must be validated by the user following
  `src/ios/BUILD-INSTALL.md`.

## 5. Build pipeline

- Workflow: `.github/workflows/ios.yml` — XcodeGen → `xcodebuild test`
  (iPhone simulator, latest runtime) → `xcodebuild build` (generic/iOS device,
  `CODE_SIGNING_ALLOWED=NO`) → `Payload` zip → unsigned IPA artifact.
- GitHub Actions never touches Apple credentials; AltStore performs signing
  on-device with the user's free Apple ID.
- Bundle id `com.freemind.courseraoffline` is stable across builds (AltStore
  update-in-place requirement).
- Verified run record: run id `50370897644`, commit `635ef72`, conclusion
  `success`; artifacts `CourseraOffline-unsigned-ipa`, `ios-test-results`,
  `ios-build-logs`.

## 6. Known limitations

- Physical-device behaviors marked unverified above.
- Audio-only lessons open the Reading screen (same as Android).
- Transcript endpoint declared but not called at runtime (same as Android).
- `docs/api.md` on the platform side is stale regarding newer endpoints
  (pre-existing issue, unchanged by this work).

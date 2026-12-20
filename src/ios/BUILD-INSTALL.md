# iOS Build and Installation Guide

The iOS app is developed on Windows and built on GitHub Actions macOS runners.
No permanently available Mac, paid Apple Developer membership, or App Store
publication is involved. The final artifact is an **unsigned IPA** that
**AltStore Classic** signs on-device with your free Apple ID.

## Trigger an iOS build

The workflow `.github/workflows/ios.yml` runs automatically when `src/ios/**` or
the workflow itself changes on `main`. To run it manually:

1. Open <https://github.com/FreemindTrader/coursera-offline-platform/actions>
2. Select **iOS Build** → **Run workflow** → *Run workflow*.

## What the workflow does

1. Checks out the repository on `macos-15` (Xcode 16).
2. Installs [XcodeGen](https://github.com/yonaskolb/XcodeGen) and generates
   `CourseraOffline.xcodeproj` from `src/ios/project.yml`.
3. Runs the XCTest suite on an iOS simulator (`xcodebuild test`).
4. Compiles a device (arm64) Release build with signing disabled
   (`CODE_SIGNING_ALLOWED=NO`).
5. Packages the `.app` into `Payload/…` → `CourseraOffline-unsigned.ipa`.
6. Uploads artifacts: the IPA (`CourseraOffline-unsigned-ipa`), test results and
   build logs.

## Obtain the IPA

1. Open the finished **iOS Build** run.
2. Scroll to **Artifacts** and download `CourseraOffline-unsigned-ipa`.
3. Unzip it once — it contains `CourseraOffline-unsigned.ipa`.

## Install with AltStore Classic (Windows AltServer, free Apple ID)

Requirements: Windows PC with [AltServer](https://altstore.io) installed and
running, iPhone on the same Wi-Fi (or USB), iTunes + Apple Devices app
installed (their drivers are needed for USB/Wi-Fi sideloading), a free Apple ID.

1. Install **AltServer** on Windows and let it run in the tray.
2. On the iPhone, install **AltStore** (via AltServer → *Sideload .ipa* the
   first time, or through the normal AltStore installation flow).
3. In AltStore on the iPhone: **My Apps → +** and pick
   `CourseraOffline-unsigned.ipa`. AltStore signs the app with your Apple ID
   and installs it (you may need to trust the developer profile under
   Settings → General → VPN & Device Management the first time).
4. Enter your Apple ID when AltStore asks — credentials are used only by
   AltStore on your devices; nothing is committed to the repository.

## Refresh (7-day signing)

Free-account signatures expire after 7 days. With AltServer running on the PC
and the phone on the same network, AltStore re-signs automatically (or via
**Refresh All** in AltStore). **The app and its downloaded library survive the
refresh** — data lives in the app's Documents directory (SQLite catalog +
media files), which stays intact across re-signing.

## Update an existing installation

Install a newer IPA via AltStore **My Apps → +** with the *same bundle id*
(`com.freemind.courseraoffline`). AltStore updates the app in place and keeps
its data. The bundle id must never change between builds.

## Troubleshooting signing failures

| Symptom | Fix |
|---|---|
| "Unable to install" in AltStore | Make sure AltServer is running and the phone is reachable (same Wi-Fi or USB); check iTunes/Apple Devices drivers. |
| Signing limit reached | A free Apple ID signs max 10 app IDs / 7-day validity; remove unused sideloaded apps or wait for slot reset. |
| "Untrusted developer" | Settings → General → VPN & Device Management → trust your Apple ID. |
| Refresh keeps failing | Re-enter the Apple ID in AltStore settings; keep AltServer running on the PC. |
| Data disappeared after install | You installed an IPA with a *different* bundle id — always use builds of `com.freemind.courseraoffline`. |

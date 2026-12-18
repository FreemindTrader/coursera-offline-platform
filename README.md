<div align="center">

# 🎓 Coursera Offline Platform

**Your courses. Your devices. Zero internet.**

A local-first learning platform that turns your Coursera downloads into a private,
Netflix-style course library — real video playback, subtitles, narrated readings, progress
tracking, an offline **JupyterLab** for hands-on notebooks, and a beautiful web UI that
runs entirely on your machine. A native **Android
app** syncs selected courses to your phone for fully offline study and syncs your
progress back.

[⭐ Star this repo](https://github.com/FreemindTrader/coursera-offline-platform/stargazers)
if you ever wished you could keep learning on a plane, on a train, or on a bad-connection day.

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.txt)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![React](https://img.shields.io/badge/frontend-React%2019-61DAFB?logo=react)](offline_platform/frontend)
[![FastAPI](https://img.shields.io/badge/backend-FastAPI-00948A?logo=fastapi)](offline_platform/backend)
[![Android](https://img.shields.io/badge/app-Android%20APK-3DDC84?logo=android)](android/README.md)
[![100% Local](https://img.shields.io/badge/network-after%20setup-none-red)](#privacy--legality)
[![Stars](https://img.shields.io/github/stars/FreemindTrader/coursera-offline-platform?style=social)](https://github.com/FreemindTrader/coursera-offline-platform/stargazers)

</div>

---

![Course library](docs/screenshots/library.png)

> 🙏 **Built on the shoulders of giants.** This platform is powered by the
> [dl_coursera](https://github.com/FLZ101/dl_coursera) download engine (MIT) by
> [FLZ101](https://github.com/FLZ101), with the media-library idea inspired by
> [coursera-dl-plex-importer](https://github.com/Joonas12334/coursera-dl-plex-importer).
> And here is the twist: **every line of the platform itself — backend, frontend, tests and
> docs — was written by AI.** See [who built this](#who-built-this--an-ai-built-project).

## Why you'll love it

You paid for the course. Coursera keeps it behind a login, a connection and a browser tab.
**Coursera Offline Platform** gives it back to you:

- ✈️ **Learn anywhere** — airplane mode, road trips, dead-zone weekends. Every lecture,
  reading and subtitle lives on your disk, not on a CDN — on your computer **and on your
  phone** with the Android app.
- 📺 **A real learning interface** — not a folder of MP4s. Browse courses the way Coursera
  does: modules, lesson groups, type badges, completion ticks.
- 🔁 **Resume exactly where you stopped** — per-lesson progress and completion are stored in
  SQLite. Close the laptop, come back tomorrow, click **Continue learning**.
- 🚫 **Zero tracking, zero cloud** — no account, no telemetry, no ads. On your LAN no key
  is needed at all; remote access uses a device **private key** instead of a username and
  password (see [LAN vs remote access](#access-model-lan-vs-remote)).
- 🛡️ **Honest by design** — content Coursera locks is shown at its online position and clearly
  labelled, never faked. Quiz questions render for self-review; answer keys are never invented.

## What's inside

| | Feature | What it means for you |
|---|---|---|
| 📚 | **Course library** | Certificate groups, course cards with progress bars, lesson-level search |
| 🎬 | **Video player** | Local MP4 playback with converted subtitles, speed control (0.75×–2×), keyboard seek |
| 🎧 | **Narrated readings** | Reading pages with embedded narration audio and synchronized transcript |
| 📖 | **Safe reading renderer** | Downloaded HTML in a sandboxed iframe — scripts and remote resources blocked |
| ✅ | **Progress & resume** | Position and completion per lesson; course progress bar drives "Continue learning" |
| 🧠 | **Self-review quizzes** | Downloaded quiz questions render like on Coursera — ungraded, no fabricated answers |
| 🧪 | **Offline Jupyter labs** | Notebooks shipped in Coursera ZIP supplements are extracted automatically; **Launch Lab** opens the lesson's notebook in a private, token-authenticated JupyterLab with persistent edits and preinstalled datasets |
| ⬇️ | **Download manager** | Paste a Coursera URL, watch live logs, get automatic import when the download finishes |
| 🕵️ | **Completeness audit** | Every outline item classified (`COMPLETE` / `PARTIAL` / `MISSING` / `UNSUPPORTED` / `ACCESS-RESTRICTED`) so nothing silently disappears |
| 🎞️ | **Media library export** | Export courses as Jellyfin/Plex-style shows: course = season, lesson = episode, with posters and NFO metadata |
| 📱 | **Android companion app** | Native APK (Kotlin + Compose): selective course sync to the phone, offline playback with subtitles, progress synced back; keyless on your LAN, device-key authentication for remote |

## See it in action

All screenshots are real captures from the running app — not mockups or placeholders.

![My Courses dashboard — real cover artwork, specializations and live progress](docs/screenshots/library.png)

| Professional Certificate program | Course overview |
|---|---|
| ![IBM RAG and Agentic AI program](docs/screenshots/program.png) | ![Course overview](docs/screenshots/course-overview.png) |

| Video with subtitles | Narrated reading |
|---|---|
| ![Video](docs/screenshots/lesson-video.png) | ![Reading](docs/screenshots/lesson-reading.png) |

More web screenshots: [dashboard](docs/screenshots/unified-dashboard.png) ·
[my courses](docs/screenshots/my-courses.png) ·
[downloads](docs/screenshots/downloads.png) ·
[settings](docs/screenshots/settings.png) ·
[quiz](docs/screenshots/ibm-ai-workflow-quiz.png) ·
[withheld item](docs/screenshots/ibm-ai-workflow-withheld.png).

### The Android app, on a real phone

| My Courses with progress | Specialization detail |
|---|---|
| ![Android My Courses](docs/screenshots/android-courses.png) | ![Android specialization](docs/screenshots/android-specialization.png) |

| Full-screen offline playback | Downloads manager |
|---|---|
| ![Android full-screen player](docs/screenshots/android-player-fullscreen.png) | ![Android downloads](docs/screenshots/android-downloads.png) |

More phone screenshots: [home](docs/screenshots/android-home.png) ·
[lesson list](docs/screenshots/android-course.png) ·
[player (normal view)](docs/screenshots/android-player.png) ·
[settings with device pairing](docs/screenshots/android-settings.png).

## Quick start — from install to binge-learning

> **Prerequisites:** Python 3.10+, [Node.js](https://nodejs.org) 18+ (one-time UI build) and
> Git. Windows is the happy path; macOS/Linux users see
> [the manual setup](offline_platform/docs/setup.md).

```bash
# 1. Get the platform
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
pip install -e .
pip install -r offline_platform/backend/requirements.txt

# 2. Launch your private learning platform
powershell -ExecutionPolicy Bypass -File offline_platform\Start-OfflineCoursera.ps1
```

The launcher builds the web UI the first time, starts the backend on
`http://127.0.0.1:8000` and opens your browser. Then:

1. Click **Connect Coursera** — the platform opens a Coursera sign-in window. Sign in
   normally (MFA included). The platform detects the session automatically and **caches
   the login for you** — no cookie files, no browser extensions, no manual exports.
2. Download any course or specialization you are enrolled in from the web UI, or click
   **Scan local Coursera library** if you already have a `dl_coursera` archive.
3. Learn: browse, play, resume — on your computer or in the Android app.

> Want it available to every device in your home, including the Android app? Skip the
> local launcher and deploy the **Docker installation** on an always-on machine — see
> [Docker installation](#docker-installation--the-always-on-server-as-implemented).

### Connecting your Coursera account

You never handle cookies yourself. The platform's **Connect Coursera** flow opens a
real Coursera login page, watches for your session to establish (the same detection the
upstream tools use), then stores the session where the downloader can use it. Cookie
values are never displayed, logged or exposed through any API, and your password never
touches this platform — you sign in on Coursera's own page.

The cached session lasts about two weeks; when downloads start failing, click
**Connect Coursera** again — the same two clicks, no extensions, no exports.

**Enroll first** — otherwise paid material is reported `ACCESS-RESTRICTED` instead of
downloaded.

<details>
<summary><b>Downloading a whole specialization (like IBM AI Enterprise Workflow)</b></summary>

The web UI downloads specializations directly — pick a specialization and start the
download. If you prefer the command line, point the bundled engine at the same session
file the platform cached during **Connect Coursera** (in the platform data directory) —
or export cookies yourself if that is how you like to work:

```bash
dl_coursera --spec --cookies <platform-data>/CourseraCookies.txt --outdir C:/Coursera/Archive \
  --quiz --download-reading-audio --verify-download ibm-ai-workflow
```

`--verify-download` audits every outline item against the files on disk and tells you exactly
what Coursera withheld, so "done" means done.
</details>

<details>
<summary><b>macOS / Linux (manual setup)</b></summary>

```bash
cd offline_platform/frontend && npm install && npm run build   # one-time UI build
cd ../backend && python -m uvicorn app.main:app --port 8000    # serve on loopback
```
</details>

<details>
<summary><b>Power-user: the full download engine</b></summary>

The bundled engine is a full-featured Coursera downloader — selective quizzes, subtitle
languages, narration-audio packaging, VR-player MP4s, Jellyfin/Plex export and an offline
completeness audit:

```bash
# Audit an existing download without cookies or network
dl_coursera --verify-only --spec --outdir C:/Coursera/Archive ibm-ai-workflow

# Export as a Jellyfin library (course = season, lesson = episode)
dl_coursera --media-export-only --media-source C:/Coursera/Archive/my-course \
  --media-profile jellyfin --media-output C:/Coursera/Jellyfin
```

Full CLI reference and media-export options: [DEVELOPMENT.md](DEVELOPMENT.md),
[COURSERA_MEDIA_LIBRARY_INTEGRATION.md](COURSERA_MEDIA_LIBRARY_INTEGRATION.md) and
[COURSERA_JELLYFIN_NFO_REPORT.md](COURSERA_JELLYFIN_NFO_REPORT.md).
</details>

## How it works

```
Coursera ──(one-time login in the app)──► dl_coursera downloader ──► C:/Coursera/Archive
                                                     │  real files: MP4 · SRT · HTML · MP3
                                                     ▼
                              ┌──────────────────────────────┐
                              │  Offline Platform server     │
                              │  FastAPI + SQLite + React UI │
                              └──────────────────────────────┘
                                │                        │
              LAN · no key      │                        │  remote · device private key
              (no username,     │                        │  (signed challenges, no
               no password)     │                        │   username, no password)
                                ▼                        ▼
                  ┌────────────────────────┐   ┌────────────────────────┐
                  │ Browser on your LAN    │   │ Android app (APK)      │
                  │ browse · play · resume │   │ sync courses · offline │
                  │ quiz · search          │   │ playback · sync progress│
                  └────────────────────────┘   └────────────────────────┘
```

The platform **never modifies your archive** — it reads it, indexes it into a local database
and serves it. Delete the database and your downloads are untouched.

### Outline parity you can trust

A rescan rebuilds the library to match the online Coursera outline item-for-item: module
order, lesson containers, item order and availability. Content Coursera did not serve (locked
quizzes, peer reviews, external labs) appears at its online position and is labelled
**Not downloaded** instead of silently vanishing. Verified against two real archives:

- `IBM AI Enterprise Workflow` — 6 courses, 304 outline entries, exact parity
- `IBM RAG and Agentic AI` — 10 courses, 418 outline entries, exact parity

## Docker installation — the always-on server (as implemented)

The production deployment runs the whole platform — FastAPI API, built React UI and the
`dl_coursera` downloader — as **one Docker container** on an always-on server (NAS), so
your courses are available to every device on your home network, 24/7. This is exactly
how this project runs in production.

### 1. Prepare the server directories

SSH into the server and create the persistent storage next to the repo clone:

```bash
ssh <nas-admin>@<server-ip>
sudo mkdir -p /volume1/docker/00-Docker/coursera-offline/{library,appdata,src}
cd /volume1/docker/00-Docker/coursera-offline/src
git clone https://github.com/FreemindTrader/coursera-offline-platform.git .
```

| Server directory | Mounted at (container) | Holds |
|---|---|---|
| `…/coursera-offline/library` | `/data/library` | Course archive (`Archive/`), Jellyfin export |
| `…/coursera-offline/appdata` | `/data/app` | SQLite DB (`platform.db`), settings, logs, `CourseraCookies.txt` |

### 2. Copy in your course library

Copy every course/specialization folder of your library root into the `library` share.
Do **not** copy a workstation `platform.db` into `appdata` — a fresh container database
imports the library automatically on first scan.

No cookies to copy: once the container is up, open the web UI and click **Connect
Coursera** — sign in on Coursera's own page and the platform caches the session into
`appdata/CourseraCookies.txt` for the downloader (the file the compose file already
points at). Re-connect whenever the session expires (~two weeks).

### 3. Start the container

```bash
sudo docker compose -f offline_platform/docker/docker-compose.yml up -d --build
sudo docker logs -f coursera-offline-platform
```

The committed compose file wires everything: port `8484:8000`, the two bind mounts,
`COURSERA_LIBRARY_ROOT=/data/library`, `OFFLINE_PLATFORM_DATA=/data/app`,
`COURSERA_COOKIES_PATH=/data/app/CourseraCookies.txt`, device-key authentication
(`OFFLINE_PLATFORM_DEVICE_AUTH=1`) and a `/api/health` healthcheck. New downloads made
from the web UI land in `/data/library/Archive/<slug>` inside the mounted volume.

### 4. Verify

```bash
curl http://<server-ip>:8484/api/health      # {"database": true, ...}
docker ps                                    # STATUS: Up (healthy)
```

Open `http://<server-ip>:8484` from any browser on the LAN — no login, no key needed
(see [Access model](#access-model-lan-vs-remote)).

> 📘 Full NAS walkthrough — directory layout, robocopy examples for moving an existing
> Windows library onto the NAS, and a verification checklist — lives in
> [offline_platform/docker/README.md](offline_platform/docker/README.md).

## Offline Jupyter labs — notebooks that actually run

Some Coursera courses ship hands-on Jupyter notebooks inside ZIP attachments
(`AIF360-tutorial.ipynb.zip`, case-study bundles). The platform already downloads those
ZIPs; now it turns them into working labs **without contacting Coursera**.

- **Automatic extraction** — every notebook-bearing ZIP is expanded into a persistent
  workspace (`/data/app/labs/<id>/`), preserving relative paths, rejecting path traversal
  and macOS `._` stubs, and keeping edits across library rescans. A `lab-index.json`
  records notebooks, supporting datasets and any missing referenced files.
- **Launch Lab** — lessons with a notebook show a **Launch Lab** button. Clicking it asks
  the backend to check JupyterLab, then opens the exact notebook at a tokenized LAN URL.
- **A separate, private JupyterLab container** — the labs stack is an independent Compose
  project (`coursera-labs`, container `coursera-jupyterlab`) so it can never disturb the
  platform container. It binds port `8888` only to the NAS private LAN address and
  requires token authentication (unauthenticated requests get HTTP 403). The backend needs
  no Docker socket: it shares the token through a mode-600 file and checks
  `/api/status`.
- **Truly offline execution** — the lab image bakes Python packages and datasets at
  **build time** (for AIF360: `aif360==0.6.1` plus the German Credit raw data inside
  `aif360/data/raw/german/`). Notebook cells that load data and compute therefore run
  with no network at all.
- **Persistent edits** — notebooks, datasets and new test notebooks are written into
  `/volume1/docker/00-Docker/coursera-offline/appdata/labs`, so they survive container
  restarts and browser closes — on desktop and on an Android browser over the private LAN.

### Set up the lab service on the NAS

The platform compose file expects a shared token file at `/data/app/labs-token`
(`OFFLINE_PLATFORM_LABS_TOKEN_FILE`), the launch URL in
`OFFLINE_PLATFORM_LABS_URL`, and `OFFLINE_PLATFORM_LABS_OWNER=1000:100` so extracted labs
stay writable by the non-root Jupyter user. Create the secrets on the server:

```bash
cd /volume1/docker/00-Docker/coursera-offline
python3 -c "import secrets; print(secrets.token_urlsafe(32))" \
  | ssh <nas-admin>@<server-ip> 'read T; \
      printf "%s\n" "$T" > /volume1/docker/00-Docker/coursera-offline/appdata/labs-token; \
      chmod 600 /volume1/docker/00-Docker/coursera-offline/appdata/labs-token; \
      printf "LABS_TOKEN=%s\nLABS_NOTEBOOK_DIR=/volume1/docker/00-Docker/coursera-offline/appdata/labs\nLABS_BIND_HOST=<server-ip>\nLABS_REQUIREMENTS_DIR=/volume1/docker/00-Docker/coursera-offline/lab-requirements\n" "$T" \
        > /volume1/docker/00-Docker/coursera-offline/labs.env; \
      chmod 600 /volume1/docker/00-Docker/coursera-offline/labs.env'
```

Build and start both stacks:

```bash
cd /volume1/docker/00-Docker/coursera-offline/src

# Platform (backend + built frontend)
sudo docker compose -f offline_platform/docker/docker-compose.yml up -d --build

# JupyterLab (separate project; builds offline_platform/docker/Dockerfile.labs)
sudo docker compose --env-file /volume1/docker/00-Docker/coursera-offline/labs.env \
  -f offline_platform/docker/docker-compose.labs.yml up -d --build
```

Then rescan the library once so notebooks get extracted
(`POST http://<server-ip>:8484/api/library/rescan`), open a notebook lesson in the web UI,
and press **Launch Lab**.

| Service | Container | Image | Port |
|---|---|---|---|
| Coursera Offline Platform | `coursera-offline-platform` | `coursera-offline-platform:latest` | `0.0.0.0:8484` |
| JupyterLab | `coursera-jupyterlab` | `coursera-jupyterlab-labs:local` | `<server-ip>:8888` (private LAN only) |

**Verify:**

```bash
curl http://<server-ip>:8484/api/health
curl -X POST http://<server-ip>:8484/api/labs/lesson/<lesson-id>/start
```

The second call returns a URL of the form
`http://<server-ip>:8888/lab/tree/<lab>/<notebook>.ipynb?token=…` (treat the token as a
secret). Open that URL in a browser on the LAN to use the notebook.

**Notes and honest limits**

- Only ZIP attachments containing `.ipynb` are expanded. Labs that exist solely as an
  external Coursera workspace without a downloaded ZIP are not covered.
- More courses may need extra Python packages or datasets. Add them to
  `offline_platform/docker/Dockerfile.labs` and rebuild the image; runtime execution
  deliberately avoids downloading packages. Notebook cells that themselves call
  `pip install` or fetch data fail offline unless those dependencies are preinstalled.
- JupyterLab is not exposed publicly and is not proxied through port 8484; it is reached
  directly at the NAS private address with the token. Use a private LAN address only.
- Backup `appdata/labs`, `appdata/labs-token`, `labs.env` and `platform.db`; stop the labs
  stack with `docker compose --env-file … -f offline_platform/docker/docker-compose.labs.yml down`
  (never use `down -v`, and never delete the course archive).
- Verified on the NAS (Docker 24.0.2, Compose v2.20.1): real AIF360 notebook execution,
  dataset loading, persistence across a JupyterLab restart, offline execution with the
  network disabled, and Android Chrome over the private LAN.

> 📘 Full implementation and evidence record: [docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md](docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md).

## Android companion app (APK)

A native Android client (Kotlin + Jetpack Compose + Material 3 + Media3 ExoPlayer)
syncs selected courses from the platform server to your phone for fully offline study —
no Coursera login on the phone, no cookies, ever.

- **Selective sync** — pick individual lessons or whole modules, "Videos only" toggle;
  subtitles are fetched automatically with each video. The whole library is never
  downloaded without your say-so.
- **Robust download engine** — WorkManager queue with per-file cancel/retry/delete,
  HTTP Range resume with validator checks (206 + `If-Range` — no corrupt appends),
  atomic `.part` → final rename, insufficient-space guard. **On your home Wi-Fi/LAN all
  queued files download in parallel at full speed**; the concurrency setting governs
  only cellular/remote transfers.
- **Offline playback** — local MP4 with local VTT subtitles, resume position, 10s seek
  controls and a **full-screen toggle** (landscape, system bars hidden, video fills the
  display with no letterbox bars); readings render offline in a sandboxed WebView with
  JavaScript disabled.
- **Progress round-trip** — progress recorded offline is queued on-device and
  reconciled with the server on reconnect (completion preserved, newer timestamp wins),
  so phone and web stay in sync.
- **Device-key authentication** — on the LAN the app connects like a browser; for
  remote access it pairs once and then signs challenges automatically — no username,
  no password (see [Access model](#access-model-lan-vs-remote)).

**Install:** grab the debug APK from
`android/app/build/outputs/apk/debug/app-debug.apk` (build it yourself below — the
release APK is built the same way with signing), allow "install from this source", then
point it at your server in **Settings → Server URL** (e.g. `http://10.86.12.88:8484`)
and tap **Test Connection**.

**Build it yourself** (JDK 17 + Android SDK API 34, or just open `android/` in Android
Studio and press Run):

```bash
cd android
./gradlew :app:assembleDebug          # Windows: gradlew.bat :app:assembleDebug
./gradlew :app:testDebugUnitTest      # JVM unit tests
```

Full app documentation: [android/README.md](android/README.md).

## iOS companion app (IPA, AltStore)

A native iOS client (SwiftUI + AVPlayer) with the same offline behavior as the
Android app: same dark Netflix-style interface, same device-key pairing, same
Range-resume download engine, same offline progress queue and conflict policy.
It works with the existing platform server — no separate iOS backend, no
Coursera cookies on the phone.

- **Supported iOS versions:** iOS 16.0+ (iPhone; portrait UI, landscape video).
- **Offline library** — course catalog, lessons, videos, VTT/SRT subtitles,
  reading lessons and progress all live in app-private storage (SQLite catalog
  + media files, excluded from iCloud backups) and survive app/device restarts
  and AltStore signing refreshes.
- **Playback** — AVPlayer with standard iOS controls, resume position, seek,
  playback-speed selection (0.5×–2×), fullscreen landscape mode, and external
  VTT/SRT subtitle files rendered by a synchronized overlay.
- **Installation** — the GitHub Actions **iOS Build** workflow produces an
  unsigned IPA artifact; **AltStore Classic** (Windows AltServer + free Apple
  ID, 7-day refresh) signs and installs it. No paid developer account, no App
  Store, no Mac required.

```bash
# iOS tests/build run on GitHub Actions (macOS runners); see:
#   .github/workflows/ios.yml     (test + unsigned IPA artifact)
#   ios/BUILD-INSTALL.md          (trigger, download, AltStore install/refresh)
#   docs/engineering/IOS-IMPLEMENTATION.md  (architecture + feature parity matrix)
```

## Access model — LAN vs remote

| | On your LAN / intranet | Remote (away from home) |
|---|---|---|
| **Browser** | Just open `http://<server-ip>:8484` — **no key, no login, no password** | Device key required (pair a device first) |
| **Android app** | Connects exactly like a browser — enter the server URL, done | Pair once on the LAN, then sign-in is automatic forever |
| **What authenticates you** | Your position on the trusted private network | A per-device **private key** (SSH-style: server issues a challenge, the device signs it) |

How the device key works:

1. **Pair on the LAN, once.** In the Android app (Settings → Device key pairing →
   **Pair with server**) while on the same Wi-Fi as the server. The server generates a
   private key and transfers it to the device over the trusted LAN. That is the only
   moment trust is established — there is no username or password anywhere in the flow.
2. **Go remote.** Away from home (cellular, another network), the server rejects
   unauthenticated requests. The paired device transparently requests a challenge,
   signs it with its private key and gets a session — you never notice, and you never
   type credentials.
3. **Revoke anytime.** Remove the device on the server or tap **Remove key** in the
   app; the key stops working immediately.

LAN clients stay keyless by design (`OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST=1`, the
compose default): anyone on your private home network can browse and learn without
setup, exactly like a household media server. Set the flag to `0` if you want the key
enforced on the LAN too — the trade-off is that the web browser cannot sign challenges
yet, so LAN browsers would need pairing support first.


## Privacy & legality

- 🔒 **Cookies are used only to talk to Coursera.** They are never displayed, logged or
  uploaded. All content is stored on your disk.
- 🏠 **Your network, your rules.** Run the server loopback-only on a laptop, or deploy it
  on your own NAS/server with Docker for whole-home access. LAN clients need no key;
  remote clients authenticate with a per-device private key — never a username/password
  pair. Never port-forward the raw port to the WAN unprotected.
- 🍪 **No Coursera credentials on your phone.** The Android app talks only to your own
  server and never touches Coursera cookies or admin endpoints.
- ⚖️ **For personal offline study of content you have lawful access to.** No DRM is
  circumvented; the downloader uses the same streams your browser plays. Please respect the
  [Coursera Terms of Use](https://www.coursera.org/about/terms) and never redistribute
  downloaded material. All course content remains the property of Coursera and its partners.
- 🧠 **No fabricated content.** Quiz answer keys are not exposed by Coursera, so quizzes run
  in self-review mode. The platform would rather show an honest gap than invent content.

## FAQ

<details>
<summary><b>Do I need to be enrolled?</b></summary>
You need access to whatever you download. Enroll first, otherwise paid material shows up as
<code>ACCESS-RESTRICTED</code> in the audit rather than being downloaded.
</details>

<details>
<summary><b>How long does the Coursera login last?</b></summary>
About two weeks. When downloads start failing, click <b>Connect Coursera</b> in the web UI
and sign in again — the platform caches the new session automatically. No browser
extensions, no cookie exports, no password stored.
</details>

<details>
<summary><b>Can I watch on my TV or media server?</b></summary>
Yes — export the archive as a Jellyfin/Plex-style library (course = season, lesson = episode)
with posters and NFO metadata. Browser playback is the primary interface; media-server
playback is a bonus.
</details>

<details>
<summary><b>How do I watch on my phone?</b></summary>
Install the <a href="#android-companion-app-apk">Android app</a> (APK), point it at your
server's URL while on the home Wi-Fi, select the lessons you want and tap <b>Sync Selected
to Phone</b>. On the LAN no key is needed; when you later leave home, pair the device once
on the LAN and it keeps working remotely via its device key — no username or password.
Downloaded lessons play in airplane mode and your progress syncs back when you reconnect.
</details>

<details>
<summary><b>Where is my data?</b></summary>
Downloads live in your archive directory (default <code>C:/Coursera/Archive</code>); platform
state lives in <code>offline_platform/backend/data/platform.db</code>. Both are yours to
move, back up or delete.
</details>

<details>
<summary><b>Something doesn't download?</b></summary>
Check the network, confirm enrollment, click **Connect Coursera** again to refresh the
cached session, and delete
<code>&lt;archive&gt;/&lt;slug&gt;/.cache</code> to force a re-crawl. If it still fails, open
an issue with the command you ran and <code>&lt;slug&gt;/.cache/main.log</code> if it exists.
</details>

## Proof, not promises

This project ships with its own test evidence:

- **104 downloader tests** — completeness audit, media export, NFO generation, CLI
- **66 platform tests** — importer parity against real archives, APIs, progress, media
- **12 frontend tests** — grouping, players, quiz rendering
- **Android JVM unit tests** — lane policy, download selection, progress reconciliation,
  URL security policy; APK built and exercised against the live server
- **End-to-end suite** — blocks every non-local network request and asserts `blocked == []`
- **Real case study** — a complete 10-course Professional Certificate: 358 tasks, 3.84 GiB,
  110 episodes exported, FFprobe-verified ([report](COURSERA_IBM_CERTIFICATE_REPORT.md))

## Documentation

| Document | Contents |
|---|---|
| [Platform docs](offline_platform/docs) | Setup, architecture, API, user guide, status, testing, known issues |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Architecture, module map, extension points |
| [COURSERA_IBM_CERTIFICATE_REPORT.md](COURSERA_IBM_CERTIFICATE_REPORT.md) | End-to-end certificate download, audit and Jellyfin verification |
| [COURSERA_COMPLETENESS_REPORT.md](COURSERA_COMPLETENESS_REPORT.md) | What the completeness audit checks |
| [COURSERA_SUBTITLE_QUALITY_REPORT.md](COURSERA_SUBTITLE_QUALITY_REPORT.md) | Subtitle alignment quality evidence |
| [docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md](docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md) | Offline JupyterLab deployment, configuration and verification evidence |
| [docs/engineering](docs/engineering) | Decisions, known issues, testing evidence, task state |

## Roadmap

- [x] Device-key authentication for remote access (LAN stays keyless by default)
- [x] Android companion app (APK): offline sync, playback, progress round-trip
- [x] LAN full-speed parallel downloads in the Android app
- [x] Android full-screen video playback (landscape, edge-to-edge, no letterbox bars)
- [x] Offline JupyterLab labs with Launch Lab, persistent edits and preinstalled datasets
- [ ] Web-browser support for device-key challenges (today only the app can sign)
- [ ] Dark mode and keyboard-only navigation
- [ ] Playlist-style continuous playback
- [ ] Linux/macOS launcher scripts
- [ ] Simplified Chinese UI

Contributions are welcome — open an issue or a pull request.

## Who built this — an AI-built project

Here is something you don't see every day: **the entire platform was built by AI agents,
end to end.** Not a snippet, not a helper — the whole thing:

- **GLM** (Z.ai) — designed and implemented the offline learning platform: the FastAPI
  backend, the React frontend, the archive importer, the Coursera-outline parity logic,
  the completeness-audit fixes, 66 backend + 12 frontend tests, the Playwright E2E suite
  and the documentation.
- **DeepSeek** — AI engineering collaboration on the development workflow.

A human product owner set the goals, made the calls and directed the work; the AI agents
wrote the code, ran the tests, captured the screenshots and wrote every page of the docs.
182 automated tests, two real-archive parity proofs and an end-to-end suite that blocks all
non-local network traffic were produced the same way.

We share this openly as a working example of how far AI-assisted engineering has come:
a multi-service product, built and verified by AI, for the benefit of everyone who wants
to keep learning offline. Fork it, read the code, reuse the patterns — that is the point.

## Credits — standing on the shoulders of giants

This project would not exist without:

- **[FLZ101/dl_coursera](https://github.com/FLZ101/dl_coursera)** (MIT) — the original
  Coursera downloader. Its crawler, download engine and archive format are the foundation
  everything here runs on. Thank you. 🙏
- **[Joonas12334/coursera-dl-plex-importer](https://github.com/Joonas12334/coursera-dl-plex-importer)**
  — the documented behaviour that inspired the media-library export (the implementation here
  is independent; no code was reused).
- **[Coursera](https://www.coursera.org)** and its university and industry partners — for the
  courses. If you like this platform, keep learning there; it exists because their content is
  worth keeping.

## License

Released under the [MIT License](LICENSE.txt).

---

<div align="center">

**If this project saved your commute, please ⭐ star it — it helps other learners find it.**

</div>

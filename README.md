<div align="center">

# Coursera Offline Platform

**Your personal, self-hosted learning library for the courses you are entitled to study.**

A private learning environment for organizing supported course materials, studying locally, and tracking your learning progress.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE.txt)
[![Platform CI](https://github.com/FreemindTrader/coursera-offline-platform/actions/workflows/platform.yml/badge.svg)](https://github.com/FreemindTrader/coursera-offline-platform/actions/workflows/platform.yml)
[![Release](https://img.shields.io/github/v/release/FreemindTrader/coursera-offline-platform)](https://github.com/FreemindTrader/coursera-offline-platform/releases)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](#quick-install-docker-recommended)
[![Issues](https://img.shields.io/github/issues/FreemindTrader/coursera-offline-platform)](https://github.com/FreemindTrader/coursera-offline-platform/issues)

</div>

![My Courses dashboard showing imported courses and progress](docs/screenshots/web/library.png)

## Project overview

Coursera Offline Platform turns a local archive produced by the bundled
[`dl_coursera`](https://github.com/FLZ101/dl_coursera) downloader into a browsable, playable
course library. It is a FastAPI backend, a React frontend and a SQLite database packaged as
one Docker container, with optional companion apps for Android and iOS.

- Import existing `dl_coursera` archives or download courses you are enrolled in.
- Study offline: videos with subtitles, narrated readings, sanitized reading pages, downloaded
  quizzes for self-review, and Jupyter notebook labs.
- Keep your progress: per-lesson position, completion, course progress and a Current Learning
  dashboard live in a local SQLite database.
- Own your data: the archive stays read-only, nothing is sent to a third party, and there is
  no telemetry, account system or advertising.

### Why the project exists

Course material you have lawful access to should not disappear when the connection drops. This
project keeps that material in a format you control and makes it pleasant to study from a
laptop, a phone or a home server. It is an independent project and is not affiliated with or
endorsed by Coursera; see [Legal and content usage](#legal-and-content-usage).

## Repository structure

Source code, tests, tooling and documentation are grouped by purpose:

```text
src/
  dl_coursera/        downloader package (CLI: src/dl_coursera_run.py)
  backend/            FastAPI backend (app/, requirements.txt)
  frontend/           React + TypeScript + Vite UI
  android/            native Android companion app
  ios/                native iOS companion app
tests/
  cli/                downloader CLI unit tests
  backend/            backend unit and API tests
scripts/
  build/              Nuitka CLI packaging script
  deployment/         Windows local launcher
docker/               Dockerfiles and fixed-mount NAS Compose files
examples/             downloader usage examples
docs/                 documentation (index: docs/README.md)
data/                 Docker quick-start bind-mount placeholders
```

See [docs/architecture/repository-structure.md](docs/architecture/repository-structure.md)
for directory purposes, documentation and screenshot conventions, and where to place new
files.

## Verified features

The table distinguishes what has been exercised in tests or on a running deployment from what
is planned.

| Area | Status | What it does |
|---|---|---|
| Course library import | Verified | Scans a library root for `dl_coursera` course/specialization folders, indexes modules, lessons and resources into SQLite, and never modifies the archive. |
| Outline parity | Verified | Locked or unsupported Coursera outline items are imported at their online position and shown as unavailable instead of silently disappearing. |
| Course discovery and downloads | Verified | Paste a Coursera course/specialization URL in the UI, follow live logs, and auto-import the result. Existing archives can be rescanned at any time. |
| Video and subtitle playback | Verified | Local video with SRT→WebVTT conversion, playback speed and resume position. |
| Reading pages and narrated readings | Verified | HTML readings are sanitized and rendered in a sandboxed frame; reading narration audio and its text transcript are served locally when downloaded with `--download-reading-audio`. |
| Quizzes (self-review) | Verified | Quizzes downloaded with `--quiz` render questions and options in an ungraded self-review view. Official answer keys are not exposed by Coursera and are never fabricated. |
| Offline Jupyter labs | Verified | Notebooks from ZIP attachments and authorized Coursera LTI descriptions are extracted, indexed, and launched in an optional token-authenticated JupyterLab container. |
| Learning progress and Current Learning | Verified | Per-lesson position/completion, course progress, resume, pause/resume state, and a Current Learning dashboard. |
| Device-key authentication | Verified | Non-LAN API clients can be required to present a paired-device session token; optional JupyterLab uses a shared token file. Web-browser pairing is not implemented yet. |
| Android companion app | Source included | Kotlin/Compose APK source in `src/android/`: selective sync, offline playback with subtitles, progress round-trip, device pairing. Build it locally with Gradle. |
| iOS companion app | Source included | SwiftUI app in `src/ios/`: offline library, AVPlayer playback, progress sync, device pairing. Built as an unsigned IPA by GitHub Actions for AltStore. |
| Media library export | Verified (CLI) | The downloader can export a course archive as a Jellyfin/Plex-style library with posters and NFO metadata. |
| Internationalization | Partial | English (default), Simplified Chinese, Traditional Chinese, Spanish, Portuguese and French are implemented for the navigation/account shell; remaining UI strings are documented in [docs/community/TRANSLATIONS.md](docs/community/TRANSLATIONS.md). |

### Screenshots

All screenshots are real captures from the running application.

| Course overview | Video with subtitles |
|---|---|
| ![Course overview](docs/screenshots/web/course-overview.png) | ![Video lesson](docs/screenshots/web/lesson-video.png) |

| Reading lesson | Self-review quiz |
|---|---|
| ![Reading lesson](docs/screenshots/web/lesson-reading.png) | ![Quiz](docs/screenshots/web/ibm-ai-workflow-quiz.png) |

More web screenshots: [program](docs/screenshots/web/program.png) ·
[my courses](docs/screenshots/web/my-courses.png) ·
[downloads](docs/screenshots/web/downloads.png) ·
[settings](docs/screenshots/web/settings.png) ·
[current learning](docs/screenshots/web/current-learning.png) ·
[withheld item](docs/screenshots/web/ibm-ai-workflow-withheld.png).

Android screenshots: [courses](docs/screenshots/android/android-courses.png) ·
[player](docs/screenshots/android/android-player.png) ·
[downloads](docs/screenshots/android/android-downloads.png) ·
[settings](docs/screenshots/android/android-settings.png).

## Quick install (Docker, recommended)

Requirements: Docker Engine 20.10+ (or Docker Desktop) with Compose v2, Git, and about 2 GB of
free disk space for the image plus whatever your course library needs.

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Open `http://localhost:8484` and check the API:

```bash
curl http://localhost:8484/api/health
```

What happens on first start:

1. The image builds the React frontend and installs the backend and downloader.
2. Persistent data is created under `./data`:
   `./data/library` is mounted at `/data/library` (put course archives in
   `./data/library/Archive/`), and `./data/app` is mounted at `/data/app` (SQLite database,
   settings, logs and cookies). The empty directories contain tracked `.gitkeep`
   placeholders, so a fresh clone already has the bind-mount directories on older Docker
   and Compose versions; everything inside them except the placeholders is git-ignored.
3. The backend creates the database and imports any course archives it finds under the
   library root.

To customize the port, data directory or authentication defaults:

```bash
cp .env.example .env
# edit .env, then:
docker compose up -d
```

Configuration values are described in [Configuration](#configuration).

### Connecting your Coursera account

The platform needs an authorized Coursera session to list your enrollments and download
courses you can access. Offline learning never requires a Coursera connection.

- **In Docker or on a headless server (supported path):** Playwright and interactive browser
  sign-in are intentionally omitted from the Docker image (and a headless Linux container
  cannot open a browser window on your desktop). Open `/login` — the app automatically detects
  headless/Docker mode (`interactive_login_available: false`), hides the browser-login button,
  and shows an **Import & verify cookies** form. Sign in to coursera.org in your own browser,
  export cookies in Netscape `cookies.txt` format (or copy the `CAUTH=...` cookie header), then
  either upload the file or paste it and click **Import & verify cookies**. The form clears on
  submit and validates immediately against Coursera. You can also import cookies via
  **Settings**, via `POST /api/coursera/cookies` (`{"content": "..."}`), or by replacing the
  mounted `<data>/app/CourseraCookies.txt` file directly. Cookie contents are never displayed,
  logged or returned by the API.
- **Desktop installation with Playwright:** the interactive browser login (**Login to
  Coursera** / **Reconnect to Coursera**) requires the desktop requirements installed into the
  backend interpreter (`pip install -r src/backend/requirements-desktop.txt`) and Microsoft
  Edge (the default `msedge` channel). If Edge is not installed, also run
  `playwright install chromium`. Manual cookie import remains available under **Or import
  Coursera cookies manually** on `/login` and in **Settings → Advanced**.

Session cookies last roughly two weeks. When downloads fail with an authentication error,
refresh the session the same way. You must already be enrolled in a course to download it;
locked or account-restricted items stay unavailable rather than being fabricated.

### Optional offline Jupyter labs

Notebook labs use a second, independent Compose project so it cannot disturb the platform:

```bash
# 1. Generate a token and write it to both places
python -c "import secrets; print(secrets.token_urlsafe(32))"
#    - put the value in .env as LABS_TOKEN=...
#    - write the same value to ./data/app/labs-token (chmod 600)

# 2. Start the labs stack
docker compose -f docker-compose.labs.yml up -d --build

# 3. If you open labs from another device, set the reachable URL in .env:
#    OFFLINE_PLATFORM_LABS_URL=http://<server-lan-ip>:8888
#    LABS_BIND_HOST=<server-lan-ip>
docker compose up -d
```

Then open a notebook lesson in the web UI and press **Launch Lab**. JupyterLab binds to
loopback by default; only override `LABS_BIND_HOST` with a private LAN address, never a public
one. See [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md) and
[docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md](docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md)
for the internals and recorded evidence.

### Manual / development installation

Python 3.10+ (3.12 recommended) and Node.js 18+:

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
pip install -e .
pip install -r src/backend/requirements-desktop.txt

cd src/frontend && npm ci && npm run build && cd ../..
python -m uvicorn app.main:app --app-dir src/backend --host 127.0.0.1 --port 8000
```

On Windows there is also a launcher that builds the UI when needed and opens the browser:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\deployment\Start-OfflineCoursera.ps1
```

See [docs/deployment/setup.md](docs/deployment/setup.md) for
`OFFLINE_PLATFORM_DATA`, `COURSERA_LIBRARY_ROOT` and the other backend settings.

## Supported environments

| Environment | Status | Notes |
|---|---|---|
| Linux server with Docker Compose | Supported | The documented quick-install path; CI builds the image and smoke-tests `/api/health`. |
| Synology NAS (DSM, Docker Compose) | Verified deployment | The reference deployment runs on a Synology NAS (Docker 24.0.2, Compose v2.20.1); the fixed-mount server layout is in [docker/docker-compose.yml](docker/docker-compose.yml). |
| Windows / macOS with Docker Desktop | Expected to work, not verified in this repository's test environment | The Compose file uses standard bind mounts and a Linux container. |
| Unraid / TrueNAS SCALE | Not tested | Community reports are welcome; no compatibility is claimed. |
| Windows desktop (no Docker) | Verified development setup | Python + Node + PowerShell launcher; interactive Coursera login additionally needs Playwright. |
| macOS / Linux desktop (no Docker) | Manual steps documented | Run the backend and built frontend directly as shown above. |

## System requirements

- Docker: Docker Engine 20.10+ with Compose v2 (or Docker Desktop).
- Manual install: Python 3.10+ (3.12 tested), Node.js 18+ (22 tested in CI) and npm.
- Disk: image (~250 MB) plus your course library; `./data/app` grows slowly (SQLite database
  and extracted notebooks).
- Optional: a desktop browser only for the interactive Playwright login; lab notebooks need
  the optional JupyterLab container plus any Python packages baked into
  `docker/Dockerfile.labs`.

## Configuration

The root Compose file reads an optional `.env` file (copy `.env.example`). Backend settings
come from environment variables; values saved on the Settings page override the defaults.

| Variable | Default (Compose) | Purpose |
|---|---|---|
| `PLATFORM_PORT` | `8484` | Host port mapped to the container's port 8000. |
| `COURSERA_DATA_DIR` | `./data` | Host directory for persistent `library/` and `app/` data. |
| `COURSERA_LIBRARY_ROOT` | `/data/library` in Docker, `C:\Coursera` locally | Root scanned for course archives. |
| `COURSERA_MEDIA_ROOT` | `<library_root>/Jellyfin` | Root for exported media/artwork. |
| `OFFLINE_PLATFORM_DATA` | `/data/app` in Docker, `src/backend/data` locally | SQLite database, settings, logs, cookies. |
| `COURSERA_COOKIES_PATH` | `<data>/CourseraCookies.txt` | Netscape cookies file used by the downloader. |
| `DL_COURSERA_PYTHON` | `/usr/local/bin/python` in Docker | Interpreter used to run `src/dl_coursera_run.py`. |
| `OFFLINE_PLATFORM_DEVICE_AUTH` | `1` in the Compose files | Require device tokens for non-LAN API clients. |
| `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST` | `1` | Allow loopback/private-network clients without a token. Set to `0` only when every client can sign device challenges (the Android app can; web browsers cannot yet). |
| `OFFLINE_PLATFORM_LABS_URL` | `http://127.0.0.1:8888` | URL a browser uses to reach JupyterLab. |
| `OFFLINE_PLATFORM_LABS_TOKEN_FILE` | `/data/app/labs-token` | Shared JupyterLab token file (mode 600). |
| `OFFLINE_PLATFORM_LABS_OWNER` | `1000:100` in the Compose files | Owner applied to extracted lab files so JupyterLab can edit them. |
| `LABS_TOKEN` | unset (required for the labs file) | JupyterLab identity token. |
| `LABS_NOTEBOOK_DIR` | `./data/app/labs` | Host path mounted read-write into JupyterLab. |
| `LABS_BIND_HOST` | `127.0.0.1` | Loopback or private LAN address for port 8888. |

Settings changed in the web UI are stored in SQLite and take precedence for that installation.
The cookie file path is shown, but cookie contents are never displayed or logged.

## Course library management

- **Adding an archive:** copy a `dl_coursera` course or specialization folder into
  `<library_root>/Archive/` (or directly under the library root and trigger an import) and
  call `POST /api/library/rescan`. The archive is read-only; rescanning rebuilds platform rows
  without touching files.
- **Downloading with the UI:** open **My Courses** or a course page, use **Connect / Login**
  (or imported cookies) and start a course or specialization download. Jobs stream progress
  and logs, and the finished download is imported automatically.
- **Downloader CLI:** the bundled engine remains available:

```bash
# Audit an existing download without cookies or network
dl_coursera --verify-only --spec --outdir C:/Coursera/Archive ibm-ai-workflow

# Add missing quizzes, readings and authorized LTI notebooks in place
dl_coursera --spec --cookies <cookies-file> --outdir C:/Coursera/Archive \
  --quiz --sync-missing my-specialization

# Export as a Jellyfin library (course = season, lesson = episode)
dl_coursera --media-export-only --media-source C:/Coursera/Archive/my-course \
  --media-profile jellyfin --media-output C:/Coursera/Jellyfin
```

Full CLI reference: [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md).

## Learning progress

- Per-lesson position and completion are stored in SQLite keyed by a stable lesson key, so
  progress survives rescans, restarts and container upgrades.
- Course cards show progress; **Continue learning** reopens the last lesson.
- The **Current Learning** page lists active courses with provider, progress and last-studied
  time, and can pause/resume a course.
- The Android and iOS apps queue offline progress and reconcile it with the server on
  reconnect (completion is preserved; the newer timestamp wins).

## Supported offline functionality

After a course is imported and any notebook assets are present, these work without internet:

- Browsing the library, programs, course outlines, lesson groups and search.
- Video playback with local subtitles, audio playback, reading pages, narrated readings and
  transcripts.
- Self-review quizzes.
- Launching and using pre-provisioned JupyterLab notebooks (packages/data must be baked into
  the lab image or provided in the read-only requirements directory).
- Recording progress and using the companion apps' downloaded course content.

Network is still needed for Coursera-side actions: refreshing enrollments, downloading new
courses, fetching quiz pages and authorized LTI notebooks, and fetching/caching course poster
images that are not yet on disk. There is no telemetry or other outbound traffic.

## Troubleshooting

| Symptom | What to check |
|---|---|
| `docker compose up` says port is already allocated | Change `PLATFORM_PORT` in `.env` and run `docker compose up -d`. |
| Web UI shows "Backend offline" | `docker compose logs -f` and `curl http://localhost:8484/api/health`; wait for the healthcheck to pass after first start. |
| Downloads fail with an authentication error | The Coursera session expired or is missing. On Docker/headless servers, open `/login` and use **Import & verify cookies** (or `POST /api/coursera/cookies` / replace `<data>/app/CourseraCookies.txt`). On desktop, use **Reconnect to Coursera**. |
| Docker login cannot open a browser / earlier builds said "Playwright is not installed" | Expected in headless Docker: the server image intentionally excludes Playwright because a Linux container cannot open a browser window on your desktop. On current builds `/login` automatically switches to the cookie file-upload / paste importer (`interactive_login_available: false`). If you still see the old Playwright button, hard-refresh the browser and make sure you rebuilt the latest image (`docker compose up -d --build`). |
| Desktop reconnect says "Playwright is not installed" | Stop the app and install `src\backend\requirements-desktop.txt` into the launcher's Python (`OFFLINE_PLATFORM_PYTHON` or the `00-Ian-AI` env); restart the launcher. If Microsoft Edge is not installed, also run `python -m playwright install chromium` in that interpreter. See [docs/deployment/setup.md](docs/deployment/setup.md). |
| A download fails on a single item | Open the job log or `<archive>/<slug>/.cache/main.log`; external links in reading supplements can fail permanently, and the downloader reports the URL. Re-run with `--sync-missing` to retry only missing resources. |
| Quizzes missing | The archive was originally downloaded without `--quiz`. Run a missing-resource sync for that course from its page or with `--quiz --sync-missing`. |
| Notebook lab will not launch | Check that `docker-compose.labs.yml` is running, `./data/app/labs-token` matches `LABS_TOKEN`, `OFFLINE_PLATFORM_LABS_URL` is reachable from the browser, and `POST /api/library/rescan` was run after notebooks were added. |
| Library looks stale or empty | Call `POST /api/library/rescan`; confirm course folders are under `<library_root>/Archive/` and visible inside the container. |
| Need to reset platform state only | Stop the container, back up and remove `<data>/app/platform.db`, then start again. Never delete `<data>/library`. |

More limits and known issues: [docs/engineering/KNOWN-ISSUES.md](docs/engineering/KNOWN-ISSUES.md)
and [docs/development/platform-known-issues.md](docs/development/platform-known-issues.md).

## Updating

For a Git checkout with the root Compose file:

```bash
git pull
docker compose up -d --build
```

- The SQLite schema is migrated in place on startup (`init_db()` adds new tables/columns
  without deleting courses, progress or quiz attempts).
- `./data` (or your `COURSERA_DATA_DIR`) is untouched by rebuilds.
- For the NAS fixed-mount layout, the equivalent is
  `docker compose -f docker/docker-compose.yml up -d --build` from the source
  checkout.
- Pin a version by changing the `image:` tag when pulling a published image from
  `ghcr.io/freemindtrader/coursera-offline-platform` (published from version tags once the
  maintainer creates the release tag).

## Backup and restore

Back up two directories: the course archive (`<data>/library`) and platform state
(`<data>/app`). For a consistent SQLite snapshot, stop the container first or use SQLite's
backup command:

```bash
# Consistent backup while the stack is stopped
docker compose stop
tar -czf coursera-offline-backup-$(date +%F).tar.gz data/library data/app

# Or hot-backup just the database with the container running
docker compose exec coursera-offline-platform python -c \
  "import os, sqlite3; os.makedirs('/data/app/backups', exist_ok=True); src=sqlite3.connect('/data/app/platform.db'); dst=sqlite3.connect('/data/app/backups/platform-manual.db'); src.backup(dst); dst.close()"
```

Restore:

```bash
docker compose stop
# replace data/library and data/app with the backed-up copies (keep permissions)
docker compose up -d
curl http://localhost:8484/api/health
```

Never use `docker compose down -v` with a Compose file that declares named volumes, and never
delete the course archive to reset platform state. Back up `data/app/labs`,
`data/app/labs-token` and any `.env` file as well if you use notebook labs.

## Security and privacy

- **Local-first by design.** No analytics, telemetry, advertising or third-party accounts.
- **Cookies are only used to talk to Coursera.** They are never logged, returned by the API or
  sent anywhere else; they live in the git-ignored/persistent data directory.
- **Network exposure.** The Docker install publishes port 8484 on all interfaces so devices on
  your LAN can connect. LAN clients are trusted by default, so do not expose the port directly
  to the internet. Put a TLS-terminating reverse proxy with proper authentication in front if
  you need remote access, and keep JupyterLab on loopback or a private LAN address.
- **Path containment.** Media, artwork, resources and reading content are resolved and checked
  against allowed roots (`app/security.py`); symlink escapes are rejected.
- **Sandboxed readings.** Downloaded HTML is sanitized and served with a restrictive CSP;
  scripts and remote resources are blocked; the iframe stays sandboxed.
- **Secrets hygiene.** `.env`, cookies, databases and local investigation captures are
  git-ignored. CI runs a gitleaks secret scan on every push and pull request.
- **Reporting a vulnerability:** see [SECURITY.md](SECURITY.md). Do not open a public issue for
  an undisclosed vulnerability.

## Legal and content usage

- The **software** in this repository is released under the MIT License ([LICENSE.txt](LICENSE.txt)).
  The license does **not** grant any rights to course content, trademarks or third-party
  materials.
- You must have the right to access and retain any course material you download or store.
  Depending on Coursera's [Terms of Use](https://www.coursera.org/about/terms) and your
  enrollment, permanent retention or redistribution may be restricted. Owning an account does
  not by itself authorize redistribution of course content.
- Do **not** commit downloaded course materials (videos, subtitles, transcripts, readings,
  notebooks, datasets or quiz pages) to this repository or share them publicly. The
  repository intentionally ships no course archives, cookies or answer keys.
- The downloader does not circumvent DRM or access controls; it uses the same authorized
  streams a signed-in browser uses and only fetches content the account can access. Locked,
  account-restricted or unsupported items are reported as unavailable.
- Quiz answer keys and grading metadata are not exposed by Coursera; quizzes run as ungraded
  self-review and no answers are invented.
- Coursera and its partners retain all rights to their course content. This project is
  independent and not affiliated with Coursera. If you believe content in this repository
  infringes your rights, see [SECURITY.md](SECURITY.md) or open an issue.
- The full release review — repository contents, open questions and compliant alternatives
  for screenshots, history and package identity — is in
  [docs/LEGAL-AND-CONTENT-USAGE.md](docs/LEGAL-AND-CONTENT-USAGE.md).

## Development roadmap

Verified and shipped:

- [x] Course library import with outline parity and unavailable-item reporting
- [x] Download manager with live logs, auto-import and idempotent missing-resource sync
- [x] Video/subtitle playback, readings, narrated readings and self-review quizzes
- [x] Offline JupyterLab labs with Launch Lab and persistent edits
- [x] Learning progress, Current Learning dashboard, pause/resume
- [x] Dark/light theme toggle and responsive layout
- [x] Android and iOS companion app source with device-key pairing
- [x] Core shell translations for Simplified/Traditional Chinese, Spanish, Portuguese, French

Planned or proposed (not yet implemented):

- [ ] Complete UI translations beyond the navigation/account shell
- [ ] Web-browser device pairing so `LAN_TRUST=0` can be used from a browser
- [ ] Playlist-style continuous playback
- [ ] Linux/macOS launcher parity with the Windows launcher
- [ ] Optional additional content providers (roadmap candidate — not implemented)
- [ ] Offline-first mobile sync refinements and learning analytics (roadmap candidates)

See [docs/community/ROADMAP.md](docs/community/ROADMAP.md) for the detailed public roadmap.

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) for the development
setup, repository layout, test commands and pull-request expectations. Please follow
[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) and report security issues privately as described in
[SECURITY.md](SECURITY.md).

Good first tasks are labelled in [docs/community/GOOD_FIRST_ISSUES.md](docs/community/GOOD_FIRST_ISSUES.md).
Issue templates live in `.github/ISSUE_TEMPLATE/` and the pull-request template in
`.github/pull_request_template.md`.

## Community support

- **Questions and ideas:** [GitHub Discussions](https://github.com/FreemindTrader/coursera-offline-platform/discussions)
- **Bugs and feature requests:** [GitHub Issues](https://github.com/FreemindTrader/coursera-offline-platform/issues)
- **FAQ:** [docs/community/FAQ.md](docs/community/FAQ.md)
- **Engineering records:** [docs/engineering](docs/engineering)
- **Platform docs:** [docs/README.md](docs/README.md)

## Documentation

| Document | Contents |
|---|---|
| [docs/README.md](docs/README.md) | Documentation index: architecture, development, deployment, guides, community and engineering records |
| [docs/architecture/repository-structure.md](docs/architecture/repository-structure.md) | Directory layout, conventions and where new files belong |
| [docs/development/DEVELOPMENT.md](docs/development/DEVELOPMENT.md) | Architecture, module map, downloader CLI, extension points |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Development setup, tests, conventions, pull requests |
| [SECURITY.md](SECURITY.md) | Security model, supported versions, private reporting |
| [docs/LEGAL-AND-CONTENT-USAGE.md](docs/LEGAL-AND-CONTENT-USAGE.md) | Copyright, platform-policy and licensing review |
| [CHANGELOG.md](CHANGELOG.md) | Release history |
| [docs/investigations/COURSERA_IBM_CERTIFICATE_REPORT.md](docs/investigations/COURSERA_IBM_CERTIFICATE_REPORT.md) | End-to-end certificate download, audit and Jellyfin verification |
| [docs/investigations/COURSERA_COMPLETENESS_REPORT.md](docs/investigations/COURSERA_COMPLETENESS_REPORT.md) | What the completeness audit checks |
| [docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md](docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md) | Offline JupyterLab deployment, configuration and evidence |
| [docs/engineering](docs/engineering) | Decisions, known issues, testing evidence, task state |

## Credits

- **[FLZ101/dl_coursera](https://github.com/FLZ101/dl_coursera)** (MIT) — the downloader
  engine whose crawler, archive format and media export this platform builds on.
- **[Joonas12334/coursera-dl-plex-importer](https://github.com/Joonas12334/coursera-dl-plex-importer)**
  — documented behaviour that inspired the media-library export (implementation is
  independent; no code was reused).
- **Coursera and its university and industry partners** — for the courses; this project exists
  to help learners study material they have lawful access to.

The platform was built with AI engineering agents (GLM and DeepSeek) under a human product
owner; engineering records and verification evidence are kept in `docs/engineering/`.

## License

Released under the [MIT License](LICENSE.txt).

<div align="center">

# 🎓 Coursera Offline Platform

**Download once. Learn anywhere. Your Coursera courses, fully offline.**

A unified, self-hosted web application that combines a Coursera course downloader with a
complete offline learning platform — authenticate, download your enrolled courses, and learn
from a real course player with videos, subtitles, readings and progress tracking. Everything
runs on your own machine.

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE.txt)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![React](https://img.shields.io/badge/frontend-React%2019-61DAFB?logo=react)](offline_platform/frontend)
[![FastAPI](https://img.shields.io/badge/backend-FastAPI-00948A?logo=fastapi)](offline_platform/backend)
[![Docker](https://img.shields.io/badge/deploy-Docker%20Compose-2496ED?logo=docker&logoColor=white)](#quick-start-with-docker)

**This is an independent, community-driven open-source project — not an official Coursera
application.** Coursera is a trademark of its respective owner.

🎬 **See it in action:** [watch the demo on TikTok](https://www.tiktok.com/@user5744491998720/video/7611078477973884191)

</div>

---

![Unified application dashboard — My Courses](docs/screenshots/unified-dashboard.png)

Coursera Offline Platform is the evolution of a plain command-line downloader into one
integrated product. Previously, *downloading* and *learning* were two separate activities
with two separate tools. Now a single web interface walks you through the whole journey:

> **Discover → Download → Organize → Learn Offline → Resume Learning**

Sign in with your Coursera account, pick a course from your enrollments (or paste any course
URL), watch the download progress live, and when it finishes the course appears in your local
library — ready to play, read, and resume, with or without an internet connection.

## Key features

### 📥 Course Downloading

- **Coursera authentication** — interactive in-app sign-in (opens a browser window, captures
  your session securely) or cookie-file import via Settings. Cookies are never displayed,
  logged, or sent anywhere except coursera.org.
- **My Courses dashboard** — your enrolled courses and programs in one place, with one-click
  download for anything not yet in your library.
- **Course URL/slug download** — download any course or full specialization by slug or URL,
  even if it is not in your enrollment list (you still need access to it on Coursera).
- **Download management** — a live queue with per-course progress, logs, and cancel support.
  Completed downloads are imported into the library automatically.
- **Verified acquisition** — the built-in completeness audit classifies every outline item
  (`COMPLETE` / `PARTIAL` / `MISSING` / `UNSUPPORTED` / `ACCESS-RESTRICTED`), so nothing
  silently disappears.

### 📚 Offline Learning

- **Local course library** — every course and program folder under your library root is
  imported automatically into a searchable, sortable library.
- **Offline video playback** — local MP4/MKV playback with converted subtitles, speed control
  (0.75×–2×), keyboard seek and fullscreen.
- **Coursera-style course navigation** — modules, lesson groups, item order and availability
  mirror the online outline, item for item.
- **Reading materials** — downloaded reading pages render in a sandboxed viewer (scripts and
  remote resources blocked).
- **Subtitles and narration audio** — subtitle tracks attach to videos automatically;
  readings with narration audio get an embedded player.
- **Learning progress and resume** — per-lesson position and completion stored locally;
  **Continue learning** picks up exactly where you stopped.

### 🖥️ Unified Web Interface

Downloading and learning live in the same application: **My Courses**, **Course Slug DL**,
**Active Downloads**, **Library**, **Settings** — one sidebar, one workflow, no file shuffling.

### 🐳 Self-Hosted Deployment

- **Docker Compose** — one container runs the whole platform (API + built web UI + download
  engine). See [Quick Start with Docker](#quick-start-with-docker).
- **LAN access** — the container listens on `0.0.0.0`, so any device on your network (laptop,
  tablet, TV browser) can reach it through the published host port.
- Runs equally well without Docker as a local Python + Node web app.

### 💾 Local Data Ownership

- Course files (MP4, subtitles, readings, audio) live in **your** library folder — plain
  files, no proprietary container.
- Metadata, settings and learning progress live in a local **SQLite** database.
- No telemetry, no cloud, no third-party service. After setup, the only network traffic is
  the one you initiate against coursera.org.

## How It Works

### 1. Sign in

Authenticate from the app: **My Courses → Sign in** opens a browser window on coursera.org
and captures your session once it succeeds, or import an exported cookie file under
**Settings**. The platform never sees your password.

![My Courses dashboard](docs/screenshots/my-courses.png)

### 2. Select a course

Choose a course or specialization from your enrollments, or open **Course Slug DL** and
paste a Coursera URL or slug. The app inspects it and shows exactly what will be downloaded.

![Course Slug DL with an inspected specialization](docs/screenshots/course-download.png)

### 3. Download

Start the download and watch it in **Active Downloads** — live progress, per-task logs and
cancel support. The downloader saves real files (video, subtitles, readings, audio) into your
library folder.

![Active Downloads queue](docs/screenshots/active-downloads.png)

### 4. Open your library

When the download finishes, the course is imported automatically. **Library** lists every
downloaded course and program; a rescan keeps the database in sync with your files.

### 5. Start learning

Open a course and you get the real learning interface: module and lesson navigation, video
player with subtitles, reading renderer, and self-review quizzes.

![Offline learning interface](docs/screenshots/offline-learning.png)

![Reading with narration audio](docs/screenshots/reading-and-subtitles.png)

### 6. Continue learning

Your position and completion are stored per lesson. Come back later — the dashboard's
**Continue learning** button resumes the next incomplete lesson. Adjust defaults any time in
**Settings**.

![Settings](docs/screenshots/settings.png)

## Quick Start with Docker

The repository ships a single-container Docker setup
(`offline_platform/docker/docker-compose.yml`): the FastAPI backend, the pre-built React UI
and the dl_coursera download engine in one image, with persistent volumes for your library
and the application database.

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform

# 1. Persistent storage for your course library and the database
mkdir -p data/library data/app

# 2. Point the compose file at your storage, then build and start
docker compose -f offline_platform/docker/docker-compose.yml up -d --build
```

The compose file's two `volumes:` entries map host folders into the container. Adapt them to
your machine — the easiest way is a small override file next to the shipped compose file
(`docker-compose.override.yml`):

```yaml
services:
  coursera-offline-platform:
    volumes:
      - ./data/library:/data/library     # your course library root
      - ./data/app:/data/app             # SQLite database, settings, logs, cookies
```

Then open the web interface on the published host port **8484**:

- on the Docker host itself: `http://localhost:8484`
- from any other device on the **same network**: `http://<your-host-ip-or-nas-name>:8484`
  (for example `http://192.168.1.50:8484` — use your own machine's address)

**Networking inside the container.** The application listens on `0.0.0.0:8000` inside the
container, and the compose file publishes it as host port `8484`. That `0.0.0.0` binding is
what makes the app reachable from other computers; if you build your own image, keep it.
Do not publish the port to the internet — the web UI has no authentication (see
[Troubleshooting](#troubleshooting)).

**First run.** Create the database automatically by scanning your library: place your
downloaded course folders (or an empty folder at first) under `data/library`, then the app
imports everything it finds on startup. Copy a Coursera cookies file to
`data/app/CourseraCookies.txt`, or sign in / import cookies from the UI. To update, `git pull`
and re-run `docker compose up -d --build` — both volumes persist, so your courses, database
and learning progress survive the rebuild.

<details>
<summary><b>Run without Docker (local development)</b></summary>

Requires Python 3.10+ and Node.js 18+:

```bash
pip install -e .
pip install -r offline_platform/backend/requirements.txt
cd offline_platform/frontend && npm install && npm run build && cd ../..
powershell -ExecutionPolicy Bypass -File offline_platform/Start-OfflineCoursera.ps1
```

The launcher serves the app on `http://127.0.0.1:8000` (loopback only) and opens your
browser. macOS/Linux: run the backend manually with
`python -m uvicorn app.main:app --port 8000` after building the frontend — see
[offline_platform/docs/setup.md](offline_platform/docs/setup.md).
</details>

## Architecture

```mermaid
flowchart LR
    subgraph browser["Web browser"]
        UI["React SPA<br/>My Courses · Course Slug DL<br/>Active Downloads · Library · Learn"]
    end
    subgraph app["Offline Platform — one FastAPI service"]
        API["REST API<br/>+ media streaming"]
        DB[("SQLite<br/>library · progress · settings")]
        AUTH["Auth manager<br/>Coursera session"]
        IMP["Library importer"]
    end
    subgraph engine["dl_coursera download engine"]
        DL["Crawler · downloader<br/>completeness audit"]
    end
    COURSERA["coursera.org"]
    LIB[("Course library folder<br/>MP4 · SRT · HTML · MP3")]

    UI -->|HTTP| API
    API --> DB
    API --> AUTH
    AUTH <-->|cookies · metadata| COURSERA
    API -->|subprocess| DL
    DL <-->|crawl · download| COURSERA
    DL -->|real files| LIB
    IMP -->|scan| LIB
    API -->|video · subtitles · readings| UI
```

| Component | Technology | Role |
|---|---|---|
| Frontend | React 19, Vite, Tailwind CSS, TanStack Query, React Router | The unified web UI |
| Backend | Python 3.10+, FastAPI, SQLAlchemy, SQLite, Uvicorn | REST API, library import, progress, media streaming |
| Download engine | [dl_coursera](https://github.com/FLZ101/dl_coursera) (MIT) | Course crawling, downloading, completeness audit, media export |
| Authentication | Cookie session manager (+ interactive browser login) | Talks to coursera.org on your behalf |
| Offline player | HTML5 video/audio + sandboxed reading iframe | Local playback of downloaded material |
| Deployment | Docker, Docker Compose | Single container, persistent bind-mount volumes |

The platform **never modifies your archive** — it reads the library folder, indexes it into
SQLite and serves it. Delete the database and your downloads are untouched.

### Outline parity you can trust

A rescan rebuilds the library to match the online Coursera outline item-for-item: module
order, lesson containers, item order and availability. Content Coursera did not serve (locked
quizzes, peer reviews, external labs) appears at its online position and is labelled
**Not downloaded** instead of silently vanishing. Verified against two real archives:

- `IBM AI Enterprise Workflow` — 6 courses, 304 outline entries, exact parity
- `IBM RAG and Agentic AI` — 10 courses, 418 outline entries, exact parity

## Supported Content

| Content type | Downloaded | Presented offline | Notes |
|---|---|---|---|
| Video lectures | ✅ | ✅ Video player | MP4/MKV, speed control, keyboard seek |
| Subtitles | ✅ | ✅ Attached to videos | SRT converted to WebVTT; configurable languages |
| Reading pages | ✅ | ✅ Sandboxed renderer | Scripts and remote resources blocked |
| Narration audio | ✅ (optional) | ✅ Embedded player | Optionally aligned with WhisperX |
| Course metadata | ✅ | ✅ | Titles, descriptions, module/lesson structure, artwork |
| Quizzes | ✅ (optional) | ⚠️ Self-review only | Answer keys are not exposed by Coursera and are never fabricated |
| Discussion forums | ❌ | ❌ | Depends on Coursera's online services |
| Graded assessments / certificates | ❌ | ❌ | Must be completed on coursera.org |

Items that Coursera locks for your account are listed at their real outline position and
labelled **ACCESS-RESTRICTED** — honestly incomplete, never faked.

## Requirements

- **Docker route:** Docker + Docker Compose. x86-64 or arm64 host.
- **Source route:** Python 3.10+ and Node.js 18+ (one-time UI build). Windows, macOS and
  Linux are supported for the backend; the one-click launcher is PowerShell (Windows).
- **Storage:** course archives grow quickly — plan tens of GB for a specialization
  (a 10-course certificate with videos, subtitles and readings is a realistic ~4 GB).
- **Network:** required for sign-in and downloads. After setup, learning itself is fully
  offline.
- **Coursera account:** you need an account with access to whatever you download. Enroll in
  paid courses first, otherwise their material is reported `ACCESS-RESTRICTED` rather than
  downloaded.

## Configuration

The app is configured through environment variables (Docker) or the in-app **Settings**
page (stored in the local database). Docker defaults:

| Environment variable | Default in container | Purpose |
|---|---|---|
| `COURSERA_LIBRARY_ROOT` | `/data/library` | Root folder scanned for downloaded course archives |
| `COURSERA_MEDIA_ROOT` | `/data/library/Jellyfin` | Optional Jellyfin/Plex-style export used for artwork |
| `OFFLINE_PLATFORM_DATA` | `/data/app` | SQLite database, settings, logs |
| `COURSERA_COOKIES_PATH` | `/data/app/CourseraCookies.txt` | Netscape-format cookies file for the downloader |
| `DL_COURSERA_PYTHON` | `/usr/local/bin/python` | Interpreter used to run the bundled download engine |
| `OFFLINE_PLATFORM_NO_AUTO_IMPORT` | unset | Set to `1` to skip the automatic library import at startup |

Cookies and other secrets are never logged or echoed. Only cookie **file paths** are stored.

## Updating

- **Docker:** `git pull`, then `docker compose -f offline_platform/docker/docker-compose.yml
  up -d --build`. Library, database and progress live on the mounted volumes and survive
  rebuilds.
- **Source:** `git pull`, `pip install -e .`, rebuild the frontend
  (`npm install && npm run build`), restart the server. The database schema is migrated
  automatically on startup.

## Troubleshooting

- **Cannot reach the app from another computer** — the published host port (default `8484`)
  must be reachable: check the host firewall and use `http://<host-ip>:8484`. The container
  binds `0.0.0.0`; a non-Docker local setup binds `127.0.0.1` only and is intentionally not
  LAN-accessible. Never expose the port to the internet — the UI has no authentication.
- **Coursera login problems** — sessions expire (cookies last roughly two weeks). Re-sign-in
  from **My Courses** (interactive login needs a desktop session — inside a headless
  container, import a fresh cookie file via **Settings → Advanced** or update
  `CourseraCookies.txt` on the volume).
- **Download failures** — check the log under **Active Downloads**, confirm enrollment,
  refresh cookies, and delete `<slug>/.cache` in the library to force a re-crawl.
- **Missing course materials** — run the completeness audit; items marked
  `ACCESS-RESTRICTED` are locked by Coursera for your account, and `UNSUPPORTED` items
  (peer reviews, external labs) cannot be downloaded at all.
- **Video playback problems** — confirm the file exists in the library folder and that your
  browser can play H.264 MP4; the media endpoint serves files with HTTP range requests.
- **Storage permissions** — bind-mount volumes must be writable by the container user; check
  host folder permissions if the database cannot be created.

## Privacy & legality

- 🔒 **Cookies are used only to talk to Coursera.** They are never displayed, logged or
  uploaded. All content is stored on your disk.
- ⚖️ **For personal offline study of content you have lawful access to.** No DRM is
  circumvented; the downloader uses the same streams your browser plays. You are responsible
  for complying with the [Coursera Terms of Use](https://www.coursera.org/about/terms) and
  applicable copyright law — never redistribute downloaded material. All course content
  remains the property of Coursera and its partners.
- 🧠 **No fabricated content.** Quiz answer keys are not exposed by Coursera, so quizzes run
  in self-review mode. The platform would rather show an honest gap than invent content.

## Proof, not promises

This project ships with its own test evidence:

- **103 platform backend tests** — importer parity against real archives, APIs, progress, media
- **22 frontend tests** — dashboard states, players, grouping
- **100+ downloader tests** — completeness audit, media export, NFO generation, CLI
- **End-to-end suite** — blocks every non-local network request and asserts `blocked == []`
- **Real case study** — a complete 10-course Professional Certificate: 358 tasks, 3.84 GiB,
  110 episodes exported, FFprobe-verified ([report](COURSERA_IBM_CERTIFICATE_REPORT.md))

All screenshots in this README were captured from the running application.

## Documentation

| Document | Contents |
|---|---|
| [Platform docs](offline_platform/docs) | Setup, architecture, API, user guide, status, testing, known issues |
| [Docker deployment](offline_platform/docker/README.md) | Container layout, NAS deployment, verification checklist |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Architecture, module map, extension points |
| [COURSERA_IBM_CERTIFICATE_REPORT.md](COURSERA_IBM_CERTIFICATE_REPORT.md) | End-to-end certificate download, audit and Jellyfin verification |
| [COURSERA_COMPLETENESS_REPORT.md](COURSERA_COMPLETENESS_REPORT.md) | What the completeness audit checks |
| [COURSERA_SUBTITLE_QUALITY_REPORT.md](COURSERA_SUBTITLE_QUALITY_REPORT.md) | Subtitle alignment quality evidence |
| [docs/engineering](docs/engineering) | Decisions, known issues, testing evidence, task state |

## Credits — standing on the shoulders of giants

This project would not exist without the open-source Coursera ecosystem. We try to credit
every project accurately and to respect its license.

### Based on

- **[FLZ101/dl_coursera](https://github.com/FLZ101/dl_coursera)** (MIT, by fengleizZZ) —
  the download engine at the heart of this platform. Its crawler, download engine, archive
  format and completeness-audit approach are the foundation everything else is built on.
  This repository continues and extends that codebase.

### Inspired by

- **[coursera-dl-plex-importer](https://github.com/Joonas12334/coursera-dl-plex-importer)**
  (by Joonas12334) — its documented course-directory / media-library behaviour inspired our
  Jellyfin/Plex-style media export (course = season, lesson = episode, NFO metadata). The
  implementation here is independent; no code was reused (the upstream repository has no
  license file).
- **[courseradl/coursera-dl-gui](https://github.com/courseradl/coursera-dl-gui)** (GPL-3.0,
  copyright Mubashar Hussain) — its desktop UI shaped the workspace concept of this web app:
  the **My Courses / Course Slug DL / Active Downloads / Settings** pages mirror its
  interface concepts. No GPL code was incorporated; the platform is an independent
  implementation.
- **[coursera-dl/coursera-dl](https://github.com/coursera-dl/coursera-dl)** (LGPL-3.0) — the
  original Coursera downloader and the project that started the open-source Coursera
  downloading ecosystem this platform grew out of. No code was taken from it; we credit it
  as the ecosystem's foundation.

### Built with

- [FastAPI](https://fastapi.tiangolo.com) · [SQLAlchemy](https://www.sqlalchemy.org) ·
  [Uvicorn](https://www.uvicorn.org) — backend
- [React](https://react.dev) 19 · [Vite](https://vitejs.dev) ·
  [Tailwind CSS](https://tailwindcss.com) · [TanStack Query](https://tanstack.com/query) ·
  [React Router](https://reactrouter.com) — frontend
- [Playwright](https://playwright.dev) — end-to-end tests and interactive login
- [FFmpeg](https://ffmpeg.org) — media inspection during verification exports
- [WhisperX](https://github.com/m-bain/whisperX) (optional) — narration-audio alignment
- [Docker](https://www.docker.com) / [Docker Compose](https://docs.docker.com/compose/) —
  deployment

### Special thanks

- **[Coursera](https://www.coursera.org)** and its university and industry partners — for
  the courses. If you like this platform, keep learning there; it exists because their
  content is worth keeping.

## Who built this — an AI-built project

Here is something you don't see every day: **the platform was built by AI agents, end to
end.** Not a snippet, not a helper — the whole thing:

- **GLM** (Z.ai) — designed and implemented the offline learning platform: the FastAPI
  backend, the React frontend, the archive importer, the Coursera-outline parity logic,
  the completeness-audit fixes, the automated test suites, the Playwright E2E suite and the
  documentation.
- **DeepSeek** — AI engineering collaboration on the development workflow.

A human product owner set the goals, made the calls and directed the work; the AI agents
wrote the code, ran the tests, captured the screenshots and wrote every page of the docs.
We share this openly as a working example of how far AI-assisted engineering has come.
Fork it, read the code, reuse the patterns — that is the point.

## License

Released under the [MIT License](LICENSE.txt). Third-party components remain under their own
licenses (see [Credits](#credits--standing-on-the-shoulders-of-giants)); upstream license
requirements, including copyright notices, are respected.

---

<div align="center">

**If this project saved your commute, please ⭐ star it — it helps other learners find it.**

[Report an issue](https://github.com/FreemindTrader/coursera-offline-platform/issues) ·
[Contribute](https://github.com/FreemindTrader/coursera-offline-platform/pulls)

</div>

# r/selfhosted post draft

**Status:** draft for owner review. Not posted. Upload the screenshots from
`docs/screenshots/` to Reddit before posting; review them for course-content excerpts first
(see `docs/LEGAL-AND-CONTENT-USAGE.md`).

## Title

I built a self-hosted offline learning platform for courses you're enrolled in (Docker,
FastAPI + React + SQLite, with optional JupyterLab)

## Body

Hi r/selfhosted,

Over the last while I have been building a self-hosted learning library for studying course
material offline on my own hardware. It started as a way to keep courses I am enrolled in
usable on a laptop away from good internet, and on my home server for the rest of the house.
It is independent, MIT-licensed and not affiliated with Coursera.

**What it does**

- Imports existing course archives into a browsable library (courses, sections, lessons,
  search, Current Learning dashboard).
- Plays offline video with local subtitles, narrated readings and transcripts, sanitized
  reading pages, and downloaded quizzes as ungraded self-review.
- Tracks progress per lesson in local SQLite, with resume, pause and course progress.
- Optional JupyterLab container for notebook labs, launched from the lesson page.
- Android and iOS companion app sources (Kotlin/Compose and SwiftUI) are in the same repo for
  offline phone playback; they are source-only, you build them yourself.

**Docker install**

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Open `http://localhost:8484`. Data lives under `./data` (`library/` for archives, `app/` for
the SQLite database, settings and cookies). Copy `.env.example` to `.env` to change the port
or data directory. The repository-root `docker-compose.yml` is the quick install; an optional
`docker-compose.labs.yml` runs JupyterLab as a separate Compose project with its own token
file.

**Local ownership and privacy**

- No accounts, telemetry, analytics or external services other than Coursera (for
  enrollments, downloads, quiz pages and authorized notebooks).
- Session cookies stay in a local file and are never logged or returned by the API.
- The course archive stays read-only; the platform only writes its own SQLite database,
  manifests and optional lab workspaces.
- Quizzes are ungraded self-review because Coursera does not expose answer keys to downloads.

**NAS deployment**

My reference deployment runs on a Synology NAS with Docker Compose (Docker 24.0.2, Compose
v2.20.1). There is a separate fixed-mount Compose file and layout notes in
`docker/` for a server where the course library lives on a fixed path
outside the repo. Windows/macOS Docker Desktop should work with the root Compose file but I
have not verified it in this repository's test environment; Unraid and TrueNAS SCALE are
untested, and reports are welcome.

**Security notes (honest ones)**

- There is no multi-user login. LAN clients are trusted by default for home use. The
  container publishes port 8484 on the host, so do not forward it to the internet; put a TLS
  reverse proxy with authentication in front for remote access.
- The optional JupyterLab service binds to loopback by default and uses token auth. Notebooks
  execute arbitrary code — only open notebooks you trust.
- Non-LAN API clients can be required to present paired-device tokens; web-browser pairing is
  not implemented yet.
- In Docker you connect your Coursera session by pasting a cookies file under
  Settings → Advanced. The interactive browser login needs Playwright and is not in the image.

**Content and legal**

The MIT license covers the software only. You need the right to access and retain anything
you download; owning an account does not by itself authorize redistribution. The downloader
uses the same authorized endpoints a signed-in browser uses, does not bypass DRM or access
controls, and leaves locked or unsupported items unavailable rather than fabricating them.
The repo ships no course content, cookies or answer keys.

**Screenshots**

- Library dashboard: `docs/screenshots/web/library.png`
- Course overview: `docs/screenshots/web/course-overview.png`
- Video with subtitles: `docs/screenshots/web/lesson-video.png`
- Reading lesson: `docs/screenshots/web/lesson-reading.png`
- Self-review quiz: `docs/screenshots/web/ibm-ai-workflow-quiz.png`

**Links**

- GitHub: https://github.com/FreemindTrader/coursera-offline-platform
- FAQ: https://github.com/FreemindTrader/coursera-offline-platform/blob/main/docs/community/FAQ.md
- Roadmap: https://github.com/FreemindTrader/coursera-offline-platform/blob/main/docs/community/ROADMAP.md

Feedback on the Docker install, NAS layouts and anything that breaks in your environment is
appreciated. Issues and Discussions are open on GitHub.

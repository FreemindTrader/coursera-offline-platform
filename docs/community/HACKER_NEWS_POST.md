# Show HN draft

**Status:** draft for owner review. Not posted. Publish only after the release is live and the
LICENSE copyright line is completed. Check every claim against the released commit.

## Title

Show HN: I built a self-hosted platform for learning from Coursera courses offline

## Body

Hi HN,

I built Coursera Offline Platform to study courses I am enrolled in when I do not have a
reliable connection — on a laptop, a phone, or a small home server. It is an independent,
MIT-licensed project and is not affiliated with Coursera.

What it does:

- Organizes course archives produced by a `dl_coursera`-style downloader into a browsable
  library: courses, sections, lessons, and a Current Learning dashboard.
- Plays downloaded video with subtitles, narrated readings and transcripts, sanitized reading
  pages, and downloaded quizzes for ungraded self-review.
- Runs notebook labs in an optional, token-protected JupyterLab container.
- Tracks per-lesson position and completion in a local SQLite database; archives stay
  read-only and the database survives restarts and upgrades.
- Runs as one Docker container (FastAPI backend, built React UI, downloader) plus an optional
  second Compose project for JupyterLab. There are also Android and iOS companion app sources
  in the repo.

Quick start:

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Open `http://localhost:8484`. On first start the database is created under `./data` and any
archives under `./data/library` are imported. To download courses you connect your own
Coursera session by pasting a cookies file under Settings → Advanced. The interactive browser
login needs Playwright and a desktop display, so it is not included in the container image.

Technical bits people might find interesting:

- **Import is read-only and idempotent.** The importer scans archives into SQLite keyed by
  stable lesson keys, so rescans and upgrades keep progress.
- **Outline parity.** Locked or unsupported Coursera items are imported at their online
  position and shown as unavailable instead of disappearing; nothing is fabricated.
- **Quizzes are self-review.** Coursera does not expose answer keys to downloads, so the UI
  shows the real questions and options without pretending to grade them.
- **Optional labs are isolated.** JupyterLab runs from a separate Compose file with its own
  token file and a loopback bind by default; the backend never invokes Docker.
- **Auth model.** There is no multi-user login. LAN clients are trusted by default for home
  use; non-LAN API clients can be required to present paired-device tokens. The Docker install
  publishes port 8484 on the host, so do not expose it directly to the internet — put it
  behind a TLS reverse proxy with your own authentication if you need remote access.
- **Cleanup and CI.** No telemetry. Cookies are never logged or returned by the API. CI runs
  the downloader, backend and frontend test suites, builds the image and smoke-tests
  `/api/health`, and runs a gitleaks secret scan.

What works today: library import and search, download jobs with live logs, video/subtitle and
reading playback, self-review quizzes, progress tracking, Current Learning, optional offline
JupyterLab labs, Docker Compose deployment, and the root Compose quick install. The Android
and iOS apps are source-only; you build them yourself. Internationalization currently covers
the navigation/account shell (English, Simplified/Traditional Chinese, Spanish, Portuguese,
French) — the rest of the UI is English.

Known limitations: quizzes have no official answers or grading; locked or account-restricted
items stay unavailable; the interactive Playwright login is not in the Docker image; the web
UI cannot sign device-key challenges yet; some notebook cells that `pip install` or fetch data
at runtime need dependencies pre-provisioned in the lab image; Windows/macOS Docker Desktop
are expected to work but were not verified in this repository's environment, and Unraid /
TrueNAS SCALE are untested.

Legal note: the license covers the software only. You need the right to access and retain any
material you download, owning an account does not automatically authorize redistribution,
and the repository ships no course content or answer keys. The downloader does not bypass DRM
or access controls.

The project is at https://github.com/FreemindTrader/coursera-offline-platform. Feedback on
the Docker install experience, NAS deployments and accessibility is very welcome. Issues and
Discussions are open.

## First-comment notes for the author (not part of the post)

- Be ready to answer: how downloads work with Coursera's terms; why quizzes are ungraded;
  what happens with DRM/locked content; memory/disk footprint; whether it supports other
  providers (no — roadmap candidate only); how cookies are stored.
- Acknowledge the README's tested/untested environments honestly. Do not claim Unraid, TrueNAS
  or macOS Docker support.
- Link the release notes and the screenshots in `docs/screenshots/` if asked.

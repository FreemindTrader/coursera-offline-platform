# Offline Coursera Platform — documentation

A self-hosted web application that turns `dl_coursera` archives into a browsable, playable
course library. It reads local files, indexes them into SQLite, and serves the built React UI
from FastAPI. On a laptop it binds `127.0.0.1`; the Docker deployment exposes it on your LAN
with optional device-key authentication for remote clients.

| Document | Contents |
|---|---|
| [setup.md](setup.md) | Prerequisites, first run, launcher, configuration, reset |
| [architecture.md](architecture.md) | Components, data model, importer, media pipeline, security |
| [api.md](api.md) | HTTP API reference |
| [user-guide.md](user-guide.md) | Day-to-day use: library, lessons, progress, downloads |
| [implementation-status.md](implementation-status.md) | Requirement-by-requirement status |
| [testing.md](testing.md) | Commands and recorded evidence |
| [known-issues.md](known-issues.md) | Limits and unresolved items |
| [screenshots.md](screenshots.md) | Reference screenshots of the real UI |

## Quick start

Docker (recommended for a server/NAS):

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Then open `http://localhost:8484`. See the root [README](../../README.md) for configuration,
upgrades, backup and the optional JupyterLab service.

Local Windows launcher (from `offline_platform/`):

```powershell
powershell -ExecutionPolicy Bypass -File .\Start-OfflineCoursera.ps1
```

## At a glance

- **Library**: every course archive placed under the configured library root is imported;
  Coursera outline entries that were locked or unsupported appear at their online position
  and are labelled as unavailable rather than fabricated.
- **Playback**: local video with converted subtitles, audio-only lessons, sanitized readings
  in a sandboxed frame, and ungraded self-review quizzes.
- **Labs**: notebook ZIP attachments are extracted, indexed and launched in an optional
  token-authenticated JupyterLab container.
- **Progress**: per-lesson position and completion stored in SQLite; resume and Current
  Learning history.
- **Downloads**: wraps the bundled `dl_coursera_run.py` CLI, streams job events to the UI,
  and imports finished downloads automatically.
- **Verification (2026-12-20)**: 164 backend tests, 66 frontend unit tests (11 files), 112
  downloader CLI tests (`OK (skipped=2)`), frontend production build clean. The Playwright
  end-to-end suite lives in `frontend/e2e/` and needs a local Microsoft Edge install.

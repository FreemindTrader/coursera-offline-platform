# Coursera Offline Platform — documentation

A self-hosted web application that turns `dl_coursera` archives into a browsable, playable
course library. It reads local files, indexes them into SQLite, and serves the built React UI
from FastAPI. On a laptop it binds `127.0.0.1`; the Docker deployment exposes it on your LAN
with optional device-key authentication for remote clients.

This page is the index for all project documentation. Start with the
[repository structure](architecture/repository-structure.md) if you are new to the codebase,
or with the [user guide](guides/user-guide.md) if you just want to use the platform.

## Documentation map

### Architecture

| Document | Contents |
|---|---|
| [repository-structure.md](architecture/repository-structure.md) | Directory layout, placement rules, documentation and screenshot conventions |
| [platform-architecture.md](architecture/platform-architecture.md) | Components, data model, importer, media pipeline, security |
| [current-system.md](architecture/current-system.md) | Downloader engine capabilities and module boundaries |

### Development

| Document | Contents |
|---|---|
| [DEVELOPMENT.md](development/DEVELOPMENT.md) | Downloader architecture, module map, CLI reference, extension points |
| [api.md](development/api.md) | HTTP API reference |
| [platform-testing.md](development/platform-testing.md) | Commands and recorded evidence |
| [implementation-status.md](development/implementation-status.md) | Requirement-by-requirement status |
| [platform-known-issues.md](development/platform-known-issues.md) | Platform limits and unresolved items |
| [engineering/](engineering/) | Engineering records: decisions, test evidence and task state |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | Development setup, tests, conventions, pull requests |

### Deployment

| Document | Contents |
|---|---|
| [setup.md](deployment/setup.md) | Prerequisites, first run, launcher, configuration, reset |
| [nas-deployment.md](deployment/nas-deployment.md) | Synology NAS fixed-mount Docker deployment |

### Guides

| Document | Contents |
|---|---|
| [user-guide.md](guides/user-guide.md) | Day-to-day use: library, lessons, progress, downloads |
| [screenshots.md](guides/screenshots.md) | Reference screenshots of the real UI |

### Community, releases and investigations

| Document | Contents |
|---|---|
| [community/README.md](community/README.md) | Community documents: FAQ, roadmap, onboarding, release process, drafts |
| [releases/v1.2.0.md](releases/v1.2.0.md) | Release notes for v1.2.0 |
| [investigations/](investigations/) | Historical investigation and validation reports (downloader audio, completeness, Jellyfin, Jupyter labs) |
| [LEGAL-AND-CONTENT-USAGE.md](LEGAL-AND-CONTENT-USAGE.md) | Copyright, platform-policy and licensing review |

## Quick start

Docker (recommended for a server/NAS):

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Then open `http://localhost:8484`. See the root [README](../README.md) for configuration,
upgrades, backup and the optional JupyterLab service.

Local Windows launcher (from the repository root):

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\deployment\Start-OfflineCoursera.ps1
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
- **Downloads**: wraps the bundled `src/dl_coursera_run.py` CLI, streams job events to the UI,
  and imports finished downloads automatically.
- **Verification (2026-12-20)**: 164 backend tests, 66 frontend unit tests (11 files), 112
  downloader CLI tests (`OK (skipped=2)`), frontend production build clean. Commands:

  ```bash
  python -m unittest discover -s tests/cli -t . -v
  python -m unittest discover -s tests/backend -t . -v
  cd src/frontend && npm test && npm run build
  ```

  The Playwright end-to-end suite lives in `src/frontend/e2e/` and needs a local Microsoft
  Edge install.

# Project overview

**Coursera Offline Platform** is a self-hosted learning library for course archives you have
lawful access to. It combines a downloader, a FastAPI backend, a React web UI, a SQLite
database and optional notebook labs in one Docker container, with Android and iOS companion
apps in the same repository (MIT licensed).

## What it does

1. **Organize** existing `dl_coursera` archives or download courses you are enrolled in
   through the UI.
2. **Study offline**: video with subtitles, narrated readings, sanitized reading pages,
   downloaded quizzes for self-review, and Jupyter notebooks in an optional token-protected
   JupyterLab service.
3. **Track progress**: per-lesson position and completion, course progress, resume and a
   Current Learning dashboard stored locally.

## Architecture

```text
Coursera (authorized session)
        │  dl_coursera downloader (Python)
        ▼
Course archive on disk (MP4, SRT/VTT, HTML, audio, notebooks, JSON caches)
        │  importer (read-only)
        ▼
SQLite (courses, modules, lessons, resources, quizzes, progress)  ──  FastAPI API
        │                                                               │
        ▼                                                               ▼
React SPA (served by FastAPI)  ◄──────── LAN / paired mobile apps ──────┘
Optional JupyterLab container ◄── shared token file ── platform backend
```

- Single container image (`offline_platform/docker/Dockerfile`): frontend build → Python
  runtime with backend + downloader.
- Root `docker-compose.yml` for a quick install (data under `./data`); a fixed-mount Compose
  file for NAS/server layouts.
- Optional `docker-compose.labs.yml` runs JupyterLab as a separate Compose project.
- Device-key pairing lets the Android app authenticate away from home; LAN clients are
  trust-by-network by default.

## Verified scope

See the README's **Verified features** table for status per area. The platform is tested by
downloader CLI, backend and frontend suites plus Docker smoke builds in CI; the reference
deployment has been verified with real archives (150 courses, 506 quiz lessons, 27 notebooks).

## Boundaries and limitations

- Quizzes are self-review only: Coursera does not expose answer keys, and none are invented.
- Locked, account-restricted or unsupported items are shown as unavailable.
- The interactive browser login requires Playwright and is not in the Docker image; Docker
  users import cookies in Settings.
- Not affiliated with or endorsed by Coursera. Course content remains the property of
  Coursera and its partners; users are responsible for having the right to access and retain
  material they download, and must not redistribute it.

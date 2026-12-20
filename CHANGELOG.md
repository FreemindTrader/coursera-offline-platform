## 1.2.0

Platform and ecosystem release (additive; existing archives, progress and settings are preserved).

* (01) Self-hosted Coursera Offline Platform (FastAPI + React + SQLite) in a single Docker
  container, with a root `docker-compose.yml` quick install, `.env.example`, healthcheck,
  persistent data under `./data`, and an optional token-authenticated JupyterLab service.
* (02) Course library importer with Coursera outline parity, unavailable-item reporting,
  rescan and per-course import.
* (03) Download manager with live logs, job recovery, cancel/retry, auto-import after
  completion and idempotent `--sync-missing` resource repair.
* (04) Video/subtitle playback (WebVTT conversion), narrated readings, sandboxed reading
  renderer, self-review quizzes parsed from downloaded quiz pages, and learning progress with
  a Current Learning dashboard and pause/resume.
* (05) Offline Jupyter labs: notebook ZIP extraction, authorized LTI notebook sync with
  referenced public data assets, Launch Lab API and notebook-only lesson UI.
* (06) Device-key authentication for remote API clients (LAN remains keyless by default) and
  paired-device management.
* (07) Android (Kotlin/Compose/Media3) and iOS (SwiftUI/AVPlayer) companion apps with offline
  sync, playback, progress reconciliation and device pairing.
* (08) Internationalization foundation with 6 locales (English, Simplified/Traditional
  Chinese, Spanish, Portuguese, French) for the navigation/account shell; remaining UI strings
  are tracked in `docs/community/TRANSLATIONS.md`.
* (09) Community files: README rewrite, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, issue and PR
  templates, roadmap, FAQ, release process and a prepared promotional package in
  `docs/community/`.
* (10) CI and security: Platform CI (downloader, backend, frontend and Docker smoke build),
  gitleaks secret scan + advisory Trivy scan, container publish workflow for version tags
  (PyPI publication is manual-dispatch only until the package identity is decided),
  Dependabot for Python, npm, Actions and Docker.
* (11) Fixes: downloader failure reporting accepts all failure shapes; PyPI version check is
  non-fatal with a timeout; SQLite busy timeout 60 s and job status update retries; stuck jobs
  on exit code 1 fixed (`_cancelled` membership check); quiz lessons only classified as quiz
  with real reading HTML; notebook missing-input detection excludes notebook-written outputs;
  notebook LTI sync downloads referenced public dataset assets.
* (12) Legal hygiene: local live-investigation captures containing third-party course
  transcripts/subtitles are no longer tracked and are git-ignored; release review recorded in
  `docs/LEGAL-AND-CONTENT-USAGE.md`.
* (13) Root Docker quick start: tracked `data/library/.gitkeep` and `data/app/.gitkeep`
  placeholders so a fresh clone mounts correctly on older Docker/Compose versions
  (Synology Docker 24.0.2 / Compose v2.20.1); the README hot-backup command creates its
  backups directory. Fresh install, restart, rebuild/recreate, hot backup, cold backup and
  restore were verified with a real archive.

## 1.1.0

* (01) Not check userId in cookies
* (02) Supports downloading quizzes
* (03) Supports selecting subtitle languages with `--subtitles`
* (04) Generates a `playlist.m3u` file for each course
* (05) Signs Windows executables with a self-signed certificate generated during the Nuitka build
* (06) Modernizes packaging with a PEP 621 `pyproject.toml`, trusted-publishing workflow, and removes legacy requirements files

## 1.0.1

* (01) Simplifies the user interface
* (02) Adds a troubleshooting guide
* (03) Adds Github CI
* (04) Generate Nuitka binaries

## 0.1.2

* (01) Removes `--email` and `--password`
* (02) Supports downloading "references" of a course
* (03) Checks whether there is a newer version
* (04) Provides SOME helpful feedbacks to users in SOME cases when dl_coursera is not used in the right way

## 0.1.1

* (01) Adds `--cookies`

## 0.1.0

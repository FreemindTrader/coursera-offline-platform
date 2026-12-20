# Dev.to article draft

**Status:** draft for owner review. Not posted. Verify code paths and claims against the
released commit before publishing.

## Title

Building a Self-Hosted Offline Learning Platform with Docker

## Tags

`selfhosted`, `docker`, `python`, `react`

## Cover image

Use `docs/screenshots/web/library.png` (real capture from the running app; review course-content
excerpts first).

## Body

I wanted a way to study courses I am enrolled in when the internet is unreliable — on a
laptop, a phone, or a small home server. The result is Coursera Offline Platform: a
self-hosted library with a FastAPI backend, a React frontend, SQLite state and an optional
JupyterLab container, all packaged for a one-command Docker install. It is MIT-licensed and
independent from Coursera.

This article walks through the architecture, the parts that were harder than expected, and
what I would tell someone building a similar self-hosted tool.

## What the platform does

- Imports course archives into a browsable library (courses, sections, lessons, search).
- Plays offline video with local subtitles, narrated readings with transcripts, sanitized
  reading pages, and downloaded quizzes for self-review.
- Tracks per-lesson position and completion in SQLite and surfaces a Current Learning
  dashboard.
- Optionally launches notebook labs in a token-protected JupyterLab container.
- Runs as one container for the platform plus an optional second Compose project for labs.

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

The Dockerfile has two stages: a Node stage builds the React bundle, then a Python slim stage
installs backend dependencies, copies the repository and installs the downloader package. The
runtime serves both `/api/*` and the SPA from the same port.

`docker-compose.yml` at the repository root builds that image, maps port 8484 to container
port 8000, keeps data under `./data` (`library/` and `app/`), and defines a healthcheck
against `/api/health`. The NAS/server layout with fixed bind mounts lives in a separate
Compose file so existing deployments did not need to change.

## Challenge 1: import without destroying progress

The archive is treated as read-only input. The importer scans courses, modules, lessons and
resources into SQLite, but lessons need a stable identity that does not change when a course
is rescanned, because progress is keyed to it. Using database row IDs or directory order
would silently reset progress after a rescan or reorder. Keying lessons by a stable lesson
key and upserting on rescan keeps progress intact. Schema changes are additive in
`init_db()` so upgrades do not drop tables or columns.

## Challenge 2: honest partial imports

Coursera outlines contain items an offline archive cannot hold: locked quizzes, peer-graded
assignments, unsupported LTI items. Dropping them makes the offline outline silently differ
from the real course. The importer preserves them at their online position and the UI shows
them as unavailable with the reason. Quizzes are parsed from downloaded quiz pages for
ungraded self-review — answer keys are not exposed to downloads, so the UI does not invent
them.

## Challenge 3: optional labs without giving the backend Docker access

Notebook labs live in a separate JupyterLab container. Rather than having the backend spawn
containers (which would mean mounting the Docker socket into the web app), the labs run from
`docker-compose.labs.yml` as a separate Compose project. The backend writes a shared token
file and returns a launch URL; JupyterLab binds to loopback by default and uses token auth.
Extracted notebooks are owned by the JupyterLab user so edits persist across rescans.

## Challenge 4: flaky downloads and stuck jobs

Long-running download jobs showed two classic failure modes:

- **Transient upstream failures.** A single temporary upstream error on one task must not
  poison the whole job. The failure reporter accepts multiple shapes and the missing-resource
  sync re-runs only absent items, so a retry is cheap and idempotent.
- **SQLite write contention and status updates.** Job state updates raced with concurrent
  writes and could leave a job stuck as running. A longer busy timeout, retries on status
  updates and a set-membership fix for job cancellation resolved it.

Log lines are not progress. The job progress parser reads the downloader's percentage output
and maps it monotonically into the UI progress bar instead of incrementing per log line.

## Challenge 5: testing a Docker quick install

A Compose file that has never been run from an empty checkout is a guess. The release
preparation verified a fresh install, container restart, image rebuild, hot SQLite backup,
cold backup and restore, and simulated data loss against a real archive. Along the way the
checks caught a messy detail: host bind-mount subdirectories must exist (or be creatable) on
the host, and backup commands that write into a new directory need that directory created
first. Both are now covered in the README commands.

## Security and privacy choices

- No telemetry and no third-party services beyond Coursera.
- Cookies are stored in a local file, never logged or returned by the API; `.env`, cookies
  and databases are git-ignored.
- Reading HTML is sanitized and served with a restrictive CSP in a sandboxed iframe; file
  paths are resolved and confined to allowed roots.
- There is no multi-user login. LAN clients are trusted by default for home use; do not
  expose the container port directly to the internet. Non-LAN API clients can require
  paired-device tokens, though browsers cannot sign device challenges yet.
- CI runs tests, a Docker smoke test, a secret scan and an advisory dependency scan.

## Lessons learned

1. **Identify what stays stable before storing state.** Progress outlives rescans and code
   changes; model it around stable keys from day one.
2. **Make partial success visible.** Reporting unavailable items with reasons is better than
   silently missing lessons.
3. **Keep optional heavy components in their own Compose project.** It keeps the platform
   container small and lets users restart labs without touching their library.
4. **Document what was actually verified.** Windows/macOS Docker Desktop are expected to
   work but not verified here; Unraid and TrueNAS SCALE are untested. Saying so is more
   useful than a compatibility badge.
5. **Check the legal boundary explicitly.** The MIT license covers the software, not course
   content. Users must have the right to access and retain what they download, and account
   ownership does not automatically authorize redistribution.

## Try it

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Open `http://localhost:8484`; data is stored under `./data`. The README covers configuration,
backup/restore, updating, troubleshooting and known limitations. The repository also holds
the downloader CLI, Android/iOS companion app sources and the engineering records.

Repo: https://github.com/FreemindTrader/coursera-offline-platform

Contributions, install reports from other environments and translation proofreading are
welcome.

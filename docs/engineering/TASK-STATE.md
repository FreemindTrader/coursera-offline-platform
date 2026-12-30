# Task state

Repository: `FreemindTrader/coursera-offline-platform` · Branch: `main`
· Updated: 2026-12-21

## Current objective — public release preparation (in progress)

Prepare the repository for public release and global adoption per the owner's dropped
assignment (Phases 1–15): make Docker installation one-command and tested, clean
legal/security issues, rewrite README/docs, add contributor/community/CI/security
infrastructure, add an i18n foundation, prepare release v1.2.0 and promotional drafts for
owner review, push validated commits, and update GitHub metadata. Promotional posts,
version tags, GitHub Release, container image and PyPI publication require explicit owner
approval; validated commits to `main` are authorized.

### Completion state (release preparation)

- Implementation: `IMPLEMENTED` — root `docker-compose.yml` + `.env.example` +
  `docker-compose.labs.yml` with tracked `data/library/.gitkeep` and
  `data/app/.gitkeep` mount placeholders; README rewrite; CONTRIBUTING,
  CODE_OF_CONDUCT, SECURITY, CHANGELOG 1.2.0, issue/PR templates, dependabot;
  `.github/workflows/platform.yml` (CLI/backend/frontend tests + Docker smoke),
  `publish-container.yml` (ghcr, tags only), `security.yml` (gitleaks + advisory Trivy);
  `publish.yml` limited to manual dispatch (PyPI package identity open);
  frontend i18n (`src/i18n.tsx`, 6 locales, shell strings) + tests; docs/community
  (onboarding, launch, FAQ, roadmap, release/feedback processes, translations,
  Hacker News/Reddit/Dev.to/Product Hunt/YouTube drafts); docs/LEGAL-AND-CONTENT-USAGE.md;
  `live_investigation/` untracked and git-ignored; version 1.2.0 in
  `src/dl_coursera/__init__.py` and `src/backend/app/config.py`.
- Automated tests: `TEST VERIFIED` — CLI `Ran 112 tests, OK (skipped=2)`; backend
  `Ran 164 tests, OK`; frontend `11 files / 66 tests passed`; `npm run build` exit 0.
- Docker quick start: `INTEGRATION VERIFIED` on DGNAS (Docker 24.0.2, Compose v2.20.1)
  with an exported checkout of the release tree on isolated project/port/container:
  build OK (image 231,189,821 bytes), healthy, health `version=1.2.0 courses=1 lessons=19`,
  SPA bundle `index-Zjg19WSm.js`, rescan `courses=1 modules=2 lessons=19 resources=28
  quizzes=2 quiz_questions=10 errors=[] skipped=[]`; progress `completed=true
  position_seconds=42.5` survived `docker compose restart`, `up -d --build
  --force-recreate` and stop/start; README hot-backup command produced
  `PRAGMA integrity_check=ok`; cold backup tar (138 MB) + simulated `data/app` loss +
  restore restored progress and course rows; default `./data` fresh-checkout start also
  verified healthy with `.gitkeep` placeholders (empty rescan `errors=[]`, course added
  and imported cleanly); `docker-compose.labs.yml config` valid. All test containers,
  `coursera-offline-platform:local` and files removed; production container/image
  untouched (production still on `dc33b4f1…`, health `courses=150 lessons=9345`).
- Push / CI: pushed `main` to `origin` (`37cc631..c086885`, then
  `c086885..02ade88` for the Trivy action pin). GitHub Actions on `02ade88`: Platform CI
  (Downloader CLI tests, Backend tests, Frontend tests and build, Docker image build and
  smoke test) `success` (run 50586929244); Security scan (Gitleaks secret scan and advisory
  Trivy filesystem scan) `success` (run 50587048317; Trivy report: npm
  `package-lock.json` 0 vulnerabilities). Literal `git clone
  https://github.com/FreemindTrader/coursera-offline-platform.git` (`c086885`) +
  `docker compose up -d --build` on DGNAS: `healthy`, health `status=ok version=1.2.0
  courses=0 lessons=0`, SPA `id="root"` with `assets/index-Zjg19WSm.js`; the temporary
  clone, container, image and network were removed afterwards.
- GitHub metadata: description and topics updated; Discussions already enabled with
  default categories Announcements, General, Ideas, Polls, Q&A and Show and tell (mapped in
  `docs/community/GITHUB_LAUNCH.md`; GitHub's API exposes no category-creation mutation).
  Dependabot opened PRs #2 and #4–#8 for dependency bumps (owner review, rebase requested
  onto the Trivy fix); PR #3 was closed as superseded by `02ade88`.
- Publication: NOT STARTED (owner approval required) — tag `v1.2.0`, GitHub Release,
  `ghcr.io` image, PyPI package and promotional posts were not published.

## Previous objective — all-course quiz and lab repair (completed)

Make sure every course in the DGNAS archive (48 collections, 150 imported
courses) has its quizzes and notebook labs downloaded and visible, fix the
importer/labs/UI defects found while doing so, verify every quiz and notebook
through the live API, and record the result. Push is not authorized.

## Completion state

- Implementation: `IMPLEMENTED` and committed locally as `a9bb89f` on `main`
  (parent `fa40c8a`).
- Automated tests: `TEST VERIFIED` — CLI 112 tests `OK (skipped=2)`, backend
  164 tests `OK`, frontend 10 files / 60 tests passed, frontend build exit 0.
- Deployment: `INTEGRATION VERIFIED` — image `sha256:dc33b4f1…` running on
  DGNAS (`http://10.86.12.88:8484`), health `courses=150, lessons=9345`.
- Live verification: `quiz_lessons=506 quiz_ok=506 quiz_failures=0
  quiz_withheld=0`; `notebook_lessons=27 notebook_ok=27
  notebook_failures=0`; rescan `courses=150 modules=726 lessons=9345
  resources=12999 quizzes=506 quiz_questions=2894 skipped=[] errors=[]`.
- Push: not authorized at the time of that task and not performed (later authorized by the
  owner's release-preparation assignment).

## Historical — iOS port (completed implementation)

- Implementation: `IMPLEMENTED` (commits f4cf9bb…635ef72, `src/ios/` + workflow).
- Automated tests: `TEST VERIFIED` — 49 XCTest tests, 0 failures on the GitHub
  Actions iOS simulator (run 50370897644, commit 635ef72).
- CI build/IPA: `BUILD VERIFIED` — unsigned device build + IPA artifact
  `CourseraOffline-unsigned-ipa` published on run 50370897644 (conclusion:
  success).
- Physical device (install, playback, AltStore refresh survival): **NOT
  STARTED** — no iPhone available to this workstation; user must follow
  `src/ios/BUILD-INSTALL.md`.

## Historical (legacy dl_coursera task, 2026-12-11)

Repository: `FreemindTrader/dl_coursera` · Branch: `feature/jellyfin-nfo-and-ibm-certificate`
· Base commit: `0457d23` · Updated: 2026-12-11

## Current objective

1. Generate Jellyfin NFO metadata for `dl_coursera` in two organisation modes: course =
   show/module = season/lesson = episode (automatic for the `jellyfin` profile), and
   Professional Certificate = show/course = season/lesson = episode. Metadata must be the
   real Coursera title/description/order/relationship/artwork, must work offline from the
   existing archive, and must degrade when a field is unavailable. Commit locally; no push.
2. Download the complete Coursera Professional Certificate `ibm-rag-and-agentic-ai` with
   `C:\Coursera\CourseraCookies.txt` into `C:\Coursera\Archive`, verify completeness and
   export it to Jellyfin, then verify the real files.

## Completion state

Task 1: `TEST VERIFIED` — committed locally as `ec5a6d6`, not pushed.
Task 2: `TEST VERIFIED` — the certificate was downloaded in full, audited per outline item,
exported as one Jellyfin show and verified with FFprobe and NFO parsing. Jellyfin server
scan/playback and VLC playback were not tested (no server, VLC not installed).

## Completed (Task 1)

- `src/dl_coursera/media_export/jellyfin.py`: `ShowInfo`/`SeasonInfo`/`EpisodeInfo`, builders
  for `tvshow`, `season` and `episodedetails`, atomic `<name>.part` writes, `unchanged`
  detection, `validate_nfo()` and `validate_library(require_media=...)`.
- `src/dl_coursera/media_export/artwork.py`: PNG/JPEG header sniffing (no Pillow), poster
  (square/portrait, min edge 400), fanart (landscape, width 800), square backdrop
  fallback, byte-stable copies, cached downloads, FFmpeg thumbnail extraction.
- `src/dl_coursera/certificate.py`: fetch public Professional Certificate metadata (ordered
  `courseIds`, titles, descriptions, tagline, partner, logo, `promoPhoto`), cache in
  `.cache/certificate.json` without cookies or signed URLs, `--fetch-certificate` entry.
- `organizer.py`: `build_certificate_plan()` (certificate = show, certificate `courseIds`
  order = season number), metadata-only execution, artwork placement, thumbnails from the
  archive source when exported media is absent, `build_plan(courses=...)` for spec-level
  metadata.
- `Crawler.py`/`define.py`: store course `description`, `partner`, `brandingImage`,
  `promoPhoto` and module `description`.
- CLI: `--generate-jellyfin-nfo`, `--jellyfin-organization`, `--jellyfin-metadata-only`,
  `--jellyfin-artwork {auto,off}`, `--fetch-certificate`; Jellyfin NFO is automatic for the
  `jellyfin` profile and metadata-only runs; certificate mode no longer passes an invalid
  `season_mode`.
- Tests: `tests/cli/test_jellyfin_nfo.py` (15) and two new CLI tests.
- Docs: README, DEVELOPMENT, ARCHITECTURE, DECISIONS, KNOWN-ISSUES, TESTING and
  `docs/investigations/COURSERA_JELLYFIN_NFO_REPORT.md`.

## Completed (Task 2)

- Cookies verified against the authenticated API (HTTP 200 for every request); the public
  certificate payload was fetched once and cached at
  `C:\Coursera\Archive\ibm-rag-and-agentic-ai\.cache\certificate.json` with 10 courses in
  `courseIds` order.
- Full download with `--spec --download-reading-audio --verify-download`: exit 0 in
  `1 h 9 m 34 s`, 358 tasks, no failed download, archive 3.84 GiB = 110 MP4, 110 SRT,
  110 HTML, 86 MP3, 52 PNG.
- Jellyfin export (`--jellyfin-organization certificate --media-profile jellyfin`): exit 0
  in `2 m 18 s`; 110 episodes, 10 seasons, 121 NFO, 110 thumbnails, 0 conflicts.
- Real-file verification: `ok=True`, 0 errors, 1 informational warning; all 110 output
  MKVs are H.264 + AAC + SubRip; season numbers/titles/IDs match Coursera; per-season media
  counts equal the archive (16, 8, 8, 6, 9, 16, 15, 14, 15, 3); 10/10 season posters;
  no `.part` files.
- Report: `docs/investigations/COURSERA_IBM_CERTIFICATE_REPORT.md`; machine evidence
  `../validation_ibm_jellyfin/verify.json`; logs `validation_ibm_certificate_download.log`,
  `validation_ibm_certificate_audit.log`, `validation_ibm_jellyfin_export.log`.

## Follow-up fixes after `ec5a6d6`

- `completeness.py`: split `cached_inventory()`/`cached_assets()` into reusable
  `inventory_from_payload()`/`assets_from_payload()`; `verify_course()` and
  `verify_and_report()` accept a pre-built `cached=` asset map.
- `src/dl_coursera_run.py`: `_spec_audit_targets()` maps the certificate-root spec cache to the
  numbered child course directories (ignoring `resource/`), and the spec audit passes the
  per-course inventory/assets. Before this, `--verify-only --spec` reported `items=0` for
  every course because child courses have no `.cache/crawl.json`.
- `artwork.py`: WebP (VP8X/VP8/VP8L) dimension parsing in `image_size()`; three course
  `promoPhoto` files are WebP and previously produced no season poster (reported as 0x0).
- `organizer.py`: `export_certificate_library()` now writes `profile` into the show
  `media-library.json`; the first export left it `null`.
- Tests: `SpecAuditTests` in `tests/cli/test_completeness.py`; WebP dimension,
  manifest-profile and missing-course-season-order tests in `tests/cli/test_jellyfin_nfo.py`
  (102 tests total).

## Verification evidence (latest run)

- `python -m unittest discover -s tests/cli -t .` → `Ran 102 tests in 18.184s`,
  `OK (skipped=2)`.
- `python -m compileall -q dl_coursera src/dl_coursera_run.py` → exit 0.
- `git diff --check` → exit 0.
- Offline spec audit (`--verify-only --spec`) → 418 items: 220 COMPLETE, 0 PARTIAL,
  0 MISSING, 42 UNSUPPORTED, 156 ACCESS-RESTRICTED; `inventory=cache`.
- Earlier Task 1 evidence: metadata-only export of
  `develop-generative-ai-applications-get-started` → 16 episodes in 3 seasons, 20 NFO,
  poster + fanart, 16 thumbnails, `validate_library(require_media=False)` `ok=True`,
  second run unchanged (`../validation_jellyfin_nfo/`).

## In progress / next executable steps

None required for the requested tasks. Optional, not authorized here:

1. Jellyfin server scan and playback of `C:\Coursera\Jellyfin\IBM RAG and Agentic AI`.
2. Re-run `--verify-only --spec` after any further exporter change (no re-download needed).

## Blocked decisions required from owner

- Push or pull request: not authorized.
- Jellyfin server scan/playback: no server available here; structural validation only.

---

## Offline learning platform (2026-12-12)

Branch: `feature/offline-learning-platform`, created from `master` `e3b49d8`.
Commits: `2cfddd3` (foundation), `93dea0e` (importer and library APIs), `140123d`
(learning interface, media, progress, downloads, E2E). Documentation, screenshots and
verification follow-ups are committed in the final local commit of this branch. Not pushed.

### Objective

A local-first web application over the downloaded archives: library import, course/module/
lesson browsing, video/audio playback with subtitles, reading renderer, progress and resume,
self-review quizzes, download manager wrapping the existing CLI, offline verification,
launcher and documentation. Real Coursera metadata only; no fabricated content.

### Completion state

`TEST VERIFIED` for the platform scope. `INTEGRATION VERIFIED` for the real archive import.
Push is not authorized.

### Evidence

- `python -m unittest discover -s tests/backend -t .` → `Ran 61 tests`, `OK`.
  `test_real_archive.py` imports `C:\Coursera\Archive\ibm-rag-and-agentic-ai`: 10 courses in
  order, 220 lessons (110 video / 110 reading), real collection title, artwork, subtitles on
  every video.
- `POST /api/library/rescan` → `courses=29 modules=104 lessons=897 resources=1535`, 0 errors.
- `npm test` → 8 passed (Vitest + Testing Library).
- `npm run build` → `tsc --noEmit && vite build`, exit 0.
- `npx playwright test` → 9 passed, 2 skipped. The offline spec blocks every non-local
  request and asserts `blocked == []`.
- `Start-OfflineCoursera.ps1 -Port 8011 -NoBrowser` → `/api/health` returned
  `courses: 29`, `lessons: 897`.
- Media: range request `206` with `Content-Range: bytes 0-3/32`; SRT→WebVTT; reading CSP
  `default-src 'none'`; asset traversal rejected; artwork outside roots `403`.
- Screenshots captured from the running UI into `docs/screenshots/`.

### Fixes made during final verification

- `services/library.py` and `LibraryPage.tsx`: certificate groups sort before standalone
  courses; the client now keys the sort on `collection_title` because child courses keep
  `kind = course`.
- `LessonView.tsx`: a downloaded quiz rendered the self-review panel twice; now exactly one.
- `services/downloads.py`: the downloader's stdout pipe is closed in `finally`, removing a
  `ResourceWarning` and the handle leak.
- `ui.test.tsx`: the `ProgressBar` clamp test selected the outer track instead of the fill.
- `scripts/deployment/Start-OfflineCoursera.ps1` added, plus `src/backend/requirements.txt`.

### Platform documentation

`docs/` (setup, architecture, API, user guide, implementation status,
testing, known issues, screenshots) and the README section "Offline learning platform".

### Known non-goals / limits

- Quizzes are self-review only; answer keys are not fabricated.
- No Jellyfin/Plex/Emby server or headset test for the platform.
- No standalone audio-only lesson exists in the current archive, so that E2E case is skipped;
  the audio player is unit-tested.
- Server binds loopback only and has no authentication.
- Push, publish and deploy remain unauthorized.

---

## IBM AI Enterprise Workflow download and offline parity (2026-12-12)

### Objective

Download
`https://www.coursera.org/organizations/eli-lilly/specializations/ibm-ai-workflow?authProvider=eli-lilly`
with the existing downloader, import it, and prove that the offline UI keeps the Coursera
outline (modules, lesson groups, item order, withheld items) and plays/renders the new
content. Fix every bug found in that path. Archive stays read-only; metadata is real Coursera
data.

### Download evidence

Command (exit non-zero, 45 m 30 s, 444/444 tasks, 0 logged errors):

```powershell
python src/dl_coursera_run.py ibm-ai-workflow --spec --outdir "C:/Coursera/Archive" `
  --cookies "C:/Coursera/CourseraCookies.txt" --quiz --download-reading-audio --verify-download
```

The non-zero exit came from four false PARTIAL audit results, not from failed downloads:
three "missing local asset references" caused by cross-page anchors, and one lecture
(`Evaluation Metrics`) whose video was attributed to the reading supplement with the same
slug. One UNSUPPORTED (`Case Study Answer Key Notebook`, ungraded lab) and 57
ACCESS-RESTRICTED locked items are expected.

### Fixes

- `src/dl_coursera/completeness.py`:
  - `_content_stats()` scans only real asset attributes (`img`, `video`, `audio`, `source`,
    `track`, `link`, `script`, `iframe`, `object`, `embed`, `input`) instead of every
    `href`/`src`, so `references.html#smote`-style page links no longer count as assets.
  - `_find_item_dir()` accepts a `claimed` set and `verify_course()` consumes one directory per
    outline item, so repeated slugs in a lesson (`evaluation-metrics` reading + lecture) map to
    their own directories.
- `src/backend/app/services/importer.py`:
  - specialization children keep `skippedItems` and `description` from the spec crawl;
  - `_outline_slots()` places modules and lessons by Coursera `module_index`/`lesson_index`,
    keyed by `module_id`/`lesson_id`, and inserts withheld-only modules/lessons
    (capstone modules 2–4, MCP lesson 3);
  - `_module_lessons()` merges withheld items at their online `position` and labels them
    `unavailable`;
  - `import_course_data()` deletes outline rows that Coursera no longer lists, including stale
    modules, so a rescan no longer leaves duplicated rows behind.
- `src/dl_coursera_run.py` audit path unchanged; the archive and its original reports were not
  rewritten.
- UI: `LessonView` hides completion for unavailable items and `UnavailableMedia` says
  "No offline copy is available for this item."; quiz pages render once with the self-review
  callout; `LessonView.test` gained a withheld case; `src/frontend/src/test/setup.ts` cleans the DOM
  between tests.

### Verification (executed in this task)

- `python -m unittest discover -s tests/backend -t .`
  → `Ran 66 tests`, `OK`.
- `python -m unittest discover -s tests/cli -t .` (downloader) → `Ran 104 tests`,
  `OK (skipped=2)`.
- `npm test` → 4 files, 12 tests passed; `npm run build` → exit 0
  (`index-BDEHv3fa.js`).
- `npx playwright test` with `OFFLINE_PLATFORM_PYTHON` set → `11 passed, 2 skipped`
  (two new specialization tests: grouped outline + withheld item).
- Import: `courses=35 modules=122 lessons=1399 resources=2063`, 0 errors.
- Outline parity: 304/304 entries for the six new courses, exact module/lesson/item order and
  availability; 7 titles differ only by collapsed whitespace. Same check on
  `ibm-rag-and-agentic-ai`: 418/418 entries.
- Re-audit of the new archive (cached spec inventory): every course `complete: True`,
  `PARTIAL=0`, `MISSING=0`; 246 COMPLETE, 57 ACCESS-RESTRICTED, 1 UNSUPPORTED.
- UI evidence: `docs/screenshots/web/ibm-ai-workflow-{course,outline,video,reading,quiz,withheld}.png`.

### State

`INTEGRATION VERIFIED` for download import and outline parity; `TEST VERIFIED` for the
platform build, unit and E2E suites. Local commit only. Push, publish and re-download remain
unauthorized.

### Limits

- Titles with double or non-breaking spaces are normalised by the importer; a handful of
  labels differ from Coursera by whitespace only.
- The specialization has no Jellyfin artwork, so course cards use the monogram placeholder.
- 57 items are locked for this account on Coursera; offline they are listed and labelled, not
  fabricated.

## 2026-12-13 — Docker deployment to the NAS (new task)

- Goal: run the platform as one Docker container on the Synology NAS at
  `dgnas.pcguard.com` (`10.86.12.88`), with the course archive bind-mounted into the
  container.
- Probed: SSH 22 / SMB 445 / DSM 5000,5001 open; no Docker API exposed; SSH requires a
  password (no key auth). Workstation has no local Docker.
- App is already env-driven (`COURSERA_LIBRARY_ROOT`, `OFFLINE_PLATFORM_DATA`,
  `COURSERA_MEDIA_ROOT`, `COURSERA_COOKIES_PATH`, `DL_COURSERA_PYTHON`,
  `OFFLINE_PLATFORM_NO_AUTO_IMPORT`), `/api/health` exists — good fit for a single image.
- Added (IMPLEMENTING, not yet built/run): `docker/Dockerfile`
  (node:20 frontend build → python:3.12-slim runtime, serves
  `src/frontend/dist`, installs dl_coursera from repo root),
  `docker/docker-compose.yml` (port 8484→8000, volumes
  `/volume1/docker/coursera-offline/library`→`/data/library`,
  `/volume1/docker/coursera-offline/appdata`→`/data/app`),
  `.dockerignore`, `docs/deployment/nas-deployment.md`
  (deploy steps + robocopy transfer of `C:/Coursera/Archive` over SMB).
- Blocked on: NAS SSH credentials (root/admin) to create directories, transfer the
  source, build and run the container. Completion state: `NOT STARTED` for build/run
  until commands actually execute on the NAS.

## 2026-12-13 — google-data-analytics certificate verification

Repository: `FreemindTrader/dl_coursera` · Branch: `feature/offline-learning-platform`
· Code commit: `8b784ab` · Updated: 2026-12-13.

### Objective

Verify the authenticated download of
`https://www.coursera.org/professional-certificates/google-data-analytics` contains the
real video, audio, subtitles, readings, quizzes and web assets, fix every bug found in
that path, and keep evidence. No push or deployment was authorized.

### Completion state

`INTEGRATION VERIFIED` for the downloaded archive and live audit. `TEST VERIFIED`
for the code fixes. Archive repair was applied in place; no re-download was needed.

### Evidence

- Platform job 4: `status=completed`, `message=Completed: 44 courses, 2227 lessons
  imported`, `error=""`; log ended with `1468/1468 Downloading...` and `Done :-)`.
- Archive: `C:\Coursera\Archive\google-data-analytics`; file sampling found `.mp4`,
  `.mp3`, `.srt`, `.html`, and shared CSS/JS/font assets.
- Final live audit command (exit 0): `python src/dl_coursera_run.py google-data-analytics
  --outdir "C:/Coursera/Archive" --spec --cookies "C:/Coursera/CourseraCookies.txt"
  --verify-only --completeness-report
  "C:/Coursera/Archive/google-data-analytics/completeness-report.json"`.
- Nine per-course reports, `complete=True` for all: `COMPLETE=618`,
  `ACCESS-RESTRICTED=192`, `UNSUPPORTED=18`, `PARTIAL=0`, `MISSING=0`,
  `NOT-APPLICABLE=0`. `ACCESS-RESTRICTED` items are locked for this account.
- Regression evidence: `ShortenedAssetTests` failed before the fix
  (`AssertionError: False is not true`) and passed after it.
- Downloader suite: `Ran 109 tests in 28.131s`, `OK (skipped=2)`.
- Backend suite: `Ran 67 tests in 2.615s`, `OK`, using `uv run --isolated --no-project
  --python 3.12 --with sqlalchemy --with pydantic --with fastapi --with uvicorn --with
  httpx --with beautifulsoup4 --with lxml`. The default Python 3.14 lacks those
  packages, so a plain run is UNAVAILABLE in this environment.
- `python -m py_compile src/dl_coursera_run.py src/dl_coursera/completeness.py` -> exit 0.
  `git diff --check` -> exit 0.

### Fix summary (`8b784ab`)

- `src/dl_coursera/lib/misc.py`: `safe_component()` bounds Windows filename components;
  `url_basename()` uses it.
- `src/dl_coursera/Downloader.py`: long paths via `\\?\`, shortened leaf names,
  `.filename-map.json`, skip-existing for non-empty files.
- `src/dl_coursera_run.py`: `_report_download_failures()` accepts dicts and tuples;
  `_rewrite_asset_references()` also repairs stale signed HTML basenames by matching
  the expiry/HMAC suffix; called after download.
- `src/dl_coursera/completeness.py`: `_has_asset()` resolves mapped shortened names.
- Tests: `tests/cli/test_misc.py`, `tests/cli/test_downloader_builtin.py`,
  `tests/cli/test_completeness.py` (signed-reference and mapped-asset regressions).

### Archive changes and limits

- 13 stored HTML files were repaired in place by
  `_rewrite_asset_references('C:/Coursera/Archive', 'google-data-analytics')`:
  `[assets] rewrote 13 HTML files for 75 shortened names`. Per-course reports under
  `completeness-report.json/` were regenerated by the final audit.
- Empty Coursera item titles still produce labels such as `01@.mp4`; the files contain
  real data, but importer/UI naming is a separate open issue.
- NAS deployment remains blocked on SSH/admin credentials. Push is not authorized.

## 2026-12-13 — Coursera DL GUI architectural evaluation

Repository: `FreemindTrader/dl_coursera` · Branch: `feature/offline-learning-platform`
· HEAD: `a8ae47e` · Upstream: `courseradl/coursera-dl-gui` clone at
`external/coursera-dl-gui`, commit `6392631cea821ce310f032993c1051bcd496eb23`.

### Objective and completion state

Investigate whether the GPLv3 Tauri/React/Rust downloader can become a better foundation
for our offline Coursera learning platform, compare it with our implementation, and
recommend one architecture. Investigation only; no implementation was changed.

Completion state: `TEST VERIFIED` in the investigation-only sense of
`Standards/Task-Completion-Report.md` — source evidence was verified directly and no
build/application test was applicable. Reports are created but uncommitted.

### Deliverables

- `docs/engineering/coursera-dl-gui-architecture-analysis.md`
- `docs/engineering/coursera-dl-gui-feature-comparison.md`
- `docs/engineering/coursera-offline-architecture-options.md`
- `docs/engineering/coursera-offline-recommendation.md`

### Evidence and conclusion

- Upstream fetches module/lesson/item hierarchy from
  `/api/onDemandCourseMaterials.v2` (`external/coursera-dl-gui/src-tauri/src/downloader.rs:285-291`)
  but flattens it into `relative_path` strings; `CourseManifest` stores only flat tasks
  (`downloader.rs:10-41`), and the active manifest is excluded from Zustand persistence
  (`src/store/useAppStore.ts:289-303`).
- Upstream GUI has no course homepage, syllabus, module/lesson navigation, video/audio/
  reading viewer, subtitle synchronization, local progress or completion model
  (`src/components/Layout.tsx:57-79`; source-wide absence of player elements).
- Its downloader covers lecture MP4, English SRT and raw supplement HTML only
  (`downloader.rs:333`, `369-465`); PDF/VTT/multilingual claims in upstream README are
  documented-only. No timeout, retry, WhisperX or Jellyfin implementation was found.
- Our platform already implements the learner loop: `src/backend/app/models.py:29-181`,
  `src/frontend/src/pages/{LibraryPage,CoursePage,LearnPage}.tsx`,
  `src/frontend/src/components/players.tsx:61-306`, plus WhisperX and
  Jellyfin pipelines in `src/dl_coursera/reading_audio.py:404-674` and
  `src/dl_coursera/media_export/jellyfin.py:14-219`.
- Recommendation: **Option B — continue our platform**; adopt upstream ideas (native
  login UX, per-file progress, pacing controls, optional packaging) without copying
  GPLv3 source. Option C is deferred unless native desktop installability becomes a
  requirement. Option A would rebuild 27–46 weeks of already working functionality.

### Scope and limits

- Static source inspection only; upstream was not launched or authenticated.
- No legal opinion: GPLv3 vs our MIT license is flagged for owner/legal review.
- Roadmap in `coursera-offline-recommendation.md` is explicitly not authorized for
  implementation. Push/deploy remain unauthorized.

## 2026-12-13 — Downloader workspace implementation (feature/coursera-dl-gui-downloader)

State: INTEGRATION VERIFIED (backend + frontend tests and build pass; live UI verified on 127.0.0.1:8901 with a seeded demo database).

### Implemented

- Backend: `src/backend/app/services/coursera_api.py` (cookie parsing/import,
  session check, enrolled courses, slug inspection) and
  `src/backend/app/api/routes_coursera.py` (`/api/coursera/session|cookies|
  enrolled|inspect`); registered in `main.py`. Cookie contents never logged or returned.
- Frontend: `MyCoursesPage` unified dashboard (states A–E: Download → Downloading (real job
  progress, blue) → Preparing course → Start Learning (0%) → Continue Learning (XX%) →
  Review Course (100%)), `SlugDownloadPage` (slug/URL inspect, specialization selection),
  Settings "Coursera account" card with cookie import, dark/light theme with persisted toggle,
  workspace nav in `AppShell`. `LearnPage` resume now prefers the next incomplete lesson when
  the last active lesson is completed.
- Pure state logic in `src/lib/courseStates.ts` (unit-tested); no new progress store; no DB
  schema change; existing downloader/importer/player/progress systems reused.

### Evidence

- Backend: `python -m unittest discover -s tests/backend -t .` → 83 tests OK (16 new in
  `tests/backend/test_coursera_api.py`), interpreter `.conda/envs/00-Ian-AI/python.exe`.
- Frontend: `npm test` → 22 passed (10 new in `src/lib/courseStates.test.ts`); `npm run build`
  (tsc + vite) OK.
- Live UI verification with screenshots: dashboard states, Continue Learning resuming the last
  active lesson via the existing player, theme toggle both ways, cookie import writing the
  configured file and live session verification reaching coursera.org (fake token correctly
  rejected), slug DL page render.

### Details

- Full report: `docs/engineering/downloader-workspace-implementation.md`.
- Not done: Playwright E2E for the new page (needs full app + real archive fixture);
  upstream-style resolution/concurrency/delay settings (CLI does not support them and
  downloader internals are off-limits without authorization).
- Push/deploy remain unauthorized.

## 2026-12-13 — Interactive login, persistent auth, specialization hierarchy (same branch)

State: INTEGRATION VERIFIED (96 backend tests OK, 22 frontend tests OK, build clean; live server verified login flow, auth status, program hierarchy with real library data).

### Implemented

- Auth: Playwright headful login reproducing the Rust GUI workflow (embedded browser at
  coursera.org/?authMode=login, poll for HttpOnly CAUTH, close, save Netscape cookies to the
  configured cookies_path, validate via adminUserPermissions.v1, store valueless metadata in
  data/auth/session.json). Endpoints /api/auth/{login,cancel,logout,status,validate}.
  Cancel/timeout paths; 409 on concurrent login; fixed a Lock-deadlock found by tests.
- Downloader integration: run_job fast-fails with "Coursera authentication failed" when the
  stored session is rejected; dl_coursera CLI unchanged.
- UI: left sidebar with account area (status/Login/Reconnect/Logout), login page with live
  phase feedback, expired-session banner on My Courses; cookie paste demoted to Advanced
  fallback.
- Hierarchy: GET /api/library/programs (metadata-driven collection grouping) + ProgramPage
  with breadcrumbs, program overview, Download All, member course cards.
- Reference: docs/engineering/rust-gui-login-analysis.md (verified Rust login facts),
  docs/engineering/interactive-login-implementation.md (full report).

### Evidence

- Backend 96 tests OK (tests/backend/test_auth.py new); frontend 22 OK; build clean.
- Live: login POST opened Chromium at coursera.org (phase waiting), cancel closed it; status
  correctly reports the expired stored session without retry loops; programs endpoint groups
  real specializations (IBM AI Enterprise Workflow 6 courses/304 lessons etc.); screenshots
  captured of login, dashboard hierarchy and program details.
- Actual Coursera sign-in pending user interaction (credentials/MFA belong to the account
  owner). Push/deploy remain unauthorized.

## 2026-12-13 — Cover images and card alignment fix

- Backend: `GET /api/coursera/photo/{slug}?type=course|program` 302-redirects to Coursera's
  public cover (no cookies sent; 24 h cache, 1 h negative cache; 404 → initials placeholder).
  Used by My Courses, Program page when local Jellyfin artwork is absent.
- Frontend: card thumbnails now layer the Coursera cover over the initials gradient; action
  buttons (Download / Start / Continue / Review / View Courses) are bottom-anchored via
  `mt-auto` so they line up across cards in a row.
- Evidence: 103 backend tests OK (3 new photo-endpoint tests), frontend 22 OK + build clean;
  live screenshot shows real covers for IBM AI Enterprise Workflow, IBM RAG and Agentic AI,
  Google Data Analytics (9 courses) and IBM Generative AI Engineering (16 courses) with
  aligned buttons.

## 2026-12-13 — NAS deployment progress (session 2)

Branch `feature/coursera-dl-gui-downloader`, HEAD `5d2fe36` (pushed to GitHub).

- Compose paths corrected to `/volume1/docker/00-Docker/coursera-offline/` in
  `docker/{docker-compose.yml,README.md}`; committed and pushed as
  `5d2fe36`.
- Source copied to NAS: robocopy repo → `\\10.86.12.88\docker\00-Docker\coursera-offline\src`
  (203 files, 4.69 MB, 0 FAILED; excludes .git, node_modules, data, live_investigation etc.).
  The earlier failure was robocopy rejecting Git-Bash `//` paths; fixed by using PowerShell
  with Windows UNC paths.
- Cookies copied: `C:\Coursera\CourseraCookies.txt` →
  `\\10.86.12.88\docker\00-Docker\coursera-offline\appdata\CourseraCookies.txt`.
- SSH resolved: user `tonyfreemind` (administrators group) accepts the workstation key
  `~/workbuddy_keys/id_ed25519` after it was installed via paramiko password auth;
  `Host dgnas` entry added to `~/.ssh/config`. `admin`/`freeman`/`root` do not accept this
  password/key. sudo requires the account password (piped via `sudo -S`).
- `docker compose up -d --build` launched over SSH (background task Rtk4Jh).
- 22 GB library copy `C:\Coursera\Archive` →
  `\\10.86.12.88\docker\00-Docker\coursera-offline\library\Archive` running in background
  (robocopy /E /MT:8, task fg8kdl). Video-playback verification must wait until it finishes.
- Local DB `src/backend/data/platform.db` deliberately NOT copied (its settings rows would
  override container env). Fresh DB auto-imports from the mounted library.
- State: `IMPLEMENTING` — build in progress; acceptance verification (LAN UI, video
  playback, persistence, container health) not yet executed.

## 2026-12-13 — NAS deployment completed (session 2 final)

State: `INTEGRATION VERIFIED` — the platform runs on the NAS and every acceptance check was
executed from the workstation over the LAN.

### Deployment

- SSH: `Host dgnas` in `~/.ssh/config` (user `tonyfreemind`, key
  `~/workbuddy_keys/id_ed25519` installed via paramiko password auth). sudo via
  `sudo -S` with the account password; Synology sudo needs the full path
  `/usr/local/bin/docker` (secure_path does not include `/usr/local/bin`).
- Image built on the NAS by `docker compose up -d --build` (8 m 22 s, COMPOSE-EXIT=0).
- Library: full workstation library root copied to
  `/volume1/docker/00-Docker/coursera-offline/library/` — `Archive/` (4094 files,
  ~21.9 GB) plus the four sibling folders (`ibm-generative-ai-engineering`,
  `generative-ai-engineering-and-fine-tuning-transformers`,
  `mastering-openclaw-from-setup-to-real-projects`, `odc-graphs-and-networks`,
  ~14.7 GB). robocopy FAILED=0 everywhere. Cookies copied to `appdata/`.
- Key finding: the workstation `library_root` setting is `C:\Coursera` (not
  `C:\Coursera\Archive`), so the container's `/data/library` must mirror the whole
  library root. README corrected and pushed (`7e0f801`).

### Acceptance verification (executed 2026-12-13, from the workstation)

- Health: `GET http://10.86.12.88:8484/api/health` →
  `{"status":"ok","database":true,"courses":48,"lessons":2488}` after
  `POST /api/library/rescan` → `courses=48 modules=184 lessons=2488 resources=3716,
  skipped=[], errors=[]`.
- Container: `docker ps` → `coursera-offline-platform Up ... (healthy)` before and after a
  restart.
- LAN browser (Playwright headless Chromium against `http://10.86.12.88:8484`): My Courses
  dashboard renders all four specializations (Google Data Analytics 9, IBM AI Enterprise
  Workflow 6, IBM Generative AI Engineering 16, IBM RAG and Agentic AI 10) plus enrolled
  courses; `docs/screenshots/nas-deploy-dashboard.png`.
- Video playback over LAN: lesson "Welcome to the Google Data Analytics Certificate"
  (`/courses/3/learn/146`) — `<video>` src
  `/api/library/resources/5359/file`, `play()` → `paused=False`,
  `currentTime≈4.96 s`, duration 548 s, 1280×720, readyState 4; HTTP range probe →
  `206 Partial Content`, ~47 MB/s. Screenshot:
  `docs/screenshots/nas-deploy-video-playback.png`.
- Persistence: `docker restart` → health returns the same 48 courses / 2488 lessons from
  the `/data/app` bind mount (SQLite on NAS), UI 200.
- Interactive Coursera login is unavailable inside the headless container (no Playwright in
  the image); the container authenticated through the copied `CourseraCookies.txt` —
  sidebar shows "Coursera connected (User 204560597)".

### Final URL

`http://10.86.12.88:8484` (LAN only). `dgnas.pcguard.com` resolves to a public IPv6 AAAA
that is not reachable from the LAN path; use the LAN IP until a LAN DNS record exists.


## 2026-12-13 — coursera-offline-platform README redesign (publish repo)

State: `BUILD VERIFIED` — publish repo `FreemindTrader/coursera-offline-platform`, branch
`main`, commits `3d64d26` (platform sync) and `95847b8` (README redesign), pushed.

- The publish repo was 5 commits behind the working branch; the platform code
  (`src/`, `src/dl_coursera/`, Docker setup) was synced and its suites re-run
  there: backend 103 tests OK, downloader 104 tests OK (skipped 2), frontend 22 tests OK,
  `npm run build` clean.
- 7 fresh screenshots captured with Playwright (1440×900 @2x) from the running app
  (127.0.0.1:8000): unified-dashboard, my-courses, course-download, active-downloads,
  offline-learning, reading-and-subtitles, settings — account ID redacted; stored in
  `docs/screenshots/`.
- README completely rewritten: unified Discover→Download→Organize→Learn→Resume story,
  hero screenshot, feature groups, 6-step How It Works, Docker quick start (real port
  8484→8000, 0.0.0.0 binding, volume override example, LAN placeholder URL), Mermaid
  architecture diagram, supported-content matrix, requirements, configuration, updating,
  troubleshooting, legal note, MIT license.
- Credits classified: Based On = FLZ101/dl_coursera (MIT, fengleizZZ); Inspired By =
  Joonas12334/coursera-dl-plex-importer (no license file, no code reused),
  courseradl/coursera-dl-gui (GPL-3.0, Mubashar Hussain — UI concepts only),
  coursera-dl/coursera-dl (LGPL-3.0, verified from its LICENSE); Built With and Special
  Thanks sections added. AI-built narrative and TikTok demo link preserved.
- Open licensing question: `LICENSE.txt` in the publish repo still carries the MIT
  template placeholders ("Copyright (c) [year] [fullname]") — owner should fill them.

## 2026-12-13 — Fix: new Coursera subscriptions not shown in My Courses

State: `TEST VERIFIED` — dl_coursera commit `18b634c` and coursera-offline-platform commit
`0b6fd52`, both pushed.

- Root cause (three stacked delays): (1) `GET /api/coursera/enrolled` served a 120 s
  server-side cache (`ENROLLED_CACHE_TTL`) that nothing external invalidates — even the
  page's Refresh button re-requested the same cached payload; (2) the frontend `enrolled`
  query had no `refetchOnMount`, so revisits inside the 15 s global staleTime did not
  refetch at all; (3) worst case therefore exceeded two minutes.
- Fix: the route accepts `?refresh=1` and forwards `force=True` to `fetch_enrolled`;
  `MyCoursesPage` fetches with `refresh=1` and `refetchOnMount: 'always'` (cached data
  renders while the revalidation runs); the Refresh button invalidates a query whose fetch
  now always bypasses the cache.
- Evidence: backend 104 tests OK (new `test_enrolled_refresh_flag_bypasses_cache` proves
  `force` forwarding), frontend 22 tests OK, `npm run build` clean.
- Could not verify against live Coursera data: the stored session (cookie file and browser
  profile) has expired — "Coursera connected" in the sidebar was a cached verdict. The
  account owner must click Reconnect / log in again; afterwards the new enrollment appears
  on the next My Courses visit.

## 2026-12-14 — Redeploy enrollment-refresh fix to the NAS

State: `INTEGRATION VERIFIED`.
- Source re-synced to `/volume1/docker/00-Docker/coursera-offline/src` (8 changed files,
  0 FAILED) and `docker compose up -d --build` re-run (COMPOSE-EXIT=0).
- Verified inside the container: the route file contains the `refresh` parameter and the
  built JS bundle contains `refetchOnMount`.
- `GET /api/coursera/enrolled?refresh=1` → 200; `/api/health` → 48 courses / 2488 lessons
  (database persisted across the rebuild); container `Up (healthy)`.
- GitHub: `dl_coursera` at `f6190bf` (branch `feature/coursera-dl-gui-downloader`) and
  `coursera-offline-platform` at `0b6fd52` (branch `main`), both pushed and clean.
- Enrollments will list only after the account owner re-authenticates (stored session
  expired); My Courses then picks up new subscriptions on every visit.

## 2026-12-14 — Fix: certificate subscriptions showed only their first course

State: `TEST VERIFIED` + live API verification. Commits: dl_coursera (this one) and
coursera-offline-platform (synced), both pushed; NAS redeployed.

- Symptom: after subscribing to
  `professional-certificates/google-advanced-data-analytics` (7 courses), My Courses
  showed only `foundations-of-data-science`.
- Root cause: Coursera's `memberships.v1` creates ONE course membership for progressive
  certificate enrollments; the platform rendered enrolled courses flat, so the program
  never appeared.
- Verified against the live API: the course's `s12nIds` resolve via
  `onDemandSpecializations.v1?ids=...` to `google-advanced-data-analytics` with all 7
  member course ids. Coursera offers no readable program-enrollment endpoint
  (`onDemandSpecializationMemberships.v1` is POST-only; `programMemberships.v2` returns
  enterprise groups, not product enrollments).
- Fix: `fetch_enrolled` now expands every enrolled course into its containing programs
  (batched courses.v1 + specializations fetch) and returns
  `{'courses': [...], 'programs': [...]}`; `/api/coursera/enrolled` forwards them with
  `in_library_courses` counts. The dashboard renders online enrolled programs in
  "Specializations & Certificates" with a "Download all/remaining courses" button that
  starts a `--spec` download for the program slug. To avoid flooding (45 containing
  programs for 12 memberships), only programs whose entry (first) course is enrolled are
  shown, excluding local programs, fully-downloaded programs and duplicate titles; the
  new certificate ranks first (largest course count).
- Evidence: backend 105 tests OK (new
  `test_enrolled_forwards_programs_with_library_counts`), frontend 22 tests OK, build
  clean; live response contains `google-advanced-data-analytics courses=7`; Playwright
  screenshot shows the certificate card with "1 of 7 in your library".

## 2026-12-14 — Fix: download jobs orphaned by container restart stayed "running"

State: `TEST VERIFIED`; NAS redeploy in progress. Commits: dl_coursera `e7bbecd`
(branch `feature/coursera-dl-gui-downloader`), coursera-offline-platform `d2d534f`
(branch `main`), both pushed.

- Symptom: after the rebuild for the progress-bar fix, `/api/downloads` kept showing 9
  jobs "running" at 10.8% with no file activity in the library; progress never moved.
- Root cause: download workers are daemon threads + subprocesses inside the API process.
  The lifespan handler only ran `init_db()` and auto-import, so a container recreate
  killed every worker while the DB rows stayed `running`/`importing` forever.
- Fix: new `resume_interrupted_jobs()` in `app/services/downloads.py` re-queues any job
  left in `queued`/`running`/`importing` (message "Resumed after restart") and starts
  fresh worker threads; `lifespan` in `app/main.py` calls it at startup and logs the
  count. dl_coursera skips already-downloaded content, so re-invoking is safe.
- Evidence: backend 106 tests OK (new `test_resume_requeues_only_in_flight_jobs`) via
  the documented isolated `uv run` command. NAS rebuild + verification to be recorded
  after completion.

## 2026-12-14 — Fix: downloader subprocess failed with ModuleNotFoundError in the image

State: `INTEGRATION VERIFIED`. Commits: dl_coursera `428d988`, coursera-offline-platform
`c6c5518`, both pushed; NAS rebuilt and verified live.

- Symptom: after the download-job resume fix, every resumed job failed immediately with
  `ModuleNotFoundError: No module named 'requests'` (`src/dl_coursera_run.py` line 16).
- Root cause: `docker/Dockerfile` installed the dl_coursera package
  with `pip install --no-deps /app`, and the backend requirements do not cover the
  downloader's dependencies (requests, tqdm, Jinja2). Downloads had worked earlier only
  because dependencies had been pip-installed manually inside a previous container;
  the recreate wiped that.
- Fix: Dockerfile now runs `pip install /app` so the package installs with its declared
  dependencies from pyproject.toml.
- Also: two duplicate jobs for the same slugs (7/11 google-advanced-data-analytics,
  5/10 google-it-automation) ran concurrently against one output directory; jobs 10 and
  11 were cancelled via the API, keeping the originals.
- Evidence (live on the NAS): container `Up (healthy)`, `/api/health` ok (48 courses /
  2488 lessons), `requests/tqdm/jinja2` importable in the image, and all 9 remaining
  jobs `running` with increasing tqdm progress (e.g. job 9 microsoft-365-copilot at
  92% crawling; log tail active). Backend suite: 106 tests OK earlier in this task.

## 2026-12-14 — Fix: dashboard hotlinked Coursera's CDN for cover images

State: `INTEGRATION VERIFIED`. Commits: dl_coursera `b949194` + `2083bb4`, publish
`371409d` + `afb695e`, both pushed; NAS rebuilt and verified live.

- Request: cache specialization/course poster images on the server instead of pointing
  the browser at Coursera's CDN (very slow with 100+ cards); remote links only for
  courses not yet downloaded.
- Existing state: downloaded courses already served local artwork via
  `/api/artwork/{id}`; enrolled-online courses/programs hotlinked Coursera URLs
  (`photo_url` / `/api/coursera/photo` 302 redirect).
- Fix: new `GET /api/coursera/poster/{slug}?type=course|program` in
  `app/api/routes_coursera.py` downloads the public cover once (no cookies), stores it
  in `DATA_DIR/posters/{slug}.jpg` (persisted in appdata), and serves it locally with
  `Cache-Control: public, max-age=604800`. Negative results are remembered for 5 min so
  missing covers don't hammer Coursera. The client never receives a Coursera URL.
- Frontend: DashboardCard Thumb (online cards), OnlineProgramCard, ProgramCard/ProgramPage
  fallbacks and SlugDownloadPage now use the poster endpoint; `courseStates.ts` sets
  `photo_url` only for downloaded courses (local artwork). No CDN hotlink remains.
- Build infrastructure: removed the `# syntax=docker/dockerfile:1` directive — it made
  BuildKit fetch an external frontend image from docker.io before every build, which
  failed with NAS DNS timeouts to auth.docker.io. All Dockerfile features are built-in.
- Evidence: backend 111 tests OK (5 new poster tests), frontend 22 tests OK, build clean.
  Live: first poster fetch 10.6 s (Coursera CDN, 515 KB), repeat fetch 0.006 s from disk;
  `appdata/posters/` holds the cached images; container `Up (healthy)`; download jobs
  auto-resumed after the rebuild (12 jobs running, one completed at 100%).

## 2026-12-14 — Fix: users stuck on stale JS bundles after deployments

State: `INTEGRATION VERIFIED`. Commits: dl_coursera `8b5189f`, publish `071a2e6`, both
pushed; NAS rebuilt and verified live.

- Report: "clicked Download remaining courses, nothing on screen, though Active Downloads
  progresses." Browser inspection of the live page with the current bundle showed the
  online program cards DO render a live progress bar, percent and "View download status"
  (e.g. Google Advanced Data Analytics 13%). The user's browser was running an old cached
  bundle: the SPA shell (`index.html`) was served without cache-revalidation headers, so
  normal navigation reused the stale shell (and its old hashed bundle reference).
- Fix: the SPA fallback route in `app/main.py` now serves `index.html` with
  `Cache-Control: no-cache` (ETag still yields cheap 304s). Hashed `/assets` stay
  immutable. Future deployments are picked up by any normal reload; no hard refresh.
- Evidence: backend 111 tests OK; live response header `cache-control: no-cache` with
  ETag; container healthy; library grew 48 -> 65 courses / 2488 -> 3509 lessons as
  running spec downloads complete; 34 jobs running with increasing progress.

## 2026-12-14 — Milestone: web platform phase complete, tagged v1.1.0

State: `INTEGRATION VERIFIED`. Both repos tagged `v1.1.0` and pushed:
- `FreemindTrader/dl_coursera` @ `a18bcad` (branch `feature/coursera-dl-gui-downloader`)
- `FreemindTrader/coursera-offline-platform` @ `228a6e4` (branch `main`)

Working tree clean in both (dl_coursera has 3 untracked local PoC media files under
`live_investigation/poc/` — deliberately not committed). All code checked in; NAS runs
this exact code (65 courses / 3509 lessons, downloads auto-resume, poster cache live).

Next phase (owner decision): Android offline app to download courses to a phone for
offline viewing. Relevant building blocks already in the platform: the download job API
(`POST /api/downloads`, SSE at `/api/downloads/events`), the library/manifest APIs, and
the media streaming routes in `routes_media.py` for serving lessons to a device.

## 2026-12-15 — Phase: Android offline companion app (P0) implemented and built

State: `BUILD VERIFIED` + `TEST VERIFIED` (device acceptance NOT executed).
Commits: dl_coursera `d91fa2e` + `04e146e` (branch `feature/coursera-dl-gui-downloader`),
publish repo (src/android/ synced), both pushed.

- Delivered per the owner's Android APK implementation prompt: native Kotlin/Compose app
  under `src/android/` (4 tabs, offline-first Room cache, selective lesson sync with
  explicit "Sync Selected to Phone", WorkManager download engine with verified HTTP
  Range/206 + If-Range resume and atomic finalize, Media3 playback with local VTT
  subtitles and resume position, progress reconciliation policy with tests, sanitized
  offline readings with cached assets, LAN-only cleartext allowlist in
  network_security_config).
- Verified backend contract first (src/android/docs/API-CONTRACT.md): ModuleOut has no id,
  ResourceOut has no size (estimates flagged incomplete), ProgressOut carries
  updated_at, resource file endpoint returns 206/Accept-Ranges/Last-Modified (live
  test + new automated test `test_video_resource_supports_http_range_resume`).
- Toolchain: JDK 17 (Temurin) + Android SDK 34 installed under workspace `toolchain/`
  (untracked). Note: Gradle transform caches inside the CodeBuddy workspace fail on
  directory renames ("Could not move temporary workspace") — building requires the
  default GRADLE_USER_HOME (`~/.gradle`), which works.
- Evidence: `./gradlew :app:assembleDebug :app:testDebugUnitTest` → BUILD SUCCESSFUL;
  app-debug.apk 21.5 MB; 18 JVM tests OK (SelectionEstimator, ProgressReconciler,
  ServerUrlValidation). ProgressReconciler bug found by tests and fixed (push decision
  compares reconciled state to the server). Backend 112 tests OK.
- NOT executed: on-device/emulator acceptance scenario (airplane-mode playback, real
  progress sync round-trip) — needs a phone or emulator; listed as the next step.

## 2026-12-15 — Fix: wrong subtitles on second and later lesson videos

State: `BUILD VERIFIED` + `TEST VERIFIED` (on-device acceptance still pending).

Owner report: "first video of the course has right subtitle but the second video is
wrong" (examples: RAG & Agentic AI Professional Certificate overview; "What are
Generative AI Models?").

Investigation ruled out (evidence in this task's session log):
- Backend `/api/library/lessons/{id}/subtitles` returns distinct, topically correct
  content per lesson (verified live for lessons 1369/1371/1373/1374/1331).
- Archive video<->SRT pairing correct (durations match per lesson).
- NAS DB resource paths are per-lesson folders.

Root causes fixed:
1. Web: `LearnPage.tsx` rendered `<LessonView>` without a `key`, and `VideoLesson`
   never calls `load()`. On SPA navigation between lessons React reused the same
   `<video>`/`<track>` DOM nodes; browsers do not re-run resource selection when
   `<source src>`/`<track src>` attributes change, so subtitle (and media) stayed
   stale from the first lesson. Fix: `key={activeLesson.id}` on `LessonView`
   (also resets the `resumed` playback-position state per lesson).
2. Android: `PlayerScreen.kt` picked `firstOrNull` subtitle row and always declared
   `MimeTypes.TEXT_VTT`. If a raw `.srt` "subtitle" resource row existed (full-mode
   download) and sorted first, it was fed to ExoPlayer as VTT. Fix: prefer the
   server-converted VTT companion (synthetic negative resourceId, `.vtt` file), then
   `.vtt` files; declare `APPLICATION_SUBRIP` for `.srt` files.
3. Android `FileDownloader.kt`: resume checked `Content-Range.startsWith("bytes=N-")`
   but Starlette emits `bytes N-M/total` (space), so every resume restarted from 0.
   Fix: `parseContentRangeStart()` accepts both forms.

Verification: frontend `npm test -- --run` 22/22 OK, `npm run build` OK;
Android `./gradlew :app:assembleDebug :app:testDebugUnitTest` BUILD SUCCESSFUL,
18/18 JVM tests OK, app-debug.apk 21.5 MB. NAS redeploy required (frontend changed).

## 2026-12-15 — Android My Courses UI (web parity) + stuck-download fix

State: `TEST VERIFIED` (on-device acceptance still pending).

Owner requirements: Android UX must equal the web app exactly; sections ordered
Specializations & Certificates -> Enrolled courses -> Downloaded courses; whole
specialization downloads in one go; 4-per-row web grid flows into 2-per-row on phone;
fix "develop generative ai applications get started" stuck at pending.

1. Stuck-pending root cause FIXED: `SyncWorker` had no `(Context, WorkerParameters)`
   constructor and no `WorkerFactory` was configured, so WorkManager could not
   instantiate the worker on-device; Room rows stayed QUEUED forever. Added a custom
   `WorkerFactory` in `CourseraOfflineApp.workManagerConfiguration`. Also: stale RUNNING
   rows are requeued at run start, worker cancellation now requeues (not FAILED), and
   progress is written to Room in 256 KB/5% batches so the Downloads screen shows real
   bytes instead of "pending…".
2. My Courses parity: new `MyCoursesScreen` (port of `MyCoursesPage.tsx`), `ProgramDetailScreen`,
   `CourseCardModel.kt` (port of `courseStates.ts` + program logic), NAS poster thumbnails
   with initials fallback, 2-column grid. Sections, card states, badges and action buttons
   (Download / Cancel download / Retry download / Start-Continue Learning / Review Course /
   View import status / Download all courses / Download remaining courses / All courses in
   your library) match the web exactly.
3. Whole-specialization downloads: OnlineProgramCard "Download all courses" POSTs the
   specialization URL to `/api/downloads` (NAS downloads all courses in one job, same as
   web); ProgramDetail "Sync all N courses to phone" enqueues every lesson of every course
   in the program (`LibraryRepository.enqueueWholeCourses`).
4. New APIs in `CourseraApi`: `/api/library/programs`, `/api/coursera/enrolled`,
   `/api/auth/status`, `/api/settings`, `/api/downloads` (+cancel/retry), `/api/coursera/poster`.
   4 s job polling mirrors the web dashboard.
5. Verified: `gradlew :app:assembleDebug :app:testDebugUnitTest` BUILD SUCCESSFUL; 28/28
   JVM tests OK (incl. 9 new parity tests in `CourseCardModelTest`). Not yet executed:
   on-device acceptance (pending fix, program sync, poster rendering).

## 2026-12-15 — Android emulator setup on the workstation (BLOCKED on WHPX)

State: `BLOCKED` — one admin action outstanding.

- Installed into workspace `toolchain/android-sdk`: `emulator` 37.3.10 and
  `system-images;android-34;google_apis;x86_64` (5.3 GB via sdkmanager). AVD
  `coursera_test` (pixel_5) created at `~/.android/avd/`.
- QEMU crashed loading `api-ms-win-crt-utility-l1-1-0.dll` (missing UCRT forwarder
  DLLs on this Server 2025 install). Fix: prepend
  `C:/Program Files\dotnet\shared\Microsoft.NETCore.App\6.0.28` (bundles the full
  api-ms-win-crt-* set) to PATH before launching `emulator.exe`. Verified to get
  past the loader error.
- Boot now fails with "x86_64 emulation currently requires hardware acceleration":
  `Hyper-V` is detected but the `HypervisorPlatform` (Windows Hypervisor Platform)
  optional feature is not enabled. Enabling requires admin; CodeBuddy runs
  non-elevated and the sandbox was ruled out (same failure with sandbox off).
- Unblock step (owner, elevated PowerShell):
  `DISM /Online /Enable-Feature /All /FeatureName:HypervisorPlatform /NoRestart`
  then reboot. Retry boot command (Git Bash):
  `PATH="/c/Program Files/dotnet/shared/Microsoft.NETCore.App/6.0.28:$PATH"
  ANDROID_SDK_ROOT=<ws>/toolchain/android-sdk <ws>/toolchain/android-sdk/emulator/emulator.exe
  -avd coursera_test -no-window -gpu swiftshader_indirect -no-snapshot -no-audio
  -no-boot-anim -memory 3072 -cores 4`
  then `adb install` app-debug.apk and drive the UI via adb screencap.

## 2026-12-15 — Emulator unblocked; SyncWorker FGS crash fixed (owner-reported sync bug)

State: `INTEGRATION VERIFIED` on the emulator. Commit `da35bff`
(branch `feature/coursera-dl-gui-downloader`), local only, not pushed.

### Emulator unblocked

- `HypervisorPlatform` was enabled with DISM in an elevated session and the
  workstation rebooted. `emulator-check accel` → exit 0, `WHPX(10.0.26100) is
  installed and usable`. AVD `coursera_test` boots to Android 14 and reaches the
  NAS at `http://10.86.12.88:8484` (connection test: 95 courses / 5833 lessons).
- Emulator notes: `adb exec-out screencap -p` returns a black frame on this
  gfxstream setup — capture with `adb shell screencap /sdcard/x.png` + `adb pull`
  instead. Program/course detail screens hide the bottom tab bar; drive them by
  back-navigation or uiautomator dump bounds.

### Owner-reported bug: "sync specialization exits the app; downloads stay in queue"

1. **Root cause (crash, fixed in `da35bff`):** when the download worker actually
   runs, `SyncWorker.setForeground()` starts WorkManager's
   `SystemForegroundService` with `FOREGROUND_SERVICE_TYPE_DATA_SYNC`, but the
   merged manifest declared that service with **no** `foregroundServiceType`.
   On API 34 `startForeground` throws `IllegalArgumentException: foregroundServiceType
   0x00000001 is not a subset of foregroundServiceType attribute 0x00000000`,
   the app process dies, WorkManager restarts the service and it crashes again in
   a loop. Captured verbatim from logcat on the emulator.
   Fix: app manifest overrides the service element with
   `android:foregroundServiceType="dataSync"` + `tools:node="merge"` (verified in
   the merged APK manifest: `foregroundServiceType(0x01010599)=0x00000001`).
2. **Second stall (configuration, not a code bug):** `SyncWorker.enqueue` applies
   `NetworkType.UNMETERED` when Settings > "Wi-Fi only downloads" is on (default).
   The emulator sits on a metered cellular network, so the worker stayed
   ENQUEUED and all 110 Room rows stayed QUEUED (verified by reading
   `coursera-offline.db` via `run-as ... sqlite3`: 110 QUEUED, 0 RUNNING).
   Toggle the setting off (or use Wi-Fi) for the worker to run.
3. **Emulator acceptance after the fix:** tapped "Sync all 10 courses to phone"
   → Home banner "Syncing: 110 file(s) in progress"; DB showed
   `DONE=4 (23.1 MB), RUNNING=2 (181 MB and increasing), QUEUED=105`, app process
   alive, no AndroidRuntime entries. One row FAILED with "unexpected end of
   stream" (transient transfer drop; Retry available).
4. `:app:assembleDebug` and `:app:testDebugUnitTest` exit 0 after the change.

### Still open

- Publish-repo (`coursera-offline-platform`) `src/android/` copy of the manifest fix
  is not synced.
- Full 110-file transfer completion and airplane-mode playback acceptance are
  still pending (multi-GB over Wi-Fi).

### Follow-up: transient transfer failures now retried (`1607088`)

- Emulator acceptance exposed a second defect: the NAS (running ~30 concurrent
  crawler jobs) intermittently drops mid-stream connections; every drop
  permanently FAILED the resource ("unexpected end of stream"), 10 rows in the
  first minutes although a direct Range probe to the same endpoint returned a
  healthy 206.
- `SyncWorker.process` now retries each transfer up to 3 attempts (2 s / 4 s
  backoff); Range + If-Range resume makes retries cheap. Cancellation
  propagates unchanged. Re-run on the emulator: previously FAILED files
  completed, `DONE=18 (178.6 MB), RUNNING=2, FAILED=0` and the app stayed
  alive with no AndroidRuntime entries.

## 2026-12-15 — Device key authentication (owner request: pair on LAN, no user/password remotely)

State: `INTEGRATION VERIFIED` on the emulator against a locally enforced backend.
Branch `feature/coursera-dl-gui-downloader`, commits on top of `2334c92`, local only.

### What was built

- **Backend** (`src/backend`): `services/device_pairing.py` +
  `api/routes_device.py` + `Device`/`DeviceSession` models. `POST /api/device/pair`
  is private-LAN-gated (HTTP 403 otherwise) and generates an ECDSA P-256 key pair
  per device — only the public key is stored; the private key is transferred once.
  `POST /api/device/challenge` (single-use 120 s nonce) and
  `POST /api/device/verify` (signature over the nonce → bearer session token,
  sha256-hashed in `device_sessions`, default TTL 720 h).
  `GET /api/device/devices` / `DELETE /api/device/{id}` are LAN-only revocation.
- **Enforcement**: `device_auth_guard` dependency on all guarded API routers. Inactive
  unless `OFFLINE_PLATFORM_DEVICE_AUTH=1`; with `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST=1`
  (default) loopback/private clients bypass, remote clients require
  `Authorization: Device <token>`. `/api/health` and `/api/device/*` stay open.
- **Android**: `DeviceAuthSigner` (pure JVM, `SHA256withECDSA` over PKCS#8),
  `DeviceKeyStore` (DataStore: device id/name/private key/token+expiry),
  `DeviceAuthClient` (pair/challenge/verify, all network work on `Dispatchers.IO`),
  `DeviceAuthInterceptor` (attaches the token; one automatic re-auth on 401),
  wired into `AppContainer.authedClient`/`downloadClient` (Retrofit, SyncWorker
  downloads, subtitle companions, ReadingScreen fetches). Settings gained a
  "Device key pairing" section (Pair with server / Remove key / status).
  `network_security_config` now also allows cleartext to `10.0.2.2` (emulator host
  alias, development only).
- Python backend needs `cryptography>=42` (added to requirements.txt; install into
  the NAS deployment venv on next deploy).

### Evidence

- Backend: `python -m unittest discover -s tests/backend -t .` → **122 tests OK** (incl. 10 new
  `tests/backend/test_device_auth.py`: LAN gating, key transferred once, roundtrip +
  single-use nonce + wrong key 401, revocation, pairing limit, enforcement
  matrix). Env note: backend tests run in a fresh `.venv` inside
  `src/backend` (system Python 3.14 lacks the deps).
- Android: `:app:assembleDebug` + `:app:testDebugUnitTest` exit 0 (4 new signer
  tests: roundtrip, message sensitivity, tamper rejection, CRLF PEM tolerance).
- **Live integration (enforcement ON, LAN trust OFF, so every request needs a
  token)**, server log verbatim: `GET /api/library/courses/20 401` →
  `POST /api/device/pair 200` → `GET /api/settings 401` →
  `POST /api/device/challenge 200` → `POST /api/device/verify 200` →
  `GET /api/settings 200` → `GET /api/library/programs 200` →
  `GET /api/coursera/enrolled 200` → poster/download calls 200. The UI showed
  "Paired (device 1) — private key stored on this phone". This proves the
  cross-language signature compatibility (Android `java.security` → Python
  `cryptography`).
- Integration defect found and fixed during acceptance: the pairing/verify calls
  initially ran on the main thread (`NetworkOnMainThreadException`); all
  `DeviceAuthClient` network work now runs on `Dispatchers.IO`.

### Still open

- Publish-repo sync of both the manifest fix and this feature is pending.

## 2026-12-15 — Device-auth backend deployed to dgnas (live) + emulator acceptance

State: `INTEGRATION VERIFIED` against the live NAS. Commits `eeca61b` + `741c3a0`
(compose flag), local only. Owner authorized the deployment and supplied the
`tonyfreemind` sudo password, now recorded in
`Z:/020-AiCompanyV5/Infrastructure/SECURITY-CREDENTIALS-dgnas.md` (owner-requested
single location; never copy it into repositories, logs or transcripts).

### Deployment

- Transfer path changed from the previous SMB robocopy (SMB now unreachable from
  the workstation, error 53) to `scp -O` over SSH — the Synology SFTP subsystem
  rejects absolute `/volume1` targets, the legacy SCP protocol works.
- Files synced (hash-verified against the NAS tree, which was otherwise current):
  `src/backend/app/{main,models,config}.py`, `src/backend/app/api/routes_device.py`,
  `src/backend/app/services/device_pairing.py`, `src/backend/requirements.txt`,
  `tests/backend/{test_device_auth,test_api}.py`,
  `docker/docker-compose.yml` (now sets `OFFLINE_PLATFORM_DEVICE_AUTH: "1"`).
- Rebuild: `docker compose up -d --build` in compose project **`docker`** (the
  container was originally created from `docker/` as the compose
  working directory — running from `src/` creates a conflicting second project).
  2 m 2 s, container recreated, `Up (healthy)`.
- Container verified: `cryptography 51.0.1` installed, `OFFLINE_PLATFORM_DEVICE_AUTH=1`.
- Live API: `/api/health` 200 with **95 courses / 5833 lessons** (DB intact across
  the rebuild), `/api/device/devices` 200, `/api/library/courses` 200 (LAN bypass).
- LAN browser exemption re-confirmed at the owner's request: tokenless requests to
  `/`, `/api/library/courses`, `/api/library/programs`, `/api/settings`,
  `/api/downloads` all return 200 from the workstation, and a Playwright headless
  Chromium against `http://10.86.12.88:8484` renders the full dashboard
  (specializations, Coursera connected sidebar) with no auth errors — same-network
  browsers never need a device key.

### Emulator acceptance against the live NAS

- App re-pointed at `http://10.86.12.88:8484`, paired again: "Paired (device 1)"
  — `sdk_gphone64_x86_64`, visible in `/api/device/devices` with `last_used_at`.
- Strict-mode proof: with `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST=0` temporarily
  set (every request needs a token, the cellular-equivalent condition), the
  container log shows the automatic transparent re-auth:
  `GET /api/settings 401 → POST /api/device/challenge 200 →
  POST /api/device/verify 200 → GET /api/settings 200 →
  /api/library/programs 200 → /api/coursera/enrolled 200 → /api/downloads 200 ×N`,
  and My Courses rendered fully in the app. LAN trust was then restored to the
  default (override removed, container recreated, env re-verified).

### Operational note (recorded decision)

- With the default `LAN_TRUST=1`, clients whose traffic reaches the NAS from a
  private-range source are exempt from the token. If the phone's cellular path
  terminates over WireGuard, its source address is a private 10.x peer address and
  the bypass would apply; if it terminates via the public address (ddns-go /
  IPv6 AAAA), enforcement applies as intended. If key enforcement is ever wanted
  for the WireGuard path too, set `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST: "0"`
  in the NAS compose and accept that LAN browser access also needs pairing
  (the web UI cannot sign challenges yet).

## 2026-12-16 — LAN full-speed downloads + full visual acceptance pass on live NAS

State: INTEGRATION VERIFIED (app functions exercised on emulator against live dgnas)

### LAN full-speed download (commit fbe1e70)

- New `src/android/.../download/DownloadLanes.kt`: lane decision = queue size when the
  network is unmetered or the server host is a private address, else the user
  concurrency setting. `SyncWorker.doWork` computes `isUnmeteredNetwork()` via
  ConnectivityManager and sizes the Semaphore from that.
- Settings label now "Download concurrency (cellular/remote)" with a note that LAN
  transfers are always full-parallel.
- Tests: `DownloadLanesTest` (5 JVM tests) pass; `:app:testDebugUnitTest` and
  `:app:assembleDebug` exit 0 (run before commit).
- Live proof on dgnas (10 Gb LAN, Wi-Fi 6 emulator): DB showed 7 simultaneous
  RUNNING rows (previous cap was 2); 220 videos (3544 MB) completed, FAILED=0.

### Visual functional pass (emulator vs http://10.86.12.88:8484)

- Playback: lesson "Course Introduction" (course 19, Build RAG Applications) played
  via Play button; video frames + subtitles render; confirmed advancing (later
  slide + new subtitle line vs first screenshot).
- Progress persistence: `pending_progress` accumulated 21 position entries
  (8.5s → 118.4s) for lesson 1369; `Settings → Sync Progress Now` pushed them —
  NAS `/api/progress/lessons/1369` then returned
  `{"completed":true,"position_seconds":172.401}` and the local queue drained to 0.
  App showed "Progress synced: 31 change(s)".
- Course/specialization progress reflected everywhere after sync: My Courses
  "IBM RAG and Agentic AI — 1%", spec page "Learning Progress: 3%", course detail
  "1/33 lessons · 3%", Home offline card "1/33 lessons · 3%" with progress bar.
- Reading screen: "Read" on "Course Overview" renders the full HTML article
  correctly (verified text). Minor: an empty audio player (0:00/0:00) shows at the
  top of the reading WebView — narration audio is not part of the videos-only
  download; harmless but could be hidden.
- Downloads screen: storage summary (3548 MB used · 1 GB free), Completed list with
  per-file Delete; Delete on a 10 MB entry removed it from the list. Cosmetic:
  entries display the raw filename ("video: 01@.mp4") instead of the lesson title;
  storage total does not refresh immediately after delete (updates on next visit).
- Settings screen: pairing status "Paired as \"sdk_gphone64_x86_64\" (device 1)",
  toggles, concurrency buttons, pairing explainer all render correctly.
- Emulator automation notes: `screencap` needs device-side save + pull (Git Bash
  mangles /sdcard paths unless MSYS_NO_PATHCONV=1); two BACK presses from a detail
  screen can exit the app — navigate with bottom tabs instead; use
  `uiautomator dump` for exact tap coordinates (Compose views are invisible to
  screenshot-based estimates).

### Still open

- Airplane-mode offline playback + progress round-trip after reconnect (long-
  standing acceptance item; the pieces verified above suggest it will hold).
- APK install on the owner's phone (owner action).
- Readings are REMOTE (306 subtitle/reading items not queued) — reading lessons
  currently fetch content on demand; offline reading of non-downloaded lessons
  unverified.

## 2026-12-16 — coursera-offline-platform is now the maintained repository (owner decision)

The owner decided that going forward only **this repository**
(`github.com/FreemindTrader/coursera-offline-platform`) is maintained; the
`dl_coursera` repository is legacy and no longer receives updates. This commit
syncs everything from the recent work into this repo:

- Device key authentication (backend routes/service/tests, Android auth client,
  signer, keystore, compose flag `OFFLINE_PLATFORM_DEVICE_AUTH=1`).
- LAN full-speed parallel downloads (`DownloadLanes.kt`, SyncWorker lanes logic,
  tests) — LAN clients need no key; remote devices sign challenges with their
  per-device private key (no username/password).
- SyncWorker bounded retry + foreground-service crash fixes.
- README rewrite documenting the Docker installation, the Android APK, and the
  LAN vs remote access model.

## 2026-12-16 — Fix: mass-parallel Android downloads exhausted the server DB pool (deployed live)

Owner report: Android app downloads "keep failing". Root cause was NOT a filename
collision (files are stored as `<library>/<courseId>/<lessonId>/<resourceId>.mp4` —
the "01@.mp4" display names are per-lesson and never collide). The real cause:

- FastAPI closes a `Depends(get_db)` yield-dependency only **after the response
  finishes streaming**, so `GET /api/library/resources/{id}/file` pinned one
  QueuePool connection per in-flight transfer (SQLite QueuePool default 5 + 10
  overflow = 15).
- The Android app's LAN full-speed sync (commit fbe1e70 lineage) opens one lane per
  queued file; >15 parallel transfers starved the pool — every request then timed
  out after 30s (`QueuePool limit of size 5 overflow 10 reached`) and downloads
  failed in bulk. NAS container logs showed the SQLAlchemy tracebacks.

Fix (commit 2ed9b10):
- `routes_media.resource_file` resolves/validates the path in a short-lived
  `SessionLocal()` that closes before the FileResponse streams.
- Engine pool raised to `pool_size=10, max_overflow=20, pool_timeout=10`.

Verification:
- Backend tests: 122 passed (`pytest tests/backend`, Python 3.12 venv).
- Deployed to dgnas (files streamed over SSH into
  `/volume1/docker/00-Docker/coursera-offline/src`, `docker compose up -d --build`,
  container Up (healthy), `/api/health` 200 with 95 courses / 5833 lessons).
- Live load test mirroring the app's behaviour: 16 concurrent full-file downloads
  (466 MB total, all HTTP 200, 38s) while polling `/api/health` 20× during the load
  — every poll 200 within 140–280 ms; NAS logs since rebuild contain 0
  `QueuePool` entries and 0 non-200 resource requests.
- Emulator app state restored after the test-setup resets (17 videos briefly set
  REMOTE; 16 restored to DONE with reconstructed local paths, files were never
  deleted on the device).

## 2026-12-18 — Android player: fullscreen toggle / remove black bars

Owner reported the lesson video showed black bars (letterboxed) and asked to make it
full screen. Change scoped to `src/android/.../ui/player/PlayerScreen.kt` only; the
maintained repo is this one (`coursera-offline-platform`), not legacy `dl_coursera`.

- Root cause: the Media3 `PlayerView` had no `resizeMode`, so its default
  `RESIZE_MODE_FIT` preserved the source aspect ratio and left black bars, and there
  was no fullscreen control anywhere in the app.
- Fix: added a `Full screen` / `Exit full screen` overlay button on the player.
  Entering fullscreen sets `requestedOrientation = SCREEN_ORIENTATION_LANDSCAPE`,
  hides system bars via `WindowCompat.getInsetsController(...).hide()` (which also
  collapses the Scaffold's NavHost padding), hides the title/"Done" row and sets
  `PlayerView.resizeMode = RESIZE_MODE_FILL` so the video fills the surface with no
  bars. Exiting/disposing restores orientation, system bars, FIT mode and the row.
- `local.properties` (SDK path, gitignored) created locally for the build; no source
  or dependency changes elsewhere.

Verification (commands executed):
- `./gradlew :app:assembleDebug :app:testDebugUnitTest --no-daemon` with workspace
  JDK 17 + SDK 34 → `BUILD SUCCESSFUL in 1m 37s`, 46/46 tasks executed.
- Unit tests: `tests=37 skipped=0 failures=0 errors=0` (parsed from
  `app/build/test-results/testDebugUnitTest/*.xml`).
- APK: `src/android/app/build/outputs/apk/debug/app-debug.apk` (21,617,070 bytes,
  2026-12-18 01:50), newer than the previous latest build.
- `git diff --stat`: 1 file changed, 70 insertions(+), 10 deletions(-).

### Emulator integration verification (2026-12-18)

State: `INTEGRATION VERIFIED`. AVD `coursera_test` (Android 14, x86_64, 1080x2340)
booted with the documented WHPX/swiftshader command; APK installed with
`adb install -r` → `Success`. Dismissed a one-time "System UI isn't responding" ANR
dialog (emulator slowness, not the app). Navigated Home → "Build RAG Applications:
Get Started" → played the downloaded "Why RAG?" lesson.

- Player opened with the new **Full screen** button at top-right and the normal
  "Why RAG?" title / "Done" row at the bottom.
- Tapping **Full screen**: `user_rotation` stayed 0 but window
  `mRotation=ROTATION_90`, bounds `Rect(0,0-2340,1080)` — landscape engaged; system
  bars hidden; title/"Done" row gone; **Exit full screen** button shown. Android's
  one-time "Viewing full screen" immersive hint appeared; tapped "Got it". Video
  (speaker + subtitle) rendered across the full landscape width — no pillarbox bars.
- Tapping **Exit full screen**: `mRotation=ROTATION_0` (portrait restored), system
  bars back, "Full screen" button and title/"Done" row restored.

Screenshots captured on-device (via `adb shell screencap /sdcard/x.png` + `adb pull`,
because `adb exec-out screencap` returns black on this gfxstream setup).

### Commit / publish (2026-12-18)

Committed all of the above on branch `main` as `e37b272` and pushed to
`origin` (`https://github.com/FreemindTrader/coursera-offline-platform.git`):
`85fc75f..e37b272 main -> main`. Post-push verification:
`git rev-list --left-right --count origin/main...main` → `0 0` (in sync),
`git status --short --branch` → `## main...origin/main` (clean).

README refresh in the same commit: replaced the stale blue-card `library.png`
hero and the "AWM" placeholder outline reference with real full-artwork captures
from the live NAS (`library.png`, `program.png`, `lesson-video.png` with playback
running, `lesson-reading.png`, `downloads.png`, `settings.png`) plus a real
Android fullscreen capture (`android-player-fullscreen.png`, 2340×1080). All 19
README screenshot references resolve to existing files. `course-overview.png`
was kept at its original version (real cover photo) after a fresh capture was
rejected for showing a placeholder card.

State: `INTEGRATION VERIFIED`. Committed and pushed to GitHub `main`.

## 2026-12-18 — Project Ian: Coursera Jupyter labs (Phase 1 investigation)

Full evidence report: `docs/investigations/COURSERA-JUPYTER-LABS-INVESTIGATION.md`.
Repo `main` @ `4e5b3e4`, working tree clean before the report; no production code
changed and nothing committed for this phase.

Current objective: assess feasibility of fully offline Jupyter labs across five
phases. Classification: SOP-000/001/002 v1.0 read first.

Phase 1 state: `INVESTIGATING` -> blocked premise, awaiting owner decision.
Key source-verified/runtime-verified findings:
- Neither codebase downloads notebooks. The bundled and legacy downloaders
  explicitly skip `notebook`/`ungradedLab` items; all lab URL helpers are dead.
- The archive has 0 `.ipynb` files; notebook mentions are instructions in HTML.
- Live workspace-launcher probe returned 403; the defined launch endpoint needs POST.
- Docker is unavailable locally; the NAS has Docker Compose.
- Reusable: cookie-jar session, generic asset pipeline, skip-with-context records.

Next action: owner chooses scope — see the report's "Options for owner decision"
section. Phases 2-5 are `BLOCKED` until that choice resolves the acquisition gap.
Tests: `NOT APPLICABLE (investigation only)`.

## 2026-12-18 — Project Ian: Jupyter labs implementation slice (Phases 2-4)

Owner feedback resolved the acquisition gap: notebooks are already present inside
ZIP supplements downloaded by the existing pipeline. Full report:
`docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md`.

Completion state: `TEST VERIFIED` for code, extraction and synthetic API checks.
Docker/JupyterLab startup, notebook execution, edit persistence on the NAS and
Android browser access remain `UNVERIFIED` locally (no Docker on this workstation).

Implemented:
- `services/labs.py`: extracts notebook-bearing ZIPs into `DATA_DIR/labs/<hash>/`,
  preserves relative paths, rejects traversal and macOS stubs, records assets and
  missing references in `lab-index.json`, and keeps user edits across rescans.
- `services/importer.py`: adds `notebook` resources, sets `lesson_type='notebook'`
  when no primary media exists, and excludes derived notebooks from the archive manifest.
- `api/routes_labs.py`: `GET /api/labs/lesson/{id}` and
  `POST /api/labs/lesson/{id}/start`; tokenized loopback launch URL, lab-root
  validation, and 503 when Docker/compose is unavailable.
- `docker/docker-compose.labs.yml`: private JupyterLab with token auth, one
  read-write lesson mount, optional read-only requirements overlay, internal
  network and no-new-privileges. `LABS_BIND_HOST` controls the bind address;
  default is loopback.
- Frontend: `LaunchLab` button on notebook lessons plus `fetchLab`/`startLab`;
  notebook badge and lesson-type label.

Verification executed:
- Backend: `python -m unittest discover -s tests/backend -t .` -> `Ran 132 tests`, `OK`.
- Frontend: `npm test` -> 5 files, 24 tests passed; `npm run build`
  (`tsc --noEmit && vite build`) exit 0.
- Real archive: `AIF360-tutorial.ipynb.zip` -> valid nbformat 4 notebook,
  34,492 bytes, 12 cells, after macOS stub filtering.
- Synthetic lab API: `GET` returned notebook/assets with empty missing list;
  `POST` returned 503 with Docker mocked unavailable.

Git state: branch `main`, implementation committed as `431289b` and pushed to
`origin/main`.

## 2026-12-18 — Project Ian: NAS deployment and integration verification

Completion state: `INTEGRATION VERIFIED` on the NAS (`dgnas`, `10.86.12.88`).
Full deployment record and evidence: `docs/engineering/JUPYTER-LABS-IMPLEMENTATION.md`.

Starting state: local repo `main` @ `84c16c7`, clean and synced with
`origin/main`; NAS checkout was pre-Jupyter at the same baseline. SOP-000/001/002/
004/005/010 and governance docs were read before work.

Deployment target discovered and verified:
- Host `dgnas` (`10.86.12.88`), Synology; SSH key auth as `tonyfreemind`; Docker
  Engine 24.0.2; Docker Compose v2.20.1-6047-g6817716.
- Docker daemon requires `sudo` on the NAS (socket `root:root`, no `docker`
  group). Access was used from the owner-provided NAS credential file without
  printing the secret; no credentials are stored in the repository or docs.
- NAS source: `/volume1/docker/00-Docker/coursera-offline/src`. Persistent
  storage: `appdata/` (`platform.db`, `labs/`, `labs-token`), `library/` (courses,
  untouched), `lab-requirements/` (read-only overlay), `labs.env` (mode 600).

Integration defects found and corrected during deployment:
1. JupyterLab previously listened on `127.0.0.1` inside the container with
   `allow_remote_access=False`, so Docker's published port could not work.
   Changed to `0.0.0.0` / `allow_remote_access=True` with token auth, host bind
   controlled by `LABS_BIND_HOST`.
2. The labs Compose file shared the platform's default project name (`docker`),
   risking `--remove-orphans` removing the platform container. Added
   `name: coursera-labs` and a distinct network.
3. The original design had the backend container invoke `docker compose`; the
   platform container has no Docker CLI/socket, so `start` returned 503.
   Replaced with an always-on tokenized JupyterLab service sharing the token via
   `/data/app/labs-token`; the backend only checks `/api/status` and builds the
   tokenized URL. No Docker socket is mounted anywhere.
4. `internal: true` network prevented Docker from publishing port 8888. Changed
   the labs network to an isolated bridge; exposure is restricted by
   `LABS_BIND_HOST=10.86.12.88` and token authentication.
5. The base image lacked scientific packages and the AIF360 German Credit raw
   dataset. Added `Dockerfile.labs` that preinstalls `aif360==0.6.1` at build
   time and bakes the German Credit files into `aif360/data/raw/german/`.
6. Synology bind-mount ACLs made extracted lab directories unwritable by UID
   1000 despite host mode `777` appearing as `555` in the container. Fixed
   ownership (`1000:100`) and added `OFFLINE_PLATFORM_LABS_OWNER` so future
   rescans re-apply the owner. Verified after `POST /api/library/rescan`.

Verification executed on the NAS (details in the implementation doc):
- Compose render/validation: PASS for both stacks.
- Containers: `coursera-offline-platform` (`coursera-offline-platform:latest`,
  `0.0.0.0:8484->8000/tcp`) healthy; `coursera-jupyterlab`
  (`coursera-jupyterlab-labs:local`, `10.86.12.88:8888->8888/tcp`) healthy.
- Auth: authenticated `/api/status` 200; unauthenticated `/api/status` HTTP 403.
- Rescan: `POST /api/library/rescan` 5.61 s, 100 courses / 450 modules / 5937
  lessons / 7810 resources, no errors; 30 notebook labs extracted; lab files
  stayed owned by `jovyan:users`.
- Launch: `GET /api/labs/lesson/1150` → `ready`, `AIF360-tutorial.ipynb`,
  `missing=0`; `POST .../start` → 200 tokenized URL (redacted); notebook content
  API returned 12 cells.
- Kernel: real kernel executed `sys.version`, `os.getcwd()`, `2 + 2 == 4`,
  printed `Jupyter execution verified`; session cwd
  `/home/jovyan/work/310f066d236f3c5c`.
- Real notebook: AIF360 imports, `GermanDataset`, metric and `Reweighing` cells
  passed (notebook's runtime `pip install` cell skipped by design).
- Dataset: loaded from preinstalled `aif360/data/raw/german/`.
- Persistence: test notebook created in `appdata/labs/310f066d236f3c5c/`,
  survived a JupyterLab container restart with content intact and editable.
- Offline: PASS in two controlled tests — kernel with non-loopback
  `socket.connect` blocked, and a one-off `docker run --network none` container
  running the real AIF360 computation (`NO_NETWORK_RESULT (700, 57) -0.147765 0.0`,
  exit 0).
- Android browser: PASS on AVD `coursera_test` Chrome over the private LAN —
  opened platform lesson 1150, tapped Launch Lab, JupyterLab authenticated and
  rendered the notebook; opened/edited the persistence notebook, ran
  `print(6*7)` → `42` (execution count 2), saved, force-stopped Chrome, reopened
  and confirmed the edited notebook listed and opened. Emulator only, not
  physical hardware.
- Regression: backend `Ran 134 tests ... OK`; frontend 5 files / 24 tests passed;
  `npm run build` exit 0; `git diff --check` exit 0; live NAS checks passed for
  health, library (96 courses), course detail, resources, video Range 206,
  subtitles WebVTT, reading HTML, progress, labs, SPA routes.

Residual limitations:
- Other courses may need additional Python packages or datasets pre-provisioned
  in the image/overlay; no runtime network installation is used.
- Notebook cells that require runtime internet still fail offline by design.
- External `ungradedLab` items without a ZIP supplement are not covered.
- Android was verified on an emulator; JupyterLab mobile layout is cramped.
- Changes beyond `84c16c7` were committed on `main` as `78db847`
  (`feat: deploy offline Jupyter labs on NAS and document launch flow`) and
  pushed to `origin/main`; the NAS checkout was synced with the same working
  tree at verification time.

## 2026-12-18 — Offline quiz parsing, storage and playback (committed, test verified)

Status: `INTEGRATION VERIFIED` — `TEST VERIFIED` locally, then deployed to the
NAS with the Current Learning slice and verified live on 2026-12-18 (see final
section). Committed and pushed to `main`. Earlier status before deployment was
`TEST VERIFIED`, not deployed. Details: `docs/engineering/QUIZ-IMPLEMENTATION.md`.

Implemented:
- Normalized quiz tables (`quizzes`, `quiz_questions`, `quiz_options`,
  `quiz_attempts`) with source path/hash/format version, warnings, local-only
  answer metadata and attempts; created by `create_all` at startup.
- `services/quizzes.py` parses real `dl_coursera` quiz HTML (`div.quiz-question`,
  `div.quiz-prompt`, `ul.quiz-options` radio/checkbox), sanitizes and rewrites
  local assets through a `__COURSE__` placeholder, validates answers and offers
  local deterministic grading only when complete local answer metadata exists.
  Downloaded quizzes are `grading_available=false`, `grading_mode=ungraded`.
- Importer parses quiz HTML resources during import/rescan; unchanged source
  preserves quiz id, questions and attempts; changed source rebuilds questions;
  non-quiz source removes the normalized quiz. Import stats now include
  `quizzes` and `quiz_questions`.
- `routes_quizzes.py` API under `/api/quizzes` (lesson quiz fetch, attempt
  create/resume/retry, draft save, submit with review, history, attempt detail)
  and `LessonOut.has_quiz`.
- React `QuizView` integrated into `LessonView` for text, single-choice,
  multi-choice and unsupported questions with draft save, submit, review,
  retry, attempt history and explicit ungraded / local-grading messaging. The
  previous raw-reading fallback remains for lessons without a parsed quiz.

Verification executed:
- Backend: `python -m unittest discover -s tests/backend -t .` → `Ran 147 tests in
  6.963s`, `OK` (13 new in `tests/backend/test_quizzes.py`; existing 134 pass).
- Frontend: `npm test` → 6 files / 32 tests passed (8 new in
  `QuizView.test.tsx`).
- Frontend: `npm run build` → `tsc --noEmit && vite build` exit 0.
- `git diff --check` → exit 0.
- Isolated real-archive import (temporary DB, archive untouched):
  `C:\Coursera\Archive\ibm-ai-workflow` → 6 courses / 15 modules / 304 lessons
  / 549 resources / 9 quizzes / 37 quiz questions / 0 errors; all 9 quiz GETs
  returned 200 ungraded with no placeholder leaks; submissions stored no score
  and all review entries were ungraded.

Residual limitations / next actions:
- Existing deployed backend must be restarted to create the new tables and the
  library rescanned (`POST /api/library/rescan`) to populate normalized quizzes
  for previously imported lessons.
- Downloaded Coursera files contain no official answer keys, thresholds or
  feedback; nothing is fabricated. Local deterministic grading is labelled as
  not official.
- Real math markup is preserved as sanitized text; offline scripts are blocked.
- NAS deployment awaits execution/verification in the deployment step.

## 2026-12-18 — Current Learning + Available to Download dashboard

Status: `INTEGRATION VERIFIED` — `TEST VERIFIED` locally (automated suites +
build + local visual verification), then deployed to the NAS and verified live
on 2026-12-18 with explicit owner authorization (see final section). Committed as
`4cb13d0` (docs `6a11643`) and pushed to `origin/main`. Details:
`docs/engineering/CURRENT-LEARNING-IMPLEMENTATION.md`.

Starting state: branch `main`, HEAD `193b4ee`, clean working tree after the quiz
slice. SOP-000/SOP-010 and repository instruction hierarchy were read before work.

Implemented:
- Canonical learning lifecycle on the existing `course_state` row:
  `learning_status` (`not_started`, `in_progress`, `paused`, `completed`),
  `started_at`, `last_studied_at`, `paused_at`; `courses.provider` added.
  Backward-compatible `ALTER TABLE` migration backfills pre-existing activity as
  `in_progress` without deleting data.
- `services/learning.py` + `routes_learning.py`: overview/history, start, resume,
  pause, activity recording, resume target priority, completion only from local
  lesson completion (never downloads). Lesson progress, quiz submission and
  successful JupyterLab launch record meaningful activity.
- Enrolled API adds per-course `download_status`, persists providers, and returns
  the cached last-known enrollment list with the real error when a refresh fails.
- Download API deduplicates active jobs by canonical slug/spec and avoids spawning
  a second worker for duplicate requests; failed/cancelled jobs can be retried.
- Frontend: `/current-learning` page and sidebar item above My Courses; My
  Courses section order Available to Download → collapsible Specializations &
  Certificates (default collapsed, localStorage
  `project-ian:my-courses:specializations-expanded`) → Enrolled Courses (active/
  partial/failed management) → Downloaded Courses; stable slug deduplication;
  Start/Continue Learning calls learning API before opening the resume lesson;
  completed downloads refresh sections without a full reload.

Verification executed:
- Backend: `python -m unittest discover -s tests/backend -t .` → `Ran 159 tests in 8.319s`,
  `OK` (12 new tests in `tests/backend/test_learning.py`; existing 147 pass).
- Frontend: `npm test` → 9 files / 59 tests passed (6 Current Learning page tests,
  12 My Courses page tests, 2 App route/sidebar tests, 17 course-state tests).
- Frontend: `npm run build` → `tsc --noEmit && vite build` exit 0.
- Visual: isolated backend on port 8011 imported the real local archive
  (48 courses / 2488 lessons); Playwright Edge rendered both pages at 1440×900
  and 390×844 with no horizontal overflow; Available to Download count 3,
  Specializations collapsed by default and toggled with correct `aria-expanded`,
  downloaded courses 44 Start Learning + 2 Continue Learning. Enrolled list/jobs
  were a clearly synthetic route fixture (no live Coursera call); screenshots
  `docs/screenshots/web/current-learning*.png` and
  `docs/screenshots/web/my-courses-learning*.png`.

Limitations:
- Provider/university for standalone local archives is not in crawl.json and
  displays "Provider not listed" until enrollment discovery persists it.
- Single-user local learning DB; no per-user profile isolation layer exists.
- Completion is derived from local lesson completion; no separate explicit
  complete-course endpoint was added.
- Not deployed to the NAS at the time of this section; superseded by the
  2026-12-18 NAS deployment entry below.

## 2026-12-18 — NAS deployment and live verification (quiz + Current Learning)

Completion state: `INTEGRATION VERIFIED` on the NAS (`dgnas`, `10.86.12.88`).
Deployment explicitly authorized by the owner for this task (SOP-010); full
evidence in `docs/engineering/CURRENT-LEARNING-IMPLEMENTATION.md` → "NAS
deployment and live verification (2026-12-18)".

- Starting state: `main` @ `6a11643`, clean; NAS source was at the older
  Jupyter-labs baseline. Credentials were read from the owner-designated
  AiCompanyV5 file without printing or storing the secret in the repo/docs.
- Pre-deployment backup: online SQLite backup via container Python to persistent
  `/data/app/backups/platform-20261218-052054.db` (6,234,112 bytes),
  `integrity_check=ok`. Pre-migration: courses 97, lessons 5,937, course_state 6,
  lesson_progress 27 (19 completed), resources 7,853, no quiz tables.
- Source sync: 311 tracked files at HEAD (`git archive` with LF preserved),
  SHA-256 parity confirmed against committed blobs. NAS `appdata/`, `library/`,
  `labs.env`, `lab-requirements/` untouched.
- Rebuild only platform compose project `docker` from
  `.../docker`: `sudo -S /usr/local/bin/docker compose
  -f docker-compose.yml up -d --build` → exit 0 in 76 s; image
  `sha256:77170a5eb78703a3e7149ba72abd9039bbaef6172e7bda1ce0d5ee81062d792f`;
  container `Up (healthy)`.
- Migration on startup: added `courses.provider` and
  `course_state.{learning_status,started_at,last_studied_at,paused_at}`; the 6
  existing rows were backfilled to `in_progress`; no data deleted. Quiz tables
  created. `POST /api/library/rescan` → 200 in 7.30 s with `quizzes=28`,
  `quiz_questions=133`, `errors=[]`; health/DB 97 courses / 5,937 lessons / 7,853
  resources after rescan.
- Live browser verification (Playwright Edge, 1440×900 and 390×844, live URL, no
  fixtures): real authenticated enrollment (`authenticated=true`, 19 courses, 53
  programs); `Available to Download (1)` matches the one not-downloaded course;
  `Specializations & Certificates (22)` defaults collapsed with storage unset,
  expands/collapses with persisted state across reload; `Downloaded Courses` 80
  unique courses (74 Start Learning, 6 Continue Learning); sidebar order Current
  Learning → My Courses → Active Downloads; `/current-learning` shows 6
  Continue Learning cards (matching API) and 0 history cards; no overflow and no
  console/page errors.
- Lifecycle: course 15 pause → `paused` and moved to history; resume →
  `in_progress`, history empty, progress/resume lesson unchanged. Quiz lesson 148:
  API 200 ungraded, 2 questions; UI rendered ungraded banner, title, inputs and
  submit/save actions with no alerts. Video lesson 146 loaded metadata
  (548.37 s, 1280×720, readyState 4, 1 track) from the resource endpoint without
  playing. JupyterLab container stayed healthy and untouched; token-auth status
  200, `/api/labs/lesson/1150` `ready` (`AIF360-tutorial.ipynb`, `missing=[]`),
  `POST .../start` returned a running tokenized URL (redacted); persistence
  notebook still listed.
- Persistence: `docker restart coursera-offline-platform` → healthy; health, 6
  course states, 28 lesson_progress rows (19 completed; +1 incomplete 0.0 s row
  from opening quiz lesson 148 during verification), 28 quizzes / 133 questions,
  learning current/history, quiz endpoint, lab endpoint, JupyterLab token status
  and backup file all intact. An independent running download job (id 43,
  `deploying-and-orchestrating-ai-agents`) was not created or modified by this
  deployment.
- AiCompanyV5 updated to point to the single credential file
  `Infrastructure/SECURITY-CREDENTIALS-dgnas.md` from `Infrastructure/247-8612-DGNAS-ACCESS.md`,
  `Infrastructure/246-8612-DGNAS-OVERVIEW.md` and a dated update note in
  `Security/902-9999-SSH-ACCESS.md`; no secret was duplicated.

## 2026-12-19 — Missing quizzes/notebooks on IBM Agentic AI (resource sync)

Completion state: `INTEGRATION VERIFIED` locally and on DGNAS (`PRODUCTION
VERIFIED` by deployment evidence). Full record:
`docs/engineering/RESOURCE-SYNC-IMPLEMENTATION.md`.

Starting state: `main` @ `37cc631`, clean. SOP-000/001/002/003/004/005/010 and
governance read before work; Layer B/C read first.

Root cause: `ibm-rag-and-agentic-ai` was downloaded 2026-12-11 with
`quiz: false`; quiz items were skipped by the crawler and no notebook ZIPs
exist in the source. DGNAS already ran the 2026-12-18 quiz/Jupyter build
(image `sha256:77170a5eb787…`), so deployment was not the cause.

Implemented:
- `src/dl_coursera_run.py --sync-missing` with resource-level completeness,
  forced fresh inventory, idempotent downloads and `.cache/resource-sync.json`.
- Cache invalidation now preserves the previous inventory as `.prev` and
  restores it when a crawl fails (expired cookies/network).
- `DLTaskGatherer` counts generated HTML files separately from URL tasks.
- Backend `DownloadOptions.sync_missing`, `build_command` flags and
  `POST /api/downloads/sync-missing`; no DB migration.
- Frontend `syncCourseResources` and a "Sync missing resources" action on the
  course page; existing downloads polling shows progress.
- Regression tests: `test_resource_sync.py`, CLI command test, `CoursePage`
  sync-button test; stale expectations updated in `test_reading_audio.py` and
  `test_real_archive.py` for the new option key and the now-present quizzes.

Verification executed:
- CLI `python -m unittest discover -s tests/cli -t .` → `Ran 108 tests`,
  `OK (skipped=2)`.
- Backend `python -m unittest discover -s tests/backend -t .` → `Ran 160 tests`, `OK`.
- Frontend `npm test` → 10 files / 60 tests passed; `npm run build` exit 0.
- Local sync: 11 quiz HTML files created; all 11 parsed to 59 questions with 0
  warnings; repeat sync `0 missing, 489 skipped existing`.
- Production: backup `platform-20261219-081003.db` (`integrity_check=ok`);
  source SHA-256 parity on 12 changed files; image rebuilt as
  `sha256:555bf558d93d573ed053a5f11965c28dc8944a25cd34ee341eab47901d450985`;
  sync `11 missing, 11 downloaded, 478 skipped existing, 0 failed`; rescan
  `quizzes=39, quiz_questions=192, errors=[]`; course 24 has 11 quiz lessons.
- Live browser: ungraded banner, readable questions/options in module order,
  no page errors; notebook lesson 1150 still `ready` with Launch Lab visible.
- Regression: video Range 206/1024 bytes, subtitle 200, lesson_progress 39 and
  course_state 6 unchanged.

Residual limitations at this checkpoint (superseded by the LTI follow-up below):
- The source inventory showed no notebooks; that conclusion was later disproved
  by the user's authorized LTI lab URLs.
- The original inventory reported 191 locked/unsupported assessment items; seven
  authorized LTI notebooks were recovered later.
- Downloaded quizzes are ungraded self-review; no official answer data exists.

## 2026-12-19 — Authorized LTI lab notebooks (follow-up to resource sync)

Completion state: `INTEGRATION VERIFIED` on DGNAS from earlier evidence in this
task; `TEST VERIFIED` for the latest automated suites in this continuation.
Full record: `docs/engineering/RESOURCE-SYNC-IMPLEMENTATION.md`.

Starting state: `main` @ `15df18d` with four uncommitted code/test paths;
SOP-000/001/004/005/009/010 and governance read before the continuation.

Correction: the previous "no notebooks in this certificate" conclusion was
wrong. The user supplied two authorized LTI lab URLs and their Skills Network
`.ipynb` links, proving that authorized LTI descriptions exposed notebooks that
the ordinary course-material inventory did not list.

Implemented:
- `src/dl_coursera/lti_notebooks.py` resolves the authenticated user id and queries
  `onDemandLtiDescriptions.v1/{uid}~{course_id}~{item_id}` for `ungradedLti`
  items. Only `.ipynb` URLs returned by Coursera are fetched; no URL is guessed.
- Each valid notebook is stored as `lti-<item>-<name>.ipynb.zip` in a stable
  item folder under its owning lesson, reusing `labs.extract_labs()` and the
  existing importer.
- `--sync-missing` calls the sync, logs counts, and writes
  `.cache/lti-notebooks.json` plus `lti_notebooks` in `.cache/resource-sync.json`.
- Existing non-empty ZIPs are skipped, making repeat syncs idempotent; HTTP 403
  descriptions are counted unavailable and never fabricated.
- Tests: `test_lti_description_yields_distinct_notebook_urls`; stale
  `test_real_archive.py` expectations updated for notebook lessons and
  `count_type(crawl, 'Quiz')`.

Verification executed earlier in this task:
- Local first sync: `available=7, downloaded=7, skipped=0, unavailable=58`.
- Local repeat sync: `available=7, downloaded=0, skipped=7, unavailable=58`.
- Isolated import: `notebook_resources=7`, `notebook_lessons=7`,
  `quiz_lessons=18`.
- Production rebuild image:
  `sha256:ac7fa7803a7b076f7d0b83e10016083ffb42288456a9e6babda458edf397760e`.
- Production sync: `SYNC_EXIT=0`, `created_files=7`, `missing=7`,
  `downloaded=7`, `failed=0`, `lti_notebooks.available=7`, `downloaded=7`,
  `skipped=0`, `unavailable=58`.
- Production rescan: `courses=120, modules=547, lessons=7019,
  resources=9015, quizzes=46, quiz_questions=233, errors=[]`.
- API: course 19 `quizzes=7, notebooks=2`; course 24 `quizzes=11, notebooks=5`.
  Lesson `38480` returned the real In-Context Learning notebook with
  `missing=[]` and `environment=ready`.
- Browser: notebook name visible, one Launch Lab button, `PAGE_ERRORS []`.

Documentation corrected in this continuation:
- `KNOWN-ISSUES.md`: blanket `ungradedLti` limitation and "no notebooks" issue
  superseded; 58 HTTP 403 items and remaining unsupported items recorded.
- `RESOURCE-SYNC-IMPLEMENTATION.md`: LTI design, local/production evidence,
  limitations and new image added.
- `DECISIONS.md`: authorized-endpoint, ZIP-supplement and idempotence decisions.
- `JUPYTER-LABS-IMPLEMENTATION.md`: lab coverage limitation updated.
- This `TASK-STATE.md` section and current header.

Residual limitations:
- 58 LTI items returned HTTP 403 for this account; no notebook was fabricated
  for them.
- Other workspace-only labs without an authorized notebook URL remain
  unsupported.
- Full execution of every notebook cell was not claimed; visibility, indexing,
  readiness and launch were verified.
- No new database backup was observed before the LTI-only rebuild; the earlier
  `platform-20261219-081003.db` (`integrity_check=ok`) remains the recorded
  pre-deployment backup.
- Push, publish and deploy are not authorized in this continuation.

## 2026-12-20 — All-course quiz and lab repair (all 48 archive collections)

Completion state: `INTEGRATION VERIFIED` on DGNAS (`10.86.12.88`).
Implementation committed locally as `a9bb89f` (parent `fa40c8a`); push and
deploy-source publishing are not authorized and were not performed. Deployment
of rebuilt images to DGNAS was authorized and executed.

Starting state: `main` @ `fa40c8a`, 18 modified files from the earlier repair
continuation. SOP-000/001/002/003/004/005/009/010 and governance were read
earlier in this task; Layer B/C read before continuing.

Goal: make sure every archived course has its quizzes and notebook labs
downloaded and visible in the platform, using only authorized Coursera URLs;
never fabricate quizzes, notebooks, datasets or answer keys.

Implemented in `a9bb89f`:
- `src/backend/app/services/importer.py` — `_fallback_lesson_type()`;
  a declared `quiz` lesson is kept only with a reading `.html/.htm` resource;
  re-import of a `quiz` lesson with resources but no parsed `Quiz` falls back
  to the real media kind; missing quiz items with no files stay
  `quiz`/unavailable.
- `src/backend/app/services/labs.py` — `_referenced_files()` only
  counts filenames near real file-access calls, maps remote URLs to basenames,
  and excludes files the notebook writes itself (write/append/exclusive
  `open(...)`, even if read back).
- `src/dl_coursera/lti_notebooks.py` — `_data_assets()` downloads `.csv/.tsv/.json/
  .txt` URLs found in notebook cells into the notebook ZIP by basename (max
  20 MB, atomic `.part`); existing notebook bytes are reused; report adds
  `assets_downloaded`, `asset_failures` and per-item `assets`.
- `src/backend/app/services/downloads.py` — `_cancelled.get(job_id)`
  on a `set` caused `AttributeError` on exit code 1, killing the job thread and
  leaving jobs stuck `running`; changed to `job_id in _cancelled`; `_update()`
  retries transient SQLite `OperationalError` up to 5 times.
  `database.py` SQLite timeout 20 s → 60 s.
- `src/dl_coursera_run.py` — `_report_download_failures()` accepts dict/tuple/
  object/string entries and non-string tracebacks; `_announce_newer_version()`
  is non-fatal and `get_latest_app_version()` / `misc.py` has a 10 s timeout.
- `src/frontend/src/components/LessonView.tsx` — notebook-only
  lessons render Launch Lab as the primary content instead of
  `<UnavailableMedia>`.
- Tests: `tests/cli/test_resource_sync.py`, `test_downloads.py`, `test_importer.py`,
  `test_labs.py`, `test_quizzes.py`, `LessonView.test.tsx`.

Archive repair executed on DGNAS:
- All 48 archive collections audited via `.cache/crawl.json` `skippedItems`;
  every archive with quiz-containing skipped items was synced with
  `POST /api/downloads/sync-missing` (authorized Coursera URLs). Final audit:
  48 archives with cache, 0 `--quiz`-skipped items remaining.
- First sync of `chatgpt-free-ai-tools-to-excel` and
  `chatgpt-gpt-zapier-excel-at-automation` (jobs 81/82, concurrent at 01:05
  UTC) hit transient `QueryState` HTTP 400 / JSON errors for 4
  `prompt-engineering` quizzes (course 69 lesson 3782; course 72 lessons
  3840/3846/3866). A failed quiz task leaves the quiz empty, so the report
  showed `failed=0` and did not re-emit the files. Sequential re-syncs (jobs
  126/127) re-crawled and downloaded them: `missing=16, downloaded=16,
  failed=0` and `missing=15, downloaded=15, failed=0`; the 4 lessons now have
  reading HTML and parsed quizzes (2/3/2/2 questions).
- Final rescan: `courses=150, modules=726, lessons=9345, resources=12999,
  quizzes=506, quiz_questions=2894, skipped=[], errors=[]`.
- Live API verification over all 150 courses: `quiz_lessons=506, quiz_ok=506,
  quiz_failures=0, quiz_withheld=0` (2,894 questions);
  `notebook_lessons=27, notebook_ok=27, notebook_failures=0`, all
  `environment=ready`.
- Notebook data assets fetched for IBM RAG (3 new CSVs); notebook reports now
  list only real missing inputs: lesson 1197 `aavail-streams.csv` (the
  Coursera ZIP genuinely lacks the file; not copied from another lab).

Deployment and backups on DGNAS:
- Database backups before rebuilds:
  `/data/app/backups/platform-20261220-083235.db` and
  `/data/app/backups/platform-20261220-101126.db`, both `integrity ok`.
- Images built/deployed in order: `sha256:3cc60bfb…` (importer/labs/LessonView),
  `sha256:4ec74f67…` (failure-report fix), `sha256:de5910af…` (all-archive
  fixes, labs write-mode filter, version guard, `_update` retry, DB timeout),
  `sha256:cf55272a…` (exclude notebook-written outputs), `sha256:dc33b4f1…`
  (`_cancelled` fix; currently running). Container `coursera-offline-platform`,
  health `{"status":"ok","courses":150,"lessons":9345}`.
- Source parity: all 13 changed runtime/backend/frontend files match SHA-256 on
  the NAS; only `tests/cli/test_resource_sync.py` is an older root-owned copy there
  (tests are not executed on the NAS).

Verification executed (local):
- CLI `python -m unittest discover -s tests/cli -t .` → `Ran 112 tests`,
  `OK (skipped=2)`.
- Backend `"<workspace>/.venv-whisperx/Scripts/python.exe" -m unittest discover
  -s tests/backend -t .` (from the repository root) → `Ran 164 tests`, `OK`.
- Frontend `npm test` → 10 files / 60 tests passed; `npm run build` exit 0
  (frontend unchanged since that run; later edits were backend/downloader/doc).
- `git diff --check` → exit 0 (CRLF notices only).

Residual limitations:
- `aavail-streams.csv` is missing from Coursera's
  `Performance_Business_Metrics-case-study-Local.zip` (lesson 1197); lab still
  launches (`environment=ready`) and reports only this missing input.
- 9 external-link downloads in `langchain-ai-engineer` fail permanently
  (TypeSafe share links, Wikipedia 403, Medium, pinned GitHub raw 404); not
  quizzes/labs and nothing fabricated. One source 404 in
  `ai-innovation-and-product-strategy` (`materiom.org` project page).
- The 1,988 remaining `skippedItems` are locked/unsupported types
  (`ungradedAssignment` 640, `ungradedWidget` 374, `staffGraded` 359,
  `ungradedLab` 196, `ungradedLti` 165, `coach` 140, `discussionPrompt` 62,
  `peer` 30, `gradedProgramming` 9, `phasedPeer` 9, `supplement` 3,
  `gradedLti` 1); LTI labs whose authorized lookup returns 403 remain
  unavailable.
- Notebook cells that install packages or download data at runtime still need
  pre-provisioning; verified checks are visibility, asset index,
  `environment=ready` and Launch Lab.
- `dgnas.pcguard.com:8484` timed out from the workstation over IPv6; use
  `http://10.86.12.88:8484` and reload to pick up the current bundle.

## Repository structure reorganization (2026-12-20)

Objective: reorganize the repository into a clean, maintainable layout and update every
affected reference, without committing or pushing automatically (per the dropped task
instruction).

Completion state: `INTEGRATION VERIFIED` (local builds/tests/runtime and DGNAS Docker
build/container smoke verified; GitHub Actions were not run because the changes remain
uncommitted and unpushed).

- Moves (via `git mv`, history preserved): `dl_coursera/` -> `src/dl_coursera/`;
  `dl_coursera_run.py` -> `src/dl_coursera_run.py`; `dl_coursera_nuitka.py` ->
  `scripts/build/dl_coursera_nuitka.py`; `offline_platform/backend/` -> `src/backend/`;
  `offline_platform/frontend/` -> `src/frontend/`; `offline_platform/backend/tests/` ->
  `tests/backend/`; `test/` -> `tests/cli/`; `example/` -> `examples/`; `android/` ->
  `src/android/`; `ios/` -> `src/ios/`; `offline_platform/Start-OfflineCoursera.ps1` ->
  `scripts/deployment/Start-OfflineCoursera.ps1`; `offline_platform/docker/*` ->
  `docker/` (Dockerfiles and NAS Compose files), `.dockerignore` at root, Docker README ->
  `docs/deployment/nas-deployment.md`; platform docs mapped into `docs/{architecture,
  development,deployment,guides}/`; root investigation reports and the Jupyter labs
  investigation -> `docs/investigations/`; `DEVELOPMENT.md` ->
  `docs/development/DEVELOPMENT.md`; `doc/*.png` -> `docs/screenshots/cli/`;
  `docs/screenshots/android-*.png` -> `docs/screenshots/android/`; remaining screenshots
  -> `docs/screenshots/web/`.
- New: `tests/__init__.py` and `tests/backend/__init__.py` (path setup for the test
  layout), `docs/README.md` documentation index, `docs/architecture/repository-structure.md`
  placement guide.
- Reference updates: `pyproject.toml` (setuptools src layout), `MANIFEST.in`, backend
  `app/config.py` (`SRC_DIR`, `FRONTEND_DIST`, `DOWNLOADER_SCRIPT`) and `main.py`, Nuitka
  script, PowerShell launcher, Dockerfiles, `.dockerignore`, all Compose files, GitHub
  workflows (`platform.yml`, `nuitka.yml`, `test.yml`, `test-single.yml`, `ios.yml`,
  `publish-container.yml`), Dependabot directories, issue/PR templates, tests, Playwright
  screenshot output and all documentation links/path references.

Verification executed:
- CLI: `python -m unittest discover -s tests/cli -t .` -> `Ran 112 tests, OK (skipped=2)`.
- Backend: `../../.venv-whisperx/Scripts/python.exe -m unittest discover -s tests/backend -t .`
  from the repository root -> `Ran 164 tests, OK`.
- Frontend: `cd src/frontend && npm test` -> `11 files / 66 tests passed`;
  `npm run build` -> exit 0 (`dist/index.html`, `dist/assets/index-Zjg19WSm.js`).
- Package build: `python -m pip wheel --no-deps .` -> wheel built
  (`dl_coursera-1.2.0`, 40 files, package data and `dl_coursera` console script present);
  sdist built with `build --sdist` (73 files including resource bundle, `tests/cli` and
  `docs/development/DEVELOPMENT.md`).
- Runtime startup: backend launched from `src/backend` layout with the built
  `src/frontend/dist`; `/api/health` returned `status=ok version=1.2.0 database=true`,
  `/` served `<div id="root">`, and `/assets/index-Zjg19WSm.js` returned HTTP 200.
- Documentation: relative Markdown link/image audit across 63 Markdown files -> 0 broken
  links; 35 screenshots (web 24, android 8, cli 3) unique (0 duplicate hashes).
- Config/CI: all Compose and GitHub YAML files parse; PowerShell launcher parses and
  resolves `src/backend` and `src/frontend/dist`; workflow/Dependabot referenced paths
  exist.
- Deployment: DGNAS (Docker 24.0.2, Compose v2.20.1) compose config valid for root,
  root labs, NAS and NAS labs Compose files; `docker build -f docker/Dockerfile .` from
  the reorganized tree succeeded; isolated container `coursera-reorg-verify` on port 18484
  returned healthy `/api/health`, SPA root, HTTP 200 asset, and `python
  /app/src/dl_coursera_run.py --version` / `dl_coursera --version` -> 1.2.0. Temporary
  container, image and files removed; production `coursera-offline-platform` container
  remained healthy and untouched.
- Git: no commit or push was made (per the task instruction); `git mv` renames are staged,
  edits remain unstaged, and two new files are untracked (`tests/__init__.py`,
  `docs/architecture/repository-structure.md`).

## 2026-12-21 — Coursera quiz official feedback extraction and offline integration

Objective (owner task, 2026-12-21): capture Coursera post-submission quiz feedback
(correctness, verified correct answers where Coursera legitimately exposes them,
explanations, per-option checkbox feedback, scores, attempt identifiers), preserve it in
the archive and normalized database, enrich existing downloaded quizzes incrementally
without re-downloading course assets, and let offline users answer, submit, review verified
results, read explanations, retake quizzes and track scores. Never fabricate unavailable
answers; explicitly mark them unknown.

Acceptance criteria:
- `AssignmentFeedback` / `QueryState` behavior recorded from real authorized probes (submitted
  attempts reveal correctness, feedback text, scores; only checkbox option-level
  `correctlyAnswered` and text exact-match `correctAnswers` expose verified keys; a rejected
  single-choice option never proves another option correct).
- Downloader writes a `.quiz-feedback.json` sidecar next to quiz HTML (schema
  `quiz-feedback-v1`); partial/unknown answers are explicit; raw Coursera IDs and source are
  preserved.
- `dl_coursera --enrich-quiz-feedback` enriches existing archive quizzes without
  re-downloading course assets; writes a JSON enrichment report; skips already fully verified
  quizzes; preserves media/readings/subtitles.
- Backend imports the sidecar idempotently into new feedback snapshot/question tables
  (history retained across new feedback snapshots), exposes official feedback summary,
  grading status and per-question verified/unknown review; local grader remains labelled
  local and non-official; existing ungraded behavior unchanged.
- Frontend shows official verified status, per-question correct/incorrect, verified correct
  answers, explanations, unknown-verification messaging, retakes and score history.
- Automated tests (CLI, backend, frontend) pass; frontend builds; real captured feedback
  fixtures and (if authorized session is valid) a live read-only enrichment check pass without
  modifying user archives except additive sidecars when explicitly run.
- Repository knowledge updated (QUIZ-IMPLEMENTATION, DECISIONS, TESTING, KNOWN-ISSUES,
  TASK-STATE, AiCompanyV5 report) and changes committed/pushed per Phase 9.

Baseline (2026-12-21, before edits, commit `1647abc`): CLI `python -m unittest discover -s
tests/cli -t .` -> OK (skipped=2); backend `python -m unittest discover -s tests/backend -t .`
-> `Ran 164 tests ... OK`; frontend `npm test -- --run` -> 11 files / 66 tests passed.

Completion record (2026-12-21):

```
Task: Extract Coursera quiz answers/feedback and integrate into offline platform
Repository: FreemindTrader/coursera-offline-platform (branch main, baseline 1647abc)
Applicable SOP: SOP-000, SOP-004, SOP-005 v2.0, SOP-010, CB-STD-001/002
Files changed:
  new  src/dl_coursera/quiz_feedback.py
  mod  src/dl_coursera/Crawler.py
  mod  src/dl_coursera/DLTaskGatherer.py
  mod  src/dl_coursera_run.py                      (--enrich-quiz-feedback)
  mod  src/backend/app/models.py                   (QuizFeedbackSnapshot, QuizFeedbackQuestion + comment)
  mod  src/backend/app/services/quizzes.py         (sidecar import, snapshot history, official grading, option feedback)
  mod  src/backend/app/schemas.py                  (QuizOfficialFeedbackOut, QuizOptionFeedbackOut, review fields)
  mod  src/backend/app/api/routes_quizzes.py       (official feedback + option feedback output)
  mod  src/frontend/src/api.ts                     (feedback/review types)
  mod  src/frontend/src/components/QuizView.tsx    (verified/partial UX, verified answers, option feedback, retake/history)
  mod  src/frontend/src/components/QuizView.test.tsx
  new  tests/backend/test_quiz_feedback.py         (5 tests)
  new  tests/cli/test_quiz_feedback.py             (20 tests)
  mod  docs/engineering/{QUIZ-IMPLEMENTATION,DECISIONS,TESTING,KNOWN-ISSUES,TASK-STATE}.md
Build status: frontend `npm run build` (`tsc --noEmit && vite build`) exit 0
  (dist/assets/index-BzH0eAFf.js); python `compileall` on changed source exit 0;
  `git diff --check` exit 0 (only Git LF/CRLF warnings). Backend is interpreted Python; no
  separate compile build.
Tests executed:
  backend  `python -m unittest discover -s tests/backend -t .` -> Ran 169 tests in 10.224s, OK
  CLI      `python -m unittest discover -s tests/cli -t .`     -> Ran 132 tests in 21.122s, OK (skipped=2)
  frontend `npm test -- --run`                                 -> 11 files, 71 tests passed
  targeted `tests.cli.test_quiz_feedback` -> 20 tests OK;
           `tests.backend.test_quiz_feedback tests.backend.test_quizzes` -> 18 tests OK;
           `tests.backend.test_quiz_feedback` -> 5 tests OK
Tests passed: all executed tests passed; 2 pre-existing cookie-gated CLI tests skipped.
Tests failed: none.
Integration verification: PASS (local, not deployed)
  - Live read-only fetch_quiz_feedback matched captured official responses for 5eDC5,
    U6cQr, mtrWw (two controlled practice attempts were submitted on the owner's authorized
    account during the earlier investigation session; none during final verification).
  - Temp-copy enrichment of real IBM RAG and Google Data Analytics quizzes:
    enriched=1/errors=0 each; IBM 4 verified of 5; Google 4 of 4 incl. checkbox option
    truth; original archives untouched; only additive sidecars + cache report written.
  - Temp DB import/API: 2 quizzes/9 questions/0 errors; IBM coursera-partial (no overall
    score, 4 verified + 1 unknown); Google coursera-verified; submit all-correct ->
    Google 4.0/4.0, IBM graded=false score=null; retakes kept history.
  - Built-UI Playwright check (local uvicorn + built dist, non-local requests aborted):
    external=[], errors=[]; Google verified flow 4/4 -> retake wrong 3/4 with verified
    correct answer, history retained; IBM partial flow 4 correct + 1 unavailable, no overall
    score, checkbox option feedback shown; history persisted across reload.
Regression verification: existing CLI/backend/frontend suites pass; legacy
  GET /api/quizzes/lesson and ungraded/local grading behavior unchanged; new API fields
  default to null/false/empty. No existing quiz tables altered columns; new tables via
  create_all.
Known limitations: single-choice INCORRECT exposes no correct option (stays unknown);
  numeric/regex/plain/rich text/code/blanks expose no keys; feedback captured only for
  submitted attempts at crawl/enrichment time; offline retakes do not submit to Coursera;
  partial quizzes show no overall score; enrichment is standalone CLI (not wired into
  --sync-missing or downloads UI/API); matching relies on part order/ids and option counts
  (mismatch -> unknown); production archives were not enriched and NAS was not redeployed;
  per-option feedback for unverified questions is not shown as new-answer grading.
Knowledge updated: docs/engineering/{QUIZ-IMPLEMENTATION,DECISIONS,TESTING,KNOWN-ISSUES,
  TASK-STATE}.md; AiCompanyV5 report
  SOP/CodeBuddy/Reports/2026-12-21-Coursera-Quiz-Official-Feedback.md (+ index entry).
Commit: af9cb6a — feat(quiz): capture official Coursera feedback and integrate offline quiz
  verification (18 files; pushed to origin/main on 2026-12-21).
Final status: INTEGRATION VERIFIED (local); not deployed to the NAS; no production archive
  was modified.
```

## 2026-12-21 — DGNAS deployment and all-course quiz feedback enrichment (completed; supersedes local-only status above)

Authorized owner follow-up: push the implementation, deploy to DGNAS, traverse all 52
downloaded archives and apply the same official-feedback enrichment. Status:
`INTEGRATION VERIFIED` (local + DGNAS production).

Commits pushed to `origin/main`:
- `7f7418a` fix(quiz): resolve feedback sidecars by crawl hierarchy. Enrichment now maps
  course → module → lesson → item by crawl index with `NN@slug[:40]` names instead of a
  course-wide first slug match. Cause: repeated slugs (`case-study-quiz`,
  `quiz-questions` in IBM's Spec) made 574 quiz items collapse to 541 sidecars in the
  first production run; the bad sidecars/reports were removed (541 + 52) before rerunning.
- `e0d568b` fix(quiz): match embedded feedback part ids and remap on HTML changes.
  Matches real `autoGradableElementId~…!~SUBMITTER_VIEW_EVALUATION!~<id>` partIds to
  local `autoGradableResponseId~<id>` when unique, aligns position fallback to 1-based
  local positions (`part_position + 1`), expires stale `quiz.questions` after HTML
  rebuilds and rebuilds feedback mappings when local HTML changes; recovered 27 verified
  answers lost behind Overview questions and fixed mapping for changed quiz HTML.
- `ffdc45c` fix(quiz): keep option truth without a true option unknown (all-false
  checkbox option truth now stays `unknown`, empty keys); the single affected NAS course
  was re-enriched.

Tests (local, after all fixes): CLI `Ran 135 tests ... OK (skipped=2)`; backend
`Ran 170 tests ... OK`; frontend 11 files / 71 tests passed and `npm run build` exit 0
(frontend unchanged since that run); `compileall` and `git diff --check` clean.
New regressions: duplicate quiz slugs across lessons, truncated-slug collision within one
lesson, embedded partId + Overview remap, zero-key option truth.

DGNAS production (`/volume1/docker/00-Docker/coursera-offline`):
- Backups before work: DB `appdata/backups/platform-20261221-133935.db`, old source
  archive, `src.prev-7f7418a`, `src.prev-e0d568b`, `src.prev-ffdc45c`; final image
  `sha256:45fa9fb716b016223399290ba35482f3cc79b7c5ddb469cd48ae83dd52091a66`; container
  healthy; `/api/health` version 1.2.0, courses 150, lessons 9345; SPA `/assets/index-BzH0eAFf.js`.
- Enrichment: `ALL_DONE seconds=932 courses=52 failed=0`, exit 0; 52 reports and 574
  sidecars; totals `quizzes_found=574, enriched=60, skipped_verified=0, no_submission=514,
  unavailable=0, missing_html=0, errors=0, verified_questions=58, unknown_questions=463`
  (graded 60, no_submission 514); 574/574 report items map to unique sidecars, 0
  duplicate/unreferenced/mismatched item_ids; IBM Spec duplicate slugs each own sidecar.
- Rescan: `{"courses":150,"modules":726,"lessons":9345,"resources":13573,"quizzes":506,
  "quiz_questions":2894,"skipped":[],"errors":[]}`; DB unchanged for progress/attempts:
  quiz_attempts 1, lesson_progress 49, course_state 7. New tables: snapshots 506 (49
  graded, 457 no_submission; one `is_current` each), feedback questions 456 (54 verified,
  402 unknown); quizzes: 1 `coursera-verified`, 22 `coursera-partial`, 483 `ungraded`.
- Live API: quiz 3 (lesson 161) `coursera-verified`, official outcome 3.25/4, 4/4
  verified; quiz 93 (lesson 32660) `coursera-partial`, 2 verified with warning; quiz 218
  (lesson 32944) `coursera-partial`, 1 verified; quiz question payloads include no
  `correct_options`.
- Known gap: 68 of 574 sidecars (57 `no_submission`, 11 graded with 4 verified questions)
  belong to 68 quiz lessons the pre-existing importer classifies as readings because
  legacy duplicate numbered item directories (`05@agents-vs-chatbots-fundamentals` vs
  `05@the-openai-agent-ecosystem-in-action`, etc.) are paired by numeric prefix only.
  Those sidecars remain on disk; fixing the pairing needs an importer/lesson migration
  reviewed against lesson progress. 54 of the 58 verified sidecar questions are in DB.
- Scratch rollback artifacts and helper scripts remain under `deploy-20261221/` and
  `src.prev-*`; `appdata/probe_*.py`, `agg_quiz_feedback.py`, diagnostics left for audit.

Final status: `INTEGRATION VERIFIED` (local tests + DGNAS live deployment, enrichment,
rescan and API); remaining importer duplicate-directory gap documented above.

```text
Task: Diagnose, fix and test the Coursera Offline Platform desktop reconnect failure
  ("Stored session exists but is not valid"; "Reconnect to Coursera" -> "Could not load
  this content" / "Playwright is not installed: No module named 'playwright'")
Repository: FreemindTrader/coursera-offline-platform
Branch: t3/e95f264c (isolated T3 worktree; base f4da31a)
Commit: 3b15fcc5f38c70938623adc9e83b6e4b481313aa (fix; pushed to origin/main 2026-12-30);
  DGNAS deployed and verified; follow-up docs commit on top records the delivery
Applicable SOP: SOP-000, SOP-002 v2.0, SOP-003 v2.0, SOP-005 v2.0, SOP-401 v2.0, SOP-402 v2.1, CB-STD-001
Files changed: src/backend/app/services/auth_manager.py (sys import, _playwright_missing_message,
  _launch_persistent_context with Edge then bundled-Chromium fallback and actionable launch
  error, used by _run_login and sync_session_from_profile); src/backend/requirements-desktop.txt
  (new: -r requirements.txt + playwright>=1.49); pyproject.toml (optional extra desktop);
  scripts/deployment/Start-OfflineCoursera.ps1 (Playwright preflight, requirements-desktop
  guidance); src/frontend/src/components/ui.tsx (optional ErrorPanel title); LoginPage.tsx
  (title "Could not sign in to Coursera"); tests/backend/test_auth.py (3 new login-flow tests);
  src/frontend/src/pages/LoginPage.test.tsx (new); docs/deployment/setup.md; README.md;
  CONTRIBUTING.md; docs/development/platform-known-issues.md; docs/engineering/{KNOWN-ISSUES,
  DECISIONS,TESTING,TASK-STATE}.md
Root cause (CONFIRMED): playwright was absent from src/backend/requirements.txt, pyproject.toml
  and every desktop install manifest; the launcher checked only fastapi/uvicorn, and the login
  thread surfaced the missing module inside a generic ErrorPanel titled "Could not load this
  content". Docker intentionally omits Playwright and keeps the base requirements unchanged.
Build status: frontend `npm run build` (tsc --noEmit && vite build) exit 0; compileall exit 0;
  git diff --check exit 0; PowerShell launcher preflight exercised in a clean venv
Tests executed: backend `python -m unittest discover -s tests/backend -t .` ->
  Ran 173 tests in 7.426s, OK (skipped=1); targeted `tests.backend.test_auth` ->
  Ran 20 tests in 0.325s, OK; frontend `npm test` -> 12 files, 73 tests passed;
  clean Python 3.12 venv: base requirements only -> launcher exit 1 with actionable message;
  after requirements-desktop.txt -> import check OK (playwright 1.66.1); headless Edge and
  headful Edge smoke pages launched (`SMOKE_OK`); missing-browser error path asserted
Tests passed: all executed
Tests failed: none
Integration verification: PASS (clean-venv dependency install + real Edge browser launch
  against a data: smoke page; launcher preflight). Interactive Coursera sign-in/MFA in the GUI
  NOT TESTED - no real credentials, cookies or stored sessions were accessed.
Regression verification: PASS - existing backend and frontend suites pass; ErrorPanel default
  title preserved for other callers; Docker base requirements and auth flow unchanged (MFA and
  normal login preserved; only missing-dependency errors were made actionable)
Known limitations: real-account login/MFA not exercised; existing desktop installations need
  one-time recovery command; fresh Microsoft Edge or bundled Chromium is required; the
  current user's 00-Ian-AI interpreter already had Playwright 1.66.0 and Edge is installed, so
  the defect reproduces on runtimes lacking the package, not on that interpreter.
Knowledge updated: docs/engineering/{KNOWN-ISSUES,DECISIONS,TESTING,TASK-STATE}.md;
  docs/deployment/setup.md; docs/development/platform-known-issues.md; README.md; CONTRIBUTING.md
Final status: PRODUCTION VERIFIED (local tests + clean-venv browser launch + pushed to
  origin/main + DGNAS deployment healthy and serving the new SPA bundle).
```

SOP-401 note: `RESULT` — reconnect failure root cause confirmed and fixed; desktop requirements
manifest, launcher preflight, actionable backend/browser errors and login error title added;
backend 173 tests OK (skipped=1), frontend 73 tests OK, clean-venv Edge launch verified.
`REMAINING` — a real-account Coursera sign-in/MFA was not exercised (no credentials/sessions
accessed); existing installations need the one-time pip install. `NEXT` — user runs the
recovery command above in the 00-Ian-AI env, restarts the launcher and clicks Reconnect.
`APPROVAL` — none required: the owner's standing directive of 2026-12-30 (AiCompanyV5
ADR-0057 / SOP-027) authorizes commit, push to FreemindTrader GitHub and DGNAS deployment for
verified Coursera Offline Platform bug fixes.

## 2026-12-30 — Delivery: commit, push and DGNAS deployment (owner directive, ADR-0057)

Owner directive: for bug fixes in this project, once the fix is verified, commit it, push to
FreemindTrader GitHub and deploy to DGNAS for owner acceptance testing. Recorded in AiCompanyV5
`ADR/ADR-0057.md` and `SOP/CodeBuddy/SOP-027-Coursera-Bugfix-Delivery.md`.

- **Commit/push:** `3b15fcc5f38c70938623adc9e83b6e4b481313aa` on `main` (fast-forward from
  `f4da31a`), pushed to `https://github.com/FreemindTrader/coursera-offline-platform.git`;
  remote `origin/main` verified equal to `3b15fcc`.
- **DGNAS backup:** `appdata/backups/platform-20261230-144949.db` (sqlite3 `.backup`,
  `integrity_check=ok`, row counts equal to production) and
  `appdata/backups/src-pre-3b15fcc-20261230-144949.tar.gz`.
- **DGNAS source swap:** tarball from `git archive HEAD` extracted to `src.new-3b15fcc`, old
  `src` moved to `src.prev-ffdc45c-20261230`, new tree moved to `src`; sanity checks passed
  (`auth_manager.py`, `requirements-desktop.txt`, `LoginPage.tsx` title, launcher preflight).
- **DGNAS rebuild:** `docker compose -f docker/docker-compose.yml up -d --build` exit 0
  (`deploy-20261230/build.log`); new image
  `sha256:1054e7b403d9af463013e6004092970ad8f1a4a3f0614635d244e0c754a73a63`.
- **DGNAS verification:** container `Up (healthy)`; `/api/health` →
  `{"status":"ok","version":"1.2.0","database":true,"library_root":"/data/library",
  "library_root_exists":true,"courses":154,"lessons":9543}`; served SPA references
  `assets/index-CcTXy3Vm.js` (HTTP 200) and that bundle contains
  "Could not sign in to Coursera"; DB counts unchanged (courses 154, modules 747, lessons
  9543, quizzes 506, quiz_questions 2894, quiz_attempts 3, lesson_progress 59,
  course_state 7); logs show clean startup; all other DGNAS containers untouched.
- **Rollback:** restore `src.prev-ffdc45c-20261230` (rename current `src` aside, rename prev
  to `src`) and rebuild; restore the DB backup if data changed.
- **Not verified:** interactive Coursera sign-in/MFA with a real account (owner acceptance
  step); the desktop fix still needs the one-time recovery command in the launcher's Python
  environment (see `docs/deployment/setup.md`).

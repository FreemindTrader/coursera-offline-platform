# Incremental resource synchronization — implementation and production repair

Delivered slice (2026-12-19, branch `main`): an idempotent **Sync Missing Course
Resources** operation. It refreshes a downloaded course's resource inventory and
fetches only files that are absent locally, so a course downloaded before
quiz/notebook support can acquire the new resources without re-downloading media.

Primary validation case: `ibm-rag-and-agentic-ai` (IBM RAG and Agentic AI
Professional Certificate) on DGNAS / `10.86.12.88`.

Status: `INTEGRATION VERIFIED` — all automated suites passed locally and the
corrected image was deployed, synced and verified live on DGNAS.

## Root cause

The course archive was downloaded on 2026-12-11 with
`.cache/options.json = {"quiz": false, "download_reading_audio": true}`. Quiz
items of types `staffGraded` / `ungradedAssignment` were therefore recorded in
`skippedItems` with reason `quiz was not crawled or downloaded (use --quiz)`
and never fetched. The archive contained 110 videos, 110 subtitles, 110 reading
HTML files and **0** quiz pages and **0** `.ipynb`/ZIP supplements.

Quiz parsing, quiz UI, notebook extraction and JupyterLab launching were
already deployed to DGNAS on 2026-12-18 (image `sha256:77170a5e…`); they were
not the defect. The missing piece was resource-level completeness for a course
that had already been marked downloaded.

## Design and components

- `dl_coursera_run.py --sync-missing` — implies `--quiz`, forces a fresh crawl
  on every run, filters URL tasks with `_missing_dl_tasks()` (absent or empty
  target only), and writes `.cache/resource-sync.json` with the counts. Queries
  generated HTML resources (quizzes/readings) are counted separately from
  URL-backed tasks.
- `dl_coursera_run._refresh_cache()` — a sync always invalidates the crawl
  cache, because resources may have appeared since the original download.
  Previous `crawl.pkl`/`crawl.json` are renamed to `.prev` rather than deleted
  and are restored automatically if the crawl raises (for example expired
  cookies). This prevents loss of the only local inventory.
- `dl_coursera/DLTaskGatherer.py` — records `file_task_count` and
  `created_file_count` so sync reports include generated HTML files.
- `offline_platform/backend/app/schemas.py` — `DownloadOptions.sync_missing`.
- `offline_platform/backend/app/services/downloads.py` — a sync job adds both
  `--quiz` and `--sync-missing` to the existing CLI command.
- `offline_platform/backend/app/api/routes_downloads.py` —
  `POST /api/downloads/sync-missing` reuses the `DownloadJob` lifecycle
  (queue/progress/logs/import/resume), the device-auth guard and the existing
  API compatibility for Android and iOS. No schema migration was required.
- `offline_platform/frontend/src/api.ts` and `pages/CoursePage.tsx` —
  "Sync missing resources" action on a downloaded course, invalidating the
  downloads query so the existing Active Downloads polling shows progress.

## Resource completeness rules

1. Compare the freshly crawled inventory against **individual files**, not the
   course-level completion flag or the crawl cache age.
2. A non-empty existing file is never re-downloaded; an absent or zero-byte
   file is a missing resource.
3. Generated HTML (quiz/reading) and URL-backed assets (video/subtitle/audio/
   image) are counted separately and both appear in the sync report.
4. Unsupported, locked and source-restricted items are reported, never
   fabricated. Notebook support only covers `.ipynb` inside downloaded ZIP
   supplements; workspace-only labs remain "not downloaded".
5. A repeated sync must report zero missing resources and create no duplicate
   files or database rows.

## Local verification (2026-12-19)

- `python -m unittest discover -s test -t .` → `Ran 108 tests`, `OK (skipped=2)`.
- Backend `python -m unittest discover -s tests -t .` → `Ran 160 tests`, `OK`.
- Frontend `npm test` → 10 files / 60 tests passed; `npm run build` → exit 0.
- CLI `--sync-missing` on `C:/Coursera/Archive/ibm-rag-and-agentic-ai`: first
  effective run downloaded 11 quiz pages; repeat run reported
  `0 missing, 0 downloaded, 489 skipped existing, 0 failed`.
- All 11 downloaded quiz pages parsed with `services.quizzes.parse_quiz_html`:
  11 parsed, 59 questions, 0 warnings.

## Production deployment and live verification (2026-12-19)

- Source synced to `/volume1/docker/00-Docker/coursera-offline/src` with
  SHA-256 parity on every changed file.
- Rebuild: `docker compose -f offline_platform/docker/docker-compose.yml up -d
  --build` → exit 0. Image changed from `sha256:77170a5eb787…` to
  `sha256:555bf558d93d573ed053a5f11965c28dc8944a25cd34ee341eab47901d450985`.
- Pre-deployment database backup:
  `/data/app/backups/platform-20261219-081003.db`, `integrity_check=ok`,
  116 courses / 6,965 lessons / 39 lesson_progress / 6 course_state / 8,670 resources.
- Production sync: `11 missing, 11 downloaded, 478 skipped existing, 0 failed`.
- `POST /api/library/rescan` → `courses=120, modules=547, lessons=7012,
  resources=8651, quizzes=39, quiz_questions=192, errors=[]`.
- Course 24 "Fundamentals of Building AI Agents" has 11 quiz lessons. Example
  `GET /api/quizzes/lesson/1506` → 3 questions, `grading_mode=ungraded`, with the
  honest warning that no official answer key is present in downloaded files.
- Live browser (Playwright Chromium, 1440×1000): ungraded banner, question
  prompts and answer options rendered in original module order; zero page
  errors. Notebook regression on course 15 lesson 1150: `environment=ready`,
  `AIF360-tutorial.ipynb`, `missing=[]`, Launch Lab button visible.
- Regression: video Range request → HTTP 206 / 1,024 bytes; subtitle → HTTP 200;
  `lesson_progress` 39 and `course_state` 6 unchanged after deploy and rescan.

## Limitations

- For `ibm-rag-and-agentic-ai` the source inventory contains **no** `.ipynb`
  and no ZIP supplement with notebooks, so no notebooks could be downloaded.
  Notebook rendering/launching works on courses that do ship notebook ZIPs
  (verified on course 15, `AIF360-tutorial.ipynb`).
- Of the assessment items in this certificate, 81 are locked for this account
  or unsupported by the downloader (`ungradedLti`, `ungradedWidget`, `coach`,
  `gradedLti`, locked `staffGraded`/`ungradedAssignment`). They are reported in
  `skippedItems` and were not fabricated.
- Downloaded quizzes never contain official answer keys, thresholds or
  feedback; the UI correctly runs them as ungraded self-review.
- A sync needs a valid authorized Coursera cookie; the platform validates it
  before starting the job.

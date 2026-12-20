# Incremental resource synchronization — implementation and production repair

Delivered slice (2026-12-19, branch `main`): an idempotent **Sync Missing Course
Resources** operation. It refreshes a downloaded course's resource inventory and
fetches only files that are absent locally, so a course downloaded before
quiz/notebook support can acquire the new resources without re-downloading media.

Primary validation case: `ibm-rag-and-agentic-ai` (IBM RAG and Agentic AI
Professional Certificate) on DGNAS / `10.86.12.88`.

Status: `INTEGRATION VERIFIED` — all automated suites passed locally and the
corrected image was deployed, synced and verified live on DGNAS. The later
authorized-LTI-notebook repair is included below; its production image was
`sha256:ac7fa7803a7b076f7d0b83e10016083ffb42288456a9e6babda458edf397760e`.

## Root cause

The course archive was downloaded on 2026-12-11 with
`.cache/options.json = {"quiz": false, "download_reading_audio": true}`. Quiz
items of types `staffGraded` / `ungradedAssignment` were therefore recorded in
`skippedItems` with reason `quiz was not crawled or downloaded (use --quiz)`
and never fetched. The archive contained 110 videos, 110 subtitles, 110 reading
HTML files and **0** quiz pages and **0** `.ipynb`/ZIP supplements. Those counts
describe the 2026-12-11 starting archive; seven authorized LTI notebook ZIPs were
added by the follow-up repair recorded below.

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
- `dl_coursera/lti_notebooks.py` — after ordinary downloads, `--sync-missing`
  resolves the authenticated user id and queries
  `onDemandLtiDescriptions.v1/{uid}~{course_id}~{item_id}` for `ungradedLti`
  items. Only `.ipynb` URLs returned by that authorized endpoint are fetched;
  each notebook is validated as nbformat-style JSON and stored as a per-item
  ZIP supplement under its owning lesson directory so the existing lab
  extractor and importer index it without new database logic. Results are
  written to `.cache/lti-notebooks.json` and embedded in
  `.cache/resource-sync.json` as `lti_notebooks`.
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
   fabricated. Notebook support covers `.ipynb` inside downloaded ZIP
   supplements and authorized LTI lab notebook URLs returned by Coursera;
   other workspace-only labs remain "not downloaded".
5. A repeated sync must report zero missing resources and create no duplicate
   files or database rows.

## Local verification (2026-12-19)

- `python -m unittest discover -s test -t .` → `Ran 109 tests`, `OK (skipped=2)`
  after the LTI test was added.
- Backend `.venv-whisperx/Scripts/python.exe -m unittest discover -s tests -t .`
  (from `offline_platform/backend`, with `requirements.txt` installed into the
  workspace venv) → `Ran 160 tests`, `OK`.
- Frontend `npm test` → 10 files / 60 tests passed; `npm run build` → exit 0.
- CLI `--sync-missing` on `C:/Coursera/Archive/ibm-rag-and-agentic-ai`: first
  effective run downloaded 11 quiz pages; repeat run reported
  `0 missing, 0 downloaded, 489 skipped existing, 0 failed`.
- All 11 downloaded quiz pages parsed with `services.quizzes.parse_quiz_html`:
  11 parsed, 59 questions, 0 warnings.
- LTI notebook sync: first local run `available=7, downloaded=7, skipped=0,
  unavailable=58`; repeat run `available=7, downloaded=0, skipped=7,
  unavailable=58`, proving idempotence. The local archive contains seven
  `lti-*.ipynb.zip` supplements, and an isolated import reported
  `notebook_resources=7`, `notebook_lessons=7`, `quiz_lessons=18`.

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

### Authorized LTI notebook repair (same day follow-up)

The earlier statement that this certificate had no notebooks was wrong. The
user supplied two authorized LTI lab URLs and the corresponding Skills Network
`.ipynb` links, proving that notebooks existed behind authorized LTI
descriptions even though the course-material inventory showed none.

- Rebuild image:
  `sha256:ac7fa7803a7b076f7d0b83e10016083ffb42288456a9e6babda458edf397760e`.
- Production sync: `SYNC_EXIT=0`, report `created_files=7`, `missing=7`,
  `downloaded=7`, `failed=0`, with `lti_notebooks.available=7`,
  `downloaded=7`, `skipped=0`, `unavailable=58`.
- Fetched notebooks: `qwJb4` In-Context Learning and Prompt Templates;
  `3Ev8z` Build Smarter AI Apps – Empower LLMs with LangChain; `IGRTX`
  Hello World; `1zJeW` LLM-Powered Data Science; `fnPFl` Interactive
  Tool-Calling Agent; `HTXhz` Tool-Calling; `W5qms` Chat With Your DataFrame
  Using LangChain.
- Rescan after LTI sync: `courses=120, modules=547, lessons=7019,
  resources=9015, quizzes=46, quiz_questions=233, skipped=[], errors=[]`.
- API: course 19 showed `quizzes=7, notebooks=2`; course 24 showed
  `quizzes=11, notebooks=5`. Lesson `38480` returned
  `In-Context Learning and Prompt Templates-v3-GenAIcourse.ipynb` with
  `missing=[]` and `environment=ready`.
- Browser check: notebook name visible, one Launch Lab button, `PAGE_ERRORS []`.
  Screenshot: `C:/Users/tonyfreemind.SERVER2025/CodeBuddy/20261210073835-dppeqcaj/evidence-lti-notebook-production.png`.

## Limitations

- The original course-material inventory still contains no `.ipynb` or ZIP
  supplement references. The seven notebooks now present were obtained only
  from authorized LTI descriptions; 58 LTI items returned HTTP 403 and were
  counted unavailable. Other workspace-only labs without an authorized
  notebook URL remain "not downloaded".
- Remaining assessment items that are locked for this account or unsupported by
  the downloader (`ungradedWidget`, `coach`, `gradedLti`, locked
  `staffGraded`/`ungradedAssignment`, and LTI items without an accessible
  notebook) are reported in `skippedItems` and were not fabricated.
- Notebook cells that require runtime internet still fail offline by design;
  the verified check was notebook visibility, indexing, environment readiness
  and launch-button availability, not full execution of every lab cell.
- No new database backup was observed before the LTI-only rebuild; the earlier
  `/data/app/backups/platform-20261219-081003.db` (`integrity_check=ok`)
  remains the recorded pre-deployment backup from the first rebuild.
- Downloaded quizzes never contain official answer keys, thresholds or
  feedback; the UI correctly runs them as ungraded self-review.
- A sync needs a valid authorized Coursera cookie; the platform validates it
  before starting the job.

## All-archive repair (2026-12-20)

After the IBM RAG repair the user asked for **all** other archived courses to
have their quizzes and labs downloaded as well. An audit over the 48 archive
collections in `/volume1/docker/00-Docker/coursera-offline/library/Archive`
found that most had been crawled with `quiz=false`, so their `skippedItems`
listed `staffGraded`/`ungradedAssignment` quizzes with reason
`quiz was not crawled or downloaded (use --quiz)`. Each affected archive was
synced with `POST /api/downloads/sync-missing` using its authorized Coursera URL
(`https://www.coursera.org/learn/<slug>` or `/specializations/<slug>`), which
adds `--quiz --sync-missing`, refreshes the crawl cache safely (`.prev` backup),
downloads only absent resources, resolves authorized LTI notebooks and their
data assets, imports the library and records `.cache/resource-sync.json`.

Code changes shipped for this repair:

- `offline_platform/backend/app/services/importer.py` — `_fallback_lesson_type()`;
  a declared `quiz` lesson is only kept as `quiz` when a reading
  `.html`/`.htm` resource exists. On re-import of a `quiz` lesson with
  resources but no parsed `Quiz`, the lesson type falls back to the real media
  kind. Lessons with no files stay `quiz`/unavailable.
- `offline_platform/backend/app/services/labs.py` — `_referenced_files()` only
  counts filenames near file-access calls, maps `http(s)` URLs to basenames,
  and excludes files the notebook writes itself (write/append/exclusive
  `open(...)`, even when read back). Real missing inputs are still reported.
- `offline_platform/frontend/src/components/LessonView.tsx` — notebook-only
  lessons no longer render `<UnavailableMedia>`; Launch Lab is the content.
- `dl_coursera/lti_notebooks.py` — `_data_assets()` downloads public
  `.csv/.tsv/.json/.txt` data URLs referenced in notebook cells into the
  notebook ZIP by basename (max 20 MB each, atomic `.part` write); existing
  notebook bytes are reused and only missing assets are fetched. The report
  includes `assets_downloaded`, `asset_failures` and per-item `assets`.
- `dl_coursera_run.py` — `_report_download_failures()` accepts dict/tuple/
  object/string failure entries and non-string tracebacks;
  `_announce_newer_version()` wraps the PyPI version check in a non-fatal
  try/except (`get_latest_app_version()` has a 10 s timeout).
- `offline_platform/backend/app/services/downloads.py` — fixed
  `_cancelled.get(job_id)` on a `set` (changed to `job_id in _cancelled`),
  which had killed the job-status thread and left exit-code-1 jobs stuck
  `running`; `_update()` retries transient SQLite `OperationalError` up to 5
  times. `database.py` SQLite timeout raised 20 s → 60 s.

Deployment sequence on DGNAS (image hashes from `docker inspect`):

1. `sha256:3cc60bfbcc9b58c56e24cd3bbf057fd8c5cef9bdcf7ce93a8466b93c1ac1d623`
   — importer, labs, LessonView fixes.
2. `sha256:4ec74f67fac3627757a93eb595f3367e77a447368e7e6dac746a4c4a73e13dc8`
   — download-failure-report fix.
3. `sha256:de5910af088760d48e7d5f2e6101503cfaaa89eceeaf5244836076d7f886581c`
   — all-archive repair, labs write-mode filter, version-check guard, `_update`
   retry, DB timeout 60 s.
4. `sha256:cf55272a1b812a1b8ca09db1509dabd035cd7d3ebc8697e0f081a7d7d31e854d`
   — exclude notebook-written outputs from missing inputs.
5. `sha256:dc33b4f1168d4fb73ffc216de9d51b999bde8763c30950221bf012fe5302cdf5`
   — `_cancelled` set-membership fix and regression test.

Database backups taken before rebuilds: `/data/app/backups/platform-20261220-083235.db`
and `/data/app/backups/platform-20261220-101126.db`, both `integrity ok`.

### Final verification (2026-12-20)

- The first sync of `chatgpt-free-ai-tools-to-excel` and
  `chatgpt-gpt-zapier-excel-at-automation` (jobs 81/82, run concurrently at
  01:05 UTC) left 4 quiz lessons withheld: `applying-prompt-patterns-i`
  (course 69 lesson 3782) and `applying-the-persona-pattern`,
  `creating-prompts-with-new-information`, `applying-few-shot-examples-concepts`
  (course 72 lessons 3840/3846/3866). The crawl log shows transient
  `QueryState` HTTP 400 / JSON errors; a failed quiz task leaves the quiz item
  with empty `items`, so the first sync report showed `failed=0` and never
  re-emitted the quiz files.
- Both collections were re-synced sequentially (jobs 126/127, same options).
  Re-running `--sync-missing` invalidates the cache and re-crawls: all 5
  `prompt-engineering` quizzes reached `[Done.]` with 0 HTTP 400 errors, and
  the reports are `missing=16, downloaded=16, failed=0` (job 126, 2 generated
  files) and `missing=15, downloaded=15, failed=0` (job 127, 7 generated
  files). The 4 quizzes now have real reading HTML and parsed quizzes (2, 3,
  2, 2 questions).
- Final rescan: `courses=150, modules=726, lessons=9345, resources=12999,
  quizzes=506, quiz_questions=2894, skipped=[], errors=[]`.
- All-course API verification (150 courses): `quiz_lessons=506, quiz_ok=506,
  quiz_failures=0, quiz_withheld=0`, 2,894 questions total;
  `notebook_lessons=27, notebook_ok=27, notebook_failures=0`, every notebook
  `environment=ready`; the only missing notebook input is lesson 1197
  `aavail-streams.csv` (genuine Coursera ZIP gap, above).
- Archive audit: 48 archives have `.cache/crawl.json`; 0 `--quiz`-skipped
  items remain. The 1,988 remaining `skippedItems` are locked or unsupported
  types: `ungradedAssignment` 640, `ungradedWidget` 374, `staffGraded` 359,
  `ungradedLab` 196, `ungradedLti` 165, `coach` 140, `discussionPrompt` 62,
  `peer` 30, `gradedProgramming` 9, `phasedPeer` 9, `supplement` 3,
  `gradedLti` 1.
- Automated suites (local): CLI `python -m unittest discover -s test -t .` →
  `Ran 112 tests, OK (skipped=2)`; backend `python -m unittest discover -s tests
  -t .` (workspace `.venv-whisperx`) → `Ran 164 tests, OK`; frontend `npm test`
  → 10 files / 60 tests passed; `npm run build` exit 0.
- Production source parity: all 13 changed runtime/backend/frontend files
  match SHA-256 on DGNAS; only `test/test_resource_sync.py` differs (root-owned
  older copy on the NAS; tests are not executed there and the deployed image
  contains the current code).

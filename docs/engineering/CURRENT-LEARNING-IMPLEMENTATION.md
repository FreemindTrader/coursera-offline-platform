# Current Learning and Available to Download — implementation record

Date: 2026-12-18
Repository: platform source under `src/` inside `FreemindTrader/coursera-offline-platform`
Branch: `main`
Starting commit: `193b4ee` (`feat: parse, store and play offline Coursera quizzes`)
Implementation commit: `4cb13d0` (`feat: add Current Learning and Available to Download dashboard`)
Completion state: `INTEGRATION VERIFIED` — local suites and build passed
(`TEST VERIFIED`), and the slice was deployed to the NAS and verified live on
2026-12-18 (see "NAS deployment and live verification" below). The deployment was
explicitly authorized by the owner for this task per SOP-010.

## Scope delivered

1. **Current Learning** page at `/current-learning` with sidebar entry directly
   above My Courses, Continue Learning and Learning History sections.
2. **Available to Download** section at the top of My Courses, with server-reported
   download status, download management in Enrolled Courses, and downloaded
   courses in Downloaded Courses.
3. **Collapsible Specializations & Certificates** in My Courses, default
   collapsed, preference persisted in localStorage.

## Learning state model and persistence

No new database or duplicate status system was introduced. The existing
canonical `courses` row (stable Coursera slug) and one-to-one `course_state` row
were extended in place:

- `courses.provider VARCHAR(300)` — partner/university persisted when Coursera
  enrollment discovery returns it.
- `course_state.learning_status VARCHAR(24)` default `not_started`, plus
  `started_at`, `last_studied_at`, `paused_at`.

`database._migrate_schema()` adds missing columns with `ALTER TABLE` on existing
SQLite databases. When `learning_status` is added to an older database, rows with
existing lesson activity (`last_lesson_id` or `last_accessed` set) are backfilled
to `in_progress` with timestamps derived from `last_accessed`; no existing rows or
progress are deleted.

Logical states (`services/learning.py`):

| State | Meaning | Where shown |
|---|---|---|
| `not_started` | Downloaded/available but no explicit start or learning activity | My Courses only |
| `in_progress` | Explicit start/resume or meaningful lesson activity | Continue Learning + My Courses |
| `paused` | Explicit Pause Learning; progress and resume position preserved | Learning History |
| `completed` | All lessons locally completed (reliable local completion data) | Learning History; Review action |

Transitions:

- `POST /api/learning/courses/{id}/start` creates/keeps the canonical
  `CourseState`, sets `in_progress` (unless already fully completed), records
  `started_at` once and updates `last_studied_at`.
- `POST .../resume` restores `in_progress`, clears `paused_at`, preserves all
  lesson progress and returns the resume target.
- `POST .../pause` sets `paused` and `paused_at`; a completed course remains
  `completed`.
- Lesson activity (`PUT /api/progress/lessons/{id}`, including reading/video
  position/completion and lesson open), quiz submission
  (`routes_quizzes.submit_attempt`) and a successful JupyterLab launch
  (`routes_labs.start_lab`) call `learning.record_activity()` or update
  `last_studied_at`/`last_lesson_id`/`last_accessed`.
- Downloading a course, browsing My Courses, refreshing enrollments and viewing
  specialization cards never write learning activity.
- A completed course stays completed when started, resumed, paused or reviewed;
  reopening a lesson sets it back to `in_progress` (less than all lessons done).
- Download state is independent of learning state.

Resume priority (`_resume_lesson`): last active lesson if incomplete; next
incomplete available lesson after the last active lesson; next incomplete
available lesson after the last completed lesson; first available incomplete
lesson; first available lesson. Saved video/audio positions remain in
`lesson_progress.position_seconds` and are restored by the existing player when
the resume lesson opens. Reading, quiz and notebook routes are unchanged; no
second player was created.

Continue Learning and History are sorted by most recent activity
(`last_studied_at`, falling back to start/pause); each course can appear in only
one section. Progress percentage is `completed_count / lesson_count` from local
`LessonProgress` rows.

## API changes

New router (registered in `main.py`, subject to the existing device-auth guard):

- `GET /api/learning/current` → `{continue_learning: [...], history: [...]}`
- `GET /api/learning/history` → paused/completed list
- `POST /api/learning/courses/{course_id}/start`
- `POST /api/learning/courses/{course_id}/resume`
- `POST /api/learning/courses/{course_id}/pause`

Each `LearningCourseOut` carries canonical `course_id`/`slug`, title, artwork,
provider, collection membership, learning status, progress/completed/lesson
counts, started/last studied/paused timestamps, last accessed lesson and resume
lesson id/title.

Enrollment API (`routes_coursera.enrolled`):

- Adds `download_status` (`not_downloaded`, `downloading`, `partial`, `failed`,
  `downloaded`) to every enrolled course and program member.
- `downloaded` is reported only for slugs present in the local library table;
  active/queued/retrying/importing jobs report `downloading`, failed jobs
  `failed`, cancelled jobs `partial`, and pre-import completed jobs
  `downloading` until the local course exists.
- Persists partner names to `courses.provider` on successful discovery.
- On Coursera error, returns the last successful in-memory enrollment snapshot
  with `authenticated=false` and the actual error instead of erasing the list.
  Without a snapshot it returns an empty list plus the error.

Download API (`routes_downloads` / `services/downloads`):

- `create_job_or_existing()` reuses an active job (`queued`, `running`,
  `importing`, `retrying`) for the same canonical slug/spec.
- The route starts a worker only when a new job was actually created, so a
  duplicate POST cannot spawn a second worker for the same course.
- Failed/cancelled jobs can still be retried; the existing downloader skips
  already-downloaded content.

## My Courses classification and deduplication

`lib/courseStates.ts` uses the stable Coursera slug as canonical identity and
deduplicates enrolled and local lists by slug; duplicate download jobs resolve
to the highest job id.

- **Available to Download (N)**: enrolled from the current discovery result, not
  in the local library, no active/partial/failed download. Downloaded,
  downloading, partial and failed courses are excluded. Count is derived from
  the list, never hardcoded. Empty state "All discovered courses are already
  downloaded." is shown only when the last discovery was authenticated; an
  authentication/refresh failure shows the real error and preserves cached
  courses.
- **Specializations & Certificates (N)**: collapsible button (`aria-expanded`,
  `aria-controls`, keyboard-focusable native button). Default collapsed; state
  is read from and written to localStorage key
  `project-ian:my-courses:specializations-expanded` inside try/catch, so
  corrupted values or unavailable storage fall back to collapsed without
  failing. Toggling only changes local state and does not refetch. Existing
  local program cards and online enrolled program cards are preserved.
- **Enrolled Courses**: enrolled courses with active, preparing, partial or
  failed downloads. Cards show progress, View Progress, Cancel download,
  Resume Download (partial/cancelled job retry) and Retry Download (failed).
- **Downloaded Courses**: every local library course (deduplicated by slug),
  showing its real local progress and Start Learning / Continue Learning /
  Review Course actions. Start Learning calls the learning API before opening
  the resume lesson so the course immediately appears in Current Learning;
  Continue Learning calls the resume API so a paused or in-progress course keeps
  its exact resume position.
- A course already in the local library is never also shown as an available or
  managing enrolled card. Specialization cards are grouping objects allowed to
  reference member courses displayed elsewhere.

The UI updates download progress from the existing job poll and invalidates
courses/programs/enrollment/learning queries when a job enters importing or
completes, so a completed download moves sections without a full page reload.
All mutations invalidate the relevant React Query caches.

## Frontend changes

- `pages/CurrentLearningPage.tsx` (new): page title/description, Continue
  Learning cards (thumbnail, title, provider, status, progress bar/percentage,
  last studied timestamp, last accessed lesson, completed lessons, Resume
  Learning, Pause Learning), Learning History cards (paused/completed badges,
  Resume Learning or Review Course), required empty states and retryable error
  panel.
- `pages/MyCoursesPage.tsx`: reordered sections, Available to Download,
  collapsible Specializations, Enrolled Courses management, Downloaded Courses,
  enrollment sync error banner, learning API mutations, download completion
  refresh.
- `components/DashboardCard.tsx`: new labels/actions (`Not Downloaded`,
  `Download Course`, `View Progress`, `Resume Download`, `Retry Download`,
  Start/Continue Learning hooks), provider and specialization membership
  display, partial state, consistent card dimensions and wrapping.
- `components/AppShell.tsx`: Current Learning nav item added above My Courses,
  keeping My Courses before Active Downloads and existing items after.
- `App.tsx`: `/current-learning` route inside the existing shell (SPA fallback
  already serves the route after refresh).
- `api.ts`: `provider`, `download_status`, learning types and APIs.
- `lib/courseStates.ts`: new classification output (`available`, `managing`,
  `downloaded`) while retaining `cards`/`localOnly` for existing consumers.
- `components/ui.tsx`: dark-theme progress track and empty state.

## Visual verification (executed)

An isolated backend instance (temporary data dir/database, port 8011) imported
the real local archive (`C:\Coursera` → 48 courses / 2488 lessons). Real archive
courses were started, advanced, paused and completed through the API in the
isolated DB to create Continue Learning and Learning History content. Because no
live Coursera enrollment call was made, the enrolled-course list and download
jobs shown in My Courses were a clearly synthetic Playwright route fixture
(`synthetic-*` slugs); Downloaded Courses used the real local archive. This is
visual/layout verification, not a claim of live enrollment integration.

Playwright (Edge, headless) rendered both pages at 1440×900 and 390×844 and
captured:

- `docs/screenshots/web/current-learning.png`
- `docs/screenshots/web/current-learning-mobile.png`
- `docs/screenshots/web/my-courses-learning.png`
- `docs/screenshots/web/my-courses-learning-mobile.png`

Observed results:

- Current Learning: sections `[Continue Learning, Learning History]`, 2 active
  cards + 2 history cards, 3 Resume Learning buttons, 2 Pause Learning actions,
  1 Review Course link; timestamps/lessons/progress readable; no horizontal
  overflow (1440/1440 and 390/390).
- My Courses headings in order: `Available to Download (3)`,
  `Specializations & Certificates (5)`, `Enrolled Courses`,
  `Downloaded Courses`; 3 Download Course buttons, 1 View Progress link, 1
  Resume Download, 1 Retry Download, 44 Start Learning + 2 Continue Learning
  downloaded cards; Specializations `aria-expanded=false` by default with panel
  absent, `true` and panel visible after click, `false` again after second click;
  no horizontal overflow before/after toggle at both viewports.
- Sidebar order: Current Learning, My Courses, Active Downloads, Course Slug DL,
  Settings, Library.

## Automated test evidence

Executed from the repository root with the project Python environment:

- `python -m unittest discover -s tests/backend -t .` → `Ran 159 tests in 8.319s`, `OK`
  (12 new tests in `tests/backend/test_learning.py`, existing 147 pass).

Executed from `src/frontend`:

- `npm test` → 9 files / 59 tests passed. New coverage: 6 Current Learning page
  tests, 12 My Courses page tests, 2 App shell/route/sidebar tests; extended
  `courseStates.test.ts` to 17 tests covering three undownloaded courses, older
  undownloaded enrollment classification, downloaded exclusion, active/partial/
  failed exclusion, server status fallback, slug deduplication, provider/
  specialization membership, and learning-status card labels.
- `npm run build` → `tsc --noEmit && vite build`, exit 0.
- `git diff --check` → exit 0.

Backend tests use synthetic fixtures (`tests/backend/fixtures.py`, `tests/backend/test_learning.py`);
they are not real-archive integration results. Real-archive verification was the
isolated import/visual run and prior archive tests above.

## NAS deployment and live verification (2026-12-18)

Deployed the quiz slice and this slice together to `dgnas` (`10.86.12.88`), source
`/volume1/docker/00-Docker/coursera-offline/src`, HEAD `6a11643` (`4cb13d0` feature
commit plus docs commit). Deployment was explicitly authorized by the owner in this
task (SOP-010). Credentials were read from the owner-designated AiCompanyV5 file and
were never printed or written into this repository or logs.

### Pre-deployment backup and state

- Backup taken before source sync/rebuild via the container's Python `sqlite3`
  online backup API to persistent storage:
  `appdata/backups/platform-20261218-052054.db` (6,234,112 bytes),
  `PRAGMA integrity_check` → `ok`.
- Pre-migration counts: courses 97, lessons 5,937, course_state 6,
  lesson_progress 27 (19 completed), resources 7,853. `course_state` had only
  `course_id`, `last_lesson_id`, `last_accessed`; `courses` had no `provider`;
  no quiz tables existed.
- Source sync: all 311 tracked files from HEAD were streamed to the NAS via
  `git -c core.autocrlf=false archive` and verified byte-for-byte
  (`sha256sum`) against committed blob contents. CRLF conversion in the initial
  archive was detected and corrected before building. NAS-only `appdata/`,
  `library/`, `labs.env`, and `lab-requirements/` were not touched.

### Rebuild, migration and quiz population

- Rebuilt/recreated only the platform stack from compose project `docker`
  (working directory `.../docker`):
  `sudo -S /usr/local/bin/docker compose -f docker-compose.yml up -d --build`
  → exit 0 in 76 s; new image
  `sha256:77170a5eb78703a3e7149ba72abd9039bbaef6172e7bda1ce0d5ee81062d792f`;
  container `Up (healthy)`.
- Startup migration added `courses.provider` and `course_state.learning_status`,
  `started_at`, `last_studied_at`, `paused_at`; all 6 existing `course_state` rows
  were backfilled to `in_progress` with timestamps derived from `last_accessed`.
  No rows were deleted; counts stayed 97 courses / 5,937 lessons / 6 course_state /
  27 lesson_progress / 7,853 resources. `quizzes`, `quiz_questions`,
  `quiz_options`, `quiz_attempts` were created empty by `create_all`.
- `POST /api/library/rescan` → HTTP 200 in 7.30 s:
  `{"courses":101,"modules":454,"lessons":5985,"resources":7853,"quizzes":28,"quiz_questions":133,"skipped":[],"errors":[]}`.
  After the rescan health/DB report 97 courses / 5,937 lessons (the same
  health-vs-rescan count difference seen before this deployment); quiz tables
  hold 28 quizzes / 133 questions, 0 errors. Course progress, settings, labs and
  archives were preserved.

### Live verification (workstation browser → NAS `http://10.86.12.88:8484`)

Playwright (Edge, headless) at 1440×900 and 390×844 against the live NAS, fresh
browser profile, no route interception or synthetic fixtures:

- `/api/coursera/enrolled?refresh=1` → 200, `authenticated: true`, `error: null`,
  19 enrolled courses, 53 programs; `download_status` values
  `downloaded` / `not_downloaded` before an independent user download job started.
  This is a real authenticated Coursera call.
- `/my-courses`: `Available to Download (1)` matched the single unique
  `not_downloaded` course (1 Download Course button); `Specializations &
  Certificates (22)` was collapsed by default (`aria-expanded="false"`, panel
  absent, localStorage unset), expanded on click (`aria-expanded="true"`, panel
  present with 22 cards, localStorage `"true"`) and stayed expanded after reload;
  collapsing wrote `"false"`, removed the panel and stayed collapsed after reload.
  `Enrolled Courses` was absent (no active/partial/failed jobs at capture time);
  `Downloaded Courses` showed 80 unique local courses with 74 Start Learning and
  6 Continue Learning actions. Section order: Available to Download →
  Specializations & Certificates → Downloaded Courses. Sidebar order:
  Current Learning, My Courses, Active Downloads, Course Slug DL, Settings, Library.
  No horizontal overflow (scrollWidth == innerWidth at 1440 and 390).
- `/current-learning`: `Continue Learning` rendered 6 cards matching
  `/api/learning/current` (6 Resume Learning + 6 Pause Learning actions; provider,
  progress, last-studied, last-accessed lesson, completed counts populated);
  `Learning History` rendered 0 cards matching empty history. No horizontal
  overflow at 1440 and 390. No browser console or page errors.
- Learning lifecycle: `POST /api/learning/courses/15/pause` → 200 `paused`, course
  moved from Continue Learning to History; `POST .../resume` → 200 `in_progress`,
  `paused_at: null`, history empty again, completed/lesson counts and resume
  lesson 1150 unchanged. Opening the quiz lesson inserted the expected
  incomplete 0.0 s progress row for lesson 148 and updated course 3's
  last-accessed fields.
- Quiz: `GET /api/quizzes/lesson/148` → 200 ungraded, 2 questions, course 3;
  `/courses/3/learn/148` rendered the "Offline practice quiz — ungraded" banner,
  quiz title, answer inputs, `Submit for self-review` and `Save draft`, with no
  error alerts.
- Video regression: `/courses/3/learn/146` loaded video metadata from
  `/api/library/resources/292762/file`, duration 548.37 s, 1280×720, readyState 4,
  1 subtitle track. Metadata was loaded without playing so existing saved
  position/progress was not modified; player code was not changed by this slice.
- JupyterLab: `coursera-jupyterlab` container remained up and healthy and was not
  rebuilt. Unauthenticated `:8888/api/status` → 403; token-authenticated status →
  200 (token not printed). `GET /api/labs/lesson/1150` → `ready`,
  `AIF360-tutorial.ipynb`, `missing: []`; `POST /api/labs/lesson/1150/start` →
  200 with a running tokenized URL (token redacted in records); the existing
  `PROJECT-IAN-PERSISTENCE-TEST.ipynb` and its checkpoint were still listed.

### Persistence after container restart

- `docker restart coursera-offline-platform` → container returned to
  `Up (healthy)`; startup logs show clean application startup and no errors.
- After restart: `/api/health` → `ok`, 97 courses / 5,937 lessons. DB counts:
  courses 97, lessons 5,937, course_state 6 (all `in_progress`), lesson_progress
  28 (19 completed — one new incomplete row from the live verification above),
  resources 7,853, quizzes 28, quiz_questions 133. `/api/learning/current`
  returned the same 6 courses/providers/resume lesson IDs; `/api/quizzes/lesson/148`
  returned the same quiz; `/api/labs/lesson/1150` remained `ready`; JupyterLab
  token status still 200; backup file still present in `appdata/backups/`.
- An independent download job (`id 43`, `deploying-and-orchestrating-ai-agents`)
  was running during verification; it was not created, cancelled or modified by
  this deployment.

## Known limitations

- Standalone local archives whose crawl metadata has no partner field display
  "Provider not listed" in Current Learning until an authenticated enrollment
  refresh persists `courses.provider`; `dl_coursera` crawl caches do not carry
  partner names.
- The platform remains a single-user local database (no per-profile learning
  history); the API is protected by the existing device-auth guard when enabled.
- Completion is derived from local lesson completion data (all lessons marked
  complete); no separate explicit "mark course complete" endpoint was added.
- Partial downloads use the existing retry/resume endpoint (dl_coursera skips
  existing files); there is no distinct partial-only UI workflow beyond Resume
  Download.
- Live NAS verification was executed on 2026-12-18; it covers the real
  authenticated enrollment list at that time and does not include a destructive
  download/reset test. Video playback itself was not re-watched in this pass
  (metadata and resource load only; player unchanged), and quiz submission was
  not exercised live to avoid creating a user attempt.

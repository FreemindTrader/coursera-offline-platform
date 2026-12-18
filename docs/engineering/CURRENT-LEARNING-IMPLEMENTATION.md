# Current Learning and Available to Download — implementation record

Date: 2026-12-18
Repository: `offline_platform` inside `FreemindTrader/coursera-offline-platform`
Branch: `main`
Starting commit: `193b4ee` (`feat: parse, store and play offline Coursera quizzes`)
Implementation commit: `4cb13d0` (`feat: add Current Learning and Available to Download dashboard`)
Completion state: `TEST VERIFIED` + local visual verification; NAS deployment
`BLOCKED` (SOP-010 requires separate deployment authorization and none was given
for this slice).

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

- `docs/screenshots/current-learning.png`
- `docs/screenshots/current-learning-mobile.png`
- `docs/screenshots/my-courses-learning.png`
- `docs/screenshots/my-courses-learning-mobile.png`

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

Executed from `offline_platform/backend` with the project Python environment:

- `python -m unittest discover -s tests -t .` → `Ran 159 tests in 8.319s`, `OK`
  (12 new tests in `tests/test_learning.py`, existing 147 pass).

Executed from `offline_platform/frontend`:

- `npm test` → 9 files / 59 tests passed. New coverage: 6 Current Learning page
  tests, 12 My Courses page tests, 2 App shell/route/sidebar tests; extended
  `courseStates.test.ts` to 17 tests covering three undownloaded courses, older
  undownloaded enrollment classification, downloaded exclusion, active/partial/
  failed exclusion, server status fallback, slug deduplication, provider/
  specialization membership, and learning-status card labels.
- `npm run build` → `tsc --noEmit && vite build`, exit 0.
- `git diff --check` → exit 0.

Backend tests use synthetic fixtures (`tests/fixtures.py`, `tests/test_learning.py`);
they are not real-archive integration results. Real-archive verification was the
isolated import/visual run and prior archive tests above.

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
- NAS deployment and live NAS workflow verification were not performed; they
  remain blocked on explicit deployment authorization per SOP-010.

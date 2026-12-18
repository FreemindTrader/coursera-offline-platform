# Offline quiz parsing, storage and playback — implementation

Delivered slice (2026-12-18, `main`): downloaded `dl_coursera --quiz`
quiz pages are parsed into normalized database rows and played in the React app
with explicit ungraded messaging. No official answer keys, grading thresholds,
feedback or attempt history are invented; downloaded quizzes never contain them.

Status: `INTEGRATION VERIFIED` — `TEST VERIFIED` locally (backend suite,
frontend suite/build and an isolated real-archive import/API run passed), then
deployed to the NAS and verified live on 2026-12-18 (see deployment record in
`CURRENT-LEARNING-IMPLEMENTATION.md`). Committed and pushed to `main`.

## Components

- `offline_platform/backend/app/models.py` — new tables: `quizzes` (one-to-one
  with `lessons`, source path/hash, format version, warnings, grading mode),
  `quiz_questions` (key, source id, position, type, sanitized prompt HTML,
  points, local-only answer metadata), `quiz_options` (key, position, sanitized
  text HTML) and `quiz_attempts` (user key, status, answers JSON, optional local
  score, timestamps). `create_all` creates the tables at startup; no existing
  table columns changed.
- `offline_platform/backend/app/services/quizzes.py` — detects `div.quiz-question`
  pages, parses `div.quiz-prompt` and `ul.quiz-options` radio/checkbox inputs
  into `text`, `single_choice`, `multiple_choice` or `unknown` questions,
  sanitizes prompt/option/description HTML (removes scripts, forms, inputs,
  styles and remote media, rewrites local assets to the course asset endpoint
  with a `__COURSE__` placeholder), validates answers and offers a deterministic
  local grader for quizzes that carry complete locally authored answer metadata.
  Imported downloaded quizzes are stored with `grading_available=false`,
  `grading_mode='ungraded'` and the ungraded warning.
- `offline_platform/backend/app/services/importer.py` — parses a quiz lesson's
  HTML resource during import/rescan. Unchanged source keeps the quiz id and
  question rows (attempts survive); changed source rebuilds questions while
  keeping the quiz id and attempts; a source that is no longer a quiz page
  removes the normalized quiz. `ImportStats` now reports `quizzes` and
  `quiz_questions`.
- `offline_platform/backend/app/api/routes_quizzes.py` — registered under
  `/api/quizzes` with the device-auth guard:
  - `GET /api/quizzes/lesson/{lesson_id}` — normalized quiz, asset placeholder
    replaced with the real course id, relative `source_file`.
  - `GET /api/quizzes/{quiz_id}/attempts?user=local` — attempt history (newest
    first; submitted attempts include review).
  - `POST /api/quizzes/{quiz_id}/attempts` — resumes the user's in-progress
    attempt; `retry=true` abandons an in-progress draft and starts a new one.
  - `GET /api/quizzes/attempts/{attempt_id}` — attempt detail.
  - `PUT /api/quizzes/attempts/{attempt_id}/answers` — validates and saves a
    draft while the attempt is in progress.
  - `POST /api/quizzes/attempts/{attempt_id}/submit` — validates answers, stores
    the submission and returns review. Ungraded quizzes return `graded=false`,
    `score=null`, `max_score=null` and review entries with `graded=false` and
    no answer keys.
- `offline_platform/backend/app/schemas.py` / `services/library.py` — quiz API
  schemas; `LessonOut.has_quiz` tells the client whether a normalized quiz
  exists.
- `offline_platform/frontend/src/api.ts` and
  `offline_platform/frontend/src/components/QuizView.tsx` — quiz types/helpers
  and interactive player: text areas, radio single choice, checkbox multiple
  choice, unsupported-type warning, draft save, submit, review, retry and
  attempt history. `LessonView` renders `QuizView` when `lesson.has_quiz` is
  true and keeps the previous raw-reading fallback for unparsed quiz pages.

## Grading policy

Downloaded Coursera quiz HTML has no answer keys. When no local answer metadata
is present, every question is ungraded and submission never produces a score.
If a test or future authoring tool sets complete local metadata
(`correct_options_json`, `accepted_answers_json`, optional
`numeric_tolerance`, `explanation_html`), the quiz reports
`grading_mode='local-deterministic'`, and both UI and API label the score as
local, not official Coursera grading. Partial metadata leaves the quiz ungraded.

## Verification evidence (2026-12-18)

- Backend: `python -m unittest discover -s tests -t .` (from `offline_platform/backend`)
  → `Ran 147 tests in 6.963s`, `OK` (13 new tests in `tests/test_quizzes.py`;
  existing 134 still pass).
- Frontend: `npm test` (from `offline_platform/frontend`) → 6 files, 32 tests
  passed (8 new in `QuizView.test.tsx`).
- Frontend: `npm run build` → `tsc --noEmit && vite build` exit 0.
- `git diff --check` → exit 0 (only expected Git LF/CRLF warnings).
- Real archive check in an isolated temporary database (archive untouched):
  imported `C:\Coursera\Archive\ibm-ai-workflow` → 6 courses, 15 modules,
  304 lessons, 549 resources, 9 normalized quizzes, 37 questions, 0 errors.
  All 9 `GET /api/quizzes/lesson/{id}` returned 200 with ungraded mode and no
  `__COURSE__` placeholder leaks; empty submissions stored no score
  (`graded=false`, `score=null`, all review entries ungraded).

## Deployment notes / limitations

- Deployed on the NAS on 2026-12-18 together with the Current Learning slice:
  the existing library was rescanned (`POST /api/library/rescan`) and populated
  28 normalized quizzes / 133 questions with 0 errors. Live verification:
  `GET /api/quizzes/lesson/148` returned 200 ungraded with 2 questions, and
  `/courses/3/learn/148` rendered the ungraded banner, title, answer inputs and
  self-review actions with no error alerts. Submission was not exercised live to
  avoid creating a user attempt. Full deployment evidence:
  `CURRENT-LEARNING-IMPLEMENTATION.md` → "NAS deployment and live verification".
- Real quiz math markup (for example KaTeX spans) is preserved as sanitized HTML
  text; scripts are intentionally not executed offline.
- No official Coursera grading, answer keys, thresholds or feedback exist in
  downloaded files and none are fabricated.

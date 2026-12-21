# Offline quiz parsing, storage and playback — implementation

Two delivered slices:

1. **2026-12-18** — downloaded `dl_coursera --quiz` pages are parsed into normalized
   database rows and played in the React app. Raw quiz HTML has no answer keys, so those
   quizzes are ungraded by default.
2. **2026-12-21** — official Coursera post-submission feedback (correctness, verified correct
   answers where Coursera exposes them, explanations, per-option feedback, scores and
   attempt identifiers) is extracted into `.quiz-feedback.json` sidecars, imported into
   dedicated snapshot tables, and used by the offline quiz player. Unverified answers stay
   explicitly unknown; nothing is fabricated.

Status (2026-12-21): `INTEGRATION VERIFIED` locally and on DGNAS production. CLI 135
tests OK (2 skipped), backend 170 tests OK, frontend 71 tests passing and production build
exit 0. DGNAS runs image `sha256:45fa9fb716b016223399290ba35482f3cc79b7c5ddb469cd48ae83dd52091a66`
(version 1.2.0); all 52 archives were traversed and enriched (574 sidecars, 52 reports,
0 errors/missing HTML), with 574/574 report items mapped to unique sidecars. Rescan
imported 506 feedback snapshots (49 graded, 457 no_submission; 54 verified / 402 unknown
questions; 1 `coursera-verified` + 22 `coursera-partial` quizzes) while preserving
courses 150, lessons 9345, quiz_attempts 1, lesson_progress 49 and course_state 7.
68 sidecars (57 no_submission, 11 graded with 4 verified questions) are not yet imported
because of a pre-existing duplicate-directory importer limitation (see §8).

## 1. Original slice — 2026-12-18

- `src/backend/app/models.py` — tables `quizzes` (one-to-one with `lessons`, source
  path/hash, format version, warnings, grading mode), `quiz_questions` (key, source id,
  position, type, sanitized prompt HTML, points, local-only answer metadata),
  `quiz_options` (key, position, sanitized text HTML) and `quiz_attempts` (user key,
  status, answers JSON, optional local score, timestamps). `create_all` creates the tables
  at startup; no existing table columns changed.
- `src/backend/app/services/quizzes.py` — detects `div.quiz-question` pages, parses
  `div.quiz-prompt` and `ul.quiz-options` radio/checkbox inputs into `text`,
  `single_choice`, `multiple_choice` or `unknown` questions, sanitizes
  prompt/option/description HTML (removes scripts, forms, inputs, styles and remote media,
  rewrites local assets to the course asset endpoint with a `__COURSE__` placeholder),
  validates answers and offers a deterministic local grader for quizzes that carry complete
  locally authored answer metadata.
- `src/backend/app/services/importer.py` — parses a quiz lesson's HTML resource during
  import/rescan. Unchanged source keeps the quiz id and question rows (attempts survive);
  changed source rebuilds questions while keeping the quiz id and attempts; a source that
  is no longer a quiz page removes the normalized quiz.
- `src/backend/app/api/routes_quizzes.py` — registered under `/api/quizzes` with the
  device-auth guard:
  - `GET /api/quizzes/lesson/{lesson_id}` — normalized quiz, asset placeholder replaced
    with the real course id, relative `source_file`.
  - `GET /api/quizzes/{quiz_id}/attempts?user=local` — attempt history (newest first;
    submitted attempts include review).
  - `POST /api/quizzes/{quiz_id}/attempts` — resumes the user's in-progress attempt;
    `retry=true` abandons an in-progress draft and starts a new one.
  - `GET /api/quizzes/attempts/{attempt_id}` — attempt detail.
  - `PUT /api/quizzes/attempts/{attempt_id}/answers` — validates and saves a draft.
  - `POST /api/quizzes/attempts/{attempt_id}/submit` — validates answers, stores the
    submission and returns review.
- `src/frontend/src/api.ts` and `src/frontend/src/components/QuizView.tsx` — quiz types
  and interactive player: inputs per question type, unsupported-type warning, draft save,
  submit, review, retry and attempt history.

Original grading policy is unchanged for quizzes without a feedback sidecar: no local
answer metadata means ungraded (`grading_available=false`, `grading_mode='ungraded'`,
score `null`). Locally authored metadata is still labelled `local-deterministic` and never
presented as official Coursera grading.

## 2. Official Coursera feedback — verified API findings (2026-12-21)

Live read-only probes and two controlled practice-quiz submissions on the owner's
authorized account were used; no restriction was bypassed. Captured responses are kept
outside the repository in the workspace probe folder and are not committed.

| Finding | Evidence |
|---|---|
| Draft pages expose prompts/options only. | The web `QueryState` query (used by the crawler) returns question prompts and options without answer keys. |
| Official verification is delivered only after a submitted attempt, through the authenticated GraphQL query `AssignmentFeedback` (`SubmissionState.queryState.feedback`). | Probe responses for IBM RAG practice `5eDC5` (submission `bwOaDvuSEfG1eA7_-AQ_6w`) and Google Data Analytics practice `U6cQr` (submission `8h9RBfaTEfGfRgr_wI-CQw`). |
| GraphQL introspection is disabled. | Introspection probe rejected; fields were taken from captured client queries. |
| `feedback` carries a per-part `correctness` (`CORRECT` / `INCORRECT`), numeric `score` / `maxScore` (graded attempts expose `autoGradedFeedbackOutcome`; manual-style parts use `manuallyGradedFeedbackOutcome`), `feedback` HTML, `questionSchema.options[]` and the learner's response. | `5eDC5`: 4/5 across 5 parts; `U6cQr`: 3.25/4 across 4 parts. |
| Checkbox parts (`Submission_GradedCheckboxQuestion`) expose option-level `correctlyAnswered` plus per-option `feedback` and `checkboxResponse.chosen`. | `U6cQr`: `m4KbXk` correct, `HqLXZy` incorrect; both selected. |
| Text exact-match parts (`Submission_GradedTextExactMatchQuestion`) expose `correctAnswers`. | Normalized into `accepted_answers` / `accepted_answer_ids`. |
| Ungraded-attempt graded quizzes can return `feedback` with score 0, "You did not choose an option." and no usable keys. | Probe `mtrWw` (0/7) normalizes to `graded` with zero verified questions. |
| Numeric, regex, plain/rich text, code-expression and multiple-fillable-blank parts expose no reliable answer key in the captured responses. | Normalized as `text` (or `unknown`) with `answer_status='unknown'`. |
| A question marked `INCORRECT` proves only that the selected option(s) were rejected; it never proves another option is correct. | Encoded in `normalize_part`; regression test `test_rejected_selection_is_never_treated_as_proof_of_another_option`. |

## 3. Extraction and normalization rules

`src/dl_coursera/quiz_feedback.py` (schema `quiz-feedback-v1`, `source='coursera_attempt_review'`):

| Case | `answer_status` | Verified answer |
|---|---|---|
| Checkbox question with any option-level `correctlyAnswered` values | `verified` | Options with `correctlyAnswered=true`. |
| Checkbox question marked `CORRECT` without option truth | `verified` | The chosen option ids (a correct checkbox submission proves every chosen option correct). |
| Single-choice question marked `CORRECT` with exactly one chosen option | `verified` | That chosen option. |
| `TextExactMatch` with non-empty `correctAnswers` | `verified` | `accepted_answers` (+ `accepted_answer_ids`). |
| Single-choice `INCORRECT`, numeric/regex/plain text/code/blanks, missing schema | `unknown` | Empty — never inferred. |

The normalizer preserves raw Coursera ids: `part_id`, `part_position`, `question_type`
(GraphQL typename), `correctness`, `score`, `max_score`, `selected_option_ids`,
`selected_answer`, `correct_option_ids`, `accepted_answers`, `accepted_answer_ids`,
`options[{position, option_id, display_text, correct, feedback_html}]`, `feedback_html`,
`feedback_text`, `source`, plus top-level `feedback_id`, `submission_id`, `attempt_id`,
`outcome{latest_score, highest_score, max_score}`, `verified_question_count` and
`unknown_question_count`. `feedback_status` is `graded`, `no_submission` or `unavailable`.

Sidecar location: `<quiz folder>/<NN@quiz-slug>.quiz-feedback.json` next to the quiz HTML
(atomic `.part` write + replace). Download flow: `Crawler.crawl_quiz` queries the latest
submission id and, when one exists, fetches feedback and stores it on the quiz dict;
otherwise it records a `no_submission` document. `DLTaskGatherer` writes that feedback
document as an additional file task. Feedback failures are logged as warnings and never
break quiz HTML download.

## 4. Incremental enrichment of existing archives

```bash
python src/dl_coursera_run.py --enrich-quiz-feedback \
  --outdir <archive-root> --cookies <cookies.txt> <course-slug>
```

`<course-slug>` is a positional argument (there is no `--slug` flag); the course
directory must already exist under `<archive-root>`.

- Requires an existing `<archive-root>/<course>/` directory with `.cache/crawl.json` and
  valid cookies; no course media, readings, subtitles or quiz HTML is downloaded or
  modified. Only additive `.quiz-feedback.json` sidecars and one cache report are written.
- Walks every `type='Quiz'` item in the crawl cache **with its crawl indices**
  (`course → module → lesson → item`) and resolves the downloader's numbered directories
  at each level (`NN@slug`, slugs truncated to 40 chars; `Spec` caches map the course to
  its numbered `NN@course` child directory). Quiz items can repeat a slug in different
  lessons (for example `case-study-quiz` and `quiz-questions` in every module of the IBM
  AI-native data engineering Specialization) and two items in one lesson can share a
  40-char truncated slug; index-based resolution keeps each quiz on its own HTML page and
  sidecar instead of matching the first slug anywhere in the course. A slug-only
  course-wide search remains only as a fallback for standalone callers without indices.
- Report items also record `module_index`, `module_slug`, `lesson_index`, `lesson_slug`
  and `item_index`, and the path fields are relative to the enriched course directory.
- Skips a quiz only when its existing sidecar is `graded` and every question is
  `verified`. Partial, ungraded, `no_submission`, `unavailable` and missing sidecars are
  re-fetched on the next run, so a quiz submitted later can gain verified answers without
  touching other content.
- Report: `<course>/.cache/quiz-feedback-enrichment.json`, schema
  `quiz-feedback-enrichment-v1`, with `summary{quizzes_found, enriched, skipped_verified,
  no_submission, unavailable, missing_html, errors, verified_questions,
  unknown_questions}` and per-quiz `items[]` (`quiz_html`, `sidecar`, `action`,
  `feedback_status`, verified/total counts, error text). The CLI prints the summary to
  stderr and exits 1 only when `errors > 0`.
- `--enrich-quiz-feedback` is a standalone mode; it is not wired into `--sync-missing` or
  the downloads API. Run it per course when quiz feedback should be refreshed.

## 5. Backend storage and import

New tables (created by `create_all`; no existing columns altered):

- `quiz_feedback_snapshots` — one row per imported feedback document:
  `quiz_id` (FK cascade), `snapshot_key` (unique per quiz: `feedback:<feedbackId>`, else
  `submission:<submissionId>`, else status or content hash), `source`, `source_path`,
  `source_hash`, `feedback_status`, `feedback_id`, `submission_id`, `attempt_id`,
  `latest_score`, `highest_score`, `max_score`, `verified_question_count`,
  `total_question_count`, `fetched_at`, `is_current`, `document_json`, timestamps.
  Historical snapshots are never overwritten by a newer submission; exactly one snapshot
  per quiz is `is_current`.
- `quiz_feedback_questions` — normalized per-question official evidence per snapshot:
  `question_key` (local quiz question), `part_id`, `part_position`, `question_type`,
  `kind`, `correctness`, `score`, `max_score`, `answer_status`,
  `correct_options_json` (local option keys), `accepted_answers_json`,
  `selected_option_ids_json`, `selected_option_keys_json`, `selected_answer`,
  `options_json` (sanitized per-option feedback), `feedback_html`, `feedback_text`,
  `feedback_source`.

Import (`services/quizzes.import_quiz_for_lesson` → `import_feedback_for_quiz`):

- Looks for `feedback_path_for_html(raw_html_path)` after parsing the HTML. No sidecar or
  an invalid one deactivates any current snapshot (history rows are kept) and restores the
  original ungraded warning.
- Matches sidecar questions to local questions by `part_id` == local `source_id`, then by
  ordinal, accepting only compatible kinds (`single_choice`/`multiple_choice`/`text`;
  `unknown` local questions are compatible with any).
- Maps Coursera option ids to local option keys by position only when option counts are
  equal and every position is present. Verified keys are stored only when every key maps;
  otherwise `answer_status` becomes `unknown`. Text accepted answers are kept as written.
- Matches real `AssignmentFeedback` partIds whose embedded response id follows
  `...!~SUBMITTER_VIEW_EVALUATION!~<response>` against local
  `autoGradableResponseId~<response>` source ids (unique match only), falls back to
  1-based local positions via `part_position + 1` (so an extra Overview question does not
  shift ordinal matching), and rebuilds snapshot question mappings when local quiz HTML
  changes even if the sidecar bytes are unchanged. Option truth with no true option (all
  `correctlyAnswered=false`) stays `unknown` with empty keys rather than claiming a
  verified answer.
- Same `snapshot_key`: row updated in place; questions rebuilt only when the document hash
  or question count changed. New key: new snapshot inserted, previous current snapshots
  set `is_current=false`. Unchanged rescans are idempotent and preserve snapshot ids,
  question ids and all local attempts.
- Warning when a `graded` snapshot verifies fewer questions than the quiz has (counts are
  included); warning naming the status (`no_submission`, `unavailable`, ...) when no
  feedback is available.

Grading (`services/quizzes.grade_attempt`, `quiz_grading_info`):

| `grading_mode` | `grading_available` | Meaning |
|---|---|---|
| `coursera-verified` | true | Every local question has a compatible officially verified answer; offline score = verified-key grading. |
| `coursera-partial` | false | Some questions are officially verified; per-question review is graded for those, unverified ones return `graded=false`, `correct=null`, `answer_status='unknown'`; overall `score=null` and `graded=false`. |
| `local-deterministic` | true | Every question is gradable through complete local metadata (if official keys also exist for some questions they take precedence, but the overall mode stays labelled local, not official Coursera grading). |
| `ungraded` | false | No keys; self-review only. |

Official verified keys take precedence over local metadata per question. Review entries
carry `answer_status` (`verified` / `local` / `unknown`), `answer_source`
(`coursera_attempt_review`, `local_metadata`, or empty), `official_correctness`,
`official_score`, `official_max_score`, `explanation_html` (official question-level
`feedback`), and `option_feedback[{option_key, feedback_html, correct}]` — the captured
per-option feedback mapped to local option keys by position when option counts match
(empty-text options omitted). Attempt-specific feedback on an unverified question is not
presented as grading for a new offline answer.

API additions (backward compatible; defaults `null`/`false`/empty):

- `QuizOut.grading_source`, `QuizOut.official_feedback`
  (`QuizOfficialFeedbackOut`: `available`, `status`, `source`, `feedback_id`,
  `submission_id`, `attempt_id`, `latest_score`, `highest_score`, `max_score`,
  `fetched_at`, `verified_questions`, `total_questions`, `imported`).
- `QuizSummaryOut.grading_source`.
- `QuizReviewOut.answer_status`, `answer_source`, `official_correctness`,
  `option_feedback`.
- Quiz questions payloads still contain no answer keys.

## 6. Offline quiz experience

`QuizView.tsx`:

- Banners: emerald "Verified Coursera quiz feedback" (with the captured official attempt
  outcome, e.g. `3.25 / 4`), violet "Partially verified quiz" (`X of N` verified, no overall
  score), sky "Locally graded quiz", amber "Offline practice quiz — ungraded" with
  `no_submission` / zero-verified / `unavailable` explanations.
- Answer, submit and review: verified questions show `Correct / Partially correct /
  Incorrect (earned / points)`, "Verified correct answer(s)" option HTML (or accepted
  answers for text), the official explanation, and `Official Coursera feedback` blocks
  for per-option feedback (shared text shown once; distinct texts labelled with the
  option(s)). Unverified questions show "Verification unavailable — Coursera did not
  expose a verified correct answer for this question." and no score.
- "Retry quiz" starts a new independent local attempt; history lists each attempt with
  `score X/Y` (verified), `partially verified`, or `ungraded` and lets the user view any
  prior attempt. Retaking never submits to Coursera; scores are computed offline from the
  captured verified answers and labelled "Calculated offline from official Coursera
  feedback; this is not a new Coursera submission."

## 7. Verification evidence (2026-12-21)

| Check | Result |
|---|---|
| `python -m unittest discover -s tests/backend -t .` | `Ran 170 tests in 11.108s` — `OK` (includes the embedded-partId/Overview regression added with `e0d568b`) |
| `python -m unittest discover -s tests/cli -t .` | `Ran 135 tests in 24.840s` — `OK (skipped=2)` (includes duplicate-slug regressions from `7f7418a` and the zero-key option-truth regression from `ffdc45c`) |
| `npm test -- --run` (from `src/frontend`) | 11 files, 71 tests passed |
| `npm run build` (from `src/frontend`) | `tsc --noEmit && vite build` exit 0 (`dist/assets/index-BzH0eAFf.js`) |
| `python -m compileall -q src/dl_coursera src/dl_coursera_run.py src/backend/app` | exit 0 |
| `git diff --check` | exit 0 |
| Live read-only `fetch_quiz_feedback` (owner cookies, existing submissions) | Official outcomes and verified keys for `5eDC5`, `U6cQr`, `mtrWw` matched captured responses. |
| Real-archive enrichment on temp copies (IBM RAG + Google Data Analytics) | `enriched=1, errors=0` each; IBM 4 verified / 5 questions; Google 4 / 4 including checkbox option truth; source archives untouched. |
| Temp-database import + API | 2 courses, 2 quizzes, 9 questions, 0 errors; IBM `coursera-partial` / `grading_available=false`; Google `coursera-verified` / true; offline submit gave Google 4.0/4.0, IBM `graded=false`, 4 correct verified entries + 1 unknown; retakes created new attempts with history retained. |
| Built UI Playwright check (local uvicorn + built `dist`, all non-local requests aborted) | 0 external requests, 0 console/page errors. Google quiz: banner outcome `3.25 / 4`; all-correct offline submit `4 / 4`, 4 correct badges, 4 verified-answer labels, explanations and per-option feedback blocks rendered; retake with one wrong answer gave `3 / 4`, 1 incorrect badge and the verified correct answer; history kept both attempts. IBM partial quiz: banner `4 of 5 questions`, submit button "Submit for self-review", 4 correct + 1 "Verification unavailable", no overall score, retake/history persisted across reload. |
| DGNAS deployment (commits `7f7418a`, `e0d568b`, `ffdc45c`) | GitHub `origin/main` pushed; NAS source swapped with backups (`src.prev-7f7418a`, `src.prev-e0d568b`); `docker compose up -d --build` exit 0 three times; final image `sha256:45fa9fb7…`; container healthy; `/api/health` `version=1.2.0 courses=150 lessons=9345`; SPA `id="root"` with `/assets/index-BzH0eAFf.js`. |
| NAS all-course enrichment (fixed hierarchy lookup) | `ALL_DONE seconds=932 courses=52 failed=0`; 52 reports + 574 sidecars; totals `quizzes_found=574, enriched=60, skipped_verified=0, no_submission=514, unavailable=0, missing_html=0, errors=0, verified_questions=58, unknown_questions=463`; 574 distinct sidecar paths, 0 duplicates/unreferenced; IBM Spec duplicate slugs (`Q3a5B`, `3ppjL`, `00zY7`, …) each map to their own lesson sidecar with matching `item_id`. |
| NAS rescan + live API | Rescan `{"courses":150,"modules":726,"lessons":9345,"resources":13573,"quizzes":506,"quiz_questions":2894,"skipped":[],"errors":[]}`; snapshots 506 (49 graded / 457 no_submission; 1 current each), feedback questions 456 (54 verified / 402 unknown); grading modes 1 `coursera-verified`, 22 `coursera-partial`, 483 `ungraded`; live API quiz 3 `coursera-verified` outcome 3.25/4 4-of-4, quiz 93 `coursera-partial` 2 verified, quiz 218 `coursera-partial` 1 verified; quiz payloads contain no `correct_options`; attempts 1 / lesson_progress 49 / course_state 7 preserved. |

Test files: `tests/cli/test_quiz_feedback.py` (23 tests: normalization, zero-key option
truth, sidecar roundtrip, enrichment writes/skips/rechecks, Spec mapping, duplicate quiz
slug and truncated-slug collision mapping, CLI flag/exit codes),
`tests/backend/test_quiz_feedback.py` (6 tests: import, embedded partId/Overview matching,
verified/unknown grading, option feedback, snapshot history, rejected-selection rule,
no_submission, option-count mismatch),
`src/frontend/src/components/QuizView.test.tsx` (13 quiz tests including verified, partial,
option feedback and explanation-deduplication rendering).

## 8. Limitations

- Single-choice `INCORRECT` responses do not reveal the correct option; those questions
  remain `unknown` unless the captured attempt answered them correctly or the question is a
  checkbox/text-exact-match type exposing keys.
- Numeric, regex, plain/rich text, code-expression and multiple-fillable-blank parts have
  no extracted verified keys; only correctness, score and question-level feedback are
  recorded.
- Feedback is captured only when a submitted attempt exists at crawl/enrichment time
  (`no_submission` otherwise) and only for questions/attempts the account can legitimately
  access. Retaking offline never creates a Coursera submission; to verify new attempts
  online, submit on Coursera and re-run enrichment.
- Partial quizzes deliberately show no overall score; offline scores exist only when every
  question is officially verified (`coursera-verified`) or complete local metadata exists.
- Enrichment needs valid cookies and account authorization; it is a separate CLI mode and
  is not wired into `--sync-missing` or the downloads UI/API.
- No-submission/draft quizzes stay unverified. The `mtrWw`-style "ungraded attempt"
  response with zero verified questions is preserved as `graded` with unknown answers
  (ungraded mode).
- Matching to local questions uses exact part id, then a unique embedded response id
  (`!~` suffix) compared with local `source_id`, then 1-based `part_position`/ordinal.
  Option mapping still requires equal option counts and positions; a mismatch or
  incompatible kind downgrades that question to `unknown` rather than guessing.
- Real quiz math markup (KaTeX spans) is preserved as sanitized HTML text; scripts are
  intentionally not executed offline.
- 68 of the 574 NAS sidecars are not yet imported: their quiz lessons remain classified as
  readings because the pre-existing importer pairs legacy duplicate `NN@slug` item
  directories by numeric prefix only (for example an archive contains both
  `05@agents-vs-chatbots-fundamentals` and an older
  `05@the-openai-agent-ecosystem-in-action`; the Quiz item receives the wrong directory
  and the real quiz page becomes a leftover reading lesson). Those sidecars stay on disk
  (57 `no_submission`, 11 graded holding 4 verified questions); fixing this requires a
  deliberate importer/lesson migration with review of preserved lesson progress.

# Candidate good-first issues

These are appropriately scoped starter tasks. They are **candidates** to be filed as GitHub
issues labelled `good first issue`; none is labelled complex architecture work.

Each item lists the verification expected so a pull request can be reviewed quickly.

## 1. Add a Linux/macOS launch script

- **Scope:** add `offline_platform/start-offline-coursera.sh` mirroring the Windows launcher's
  behavior: check Python dependencies, build the frontend if `dist/index.html` is missing or
  `--rebuild` is passed, start uvicorn on a configurable port (`--port`, default 8000).
- **Files:** new shell script, short section in `offline_platform/docs/setup.md`, README manual
  installation note.
- **Acceptance:** `bash -n` clean; script runs with `--help` or documented flags; manual smoke
  run documented in the PR.

## 2. Document environment variables in the platform docs

- **Scope:** make `offline_platform/docs/setup.md` match the Configuration table in the root
  README (Docker vs manual defaults), including `OFFLINE_PLATFORM_DEVICE_AUTH*` and the labs
  variables.
- **Files:** `offline_platform/docs/setup.md`.
- **Acceptance:** every variable in `.env.example`, `docker-compose.yml` and `config.py` is
  listed with default and purpose; no secret values.

## 3. Translate remaining Settings page strings

- **Scope:** move Settings page labels/buttons in `offline_platform/frontend/src/pages/SettingsPage.tsx`
  into `src/i18n.tsx` keys and provide translations for the six supported locales.
- **Acceptance:** English rendering unchanged; `npm test` passes; a test asserts a non-English
  label switch; `docs/community/TRANSLATIONS.md` status updated.

## 4. Add an aria-label to the mobile navigation toggle

- **Scope:** review `AppShell.tsx` and `LearnPage.tsx` interactive-only controls and add
  missing `aria-label`/`aria-current` attributes where an icon has no accessible name.
- **Acceptance:** existing tests pass; new test in `App.test.tsx` or `ui.test.tsx` queries the
  control by role/name; no visual change.

## 5. Add a copy-to-clipboard helper for the lab launch URL

- **Scope:** on notebook lessons with a Launch Lab button, add a small "Copy link" button
  next to Launch Lab that copies the tokenized URL returned by the API.
- **Acceptance:** frontend test mocks `navigator.clipboard.writeText`; token is never logged;
  `LessonView.test.tsx` updated.

## 6. Improve troubleshooting for a locked quiz

- **Scope:** add an FAQ entry explaining why a quiz can show "Not downloaded" (locked by
  account/Coursera) and how to verify enrollment and `skippedItems`.
- **Files:** `docs/community/FAQ.md`, `offline_platform/docs/known-issues.md`.
- **Acceptance:** factual wording consistent with `KNOWN-ISSUES.md`; no claims of content
  fabrication.

## 7. Document the SQLite schema in the platform docs

- **Scope:** add a short table of the main tables (`courses`, `modules`, `lessons`,
  `resources`, `quizzes`, `lesson_progress`, `course_state`, `download_jobs`) to
  `offline_platform/docs/architecture.md` based on `app/models.py`.
- **Acceptance:** matches `models.py`; diagram or table readable on GitHub.

## 8. Add a Docker health smoke check script

- **Scope:** add `scripts/check-health.sh` that waits up to 60 s for
  `http://localhost:${PLATFORM_PORT:-8484}/api/health` and exits non-zero on failure.
- **Files:** new script plus a line in the README troubleshooting section.
- **Acceptance:** `bash -n` clean; tested against a running container and reported in the PR.

## 9. Add a test for invalid download URLs

- **Scope:** in `offline_platform/backend/tests/test_downloads.py`, add cases for non-Coursera
  hosts, relative URLs and invalid slugs in `parse_target` (error messages, 400 responses).
- **Acceptance:** tests fail without the validation and pass with it; no production code
  change expected unless a gap is found.

## 10. Proofread the Spanish shell translations

- **Scope:** review the 25 shell strings in `offline_platform/frontend/src/i18n.tsx` for
  natural Spanish (and optionally Portuguese/French) and adjust only wording.
- **Acceptance:** `npm test` passes; a short note in the PR lists the strings reviewed and any
  terminology choices.

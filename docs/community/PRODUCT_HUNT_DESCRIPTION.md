# Product Hunt launch draft

**Status:** draft for owner review. Not submitted. Product Hunt requires a live product URL
and gallery images; prepare those only after the release is published and the LICENSE
copyright line is complete.

## Tagline (60 characters max)

Self-hosted offline learning library for courses you take

## Short description

Coursera Offline Platform organizes course archives into a private, self-hosted library:
browse courses, study video and readings offline, review quizzes, launch notebook labs and
keep your progress in local SQLite. One Docker command to install; optional JupyterLab labs;
no telemetry.

## Product description

**Study the courses you're enrolled in — offline, on your own hardware.**

Coursera Offline Platform turns course archives into a browsable learning library. It runs as
a single Docker container with a FastAPI backend, a React UI and a SQLite database; your
course library and learning progress stay on your machine.

**What you can do**

- Browse courses, sections, lessons and search results from a library dashboard.
- Watch videos with local subtitles and resume where you left off.
- Read sanitized reading pages and listen to narrated readings with transcripts.
- Review downloaded quizzes in an ungraded self-review view.
- Launch Jupyter notebook labs in an optional, token-protected JupyterLab container.
- Track completion and positions per lesson, with a Current Learning dashboard and
  pause/resume.
- Download courses you are enrolled in from the UI, with live logs and missing-resource sync.

**Built for self-hosters**

- One-command Docker Compose install with persistent data under `./data`.
- Read-only archive import; progress and settings live in SQLite and survive upgrades.
- Backup/restore and update instructions in the README.
- No accounts, telemetry or third-party services other than Coursera.
- Android and iOS companion app sources in the repository.

**Honest limitations**

- Quizzes are ungraded self-review; answer keys are not available from Coursera downloads.
- Locked or account-restricted course items stay unavailable rather than being fabricated.
- Docker installs connect to Coursera by importing cookies in Settings; the interactive
  browser login needs Playwright and is not in the container image.
- There is no multi-user login; do not expose it directly to the public internet.
- UI translations currently cover the navigation/account shell (six locales); the rest is
  English.
- Windows/macOS Docker Desktop are expected to work but not verified here; Unraid and
  TrueNAS SCALE are untested.

The software is MIT licensed; course content remains the property of Coursera and its
partners. You must have the right to access and retain any material you download.

## Gallery plan

| Order | Image | Notes |
|---|---|---|
| 1 | `docs/screenshots/web/library.png` | Hero: My Courses dashboard |
| 2 | `docs/screenshots/web/course-overview.png` | Course outline and progress |
| 3 | `docs/screenshots/web/lesson-video.png` | Video playback with subtitles |
| 4 | `docs/screenshots/web/lesson-reading.png` | Reading lesson |
| 5 | `docs/screenshots/web/ibm-ai-workflow-quiz.png` | Self-review quiz |
| 6 | `docs/screenshots/web/current-learning.png` | Current Learning dashboard |
| 7 | `docs/screenshots/web/downloads.png` | Download jobs with live logs |

Use real captures only; review course-content excerpts before uploading and consider
re-capturing with openly licensed demo content if needed.

## First comment / launch description

Hi Product Hunt! I built Coursera Offline Platform because course material I am enrolled in
should not disappear when the connection does. It is a self-hosted learning library for
course archives: video with subtitles, readings, self-review quizzes, optional JupyterLab
labs and progress tracking, all in one Docker container with local SQLite state.

It is open source (MIT) and independent from Coursera. Quizzes are ungraded self-review
because answer keys are not exposed to downloads, and locked items are shown as unavailable
rather than invented. If you self-host on a NAS or home server, I would love feedback on the
install experience and what you would want next. The code and roadmap are on GitHub.

## Links and assets checklist

- [ ] Website/repo URL: https://github.com/FreemindTrader/coursera-offline-platform
- [ ] Gallery images exported to 1270x760 (Product Hunt recommended size) from the real
      screenshots above.
- [ ] Square logo/thumbnail prepared from the app UI (no Coursera logo).
- [ ] Maker comment and topics selected: Developer Tools, Open Source, Education, Self-Hosted.
- [ ] Release notes URL from the published GitHub Release.

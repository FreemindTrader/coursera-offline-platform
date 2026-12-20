# r/opensource post draft

**Status:** draft for owner review. Not posted. Check the released commit and LICENSE line
before posting.

## Title

Coursera Offline Platform — a self-hosted learning library (MIT, FastAPI + React + SQLite, Docker quick install)

## Body

Hi r/opensource,

I have been building an open-source, self-hosted platform for studying the courses you are
enrolled in offline. It is MIT licensed, independent, and not affiliated with Coursera. I am
posting it to get feedback on installability, contributor friendliness and the legal/doc
boundaries — not just stars.

**What is in the repo**

- `dl_coursera/` — downloader engine (Python) for archives, quizzes, readings, reading audio,
  LTI notebooks and Jellyfin-style media export.
- `offline_platform/backend/` — FastAPI API, SQLAlchemy/SQLite models, importer, download
  jobs, quizzes, labs and learning progress.
- `offline_platform/frontend/` — React + TypeScript + Vite UI with unit tests.
- `offline_platform/docker/` — single-container Dockerfile, fixed-mount NAS Compose file,
  labs Dockerfile.
- `android/`, `ios/` — companion app sources (Kotlin/Compose, SwiftUI).
- `docs/` — real screenshots, community documents, engineering records and test evidence.

**Install**

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

The root `docker-compose.yml` builds one image (API + built UI + downloader), keeps data under
`./data`, includes a healthcheck, and reads an optional `.env` (see `.env.example`). An
optional second Compose project runs JupyterLab for notebook labs.

**Engineering choices**

- Archive import is read-only and idempotent; SQLite schema changes are additive in
  `init_db()` so existing courses and progress survive upgrades.
- Locked or unsupported outline items are preserved and marked unavailable rather than
  dropped or fabricated. Quizzes are ungraded self-review because answer keys are not
  exposed by Coursera.
- CSV/TSV dataset assets referenced by authorized LTI notebooks are fetched when public,
  and notebook-written outputs are not flagged as missing inputs.
- CI runs downloader, backend and frontend tests plus a Docker build and `/api/health` smoke
  test. A gitleaks secret scan blocks pushes/PRs; Trivy produces an advisory report;
  Dependabot covers pip/npm/Actions/Docker.
- No telemetry. Cookies are never logged or returned by the API.

**Honest scope and limitations**

- Quizzes: self-review only; no grading, certificates or fabricated answers.
- Locked, account-restricted and unsupported Coursera items stay unavailable.
- i18n infrastructure is in place (dependency-free `src/i18n.tsx`, six locales) but only the
  navigation/account shell is translated; page bodies remain English. Native speakers are
  welcome to help.
- The interactive browser login needs Playwright and a desktop display and is not in the
  Docker image; container users import cookies under Settings → Advanced.
- Web browsers cannot sign device-key challenges yet, and there is no multi-user auth — do
  not expose the container directly to the internet.
- Windows/macOS Docker Desktop are expected to work but not verified here; Unraid and
  TrueNAS SCALE are untested.
- The LICENSE file is MIT; the copyright line should be completed by the maintainer.
- Git history still contains earlier commits that tracked local investigation captures
  (subtitle/transcript samples); they are removed from the current tree and git-ignored, but
  history rewriting needs maintainer approval because it requires a force-push.

**Ways to contribute**

Good first issues are scoped in `docs/community/GOOD_FIRST_ISSUES.md` (docs, shell
translations proofreading, accessibility labels, focused tests, a Linux/macOS launcher).
`CONTRIBUTING.md` and `docs/community/CONTRIBUTOR_ONBOARDING.md` cover setup and test
commands. Issue templates exist for bugs, features, installation problems and docs.

**Legal boundary**

The MIT license covers the software, not course content. Users must have the right to access
and retain what they download; account ownership does not authorize redistribution. The
project ships no course archives, cookies or answer keys and does not bypass DRM or access
controls. See `docs/LEGAL-AND-CONTENT-USAGE.md` for the full review.

**Links**

- Repo: https://github.com/FreemindTrader/coursera-offline-platform
- Contributing: https://github.com/FreemindTrader/coursera-offline-platform/blob/main/CONTRIBUTING.md
- Roadmap: https://github.com/FreemindTrader/coursera-offline-platform/blob/main/docs/community/ROADMAP.md
- FAQ: https://github.com/FreemindTrader/coursera-offline-platform/blob/main/docs/community/FAQ.md

Reviews, bug reports from other environments and translation help are all welcome.

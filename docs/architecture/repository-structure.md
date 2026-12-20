# Repository structure

This document defines where files live in the Coursera Offline Platform repository and where
new files should be added. The layout keeps the three Python/TypeScript applications, the two
mobile apps, tests, documentation and deployment assets separated while preserving the paths
required by their toolchains.

## Directory tree

```text
coursera-offline-platform/
├── src/
│   ├── dl_coursera/              Python downloader package (crawler, tasks, media export, LTI sync)
│   ├── dl_coursera_run.py        Downloader CLI entry point (console script `dl_coursera`)
│   ├── backend/                  FastAPI backend (`app/`) and `requirements.txt`
│   ├── frontend/                 React + TypeScript + Vite UI, Vitest tests, Playwright e2e specs
│   ├── android/                  Native Android companion app (Kotlin, Jetpack Compose, Gradle project)
│   └── ios/                      Native iOS companion app (SwiftUI, XcodeGen project)
├── tests/
│   ├── cli/                      Downloader CLI unit tests
│   └── backend/                  Backend unit and API tests
├── scripts/
│   ├── build/                    Nuitka single-file packaging script for the downloader CLI
│   └── deployment/               Windows local launcher (Start-OfflineCoursera.ps1)
├── docker/                       Dockerfiles, NAS Compose files
├── examples/                     Downloader usage examples
├── docs/
│   ├── README.md                 Documentation index (start here)
│   ├── architecture/             System design and this structure guide
│   ├── development/              Developer guides, API reference, testing and status records
│   ├── deployment/               Setup and NAS deployment procedures
│   ├── guides/                   User guide and screenshot gallery
│   ├── community/                FAQ, roadmap, onboarding, release process and launch drafts
│   ├── engineering/              Repository engineering knowledge (decisions, task state, evidence)
│   ├── investigations/           Historical investigation and validation reports
│   ├── releases/                 Version release notes
│   ├── screenshots/              Documentation screenshots grouped by purpose
│   │   ├── web/                  Web UI captures
│   │   ├── android/              Android app captures
│   │   └── cli/                  Downloader login/cookie/run helper images
│   └── LEGAL-AND-CONTENT-USAGE.md
├── data/                         Docker quick-start bind-mount placeholders (`library/`, `app/`)
├── .github/                      CI workflows, Dependabot, issue and PR templates
├── docker-compose.yml            Root quick-start Compose file
├── docker-compose.labs.yml       Optional offline JupyterLab Compose file
├── .env.example                  Example environment file for the root Compose stack
├── .dockerignore                 Docker build context exclusions (root build context)
├── pyproject.toml                Python package metadata (setuptools src layout)
├── MANIFEST.in                   Source distribution contents
├── .pre-commit-config.yaml       Formatter check (black)
├── .gitignore
├── README.md                     Primary project readme
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── CHANGELOG.md
└── LICENSE.txt
```

## Source code organization

| Path | Responsibility | Notes |
|---|---|---|
| `src/dl_coursera/` | Downloader engine: `Crawler.py`, `DLTaskGatherer.py`, `Downloader.py`, `define.py`, `markup.py`, `completeness.py`, `certificate.py`, `reading_audio.py`, `lti_notebooks.py`, `lib/`, `media_export/`, `resource/` | Installed as the `dl_coursera` package. `pyproject.toml` maps packages to `src/` (`package-dir = { "" = "src" }`); keep package data under `src/dl_coursera/resource/`. |
| `src/dl_coursera_run.py` | Downloader CLI (`dl_coursera` entry point) | Also executed directly by the backend download runner as `python src/dl_coursera_run.py`; the backend resolves it through `config.DOWNLOADER_SCRIPT`. |
| `src/backend/` | FastAPI app (`app/main.py`, `app/api/`, `app/services/`, models, schemas, security) and `requirements.txt` | `app/config.py` derives `SRC_DIR`, `REPO_ROOT`, `FRONTEND_DIST` (`src/frontend/dist`) and `DOWNLOADER_SCRIPT` from the file location. Runtime state goes to `src/backend/data/` locally (git-ignored) or `/data/app` in Docker. |
| `src/frontend/` | React + TypeScript + Vite UI | Self-contained npm project (`package.json`, lockfile, Vite/Vitest/Playwright configs). Components stay in `src/components/`, pages in `src/pages/`, helpers in `src/lib/`. Build output `dist/` is served by the backend. |
| `src/android/` | Native Android companion app | Independent Gradle project; open `src/android/` in Android Studio or run `gradlew` from that directory. Its `.gitignore` keeps local `local.properties`, `.gradle/` and `app/build/` out of Git. |
| `src/ios/` | Native iOS companion app | Independent XcodeGen project; CI generates the Xcode project and builds it from `src/ios/`. |

Module boundaries are preserved: the backend imports only the downloader CLI as a subprocess,
never internal downloader modules except through the installed package. Do not move files
between `src/backend/app/api`, `services`, `models` and `schemas` without a deliberate
architectural change.

## Tests

Tests live under `tests/`, separate from the source tree:

- `tests/cli/` holds the downloader CLI unit tests (`test_*.py`). `tests/__init__.py` adds
  `src/` to `sys.path` so the package imports from a checkout.
- `tests/backend/` holds the backend unit/API tests. `tests/backend/__init__.py` adds
  `src/backend/` to `sys.path` so tests import `app.*` and `tests.backend.support`.
- Frontend unit tests stay co-located with their components/pages as `*.test.ts(x)` and run
  with Vitest from `src/frontend/`.
- Playwright specs live in `src/frontend/e2e/`; they start the backend via
  `src/frontend/playwright.config.ts` (`cwd: '../backend'`).

Run from the repository root:

```bash
python -m unittest discover -s tests/cli -t . -v
python -m unittest discover -s tests/backend -t . -v
cd src/frontend && npm test && npm run build
```

## Scripts and examples

- `scripts/build/dl_coursera_nuitka.py` packages the CLI into a single-file executable with
  Nuitka. It resolves the repository root from its own location, adds `src/` to `PYTHONPATH`
  and writes output to `__data/` at the repository root.
- `scripts/deployment/Start-OfflineCoursera.ps1` is the Windows local launcher. It resolves
  the backend at `src/backend` and frontend at `src/frontend` relative to its own location; it
  can still be copied elsewhere as a forwarding shim as long as the repository layout is
  intact.
- `examples/` contains standalone downloader usage examples. They import the installed
  `dl_coursera` package.

## Documentation conventions

- Root `README.md` is the primary entry point. `docs/README.md` is the complete documentation
  index.
- Topic directories: `docs/architecture/` (design and structure), `docs/development/`
  (developer guides and references), `docs/deployment/` (installation and deployment),
  `docs/guides/` (end-user guides), `docs/community/` (community and launch material),
  `docs/engineering/` (project engineering records, decisions and task state),
  `docs/investigations/` (historical investigation reports), `docs/releases/` (release
  notes).
- Use relative Markdown links between documents. When a document moves, update its inbound
  and outbound links.
- Keep standard GitHub community files (`README.md`, `CONTRIBUTING.md`,
  `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `LICENSE.txt`) at the repository root.
- Keep `docs/engineering/` records append-only for history; update status/evidence in place
  when behavior changes.

## Screenshot storage conventions

Documentation screenshots are under `docs/screenshots/` and grouped by purpose:

| Directory | Purpose | Examples |
|---|---|---|
| `docs/screenshots/web/` | Current web UI captures used by the README and guides | `library.png`, `lesson-video.png`, `ibm-ai-workflow-quiz.png` |
| `docs/screenshots/android/` | Android companion app captures | `android-courses.png`, `android-player.png` |
| `docs/screenshots/cli/` | Downloader login/cookie/run helper images | `cookies.png`, `enroll.png`, `run.png` |

Rules:

- Use descriptive, lowercase, hyphenated filenames; prefer one consistent name per view and
  keep filenames stable when moving directories.
- Reference images with relative links from the document that embeds them (for example
  `../screenshots/web/library.png` from `docs/guides/`).
- `src/frontend/e2e/screenshots.spec.ts` writes regenerated captures to
  `docs/screenshots/web/`.
- Do not commit ad-hoc test artifacts, Playwright failure screenshots (`test-results/`,
  `playwright-report/`) or local investigation captures (`live_investigation/` is ignored).
  Only intentional reference images belong in `docs/screenshots/`.
- Check for duplicates and update every reference when a screenshot is moved.

## Build, deployment and CI configuration

- Keep `pyproject.toml`, `MANIFEST.in`, `.pre-commit-config.yaml`, `.gitignore`,
  `.dockerignore`, `docker-compose.yml`, `docker-compose.labs.yml`, `.env.example`, `.github/`
  and the standard community files at the repository root; toolchains expect them there.
- Docker assets other than the root Compose quick-start files live in `docker/`:
  - `docker/Dockerfile` — single-container image; build context is the repository root
    (`docker build -f docker/Dockerfile .` or `docker compose up -d --build`).
  - `docker/Dockerfile.labs` — JupyterLab image for notebook labs.
  - `docker/docker-compose.yml` — fixed-mount Synology NAS deployment (documented in
    `docs/deployment/nas-deployment.md`).
  - `docker/docker-compose.labs.yml` — NAS JupyterLab service.
- `data/` at the root only carries `.gitkeep` placeholders for the Docker quick-start bind
  mounts; never commit runtime databases or downloaded course archives.
- `.github/dependabot.yml` points to `/` (Python package), `/src/backend`, `/src/frontend` and
  `/docker`.

## Where new files should go

| New file | Location |
|---|---|
| Downloader module | `src/dl_coursera/` (subpackage for a new subsystem) |
| Backend router / service / model | `src/backend/app/api/`, `services/`, `models.py` / `schemas.py` |
| Frontend component / page / helper | `src/frontend/src/components/`, `pages/`, `lib/` |
| Downloader test | `tests/cli/test_<topic>.py` |
| Backend test | `tests/backend/test_<topic>.py` |
| Frontend unit test | next to the unit as `<name>.test.ts(x)` |
| End-to-end test | `src/frontend/e2e/` |
| Build or maintenance script | `scripts/build/` or `scripts/maintenance/` |
| Local launcher script | `scripts/deployment/` |
| Dockerfile / Compose deployment asset | `docker/` (except root quick-start `docker-compose*.yml`) |
| Documentation page | Matching `docs/<topic>/` directory; link it from `docs/README.md` |
| Documentation screenshot | `docs/screenshots/web/`, `android/` or `cli/` |
| Engineering decision / evidence | `docs/engineering/DECISIONS.md`, `TASK-STATE.md`, `KNOWN-ISSUES.md` |
| Historical investigation report | `docs/investigations/` |
| Android / iOS change | `src/android/`, `src/ios/` |

## Exceptions to the layout

- Native mobile apps keep their own complete project directories inside `src/android/` and
  `src/ios/` because Gradle and XcodeGen expect their project files at the app root; their
  launcher icons and bundled resources stay under their framework-specific `res/` and asset
  directories.
- There is no top-level `assets/` directory: the platform has no shared runtime image, icon or
  font assets outside the apps (the frontend uses inline/CSS assets, and Android launcher
  resources stay in `src/android/app/src/main/res/`).
- `docs/screenshots/cli/` retains the upstream downloader helper images (`cookies.png`,
  `enroll.png`, `run.png`) moved from the former `doc/` directory.
- `data/library/.gitkeep` and `data/app/.gitkeep` are tracked placeholders required by the
  root Docker Compose bind mounts.
- `live_investigation/` is an ignored local working directory and is not part of the tracked
  repository layout.
- `src/backend/data/`, `src/frontend/node_modules/`, `src/frontend/dist/`, Android build
  outputs and Python caches are generated locally and git-ignored.

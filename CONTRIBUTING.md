# Contributing to Coursera Offline Platform

Thank you for considering a contribution. This guide covers the development setup, repository
layout, test commands, conventions and pull-request expectations.

## Ways to contribute

- Report a bug or installation problem with the issue templates.
- Improve documentation or add a translation.
- Fix a bug or implement a roadmap item with a focused pull request.
- Share your deployment experience (NAS, Unraid, TrueNAS, Docker Desktop) in Discussions.

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md). Do **not** include cookies, personal
data or downloaded course material in issues, pull requests, screenshots or fixtures.

## Development environment

Requirements:

- Python 3.10+ (3.12 recommended)
- Node.js 18+ and npm
- Git
- Optional: Docker with Compose v2 for container builds
- Optional: `playwright` for the desktop browser login and the e2e suite
  (`python -m pip install -r src/backend/requirements-desktop.txt` installs it with the
  backend requirements; browser provisioning uses Microsoft Edge by default)

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform

# Downloader package (also provides the dl_coursera CLI)
python -m pip install -e ".[dev]"

# Backend (requirements-desktop.txt includes these plus Playwright for browser login)
python -m pip install -r src/backend/requirements-desktop.txt

# Frontend
cd src/frontend
npm ci
```

Run the app locally:

```bash
# terminal 1 — API on :8000
python -m uvicorn app.main:app --app-dir src/backend --reload --port 8000

# terminal 2 — Vite dev server on :5173 (proxies /api to :8000)
cd src/frontend && npm run dev
```

Or use the single-container build described in the [README](README.md#quick-install-docker-recommended).

## Repository structure

Full conventions and placement rules are in
[docs/architecture/repository-structure.md](docs/architecture/repository-structure.md).

| Path | Purpose |
|---|---|
| `src/dl_coursera/` | Downloader engine: crawler, task scheduler, media export, LTI notebook sync, reading audio |
| `src/dl_coursera_run.py` | Downloader CLI (`dl_coursera` entry point) |
| `src/backend/` | FastAPI app, SQLite models, importer, download jobs, quizzes, labs, learning APIs |
| `src/frontend/` | React + TypeScript + Vite UI, Vitest tests and Playwright e2e specs |
| `src/android/` | Native Android companion app (Kotlin, Jetpack Compose, Media3) |
| `src/ios/` | Native iOS companion app (SwiftUI, AVPlayer) |
| `tests/cli/` | Downloader CLI unit tests |
| `tests/backend/` | Backend unit and API tests |
| `scripts/build/` | Nuitka single-file build script for the downloader CLI |
| `scripts/deployment/` | Windows local launcher script |
| `docker/` | Single-container Dockerfile, labs Dockerfile and NAS Compose files |
| `examples/` | Downloader usage examples |
| `docs/` | Documentation index, architecture, development, deployment, guides, community, engineering records, investigations, releases and screenshots |
| `docs/engineering/` | Architecture, decisions, test evidence and task state (updated with noteworthy changes) |

## Running tests

```bash
# Downloader CLI tests (from repository root)
python -m unittest discover -s tests/cli -t . -v

# Backend tests (from repository root)
python -m unittest discover -s tests/backend -t . -v

# Frontend unit tests and production build (from src/frontend)
npm test
npm run build
```

Docker validation:

```bash
docker compose up -d --build
curl http://localhost:8484/api/health
```

The Playwright end-to-end specs in `src/frontend/e2e/` expect a local Microsoft
Edge installation (`msedge` channel) and a running server on `http://127.0.0.1:8000`.

Android unit tests require JDK 17 and the Android SDK:

```bash
cd src/android && ./gradlew :app:testDebugUnitTest     # Windows: gradlew.bat
```

iOS tests and the unsigned IPA artifact run on GitHub Actions (`.github/workflows/ios.yml`);
see `src/ios/BUILD-INSTALL.md`.

## Coding conventions

- **Python:** keep existing modules small and typed where practical; follow the style of the
  surrounding file (single quotes and compact helpers are used in the backend). Avoid new
  dependencies unless necessary; update `pyproject.toml`, `src/backend/requirements.txt`
  or `package.json` explicitly when you add one.
- **TypeScript/React:** keep components in `src/frontend/src/`; add or update
  Vitest tests for behavior changes; use the existing Tailwind classes and the `api.ts` client.
- **Database changes:** add migrations in `init_db()` in a backward-compatible way (new
  tables/columns, no destructive changes without a clear migration path); existing archives
  and learning progress must survive upgrades.
- **Filesystem safety:** any path derived from the database or a request must stay inside its
  allowed root using `app.security.resolve_within` / `resolve_relative`.
- **New UI strings:** add English keys to `src/frontend/src/i18n.tsx` and, when
  possible, translations for the supported locales. Do not replace untranslated text with raw
  keys; English is the fallback.
- **Legal hygiene:** never commit course downloads, cookies, tokens, databases or transcripts.

## Pull requests

Before opening a PR:

1. Rebase or merge the latest `main`; keep the change focused.
2. Run the relevant test suites and the frontend build; report skipped checks honestly.
3. Update documentation and `docs/engineering/DECISIONS.md` / `TASK-STATE.md` when behavior or
   deployment steps change.
4. Use the pull-request template: explain what changed, why, how it was tested, whether a
   database migration is involved and whether existing installations are affected.
5. Ensure CI (Platform CI, Security scan, iOS Build when relevant) is green.

Maintainers review for correctness, security, offline behavior, accessibility and accurate
documentation. Do not force-push or rewrite shared history.

## Reporting bugs and requesting features

Use the issue templates under `.github/ISSUE_TEMPLATE/`. Include:

- the commit or release version (`/api/health` shows the version),
- your deployment method (Docker Compose, manual, NAS) and OS,
- exact commands and the relevant log excerpt with cookies/tokens removed,
- whether the archive was created with `--quiz` / `--sync-missing`.

For questions, ideas and show-and-tell, use
[GitHub Discussions](https://github.com/FreemindTrader/coursera-offline-platform/discussions).

## License

By contributing you agree that your contributions are licensed under the MIT License
([LICENSE.txt](LICENSE.txt)).

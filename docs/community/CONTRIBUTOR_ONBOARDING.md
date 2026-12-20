# Contributor onboarding

A first-day path from clone to first merged pull request. Read
[CONTRIBUTING.md](../../CONTRIBUTING.md) for the full conventions; this page is the short
version.

## 1. Get the project running (about 15 minutes)

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform

# Downloader package + backend dependencies
python -m pip install -e ".[dev]"
python -m pip install -r src/backend/requirements.txt

# Frontend dependencies
cd src/frontend
npm ci
```

Start the API and the Vite dev server in two terminals:

```bash
# terminal 1 (repository root)
python -m uvicorn app.main:app --app-dir src/backend --reload --port 8000

# terminal 2
cd src/frontend && npm run dev
```

Open `http://localhost:5173`. With an empty data directory the library is empty; that is
expected. To exercise the import path, create a minimal archive or set
`COURSERA_LIBRARY_ROOT` to a local archive directory (never commit archives).

If you have Docker with Compose v2, the one-command path is also a good smoke test:

```bash
docker compose up -d --build
curl http://localhost:8484/api/health
```

## 2. Run the test suites

| Suite | Command | Where |
|---|---|---|
| Downloader CLI | `python -m unittest discover -s tests/cli -t . -v` | repository root |
| Backend API/services | `python -m unittest discover -s tests/backend -t . -v` | repository root |
| Frontend unit tests | `npm test` | `src/frontend` |
| Frontend production build | `npm run build` | `src/frontend` |

Run at least the suites that cover the area you change. Report skipped or failing checks
honestly in your pull request. The Playwright e2e specs are optional and need a local
Microsoft Edge installation.

## 3. Understand the layout

```text
src/
  dl_coursera/                   downloader engine (crawler, tasks, media export, LTI sync)
  dl_coursera_run.py             downloader CLI entry point
  backend/                       FastAPI app: models, importer, media, downloads, labs, progress
  frontend/                      React + TypeScript + Vite UI
  android/, ios/                 optional companion apps
tests/
  cli/                           downloader CLI unit tests
  backend/                       backend unit and API tests
scripts/
  build/                         Nuitka CLI packaging script
  deployment/                    Windows local launcher
docker/                          Dockerfiles and the fixed-mount NAS Compose files
docs/                            documentation index, guides, community, engineering, investigations
examples/                        downloader usage examples
```

Key backend entry points:

- `app/main.py` — FastAPI app, SPA fallback, startup import.
- `app/importer.py` — turns course archives into SQLite rows (read-only on the archive).
- `app/api/` — HTTP routers (`library`, `media`, `progress`, `downloads`, `settings`, ...).
- `app/database.py` — SQLAlchemy engine and additive schema migrations in `init_db()`.

Key frontend entry points:

- `src/main.tsx` — router and i18n provider.
- `src/api.ts` — typed API client.
- `src/pages/` — Library, My Courses, Course, Learn, Downloads, Settings, Current Learning.
- `src/i18n.tsx` — translation catalog and locale switcher.

More detail: [DEVELOPMENT.md](../development/DEVELOPMENT.md),
[docs/architecture/platform-architecture.md](../architecture/platform-architecture.md) and
[docs/engineering/ARCHITECTURE.md](../engineering/ARCHITECTURE.md).

## 4. Pick a first task

Start with [GOOD_FIRST_ISSUES.md](GOOD_FIRST_ISSUES.md). Each candidate lists the scope,
files and acceptance checks. If you want to work on something else, open an issue first so
we can agree on the scope before you write code.

Good areas for newcomers:

- Documentation and screenshots of a deployment you actually ran.
- Shell translations and native-speaker proofreading (see [TRANSLATIONS.md](TRANSLATIONS.md)).
- Small frontend accessibility and keyboard fixes.
- Focused backend tests for uncovered edge cases.

## 5. Make the change

1. Create a branch: `git switch -c fix/short-description`.
2. Keep the change focused; avoid unrelated formatting churn.
3. Add or update tests for behavior changes.
4. If you touched deployment, configuration or behavior, update the relevant docs and note it
   in `docs/engineering/TASK-STATE.md` (and `DECISIONS.md` for durable decisions).
5. Run the relevant tests and the frontend build.

## 6. Open the pull request

- Fill in `.github/pull_request_template.md`: what changed, why, how it was tested, database
  migration impact and upgrade impact.
- Make sure CI (Platform CI and Security scan) is green.
- Never include cookies, tokens, personal data, archives or downloaded course content in a
  commit, test fixture, screenshot or issue.
- Do not force-push or rewrite shared history.

## 7. Where to ask questions

- Open a [GitHub Discussion](https://github.com/FreemindTrader/coursera-offline-platform/discussions)
  for setup help, design questions or showcase posts.
- Open an issue with the matching template for bugs, installation problems and documentation
  gaps.
- Security issues go through [SECURITY.md](../../SECURITY.md), never a public issue.

# Setup

## Prerequisites

| Requirement | Version used | Purpose |
|---|---|---|
| Python | 3.12.14 (`%USERPROFILE%\.conda\envs\00-Ian-AI\python.exe`) | Backend |
| Node.js / npm | 24.18.0 / 12.0.1 | Frontend build, unit tests, Playwright |
| Microsoft Edge | installed | Playwright channel (`msedge`); no browser download |
| `dl_coursera` checkout | this repository | Downloader invoked by the download manager |
| Coursera archive | `C:\Coursera\Archive` | Source of the library |

Desktop Python packages are listed in `src/backend/requirements-desktop.txt`, which includes
`src/backend/requirements.txt` plus `playwright` for the interactive Coursera login window:

```powershell
& "$env:USERPROFILE\.conda\envs\00-Ian-AI\python.exe" -m pip install -r src\backend\requirements-desktop.txt
```

Install into the exact interpreter that runs the launcher/backend (`OFFLINE_PLATFORM_PYTHON`
when set, otherwise the `00-Ian-AI` environment). Do not install Playwright into a different
Python or user site; the backend imports it from its own runtime. Microsoft Edge is the default
login browser channel (`msedge`), so no browser download is needed when Edge is installed. On
machines without Edge, also provision Playwright's bundled Chromium:

```powershell
& "$env:USERPROFILE\.conda\envs\00-Ian-AI\python.exe" -m playwright install chromium
```

## Docker quick start

From the repository root, Docker Compose builds the frontend, backend and downloader into a
single image and stores all persistent data under `./data`:

```bash
cp .env.example .env        # optional: change port, data dir, auth defaults
docker compose up -d --build
curl http://localhost:8484/api/health
```

The container does not include Playwright or a desktop browser, so the interactive browser
login window is unavailable inside Docker. In the web UI open **Settings → Advanced**, paste
a Netscape cookies file (or the `CAUTH` cookie value) and click **Save cookies file**.
Interactive login remains available in the desktop installation below once
`src/backend/requirements-desktop.txt` is installed into the backend interpreter (or, for a
manual setup, `pip install playwright` plus `playwright install chromium` if Edge is absent).

## First run

From the repository root:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\deployment\Start-OfflineCoursera.ps1
```

The launcher:

1. chooses Python (`OFFLINE_PLATFORM_PYTHON`, then the `00-Ian-AI` conda env, then `python`
   on `PATH`) and checks that `fastapi`, `uvicorn` and `playwright` import; if `playwright` is
   missing it stops with the exact `pip install -r src\backend\requirements-desktop.txt`
   command for that interpreter;
2. builds the frontend with npm if `src\frontend\dist\index.html` is missing or `-Rebuild` is
   passed;
3. serves the API and the built SPA on `http://127.0.0.1:8000`, opening the default browser
   once `/api/health` answers;
4. runs uvicorn in the foreground — close the window or press `Ctrl+C` to stop it.

Options:

```powershell
.\scripts\deployment\Start-OfflineCoursera.ps1 -Port 8010 -NoBrowser
.\scripts\deployment\Start-OfflineCoursera.ps1 -Rebuild
```

There is also a convenience copy at `C:\Coursera\Start-OfflineCoursera.ps1` that forwards to
this repository checkout.

### Recovering an existing desktop installation (reconnect shows "Playwright is not installed")

Existing checkouts may predate `requirements-desktop.txt`, or the launcher may have selected a
Python that has the base backend packages but no Playwright. Stop the platform, then install the
desktop requirements into the same interpreter (substitute `OFFLINE_PLATFORM_PYTHON` if you set
it):

```powershell
& "$env:USERPROFILE\.conda\envs\00-Ian-AI\python.exe" -m pip install -r src\backend\requirements-desktop.txt
# Only when Microsoft Edge is not installed:
& "$env:USERPROFILE\.conda\envs\00-Ian-AI\python.exe" -m playwright install chromium
```

Restart the launcher and click **Reconnect to Coursera**. No browser profile or cookie is
deleted; sign in and complete MFA in the window as usual. If the login fails with "Could not
launch a Coursera login browser", install Edge or run the `playwright install chromium` command
shown in the message. Docker installations cannot open a desktop browser; use **Settings →
Advanced** cookie import instead.

## Development mode

Two terminals, with hot reload:

```powershell
# terminal 1 — API on 8000
cd src\backend
& "$env:USERPROFILE\.conda\envs\00-Ian-AI\python.exe" -m uvicorn app.main:app --reload --port 8000

# terminal 2 — Vite on 5173, proxying /api to 8000
cd src\frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. FastAPI's interactive documentation is at
`http://127.0.0.1:8000/docs`.

## Configuration

Defaults live in `src/backend/app/config.py` and can be overridden by environment variables
before the backend starts:

| Variable | Default | Meaning |
|---|---|---|
| `COURSERA_LIBRARY_ROOT` | `C:\Coursera` | Root scanned for courses and assets |
| `COURSERA_MEDIA_ROOT` | `C:\Coursera\Jellyfin` | Exported media / artwork root |
| `COURSERA_COOKIES_PATH` | `C:\Coursera\CourseraCookies.txt` | Cookies file used by the downloader |
| `DL_COURSERA_PYTHON` | current interpreter | Python used to run `src/dl_coursera_run.py` |
| `OFFLINE_PLATFORM_DATA` | `src\backend\data` | Manifests, logs and the SQLite database |
| `OFFLINE_PLATFORM_DB` | `data\platform.db` | Database URL override |
| `OFFLINE_PLATFORM_NO_AUTO_IMPORT` | unset | Set to `1` to skip the startup import |
| `OFFLINE_PLATFORM_PYTHON` | unset | Interpreter used by the launcher and Playwright |
| `OFFLINE_PLATFORM_AUTH_BROWSER` | `msedge` | Login browser channel; empty uses Playwright's bundled Chromium (`playwright install chromium` required) |

Values changed in the **Settings** page are stored in the database and take precedence over
the defaults above, including `download_dir` (default `C:\Coursera\Archive`). The settings
page never renders cookie file contents, only the path and whether the file exists.

## Library layout

The importer understands both the current and the older cache layouts:

- Certificate groups created with `--spec` carry `collection_title` / `collection_slug`, so
  child courses are grouped under one heading in the library.
- A course directory contains per-module lesson items; each lesson is classified as `video`,
  `audio`, `reading`, `quiz`, `attachment` or `unavailable`.
- Subtitles are discovered from the archive; SRT is converted to WebVTT on demand.
- Exported Jellyfin posters are used as course artwork when present, otherwise the library
  falls back to initials.

## Startup import

On startup, if the database has no courses and `OFFLINE_PLATFORM_NO_AUTO_IMPORT` is not `1`,
the backend imports the configured library root. Re-run an import at any time:

```powershell
curl -X POST http://127.0.0.1:8000/api/library/rescan
```

To import a specific directory inside the library root:

```powershell
curl -X POST http://127.0.0.1:8000/api/library/import -H "Content-Type: application/json" -d "{\"path\":\"C:\\Coursera\\Archive\\ibm-rag-and-agentic-ai\"}"
```

Paths outside the library root are rejected with `403`.

## Resetting the platform

The archive is never written to. To reset only the platform state:

1. stop the server;
2. delete `src\backend\data\platform.db` (progress, settings, download job history);
3. optionally delete `src\backend\data\manifests` and `src\backend\data\logs`;
4. start the launcher again — an empty database triggers a fresh import.

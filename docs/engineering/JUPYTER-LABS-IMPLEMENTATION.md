# Jupyter lab notebooks — implementation and deployment

Delivered slice (2026-12-18, branch `main`): notebooks that Coursera ships inside
ZIP supplements are extracted, classified and launchable in a private local
JupyterLab container. No Coursera API is invented; the existing downloader keeps
fetching the ZIPs exactly as before.

Status: `INTEGRATION VERIFIED` on the NAS deployment (see "Verification
executed" below). The code changes beyond commit `84c16c7` were applied and
verified on the NAS and committed on `main` as `78db847` (plus the
documentation/README follow-up); see `TASK-STATE.md` for Git state.

## Components

- `offline_platform/backend/app/services/labs.py` — extracts `.ipynb` plus
  supporting files from ZIP attachments into `OFFLINE_PLATFORM_DATA/labs/<hash>/`.
  Preserves relative paths, rejects path traversal and macOS `._`/`__MACOSX`
  stubs, caps uncompressed size at 100 MB, is idempotent (user edits survive
  rescans), and writes `lab-index.json` recording notebooks, assets and missing
  referenced data files. When `OFFLINE_PLATFORM_LABS_OWNER` (numeric `UID:GID`)
  is set and the process has permission, the extracted directory is chowned so
  the non-root JupyterLab user can edit it after future rescans.
- `offline_platform/backend/app/services/importer.py` — adds a `notebook`
  resource for each extracted notebook; a lesson with no other primary media
  becomes `lesson_type='notebook'`. Notebooks are excluded from the archive
  manifest because they are derived data in the app data directory.
- `offline_platform/backend/app/api/routes_labs.py` — `GET /api/labs/lesson/{id}`
  returns notebooks, assets, missing files and environment state. The
  environment is `ready` when the shared token file exists and JupyterLab
  answers an authenticated `/api/status`, `jupyter-unavailable` when not
  reachable, and `not-configured` when the token file is missing.
  `POST /api/labs/lesson/{id}/start` validates that the notebook stays under the
  lab root and returns a tokenized URL for the requested notebook
  (`OFFLINE_PLATFORM_LABS_URL/lab/tree/<relative>?token=<token>`), or HTTP 503
  with a clear message when JupyterLab is not ready. The backend does not invoke
  Docker and needs no Docker socket.
- `offline_platform/docker/docker-compose.labs.yml` — always-on JupyterLab
  service `coursera-jupyterlab` in Compose project `coursera-labs` (separate from
  the platform stack so `--remove-orphans` cannot touch it). It builds
  `offline_platform/docker/Dockerfile.labs` as image
  `coursera-jupyterlab-labs:local`, mounts the whole persistent labs root
  read-write, and publishes `${LABS_BIND_HOST:-127.0.0.1}:8888:8888`. Inside the
  container JupyterLab listens on `0.0.0.0:8888` with token authentication and
  `allow_remote_access=True`; the host binding defaults to loopback and on the
  NAS is set to the private LAN address `10.86.12.88`. The service uses a
  dedicated bridge network (`coursera-labs_labs-internal`, not `internal: true`
  because Docker does not publish ports on an internal network), drops all
  capabilities, sets `no-new-privileges`, mounts `/tmp` as tmpfs, and checks
  health with an authenticated `/api/status` request.
- `offline_platform/docker/Dockerfile.labs` — `jupyter/base-notebook:python-3.11`
  with build-time `pip install aif360==0.6.1` (which brings numpy, pandas,
  scikit-learn, scipy, matplotlib). It also downloads the AIF360 German Credit
  raw files (`german.data`, `german.doc`) at build time into
  `aif360/data/raw/german/`, because AIF360 does not bundle datasets. Runtime
  execution requires no downloads.
- `offline_platform/docker/docker-compose.yml` (platform) — passes
  `OFFLINE_PLATFORM_LABS_URL`, `OFFLINE_PLATFORM_LABS_TOKEN_FILE=/data/app/labs-token`
  and `OFFLINE_PLATFORM_LABS_OWNER=1000:100` to the platform backend.
- `offline_platform/frontend/src/components/LaunchLab.tsx` — "Launch Lab" button
  shown on lessons with a notebook resource; handles missing data files and
  environment errors with readable messages.
- `offline_platform/frontend/src/api.ts` — `fetchLab` / `startLab`.

## Actual NAS deployment

### Host and tooling

- Host `dgnas`, private IP `10.86.12.88` (Synology NAS, SSH user `tonyfreemind`,
  authorized key authentication).
- Docker Engine 24.0.2; Docker Compose v2.20.1-6047-g6817716.
- Docker daemon is accessed on the NAS only with `sudo` (the socket is
  `root:root`; no `docker` group exists). No credentials are stored in the repo
  or in this document.
- Source used by Compose: `/volume1/docker/00-Docker/coursera-offline/src`
  (working tree synced from the local repository).

### Containers

| Container | Image | Compose project | Port binding | Status |
|---|---|---|---|---|
| `coursera-offline-platform` | `coursera-offline-platform:latest` | `docker` (`offline_platform/docker/docker-compose.yml`) | `0.0.0.0:8484->8000/tcp` | running, healthy |
| `coursera-jupyterlab` | `coursera-jupyterlab-labs:local` | `coursera-labs` (`offline_platform/docker/docker-compose.labs.yml`) | `10.86.12.88:8888->8888/tcp` | running, healthy |

Networks: the platform uses the existing `docker_default` bridge; JupyterLab uses
`coursera-labs_labs-internal`. No named Docker volumes are used for labs: all
data is bind-mounted from the NAS filesystem.

### Persistent storage

| Purpose | NAS path | Container path | Mode |
|---|---|---|---|
| Extracted labs / notebooks / datasets | `/volume1/docker/00-Docker/coursera-offline/appdata/labs` | platform `/data/app/labs`; JupyterLab `/home/jovyan/work` | rw |
| Platform database | `/volume1/docker/00-Docker/coursera-offline/appdata` | `/data/app` | rw |
| Course archive / media | `/volume1/docker/00-Docker/coursera-offline/library` | `/data/library` | rw (platform), ro (JupyterLab not mounted here) |
| Shared Jupyter token (platform side) | `/volume1/docker/00-Docker/coursera-offline/appdata/labs-token` | `/data/app/labs-token` | mode 600, value not recorded |
| Compose env file (JupyterLab side) | `/volume1/docker/00-Docker/coursera-offline/labs.env` | consumed by Docker Compose | mode 600, value not recorded |
| Optional dependency overlay | `/volume1/docker/00-Docker/coursera-offline/lab-requirements` | `/opt/lab-requirements` | ro |

`labs.env` defines `LABS_TOKEN`, `LABS_NOTEBOOK_DIR=/volume1/docker/00-Docker/coursera-offline/appdata/labs`,
`LABS_BIND_HOST=10.86.12.88` and `LABS_REQUIREMENTS_DIR=/volume1/docker/00-Docker/coursera-offline/lab-requirements`.
The token value itself is never printed in logs or documentation.

Original downloaded course archives are never modified: notebook-bearing ZIPs
are extracted read-only from the archive into the persistent `appdata/labs`
workspace, and edits happen in that workspace copy.

### Permissions note

On this Synology bind mount, a directory whose host mode appeared as `777` was
seen inside the container as `555` for UID 1000 until ownership was changed to
`1000:100` and write bits applied (`chown -R 1000:100` plus `chmod -R u+rwX` on
`appdata/labs`). The platform now sets `OFFLINE_PLATFORM_LABS_OWNER=1000:100`, so
subsequent extraction/rescans chown the lab tree back to the JupyterLab user;
this was verified by triggering `POST /api/library/rescan` after the change and
observing all lab entries as `jovyan:users` in the JupyterLab container.

### Environment variables

| Variable | Consumer | NAS value |
|---|---|---|
| `OFFLINE_PLATFORM_LABS_URL` | platform backend (URL returned by `POST .../start`, base for reachability check) | `http://10.86.12.88:8888` |
| `OFFLINE_PLATFORM_LABS_TOKEN_FILE` | platform backend | `/data/app/labs-token` |
| `OFFLINE_PLATFORM_LABS_OWNER` | platform extraction | `1000:100` |
| `LABS_TOKEN` | JupyterLab token / healthcheck (via `labs.env`) | generated secret, stored only on NAS |
| `LABS_NOTEBOOK_DIR` | JupyterLab bind mount source (via `labs.env`) | `/volume1/docker/00-Docker/coursera-offline/appdata/labs` |
| `LABS_BIND_HOST` | host IP for published port 8888 (via `labs.env`) | `10.86.12.88` |
| `LABS_REQUIREMENTS_DIR` | read-only overlay mount source (via `labs.env`) | `/volume1/docker/00-Docker/coursera-offline/lab-requirements` |

## Operations

Run from the NAS source checkout with the repository working tree present.

```sh
cd /volume1/docker/00-Docker/coursera-offline/src

# Build/start the platform (includes backend + built frontend)
sudo docker compose -f offline_platform/docker/docker-compose.yml up -d --build

# Build/start JupyterLab
sudo docker compose --env-file /volume1/docker/00-Docker/coursera-offline/labs.env \
  -f offline_platform/docker/docker-compose.labs.yml up -d --build

# Restart only JupyterLab (persistent labs untouched)
sudo docker compose --env-file /volume1/docker/00-Docker/coursera-offline/labs.env \
  -f offline_platform/docker/docker-compose.labs.yml restart

# Health and status
sudo docker ps --filter name=coursera --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
sudo docker inspect coursera-jupyterlab --format "{{.State.Status}} {{.State.Health.Status}}"
sudo docker inspect coursera-offline-platform --format "{{.State.Status}} {{.State.Health.Status}}"
```

If the shared token must be rotated, generate a new random value, update both
`appdata/labs-token` and `LABS_TOKEN` in `labs.env` (mode 600), recreate
JupyterLab and restart the platform. Do not print the value.

### Backup considerations

- Back up `/volume1/docker/00-Docker/coursera-offline/appdata` (includes
  `platform.db`, extracted `labs/` with user-edited notebooks, and `labs-token`),
  `/volume1/docker/00-Docker/coursera-offline/labs.env` and the optional
  `lab-requirements/` directory.
- The course `library/` archive is already the source of record and is not
  modified by the lab feature.
- JupyterLab has no named Docker volume; there is nothing to snapshot on the
  Docker side.
- Losing `labs.env` only loses the token; reusing the existing `labs-token`
  file or rotating both files restores access without touching notebooks.

### Rollback procedure

- Code/config rollback: revert the later changes (or redeploy commit `84c16c7`
  config) and rebuild the platform stack; JupyterLab can be stopped with
  `sudo docker compose --env-file ... -f offline_platform/docker/docker-compose.labs.yml down`
  (this removes the container/network, not the persistent `appdata/labs` files).
- Never use `docker compose down -v`, do not prune volumes, and do not delete
  `appdata/labs` or the course archive.
- Existing platform functionality is independent of the labs stack: stopping
  JupyterLab only makes `/api/labs/.../start` return HTTP 503 with a readable
  reason.

## Verification executed

Evidence collected on the NAS on 2026-12-18 (tokens redacted in all output).

- **Compose validation — PASS.** Both compose files rendered on the NAS with
  `docker compose ... config`. Labs stack renders project `coursera-labs`,
  container `coursera-jupyterlab`, image `coursera-jupyterlab-labs:local`,
  published port `10.86.12.88:8888` (`host_ip: 10.86.12.88`), JupyterLab
  arguments `--ServerApp.ip=0.0.0.0` and `--ServerApp.allow_remote_access=True`,
  and has no Docker socket mount.
- **Container startup — PASS.** `coursera-offline-platform` runs with health
  `healthy` and `0.0.0.0:8484->8000/tcp`; `coursera-jupyterlab` runs with health
  `healthy` and `10.86.12.88:8888->8888/tcp`.
- **JupyterLab health and authentication — PASS.** Authenticated `/api/status`
  returns 200 (used by the container healthcheck and the backend readiness
  check); unauthenticated `GET http://10.86.12.88:8888/api/status` returns
  HTTP 403.
- **Library rescan/import — PASS.** `POST /api/library/rescan` completed in
  5.61 s with `courses=100, modules=450, lessons=5937, resources=7810`,
  `errors=[]`; 30 notebook resources were extracted (course 15 AIF360 lesson
  1150 among them), and lab ownership stayed `jovyan:users` afterward.
- **Platform-to-JupyterLab launch — PASS.** From live API:
  `GET /api/labs/lesson/1150` → `environment=ready`,
  `notebook=AIF360-tutorial.ipynb`, `missing=0`;
  `POST /api/labs/lesson/1150/start` → HTTP 200 with
  `http://10.86.12.88:8888/lab/tree/310f066d236f3c5c/AIF360-tutorial.ipynb?token=<redacted>`.
  The notebook content API returned the valid notebook with 12 cells.
- **Python kernel execution — PASS.** A real Jupyter kernel (started through the
  Jupyter server API for the opened notebook) executed `import sys`, printed
  `sys.version` and `os.getcwd()`, computed `2 + 2 == 4` and printed
  `Jupyter execution verified`; the notebook session's working directory was
  `/home/jovyan/work/310f066d236f3c5c` and listed the lab files.
- **Real Coursera notebook — PASS.** Representative cells from
  `AIF360-tutorial.ipynb` executed successfully in the kernel: imports
  (`numpy`, `aif360.datasets`, `aif360.metrics`, `aif360.algorithms.preprocessing`),
  `GermanDataset` construction and split, `BinaryLabelDatasetMetric`, and
  `Reweighing.fit_transform`. The notebook's own runtime `pip install` cell was
  intentionally not executed because it requires internet; its dependencies are
  preinstalled in the image.
- **Dataset access — PASS.** `GermanDataset` loads the German Credit data
  preinstalled in the image at `aif360/data/raw/german/` (baked at build time).
  The lab index for the AIF360 lesson reports `missing=0`.
- **Persistence — PASS.** Created
  `310f066d236f3c5c/PROJECT-IAN-PERSISTENCE-TEST.ipynb` with the cell
  `PROJECT_IAN_PERSISTENCE_TEST = "verified"`, restarted only the JupyterLab
  container (`docker compose ... restart`), and reopened the file: it still
  existed with the same cell content and remained editable by the Python kernel.
  On-disk path: `/volume1/docker/00-Docker/coursera-offline/appdata/labs/310f066d236f3c5c/PROJECT-IAN-PERSISTENCE-TEST.ipynb`.
  The test notebook later also recorded an Android-browser-executed cell
  (`print(6*7)` → `42`, execution count 2) that persisted after save.
- **Offline execution — PASS (controlled).**
  1. Kernel-level: in a live kernel, `socket.socket.connect` was replaced to
     reject any non-loopback destination, an external `urllib` fetch was
     blocked, and the real AIF360 pipeline (`GermanDataset`, metric,
     `Reweighing`) still executed with outbound connections denied.
  2. Network-level: a one-off container on the same image was run with
     `docker run --rm --network none ... python -c ...`; the same AIF360
     computation completed with exit 0 and output
     `NO_NETWORK_RESULT (700, 57) -0.147765 0.0`, proving no network access is
     needed for execution.
- **Android browser — PASS (emulator).** Android AVD `coursera_test`
  (`sdk_gphone64_x86_64`) with Chrome, reached the NAS over the private LAN:
  opened `http://10.86.12.88:8484/courses/15/learn/1150`, tapped **Launch Lab**,
  JupyterLab opened and authenticated via the tokenized URL, the AIF360 notebook
  rendered, the persistence notebook was opened and edited, a code cell was
  executed (`print(6*7)` → `42`), the notebook was saved, and after
  force-stopping and reopening Chrome the file browser listed the edited
  notebook (modified 1 minute ago) and it reopened. The device was an emulator
  (physical Android hardware not tested).
- **Regression — PASS.**
  - Backend unit suite: `Ran 134 tests ... OK` (local; run after the
    owner-apply change).
  - Frontend: `Test Files 5 passed (5)`, `Tests 24 passed (24)`.
  - Frontend production build: `tsc --noEmit && vite build` succeeded
    (exit 0).
  - `git diff --check`: exit 0.
  - Live NAS platform checks: `/api/health` 200; `/api/library/courses` 200 with
    96 courses; `/api/library/courses/15` 200; lesson resources 200; video file
    Range request `bytes=0-1023` → HTTP 206 with 1024 bytes; subtitles 200
    (WebVTT); reading 200 (HTML); progress 200; lab info/start 200; SPA routes
    `/` and `/courses/15/learn/1150` 200.
  - Platform container health: `healthy`.

## Known limitations

- The base image provides Python 3.11, JupyterLab, `aif360==0.6.1` and its
  scientific dependencies. Other courses may need additional packages; these
  must be pre-provisioned in the image (extend `Dockerfile.labs` and rebuild).
  The read-only `/opt/lab-requirements` mount is available for local
  requirements/wheels, but nothing installs from it automatically at runtime,
  and no runtime network installation is performed.
- The notebook's own cells that call `pip install` or download data at runtime
  still fail in offline execution by design; the AIF360 case was handled by
  preinstalling the dependency and dataset at image build time, which required
  internet during the image build only.
- Only ZIP attachments containing `.ipynb` are expanded. LTI labs whose
  authorized description returns an `.ipynb` URL are now fetched by
  `--sync-missing` and stored as ZIP supplements (seven IBM RAG notebooks);
  other workspace-only labs (`ungradedLab` without an accessible ZIP or
  authorized notebook URL) remain labelled "Not downloaded" by the completeness
  audit.
- JupyterLab is reachable only at the private NAS address `10.86.12.88:8888`
  with token authentication; it is not exposed publicly and not behind the
  platform reverse proxy. Any change to the NAS LAN IP requires updating
  `OFFLINE_PLATFORM_LABS_URL` and `LABS_BIND_HOST`/`labs.env` together.
- Android verification was performed on an emulator, not physical Android
  hardware; JupyterLab's desktop-oriented interface is cramped on a phone
  (a restored split workspace made it narrower), though navigation, editing,
  execution and saving worked.
- Missing data files referenced by notebooks are recorded in `lab-index.json`
  and shown in the UI rather than fabricated. Since 2026-12-20 `--sync-missing`
  also downloads public `http(s)` data files (`.csv/.tsv/.json/.txt`, max 20 MB
  each) referenced in notebook cells into the notebook ZIP, saved by basename,
  and `labs._referenced_files()` only counts filenames near file-access calls.
  IBM RAG notebook assets `classification-dataset.csv`, `regression-dataset.csv`
  and `student-mat.csv` were fetched this way and the IBM RAG notebook lessons
  re-indexed without missing assets; `GET /api/labs/lesson/38480` reports
  `environment=ready, missing=[]`.
- The code changes for the NAS integration (`routes_labs.py`, `labs.py`,
  `test_labs_api.py`, `Dockerfile.labs`, both compose files) were deployed and
  verified on the NAS and committed as `78db847`; the local working tree was
  clean and synced with `origin/main` after the push.

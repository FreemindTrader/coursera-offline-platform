# Jupyter lab notebooks — implementation and deployment

Delivered slice (2026-12-18, branch `main`): notebooks that Coursera ships inside
ZIP supplements are extracted, classified and launchable in a private local
JupyterLab container. No Coursera API is invented; the existing downloader keeps
fetching the ZIPs exactly as before.

## Components

- `offline_platform/backend/app/services/labs.py` — extracts `.ipynb` plus
  supporting files from ZIP attachments into `OFFLINE_PLATFORM_DATA/labs/<hash>/`.
  Preserves relative paths, rejects path traversal and macOS `._`/`__MACOSX`
  stubs, caps uncompressed size at 100 MB, is idempotent (user edits survive
  rescan), and writes `lab-index.json` recording notebooks, assets and missing
  referenced data files.
- `offline_platform/backend/app/services/importer.py` — adds a `notebook`
  resource for each extracted notebook; a lesson with no other primary media
  becomes `lesson_type='notebook'`. Notebooks are excluded from the archive
  manifest because they are derived data in the app data directory.
- `offline_platform/backend/app/api/routes_labs.py` —
  `GET /api/labs/lesson/{id}` (notebooks, assets, missing files, Docker status)
  and `POST /api/labs/lesson/{id}/start` (starts the lab container with a
  generated token, validates the path stays under the lab root, returns a
  loopback URL with the token). It returns 503 with a clear message when Docker
  is unavailable or the compose file is absent.
- `offline_platform/docker/docker-compose.labs.yml` — JupyterLab bound to
  `127.0.0.1:8888`, token auth, internal-only network, one lesson directory
  mounted read-write, optional read-only requirements overlay, no new privileges.
- `offline_platform/frontend/src/components/LaunchLab.tsx` — "Launch Lab" button
  shown on lessons with a notebook resource; handles missing data files and
  environment errors with readable messages.
- `offline_platform/frontend/src/api.ts` — `fetchLab` / `startLab`.

## Deployment (NAS)

1. Keep `offline_platform/docker/docker-compose.labs.yml` in the repo clone.
2. Create a read-only requirements overlay if a course needs extra Python
   packages:
   ```
   mkdir -p /volume1/docker/00-Docker/coursera-offline/lab-requirements
   # place requirements.txt and/or local wheels there (e.g. pandas, numpy)
   ```
   Set `LABS_REQUIREMENTS_DIR` to that path when starting the lab. No automatic
   network install is performed: packages must be pre-provisioned in the image
   or supplied as local wheels in the overlay.
3. No manual service startup is needed: `POST /api/labs/lesson/{id}/start`
   runs `docker compose -f ... up -d` with `LABS_NOTEBOOK_DIR`, `LABS_TOKEN` and
   `LABS_NAME` set by the backend. The container is reused across launches;
   restarting with a new lesson remounts the notebook directory.
4. For browser access from another device on the NAS LAN, set
   `LABS_BIND_HOST` to a private LAN address (for example the NAS IP) in the
   platform environment and set `OFFLINE_PLATFORM_LABS_URL` to the matching
   `http://<address>:8888`. Leave both at their defaults for host-only access.
5. Stop with `docker compose -f offline_platform/docker/docker-compose.labs.yml down`.

Persistence: notebooks are written inside `OFFLINE_PLATFORM_DATA/labs/...`, which
on the NAS is `/data/app` — already a persistent bind mount. Edits survive
container restarts and library rescans.

Security: by default JupyterLab binds to loopback and is reachable only from the
Docker host; the browser opens the tokenized URL returned by the lab API. No
unauthenticated public exposure. `LABS_BIND_HOST` must never be set to a public
interface. The container has no Docker socket, drops all capabilities and uses an
internal-only network. Per-course dependency overlays are mounted read-only.

## Verification executed

- Backend: `python -m unittest discover -s tests -t .` -> **132 tests OK**
  (includes 6 extraction tests and 4 lab API tests, with Docker mocked).
- Frontend: `npm test` -> **24 tests passed** (includes Launch Lab rendering tests);
  `npm run build` -> `tsc --noEmit && vite build` succeeded.
- Real archive extraction: `AIF360-tutorial.ipynb.zip` -> one valid notebook
  (34,492 bytes, 12 cells) after filtering macOS resource-fork stubs.
- Lab API with a synthetic notebook ZIP: `GET /api/labs/lesson/{id}` returned the
  notebook, assets and empty missing list; `POST .../start` returned 503 when
  Docker was unavailable, as designed.

## Known limitations

- Notebook execution and persistence inside JupyterLab were **not** executed in
  this task: Docker is not installed on the workstation (`docker: command not
  found`). The compose service must be validated on the NAS Docker host.
- Per-course Python packages must be pre-provisioned into the read-only overlay;
  installing them at runtime requires internet, which this platform avoids.
- Only ZIP attachments containing `.ipynb` are expanded. Truly external
  workspace-only labs (`ungradedLab` without a ZIP supplement) are not covered;
  those remain labelled "Not downloaded" by the completeness audit.
- The launch URL and compose bind use `127.0.0.1` by default. Android browsers on
  another device need both `OFFLINE_PLATFORM_LABS_URL` and `LABS_BIND_HOST` set to
  the NAS LAN address — not validated here.
- Notebook code may reference files Coursera withheld; missing references are
  listed in the UI and in `lab-index.json` rather than silently ignored.

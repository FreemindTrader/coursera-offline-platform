# Investigation: integrating Coursera Jupyter labs (Project Ian)

Repository: `FreemindTrader/coursera-offline-platform` · Branch `main` ·
Commit `4e5b3e4` · Date 2026-12-18 · SOP: SOP-000/001/002 v1.0 (read before work).
Scope: read-only source + read-only runtime probes. No production files changed;
no commits made in this investigation.

## Questions

1. Does either codebase download Jupyter notebooks or lab assets?
2. What is the course download / import pipeline, and where would notebooks enter?
3. Can the live authenticated session acquire a real notebook workspace today?
4. What can be reused, and what is genuinely blocked?

## Classification legend

`SOURCE-VERIFIED` (exact file:line), `RUNTIME-VERIFIED` (command + output),
`INFERRED`, `UNKNOWN` (missing evidence named), `UNSUPPORTED` (positive absence).

## Findings

| # | Claim | Class | Evidence |
|---|---|---|---|
| 1 | The platform never fetches individual lesson resources from Coursera. It runs the bundled `dl_coursera_run.py` CLI per course, then scans the resulting archive with `services/importer.py`, then serves local files. | SOURCE-VERIFIED | `offline_platform/backend/app/services/downloads.py:36-88, 177-296`; `routes_library.py:165-176`; `importer.py:749-860` |
| 2 | `.ipynb` is recognized only as a generic attachment (MIME `application/x-ipynb+json`); no notebook lesson type, renderer, or endpoint exists. | SOURCE-VERIFIED | `importer.py:47, 58, 71`; `frontend/src/components/ui.tsx:58-65`; `players.tsx:323-345` |
| 3 | The bundled legacy downloader explicitly skips `notebook` and `ungradedLab` item types; they become `skippedItems`, not downloads. | SOURCE-VERIFIED | `dl_coursera/Crawler.py:28-37, 606-630, 709-717`; `dl_coursera/completeness.py:33-34` |
| 4 | The workspace/lab URL helpers in `define.py` (`URL_UNGRADED_LAB`, `URL_WORKSPACE`, `URL_WORKSPACE_DOWNLOAD`) are dead code: defined, never called; `Course['workspaces']` is always `[]`. | SOURCE-VERIFIED | `dl_coursera/define.py:81-96, 186`; grep across all refs = definitions only |
| 5 | No commit in either repo ever added notebook/dataset/requirements download logic. A `CourseMaterialNotebook` model existed historically and was removed; it never produced download tasks. | SOURCE-VERIFIED | `git log --all -S'notebook'` per file; `dl_coursera/DLTaskGatherer.py` `_gather_lesson` has only Lecture/Supplement branches |
| 6 | Generic reusable pieces exist: cookie-jar session, asset `id -> URL -> name+extension -> task`, skip-with-context pattern, GitHub blob -> raw URL rewrite. | SOURCE-VERIFIED | `Crawler.py:456-474, 1073-1099`; `DLTaskGatherer.py:311-312`; `Downloader.py:24-31` |
| 7 | Real archive at `C:/Coursera/Archive` contains **0** `.ipynb` files. Notebook mentions in crawl caches are text inside reading HTML (instructions naming notebook files expected to be unzipped manually), not downloadable assets. | RUNTIME-VERIFIED | `find C:/Coursera/Archive -iname '*.ipynb'` -> 0; crawl-cache snippets show `.ipynb` only in `<p>`/`<li>` text |
| 8 | Real skipped lab items exist and carry lesson/module context, e.g. `Sehg1` "Case Study Answer Key Notebook" in `ibm-ai-workflow-business-priorities-data-ingestion`. | RUNTIME-VERIFIED | `C:/Coursera/Archive/ibm-ai-workflow/.cache/crawl.json` -> `skippedItems`, reason "item type is not supported by the downloader" |
| 9 | Live session is authenticated (`user_id 204560597`), so acquisition probes used valid cookies. | RUNTIME-VERIFIED | `GET http://10.86.12.88:8484/api/coursera/session` -> `authenticated:true` |
| 10 | `GET onDemandWorkspaceLaunchers.v2/<uid>~<course>~<item>` returns **403 Not Authorized** for two correct course/item pairs. | RUNTIME-VERIFIED | Python urllib + Netscape cookie jar; both `kl1SGpRzEembThIC62Cw7g~Sehg1` and `zeI6XJgzEemFZQpjgGktLA~aFltr` -> `403 {"errorCode":"Not Authorized"}` |
| 11 | Defined launch endpoint `onDemandLearnerWorkspaces.v1?action=launch` returns 405 on GET (requires POST/other method). | RUNTIME-VERIFIED | Same probe: `HTTP 405 "Routing error: 'get-all' not implemented"` |
| 12 | Docker is not available on this workstation (`docker: command not found`). The NAS deployment uses Docker Compose, so a lab container could be deployed there, but cannot be executed/validated locally. | RUNTIME-VERIFIED | `docker --version` -> command not found; `offline_platform/docker/docker-compose.yml` is the production deployment |
| 13 | Whether a POST-based workspace launch would succeed, and whether a lab workspace exposes a file-browser download for the notebook + datasets. | UNKNOWN | Needs authenticated POST launch experiment + ToS/authorization decision; not attempted (write action, not read-only) |

## Comparison of the two downloaders

| Aspect | coursera-offline-platform (bundled `dl_coursera_run.py`) | legacy `dl_coursera` repo |
|---|---|---|
| Course graph | Same `onDemandCourseMaterialItems.v2` crawler | Same |
| Item dispatch | Lecture / Supplement / Quiz | Identical |
| Notebook items | Skipped (`Crawler.py:28-37`) | Skipped (identical code) |
| `.ipynb` handling | Import-time attachment only | Import-time attachment only |
| Lab workspace API | Dead helpers, never called | Dead helpers, never called |
| Git history | Inherited; no notebook downloader | No notebook download logic ever |

The two implementations are effectively the same downloader. There is no "working
notebook download logic" in one to port into the other.

## Correction after owner feedback (2026-12-18)

The owner pointed to the original `FLZ101/dl_coursera` (cloned at `c4c60dd`, full
history). That repo also has "Download jupyter notebooks" as an **unchecked TODO**
(`README.md:8`) and the same skip list; the only historical notebook code is a
v0.1.0 `CourseMaterialNotebook` model (id/name/slug, no URL) removed later.

**Decisive new evidence:** notebooks are already downloaded — inside ZIP
attachments. The real archive has 37 ZIPs containing **97 `.ipynb`**, 62 `.py`
and 58 data/dependency files (e.g. `AIF360-tutorial.ipynb.zip`,
`AI-Enterprise-Workflow-Module-1-Case-Study-Local.zip`). The generic supplement/
asset pipeline has always fetched them; the missing pieces are extraction,
classification, execution and UI. The workspace launcher 403 remains irrelevant
to this path: no Coursera lab API is needed.

## Blocker (original Phase 2 premise) — resolved by ZIP path

The objective's premise "reuse existing DL Coursera download logic" is satisfied
by the existing ZIP attachment pipeline; no unsupported endpoint is used. The
remaining limitation is that **notebook execution cannot be validated locally**
because Docker is unavailable here (finding 12).

Per SOP-004 §9 (ambiguous/defective criteria) and SOP-002 §8 (runtime-blocked ->
`UNKNOWN`), the blocked scope is stopped with evidence and handed to the owner for
a decision. Building a full download -> Docker -> frontend stack on an acquisition
path that returns 403 would violate the stated constraints
("do not invent unsupported API endpoints", "do not claim full offline
compatibility unless execution tests pass").

## Reusable, unblocked work (for owner choice)

A. **Lab asset import classification (source-testable):** add a dedicated
   `notebook` kind/lesson type, associate `.ipynb` + sibling datasets/modules with
   lessons, and record missing resources — reusing `importer.py` and skipped-item
   records. Unit-testable with fixtures; does not require Coursera acquisition.
B. **Docker JupyterLab configuration (deployable, not locally runnable):** compose
   service, persistent notebook volume, per-course requirements overlay, auth and
   restricted mount. Can be written and reviewed; runtime stays UNVERIFIED locally.
   Can be validated only on the NAS Docker host.
C. **Frontend "Launch Lab"**: rendered for lessons with a notebook resource; opens
   JupyterLab via a backend route. Unit-testable with mocks; end-to-end blocked
   until a notebook exists on disk.
D. **Acquisition research (needs owner decision):** authenticated POST launch
   experiment to see whether Coursera still serves lab workspaces. Uncertain, and
   may conflict with Coursera's Terms of Use.

## Evidence log (commands executed)

- `git -C <repo> status --short --branch` -> `## main...origin/main`, clean.
- `grep -r "jupyter" <repo>` -> no matches; Android subtree -> no ipynb/notebook matches.
- `find C:/Coursera/Archive -type f -iname '*.ipynb'` -> 0.
- crawl-cache parse -> `skippedItems` with `type=ungradedLab` and context fields.
- Python urllib probes (correct uid/course/item from cache) -> 403 launcher, 405 launch GET.
- `docker --version` -> `command not found`.

## State

Phase 1: `SOURCE-VERIFIED` + `RUNTIME-VERIFIED`; acquisition blocker resolved via
ZIP attachments. See `JUPYTER-LABS-IMPLEMENTATION.md` for the implemented slice
and verification results. Notebook execution on the NAS Docker host remains
`UNVERIFIED` locally (no Docker on this workstation).

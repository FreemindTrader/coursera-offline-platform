# Known issues and limits

Repository: `FreemindTrader/dl_coursera` · Branch: `feature/jellyfin-nfo-and-ibm-certificate` · Base commit: `0457d23` · Date: 2026-12-11

| Issue | Status | Detail / action |
|---|---|---|
| `ungradedLti` labs had no downloadable payload | Resolved for authorized notebooks | The course-material API still omits LTI payloads, but `--sync-missing` now queries the authorized `onDemandLtiDescriptions.v1` endpoint and fetches only `.ipynb` URLs it returns. Seven IBM RAG notebooks were recovered; items returning HTTP 403 or without a notebook URL remain reported and are not fabricated. |
| `coach` items cannot be downloaded | External limitation | The pre-lab readiness item type is not handled by the downloader; it is reported as `UNSUPPORTED`. |
| Quizzes need `--quiz` | By design | Without the flag the report lists `staffGraded`/`ungradedAssignment` as `UNSUPPORTED` with the instruction to use `--quiz`. |
| CML wrapper tags are flattened | Accepted limitation | Unknown wrappers such as `<thead>` and `<var>` are dropped, while their text and cells are kept (verified: table `<th>` text is present). The wrapper element and its styling are not recreated. |
| Old caches lack skipped items | Accepted limitation | `.cache/crawl.json` written by an older version has no `skippedItems`, so an offline `--verify-only` audit cannot name unsupported types. Use `--cookies`, or re-crawl, to get the full list. |
| Reading narration has no native timings | Accepted limitation | Coursera exposes only `audioUrl` for readings, so SRT/ASS generation requires `--generate-audio-subtitles` and a working WhisperX install. Every transcript word is kept; a sentence that cannot be aligned is listed in `<basename>.subtitle-report.json` rather than given an invented timestamp. |
| WhisperX on Python 3.14 | Environment limitation | `pip index versions whisperx` shows only 3.2.0 for Python 3.14, but 3.2.0 pins `ctranslate2==4.4.0`, which has no Python 3.14 wheel. WhisperX 3.3+ excludes Python 3.14. Use Python 3.10–3.13 for forced alignment; an isolated Python 3.12 venv with WhisperX 3.8.6 succeeded here. |
| NLTK `punkt_tab` data | Resolved for verification | WhisperX sentence splitting requires `python -m nltk.downloader punkt_tab`; it was installed into the isolated venv data directory. |
| SKYBOX headset playback not verified | Open | MP4 structure and external subtitle naming were verified with FFprobe; actual SKYBOX VR playback requires a headset test by Freeman. |
| Presigned audio URLs expire | Mitigated | URLs are obtained during crawl and cached with the crawl result. If a saved cache is old enough for URLs to expire, remove `<outdir>/<slug>/.cache` and re-run. |
| MP3 audio is stream-copied into the MP4 | Intentional trade-off | Copying the original MP3 keeps the narration bit-exact and makes the MP4 duration match the MP3 exactly. AAC is used only when FFmpeg cannot copy the source stream. The standalone MP3 is preserved. |
| Signed URL refresh during download | Not implemented | Existing retry logic covers transient failures; expired URLs require a fresh crawl because no authenticated download-time refresh hook was added. |
| Plex/Jellyfin/SKYBOX app playback and library scans not tested | Open | Exports were validated with FFprobe and extracted subtitle cues. Actual server scans, metadata agents, and headset playback require the applications. |
| MKVToolNix is not installed here | Environment limitation | FFmpeg was used for real MKV muxing. The `mkvmerge` command is covered by unit tests but not executed in this environment. |
| Generated narration subtitles have no language code | Accepted limitation | Reading text carries no language metadata; embedded tracks use `und` rather than guessing. Source subtitles such as `name.en.srt` map to `eng`. |
| Cross-page HTML links are not exported | Accepted limitation | The exporter preserves direct media/CSS/JS dependencies of each HTML file; links to other HTML pages are logged and left out rather than copied with broken dependencies. |
| Pre-existing assets are not fingerprinted | Accepted limitation | Media uses source fingerprints and the manifest. An asset that already exists is kept unless `--media-replace` is given; it is not reported as a conflict. |
| Specialization directories use prefix matching | Accepted limitation | A specialization export expands child course directories by numeric prefix or slug fragment. Unusual layouts fall back to treating the specialization root as one course. |
| Coursera exposes no per-item description | External limitation | `onDemandCourseMaterialsItems.v2` returns `name`, `slug`, `timeCommitment` and `contentSummary` but no description. Episode `plot` is therefore empty; course and module plots are real. |
| Course artwork is usually only 200x50 | External limitation | `brandingImage` is a 200x50 JPEG. The 1200x1200 `promoPhoto` is used instead; if it is missing, no poster is written rather than stretching the small image. |
| Square artwork used as Jellyfin backdrop | Accepted trade-off | Coursera usually publishes no landscape course image. A 1200x1200 `promoPhoto` is used for `fanart.jpg`; Jellyfin scales it. |
| Course-mode season posters are absent | Accepted limitation | Coursera has no per-module artwork. Reusing the course poster for every season would be misleading, so `artwork.missing` reports the gap. |
| Old crawl caches lack NFO fields | Accepted limitation | Caches written before this change have no `description`, `partner`, `promoPhoto` or module description. Re-crawl to enrich; missing fields are omitted, not guessed. |
| `validate_library` needs `require_media=False` for metadata-only libraries | By design | Metadata-only exports intentionally have episode NFOs without media. The default still treats unmatched NFOs as orphans for real media libraries. |
| Jellyfin server scan/playback not tested | Open | NFO structure, numbering, pairing and image dimensions were validated locally; an actual Jellyfin scan requires a server and was not run here. |
| Certificate logo is square | Accepted limitation | The certificate API exposes only a 600x600 PNG logo; it is used as the show poster and is large enough to meet the poster rule. |
| Some course `promoPhoto` files are WebP | Resolved | Three courses in this certificate publish 1024x1024 WebP. `artwork.image_size()` now reads VP8X/VP8/VP8L headers, so those season posters are written instead of skipped. |
| Spec archives have no child crawl cache | Resolved | A `--spec` download keeps one crawl cache at the certificate root. `--verify-only --spec` previously reported `items=0` for every child course; the audit now maps the spec cache to the numbered child directories. |
| Certificate manifest recorded `profile: null` | Resolved | `export_certificate_library()` now writes the profile. The live `C:\Coursera\Jellyfin\IBM RAG and Agentic AI\media-library.json` was corrected in place; existing manifests from earlier runs would need a re-export or manual correction. |
| Quizzes were not downloaded for the certificate | By design | `--quiz` was not used, so accessible quizzes are `UNSUPPORTED` ("use --quiz") and locked ones are `ACCESS-RESTRICTED`. 42 + 156 of 418 items are in those categories. |
| Episode duration can exceed source video end | Accepted limitation | One subtitle cue (`S06E07`) ends 0.761 s past the video/audio packets; the file is otherwise packet-identical to the source and within the `max(1 s, 0.5%)` tolerance. |
| VLC playback was not used for verification | Environment limitation | VLC is not installed; FFmpeg/FFprobe 9.0.2 and XML parsing were used for all 110 outputs. |

## 2026-12-13 — google-data-analytics download run

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| Download hung indefinitely on a Coursera API request | Resolved | Job 1 stalled at 20/96 crawl for >5 min with one ESTABLISHED socket and no CPU/log activity. `src/dl_coursera_run.py` now sets `socket.setdefaulttimeout(60)` so requests without an explicit timeout fail instead of hanging. Job 2 restarted and crawled normally. |
| Progress showed 90% within seconds | Resolved | `services/downloads.py` advanced progress `+1` per log line. It now parses tqdm's `[ NN%]` and maps it into 10..90, monotonically. Unit test added in `tests/backend/test_downloads.py` (14 tests OK). |
| Some lessons produce filenames like `01@.mp4` / `01@.srt` | Open — upstream data | Coursera's item title is empty for certain items; files contain real data (e.g. 8 KB SRT). Needs name fallback in the downloader and/or importer before the UI can label those lessons well. |
| Platform download options omit downloader features | Open — feature gap | `DownloadOptions` exposes only quizzes, reading_audio, subtitles. The CLI also supports `--verify-download`, `--generate-audio-mp4`, `--export-media-library`, `--fetch-certificate`; to get "everything" in one click these need UI/API options. |
| Job 2 crashed at 99% with `AttributeError: 'str' object has no attribute 'kwargs'` | Resolved in `8b784ab` | `DownloaderBuiltin.download()` returns task kwargs dicts, but `_report_download_failures()` expected `(task, traceback)` tuples. It now accepts both shapes. |
| 13 asset downloads failed with `OSError: [Errno 22] Invalid argument` | Resolved in `8b784ab` | Leaf names were 457–461 chars; Windows allows 255 per component. `safe_component()` now shortens long names with a stable hash, `.filename-map.json` records old -> new, and completed non-empty files are skipped on re-runs. |
| Stored HTML referenced an older signed asset basename | Resolved in `8b784ab` | Coursera's HTML used a different basename from the crawl asset list although both shared expiry/HMAC. `_rewrite_asset_references()` now matches that suffix and repoints refs to the shortened saved file; 13 archive HTML files were repaired in place. |
| Two BigQuery review supplements reported `PARTIAL` despite present assets | Resolved in `8b784ab` | The auditor checked only original long names and ignored `.filename-map.json`. `_has_asset()` now resolves mapped names, including percent-encoded variants. Final live audit: 0 `PARTIAL`, 0 `MISSING` over 9 course reports. |

## 2026-12-13 — Coursera DL GUI evaluation findings

| Issue | Status | Evidence / action |
| --- | --- | --- |
| Reusing upstream GPLv3 source in our MIT project | Open — legal review required | `courseradl/coursera-dl-gui` commit `6392631` is GPL-3.0 (`external/coursera-dl-gui/LICENSE:1-6`); our `LICENSE.txt:1-12` is MIT. A sidecar boundary alone does not settle combined-work obligations. Adopt ideas only until owner/legal review, or relicense/distribute deliberately. |
| Upstream README overstates media support | Open — evaluation finding | PDF slides, VTT and multilingual subtitles are `DOCUMENTED-ONLY` (`external/coursera-dl-gui/README.md:61-63`); source implements English SRT only (`src-tauri/src/downloader.rs:416-432`) and raw supplement HTML (`437-465`). |
| Upstream cannot reconstruct an offline learner from its archive | Open — architectural finding | Hierarchy is flattened into folder paths (`src-tauri/src/downloader.rs:285-353`, `399-449`); no player, progress DB or persisted item semantics. See `docs/engineering/coursera-offline-recommendation.md`. |
| Native desktop packaging remains absent from our platform | Open — product decision | Our launcher binds loopback and Docker deployment is blocked on NAS credentials; Tauri packaging is optional future work, not required for the offline learner. |

## 2026-12-15 — Wrong subtitles on second and later lesson videos (resolved)

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| Web player showed lesson-1 subtitles after navigating to lesson 2+ | Resolved | `LearnPage.tsx` had no `key` on `<LessonView>` and `VideoLesson` never called `load()`; React reused the `<video>`/`<track>` DOM nodes on SPA navigation and browsers do not re-run media/text-track selection when only `src` attributes change. Fixed with `key={activeLesson.id}`. |
| Android player could feed a raw `.srt` row to ExoPlayer as VTT | Resolved | `PlayerScreen.kt` used `firstOrNull` subtitle + hardcoded `TEXT_VTT`. Now prefers the server-converted VTT companion (negative synthetic resourceId / `.vtt` file) and declares `APPLICATION_SUBRIP` for `.srt` files. |
| Android download resume always restarted from byte 0 | Resolved | `FileDownloader.kt` expected `Content-Range: bytes=N-` but Starlette emits `bytes N-M/total`. Resume now parses the start offset from both forms. |
| Backend subtitle endpoint suspected | Ruled out | Live NAS responses for lessons 1369/1371/1373/1374/1331 are distinct and topically correct; archive video<->SRT durations match per lesson. |
| On-device acceptance of Android playback | Still open | Requires a phone or emulator (airplane-mode playback, progress round-trip). |

## 2026-12-15 — Android downloads stuck at "pending" (resolved) + My Courses parity

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| Android download jobs stuck at "pending…" forever | Resolved (root cause) | `SyncWorker` lacked a `(Context, WorkerParameters)` constructor and no `WorkerFactory` was configured, so WorkManager could not instantiate it on-device; the queue in Room stayed QUEUED. Custom `WorkerFactory` added to `CourseraOfflineApp`; JVM tests never caught it because WorkManager is Android-runtime only. |
| Downloads screen showed no progress | Resolved | Progress was never persisted during transfer; now batched (256 KB / 5%) into Room. |
| Worker cancelled mid-run marked resources FAILED | Resolved | `CancellationException` now requeues the resource. |
| Whole-specialization downloads | Delivered | Online program cards POST the specialization URL to `/api/downloads` (one NAS job for all courses); ProgramDetail screen queues all program courses to the phone in one tap. |
| Android UI parity with web My Courses | Delivered | `MyCoursesScreen`/`CourseCardModel` port the web model and states verbatim; 2-column grid for phone. |
| On-device acceptance (pending fix, program sync, posters) | Still open | Requires a phone or emulator. |

## 2026-12-15 — Specialization sync crashed the app and downloads never started (resolved)

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| Tapping "Sync all N courses to phone" made the app exit | Resolved (`da35bff`) | WorkManager `SystemForegroundService` started with `FOREGROUND_SERVICE_TYPE_DATA_SYNC` while the merged manifest declared no `foregroundServiceType`; on API 34 `startForeground` throws `IllegalArgumentException` (captured on the emulator). App manifest now overrides the service with `android:foregroundServiceType="dataSync"` + `tools:node="merge"`. JVM tests never caught it: foreground-service typing is Android-runtime only. |
| Downloads stuck in queue forever | Resolved (two causes) | (1) The FGS crash above killed the worker before any transfer — after the fix, queued files transfer (RUNNING bytes increasing on the emulator). (2) With "Wi-Fi only downloads" ON, the worker carries an `UNMETERED` constraint; on a metered network (emulator 3G) it never runs and rows stay QUEUED — verified via `run-as ... sqlite3`. Toggle the setting off or use Wi-Fi. |
| UI shows "downloading…" with no error for rows that then fail | Open — UX gap | `CourseDetailScreen` labels QUEUED/RUNNING as "downloading…" but FAILED rows lose the suffix and the failure reason is only in Room (`resources.error`); the Downloads screen exposes per-item errors, the course list does not. |
| One video failed with "unexpected end of stream" during emulator acceptance | Resolved (`1607088`) | Pattern was systematic: the NAS drops mid-stream connections under crawler load and SyncWorker had no retry, so each drop permanently failed a file (10 FAILED rows). `SyncWorker.process` now retries up to 3 attempts with backoff; Range resume makes retries cheap. Emulator re-run: FAILED 10 → 0, DONE 4 → 18 (178.6 MB). |
| Emulator screen capture is black via `adb exec-out screencap -p` | Workaround known | gfxstream capture path returns a black frame; use `adb shell screencap /sdcard/x.png` + `adb pull`. |

## 2026-12-19 — IBM RAG and Agentic AI had no visible quizzes (resolved)

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| 11 quiz lessons absent from the offline UI | Resolved | Archive downloaded 2026-12-11 with `quiz: false`; `skippedItems` recorded 7 quiz-type items as "use --quiz". `--sync-missing` re-crawled and downloaded 11 quiz pages; rescan produced 39 quizzes / 192 questions; course 24 shows 11 quiz lessons with real questions. |
| Production appeared to lack quiz/notebook support | Ruled out | DGNAS was already running the 2026-12-18 image with quiz parsing and JupyterLab. The gap was resource-level, not code deployment. |
| Refresh could destroy the crawl cache when cookies were expired | Resolved | `_refresh_cache` now renames cache files to `.prev` and restores them if the crawl raises. Restored from the NAS copy after the observed failure. |
| No notebooks for this certificate | Superseded | The initial refreshed crawl inventory had 0 `.ipynb` and 0 ZIP supplement references, but the user-provided authorized LTI lab URLs disproved that conclusion. `--sync-missing` now recovers 7 notebook ZIP supplements; `lti-notebooks.json` records 7 available, 7 downloaded and 58 unavailable on a repeat local sync. See `RESOURCE-SYNC-IMPLEMENTATION.md`. |
| 58 LTI lab items unavailable | Open — account/source restriction | Authorized LTI description lookups returned HTTP 403 `Not Authorized` for 58 items. They are counted as unavailable; no notebook URL or content is guessed. |
| Remaining assessment items unavailable | Open — account/source restriction | The original inventory reported 191 locked/unsupported items (`ungradedLti`, `ungradedWidget`, `coach`, `gradedLti`, locked `staffGraded`/`ungradedAssignment`). After the LTI repair, recovered notebooks are available and the remaining items are still reported in `skippedItems`; nothing fabricated. |
| Default Python lacks backend test dependencies | Environment limitation | `python -m unittest discover -s tests/backend -t .` failed at import with `ModuleNotFoundError: No module named 'sqlalchemy'` / `'pydantic'`. Installing `src/backend/requirements.txt` into the workspace `.venv-whisperx` and rerunning that interpreter produced `Ran 160 tests`, `OK`; no source change was required. |

## 2026-12-20 — All-course quiz and lab repair

The user asked to make sure every archived course has its quizzes and labs
downloaded and visible. All 48 archive collections were audited through
`.cache/crawl.json` `skippedItems` and repaired with `--sync-missing` through
`POST /api/downloads/sync-missing` (authorized Coursera URLs only).

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| Most archived courses had no quizzes because they were crawled with `quiz=false` | Resolved | `--sync-missing` re-crawls with `--quiz` and downloads only missing quiz/reading pages. Synced archives moved from `--quiz`-skipped items to real quiz lessons; full verification after the final rescan is recorded below. |
| Declared `quiz` lessons had wrong types on re-import | Resolved | `importer._fallback_lesson_type()` now classifies a lesson as `quiz` only when a reading `.html/.htm` resource exists; re-import of a `quiz` lesson with resources but no parsed quiz falls back to the real kind (`video`, `reading`, ...). Missing quiz items with no files stay `quiz`/unavailable. 9 misclassified lessons (7 video-only, 2 reading pages) were corrected. |
| Notebook labs reported false missing inputs | Resolved | `labs._referenced_files()` now counts only filenames near real file-access calls (`open(`, `read_csv(`, `read_table(`, `read_json(`, `wget`, `path(`), maps remote URLs to their basename, and excludes files the notebook writes itself (write/append/exclusive `open`), even when read back. `calculate-pi-out.txt` and `significant_tfidf.pkl` are notebook outputs and no longer listed. |
| Notebook-only lessons showed an "unavailable" placeholder | Resolved | `LessonView.tsx` renders Launch Lab as the primary content when a notebook exists and there is no video/reading/audio; the placeholder is gone (`LessonView.test.tsx` asserts no "No notebook file is available offline"). |
| Notebooks referenced public CSV datasets not stored inside the ZIP | Resolved | `src/dl_coursera/lti_notebooks.py::_data_assets()` downloads `.csv/.tsv/.json/.txt` URLs found in notebook cells (max 20 MB each, atomic `.part` write) into the notebook ZIP by basename; repeat syncs reuse existing notebook bytes and fetch only missing assets. IBM RAG assets `classification-dataset.csv`, `regression-dataset.csv`, `student-mat.csv` were fetched (`assets_downloaded=3`, `asset_failures=[]`). |
| `aavail-streams.csv` missing from a Performance Business Metrics lab | Open — source gap | The notebook reads `os.path.join(DATA_DIR, "aavail-streams.csv")` (and links `./data/aavail-streams.csv`), but Coursera's `Performance_Business_Metrics-case-study-Local.zip` genuinely contains only `simulated_user_comments.csv`, `simulated_user_comments_processed.csv` and `simulation_data.csv`. The same dataset exists in other IBM AI Workflow lab ZIPs; it was not copied across labs because that would fabricate the lab package. The lab still launches (`environment=ready`) and reports only this missing input. |
| CLI crashed after downloading when reporting failures | Resolved | `DownloaderTS.download()` can return failure entries as dicts, tuples, objects, strings, and non-string tracebacks; `_report_download_failures()` assumed `.kwargs`. It now accepts all shapes. |
| CLI crashed at startup when PyPI was unreachable | Resolved | `get_latest_app_version()` now has a 10 s timeout and `_announce_newer_version()` catches all failures (logs `Version check skipped`) instead of blocking/crashing a download. The check had produced `SSLError`/`JSONDecodeError` during concurrent syncs. |
| Download job stayed `running` after exit code 1 | Resolved (root cause) | `downloads.py` treated `_cancelled` as a dict (`_cancelled.get(job_id)`) although it is a `set`; Python only evaluates that branch when the exit code is `-15` or `1`, so any failed or crashed downloader killed the `run_job` thread and left the job stuck `running` forever (explains earlier stuck jobs 74/75/104/108). Changed to `job_id in _cancelled`; regression test `test_job_exit_code_one_marks_failed_without_crashing`. |
| Concurrent imports could lose job status updates | Mitigated | SQLite `timeout` raised from 20 to 60 s and `_update()` retries up to 5 times on `OperationalError` (sleeps 1–4 s) so terminal statuses are not dropped during write-lock contention. |
| Concurrent crawls hit Coursera/PyPI throttling | Operational limitation | Running 8 crawl jobs at once produced `requests.exceptions.JSONDecodeError: Expecting value: line 1 column 1 (char 0)` in `crawl()` (`URL_COURSE_1`) and PyPI SSL/JSON errors. Failed jobs fail cleanly now and the archive cache is restored (`.prev`); remaining syncs are submitted at most 3–4 concurrently. |
| 4 quiz lessons stayed withheld after the first parallel sync | Resolved | Jobs 81/82 hit transient `QueryState` HTTP 400 / JSON errors for 4 `prompt-engineering` quizzes (course 69 lesson 3782; course 72 lessons 3840/3846/3866). A failed quiz task leaves the quiz empty, so the sync report showed `failed=0` and did not re-emit the files. Sequential re-syncs (jobs 126/127) re-crawled and downloaded them: `16/16` and `15/15` downloaded, `failed=0`; the 4 lessons now have reading HTML and parsed quizzes. Final coverage: 506/506 quiz lessons, 0 withheld. |
| Genuine source 404 in AI Innovation and Product Strategy | Open — source restriction | `https://www.materiom.org/projects/google-org-accelerator-generative-ai%E2%80%AF` (lesson "Recourse link") returns HTTP 404 from the source site. The sync report records `missing=33, downloaded=32, skipped_existing=236, failed=1`; nothing is fabricated. Re-running the sync cannot fetch this URL until the source changes. |
| External supplement links fail on some courses | Open — source restriction | Sync of `langchain-ai-engineer` and other refresh-based syncs also attempts external links found in reading supplements (e.g. `en.wikipedia.org/wiki/Thinking,_Fast_and_Slow` returned HTTP 403, `pypi.org` content). These failures are reported as download failures and do not affect quizzes, videos, readings or notebook launches. |
| LTI labs restricted for this account | Open — account restriction | Across all archives, `ungradedLti` items whose authorized `onDemandLtiDescriptions.v1` lookup returns HTTP 403 or has no `.ipynb` URL remain unavailable (for example 58 in IBM RAG; 70 `ungradedLti` in IBM AI Native Data Engineering awaiting the same authorized check). They are counted, not fabricated. |
| Locked assessments remain unavailable | Open — account restriction | Locked `staffGraded`/`ungradedAssignment`/`ungradedWidget`/`coach`/`peer` and other unsupported item types are recorded in `skippedItems` and shown as withheld/unavailable; no quiz content is invented. |
| Lab launched but runtime internet not available | Accepted limitation | Notebook cells that install packages or download data at runtime still need pre-provisioning; the verified checks are notebook visibility, asset index, `environment=ready` and Launch Lab. |
| DGNAS source copy of `tests/cli/test_resource_sync.py` is root-owned | Environment limitation | All changed runtime files, backend tests and frontend files match SHA-256 on the NAS. Only `tests/cli/test_resource_sync.py` stays an older root-owned copy there; tests are not executed on the NAS and the deployed image contains the current code (local CLI suite passes). |

## 2026-12-20 — Public release preparation findings

| Issue | Status | Evidence / resolution |
|---|---|---|
| Fresh clone `docker compose up` failed on Synology (`Bind mount failed: .../data/library does not exist`) | Resolved | Docker 24.0.2 / Compose v2.20.1 did not create missing bind-mount subdirs for `./data/library` and `./data/app`. Added tracked `data/library/.gitkeep` and `data/app/.gitkeep` (runtime contents ignored). Fresh-clone default `./data` start verified healthy; empty rescan `errors=[]`; course import worked with placeholders present. |
| README hot-backup command failed if `/data/app/backups` did not exist | Resolved | Added `os.makedirs('/data/app/backups', exist_ok=True)` to the documented one-liner; verified on DGNAS (`PRAGMA integrity_check=ok`, 19 lessons, saved progress present). |
| `publish.yml` would run PyPI publish on any `v*` tag | Mitigated | Distribution name `dl_coursera` and upstream metadata belong to the upstream project; workflow changed to `workflow_dispatch` only. Package identity/rename remains an owner decision (see `docs/LEGAL-AND-CONTENT-USAGE.md`). |
| `LICENSE.txt` contains `[year] [fullname]` placeholders | Open — owner action | MIT text present but copyright line unfilled; not modified because the process does not overwrite an existing license without owner approval. |
| Git history still contains earlier `live_investigation/` captures | Open — owner decision | Removed from current tree and git-ignored; history rewrite would require `git filter-repo` + force-push. |
| Screenshots show excerpts of the owner's course content | Open — owner decision | `docs/screenshots/` are real UI captures used by README; owner to confirm or re-capture with openly licensed content/blur. |
| Promotional drafts not posted | By design | `docs/community/` drafts prepared for owner review; no posts, tags, GitHub Release, ghcr image or PyPI package published by this task. |
| `npm audit --omit=dev` could not run locally | NOT TESTED | Local network TLS error during the task (`npm audit` failed before producing a report); Dependabot configured for ongoing dependency updates. |
| Windows/macOS Docker Desktop, Unraid, TrueNAS SCALE not tested | Open — not verified | Documented as expected/untested in README and FAQ; only Linux/Synology Docker Compose and manual Windows dev were exercised. |

## 2026-12-21 — Official Coursera quiz feedback

| Issue | Status | Evidence / action |
|---|---|---|
| Single-choice `INCORRECT` feedback does not reveal the correct option | External limitation | Coursera exposes only `correctness` and the chosen option for single choice; IBM `5eDC5` rejected part stays `answer_status='unknown'` and is not shown as verified. |
| Numeric, regex, plain/rich text, code-expression and multiple-fillable-blank parts expose no usable answer key | External limitation | Normalized as `text`/`unknown` with `answer_status='unknown'`; only correctness, score and question-level feedback are stored. |
| Feedback exists only after a submitted attempt, at crawl/enrichment time | By design | `no_submission` sidecar is recorded when no submission exists; active draft state exposes no keys. Offline retakes never submit to Coursera. |
| Partial quizzes show no overall offline score | By design | Only per-question verified results are shown (`coursera-partial`, `graded=false`, `score=null`); a full score requires every question verified. |
| `--enrich-quiz-feedback` is not wired into `--sync-missing` or the downloads UI/API | Open — feature gap | Enrichment is a standalone per-course CLI command; the downloads options and sync flows do not call it yet. |
| Production archive enrichment and NAS deployment | Resolved 2026-12-21 | `coursera-offline-platform` main pushed through `ffdc45c`; DGNAS deployed image `sha256:45fa9fb7…` (v1.2.0), all 52 archives enriched: 574 sidecars, 60 graded, 514 no_submission, 58 verified / 463 unknown questions, 0 errors/missing HTML. Rescan imported 506 snapshots (49 graded; 54 verified / 402 unknown questions; 1 `coursera-verified`, 22 `coursera-partial`); courses 150, lessons 9345, attempts 1, lesson_progress 49, course_state 7 preserved. |
| Legacy duplicate numbered item directories mis-pair quiz resources during import | Open — pre-existing importer limitation | Some archives contain two `NN@…` directories for one position (e.g. `05@agents-vs-chatbots-fundamentals` and an older `05@the-openai-agent-ecosystem-in-action`). `importer._merge_lesson_items` pairs by numeric prefix, so 68 quiz HTMLs (with sidecars: 57 `no_submission`, 11 graded holding 4 verified questions) are normalized as reading lessons instead of quizzes; 574 sidecars exist on disk but only 506 quizzes are normalized. Fixing needs directory pairing by slug plus stale-duplicate cleanup with progress-preservation review. |
| Option truth from Coursera can mark every checkbox option `correctlyAnswered=false` | Resolved in normalizer (`ffdc45c`) | `normalize_part` now keeps a question `unknown` with empty keys when no option is true; NAS re-enrichment left 0 verified questions without keys. |
| Quiz-to-feedback matching depends on part order/ids and option counts | Accepted limitation | `part_id`/ordinal matching and option-position mapping; incompatible kinds or option-count mismatches downgrade to `unknown` instead of guessing. Re-run enrichment after quiz HTML structure changes. |
| Checkbox option feedback often repeats one explanation across options | Source data behaviour | Stored per option; UI collapses identical text into one block and labels distinct option groups (real `U6cQr` Q3 produces two groups, one shared by three options). |
| Offline scoring is not official Coursera grading | By design | UI labels scores as "Calculated offline from official Coursera feedback; this is not a new Coursera submission." |

## 2026-12-30 — Desktop "Reconnect to Coursera" failed with Playwright missing (resolved)

| Issue | Status | Evidence / resolution |
| --- | --- | --- |
| Settings showed "Stored session exists but is not valid" and "Reconnect to Coursera" returned "Could not load this content" / "Playwright is not installed: No module named 'playwright'" | Resolved | `playwright` was not declared in `src/backend/requirements.txt`, `pyproject.toml`, or any repeatable desktop manifest, and the launcher checked only `fastapi`/`uvicorn`. Added `src/backend/requirements-desktop.txt` (`-r requirements.txt` + `playwright>=1.49`), `pyproject.toml` extra `desktop`, and a launcher preflight that reports the exact interpreter and install command. Docker/CI base requirements remain Playwright-free. |
| Failed login showed the generic "Could not load this content" error | Resolved | `LoginPage` now renders `ErrorPanel` with title "Could not sign in to Coursera" and the actionable backend message. `LoginPage.test.tsx` covers the title and Playwright/remediation text. |
| Missing browser binaries produced only a bare Playwright launch error | Resolved | `auth_manager._launch_persistent_context()` tries the Edge channel then bundled Chromium and raises one error naming Edge or `-m playwright install chromium` with the interpreter path and first-line detail. |
| Existing desktop installs | Recovery required | Run `& "$env:USERPROFILE\.conda\envs\00-Ian-AI\python.exe" -m pip install -r src\backend\requirements-desktop.txt`, optionally `-m playwright install chromium` if Edge is absent, restart the launcher, then click "Reconnect to Coursera". See `docs/deployment/setup.md`. |
| Interactive Coursera sign-in/MFA was not exercised | Unverified | No real credentials, cookies or stored sessions were accessed. Browser launch was verified in a clean Python 3.12 venv (headless and headful Edge). |

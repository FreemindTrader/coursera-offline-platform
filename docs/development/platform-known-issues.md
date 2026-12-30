# Known issues and limits

These are deliberate scope boundaries or honest gaps, not hidden failures.

## Content and quizzes

- **Quiz answer keys do not exist offline.** Coursera does not expose them to downloads, so
  the platform shows a self-review panel and never fabricates answers. Graded assignments are
  out of scope.
- **Quizzes appear only when downloaded with `--quiz`.** Otherwise the lesson is marked
  `Not downloaded`; for archives that record `skippedItems` it still appears in the outline at
  its online position, otherwise it is absent.
- Items Coursera did not serve (locked quizzes, labs, peer reviews) remain `unavailable`; the
  UI says so explicitly rather than inventing content. Such a lesson offers no completion
  button.
- Some Coursera titles contain double spaces or non-breaking spaces. The importer collapses
  them (`Case  Study` → `Case Study`), so a handful of titles differ by whitespace only; item
  order, grouping and availability stay exact.

## Audio

- The audio player and synchronized transcript are implemented and unit-tested.
- The current certificate archive contains narration audio inside reading lessons rather than
  standalone audio lessons, so the end-to-end audio test is skipped. Reading pages with
  narration are covered.

## Import heuristics

- Withheld outline entries are attached to their module and lesson by Coursera `module_id`,
  `lesson_id` and online index, not by local directory number. Modules or lessons that were
  withheld entirely (for example modules 2–4 of the RAG capstone) are reconstructed from
  `skippedItems` metadata and appear with their real titles.
- Lessons are matched to downloaded directories by numeric prefix with a position fallback.
  Unusual directory layouts can still group items differently; extra files are appended rather
  than dropped.
- A rescan rewrites platform rows and deletes outline entries Coursera no longer lists. The
  archive is never modified. Progress survives because lessons carry a stable key.

## Deployment and security

- **Device-key authentication is optional and LAN-trusting by default.** Both Compose files
  set `OFFLINE_PLATFORM_DEVICE_AUTH=1`: non-LAN clients must present a paired-device
  session token (`Authorization: Device <token>`), while clients from loopback/private
  networks pass without a token when `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST=1` (the
  default). Anyone on the same private network can therefore browse and change settings —
  do not expose the port to the public internet. Setting `LAN_TRUST=0` enforces tokens on
  the LAN too, but web browsers cannot sign device challenges yet (only the Android app
  can), so the web UI would stop working until browser pairing support exists.
- **Interactive Coursera login needs Playwright and a desktop session.** The **Login to
  Coursera** browser window requires the `playwright` package in the backend interpreter
  (`pip install -r src/backend/requirements-desktop.txt`) and a display. Microsoft Edge is the
  default channel; without Edge run `playwright install chromium` in that interpreter for the
  bundled browser. It is not installed in the Docker image. In Docker, or whenever the window
  cannot open, paste a Netscape cookies file (or a `CAUTH` cookie value) under
  **Settings → Advanced** and click **Save cookies file**. Cookie contents are never logged or
  returned by the API. Session cookies expire after roughly two weeks; reconnect or re-import
  when downloads fail with an auth error.
- **Single-user SQLite.** Writes are serialized; a large rescan can briefly delay progress
  writes. This is fine for one workstation or a household server.
- The app data directory (`/data/app` in Docker, `src/backend/data` locally)
  must be writable. The archive itself stays read-only.
- Default paths outside Docker are Windows-specific (`C:\Coursera`). Other layouts
  require changing the settings or the environment variables listed in [setup.md](../deployment/setup.md);
  the Compose files set Linux container paths automatically.
- Reading pages are sandboxed and sanitized, but they are still third-party HTML. Keep the
  `sandbox=""` frame and the CSP if you modify the renderer.

## Testing gaps

- No Jellyfin/Plex/Emby server scan or headset playback was performed. The platform only
  consumes archives and exported artwork, so this does not affect its own behaviour.
- Playwright defaults to the installed Microsoft Edge (`msedge` channel). A machine without
  Edge needs a different channel (`OFFLINE_PLATFORM_AUTH_BROWSER`) or the bundled browser
  provisioned with `python -m playwright install chromium`; the login error names that command.
- Downloads were validated structurally and through the downloader's own test suite; no live
  Coursera download was started during platform verification because cookies are
  account-bound and the archive was already complete.

## Minor

- The subtitle-cue warning recorded for `S06E07` (a cue ending 0.761 s past the media) comes
  from the exporter's audit of the existing archive, not from the platform.
- Screenshot fidelity depends on the installed fonts; layout is otherwise deterministic at the
  recorded viewport sizes.

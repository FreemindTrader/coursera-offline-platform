# Public roadmap

This roadmap lists verified, shipped capabilities separately from proposed work. Proposed items
are candidates, not commitments or existing features.

## Shipped and verified

- Course library import from `dl_coursera` archives (courses, specializations, outline parity,
  unavailable items preserved at their online position).
- Download manager: paste a Coursera URL, stream logs, cancel/retry jobs, auto-import on
  completion, recover interrupted jobs on restart.
- Missing-resource sync (`--sync-missing`): idempotently downloads absent quizzes, readings,
  media and authorized LTI notebooks plus referenced public notebook data assets.
- Video playback with converted subtitles and speed control; narrated readings with audio and
  transcript; sanitized reading renderer in a sandboxed iframe.
- Self-review quizzes parsed from downloaded quiz pages (ungraded, no fabricated answers).
- Offline Jupyter labs: notebook ZIP extraction, authorized LTI notebooks, dataset asset
  download, optional token-authenticated JupyterLab service, **Launch Lab**, persistent edits.
- Learning progress: per-lesson position/completion, course progress, resume, pause/resume,
  Current Learning dashboard.
- Device-key authentication for non-LAN API clients; LAN trust default for home networks.
- Dark/light theme, responsive layout and a keyboard-accessible shell.
- Core shell translations: English, Simplified/Traditional Chinese, Spanish, Portuguese,
  French.
- Android and iOS companion app source with selective sync, offline playback, progress
  round-trip and device pairing.
- CLI completeness audit and Jellyfin/Plex-style media library export with posters/NFO.
- Docker quick install (`docker compose up -d --build`), fixed-mount NAS Compose file, health
  checks, CI tests and image smoke build, gitleaks scan, Dependabot.

## Proposed / next candidates

Prioritized by usefulness and community demand; none of these are implemented yet.

1. **Complete UI internationalization** — move remaining page/component strings into the
   i18n catalog, add RTL support and community-reviewed translations for all six locales.
2. **Web-browser device pairing** — allow the browser UI to pair and sign device challenges so
   `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST=0` can be used without the Android app.
3. **Playlist/continuous playback** — auto-advance through a module or lesson group.
4. **Linux/macOS launcher parity** — a shell launcher alongside the Windows PowerShell
   launcher.
5. **Media export from the UI** — expose the existing CLI Jellyfin export options as a job
   option in the web UI.
6. **Additional downloader-option coverage in the UI** — surface verbose/verify/reading-audio
   options that are currently CLI-only.
7. **Mobile offline-first refinements** — background sync policies, storage limits and
   optional analytics/local study statistics.
8. **Additional content providers** — a long-term architecture exploration; no provider beyond
   the bundled `dl_coursera` engine is supported today.
9. **Accessibility audit against WCAG 2.2 AA** — automated axe checks in CI, focus-order and
   screen-reader review of the player and quiz views.

## Out of scope

- Circumventing DRM, paywalls, access controls or Coursera account restrictions.
- Distributing course content, answer keys or downloadable archives with the repository.
- Grading or certificates: quizzes remain self-review; the platform is not an accredited LMS.

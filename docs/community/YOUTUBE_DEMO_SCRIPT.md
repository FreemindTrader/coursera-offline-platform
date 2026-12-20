# Two-minute YouTube demo script

**Status:** draft for owner review. Record only verified features from the released build.
Nothing here is recorded or published automatically. Target length: 2:00.

## Preparation before recording

- Use the released Docker quick install on a machine with no existing data directory:
  `git clone ... && cd coursera-offline-platform && docker compose up -d --build`.
- Prepare a library with a course you have the right to demonstrate. If you plan to publish
  the video, prefer openly licensed or demo material, or blur course text in editing.
- Before recording, know what is actually offline: once the page is loaded from the local
  server and the browser's network is disabled, browsing, playback, readings, quizzes and
  progress keep working. Do not claim that downloading new courses works offline.
- Record at 1080p; use a clean browser profile with no cookies, tabs or personal data visible.

## Shot list

### 0:00–0:10 — Hook and result

- **Screen:** library dashboard at `http://localhost:8484`.
- **Narration:** "This is Coursera Offline Platform — a self-hosted learning library for
  the courses you're enrolled in. One Docker command, your own SQLite database, and your
  progress stays on your own hardware."

### 0:10–0:30 — Installation

- **Screen:** terminal showing the three commands:
  `git clone https://github.com/FreemindTrader/coursera-offline-platform.git`,
  `cd coursera-offline-platform`, `docker compose up -d --build`, then
  `curl http://localhost:8484/api/health` returning `"status":"ok"`.
- **Narration:** "Install is a single Docker Compose command. It builds the API, the React UI
  and the downloader into one container. Data lives under the `data` folder in the repo —
  courses in `data/library`, the database and settings in `data/app`."

### 0:30–0:45 — Learning dashboard

- **Screen:** scroll the My Courses / Current Learning dashboard.
- **Narration:** "The dashboard lists your courses with progress and a Current Learning view
  for what you're studying now. There is a dark and light theme and a language selector
  for the navigation shell."

### 0:45–1:00 — Course browsing

- **Screen:** open a course; expand sections; show a locked or unavailable item if present.
- **Narration:** "Open a course to see the real outline. Lessons are grouped by section, and
  items Coursera locks or doesn't provide offline are kept in place and marked unavailable
  instead of disappearing."

### 1:00–1:15 — Video playback offline

- **Screen:** open a video lesson; show local subtitles and resume position; optionally toggle
  browser offline mode after the page is loaded.
- **Narration:** "Videos play from your local archive with subtitles and resume position.
  Once the library is imported, browsing and playback work without an internet connection."

### 1:15–1:30 — Reading, quiz and lab

- **Screen:** cut between a reading lesson (sanitized page), a self-review quiz, and a
  notebook lesson showing **Launch Lab** (if the labs stack is running).
- **Narration:** "Reading pages render safely, narrated readings include audio and a
  transcript, and downloaded quizzes open in a self-review view. Coursera doesn't expose answer
  keys to downloads, so quizzes are ungraded and nothing is invented. Notebook lessons can
  launch an optional JupyterLab container."

### 1:30–1:45 — Progress tracking

- **Screen:** mark a lesson complete / move position, return to dashboard and show updated
  progress; optionally show the same progress after a page refresh.
- **Narration:** "Progress is saved per lesson in a local SQLite database. Rescans, restarts
  and container upgrades keep your progress and your archive intact."

### 1:45–2:00 — Install recap, limits and call to action

- **Screen:** GitHub repository README with the Quick install section and Verified features
  table.
- **Narration:** "The code is MIT licensed on GitHub — not affiliated with Coursera. It runs
  on Docker Compose, with Android and iOS companion source in the repo. Windows and macOS
  Docker Desktop are expected to work but untested here; Unraid and TrueNAS SCALE are
  untested. You need the right to access and retain anything you download. Links and known
  limitations are in the README."

## End screen text

- Repository: `github.com/FreemindTrader/coursera-offline-platform`
- Quick install: `docker compose up -d --build`
- MIT license — course content remains the property of Coursera and its partners.

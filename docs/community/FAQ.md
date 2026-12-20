# FAQ

## General

**Is this affiliated with Coursera?**
No. It is an independent open-source project. Coursera and its partners retain all rights to
their course content; the MIT license covers only this software.

**Is it legal to download courses?**
You must have the right to access and retain the material you download. That depends on
Coursera's Terms of Use and your enrollment or licensing. Owning an account does not
automatically authorize permanent retention or redistribution. The platform does not
circumvent DRM or access controls and never bundles course content. Never redistribute
downloaded material.

**What does “offline” mean if downloads need the internet?**
Downloading and enrollment refresh need a connection to Coursera. Once a course is imported,
browsing, playback, readings, self-review quizzes, progress and pre-provisioned labs work
without internet. There is no telemetry or other outbound traffic.

## Installation

**What is the fastest install?**
Docker with Compose v2:

```bash
git clone https://github.com/FreemindTrader/coursera-offline-platform.git
cd coursera-offline-platform
docker compose up -d --build
```

Then open `http://localhost:8484`.

**Does it run on a Synology NAS?**
Yes — the reference deployment is a Synology NAS with Docker Compose. A fixed-mount Compose
file and layout notes are in `docs/deployment/nas-deployment.md`. Unraid and TrueNAS SCALE
have not been tested; reports are welcome.

**Where is my data stored?**
With the root Compose file, persistent data is under `./data`: `./data/library` for archives
and `./data/app` for the SQLite database, settings, cookies and logs. Back up both.

**How do I upgrade without losing progress?**
Pull the latest code and run `docker compose up -d --build` again. The schema is migrated in
place on startup; archives and the database live in your data directory, not the image.

**How do I back up and restore?**
Stop the stack and copy `data/library` and `data/app`, or use the SQLite backup command in
the README. To restore, stop the stack, put the directories back and start it again.

## Using the platform

**How do I connect my Coursera account in Docker?**
Open **Settings → Advanced**, paste a Netscape cookies file or the `CAUTH` cookie value from a
signed-in coursera.org browser session, and click **Save cookies file**. The interactive
browser login is only available in desktop installs with Playwright installed.

**Why are some lessons marked unavailable or “Not downloaded”?**
They were locked, account-restricted or of an unsupported item type in Coursera's outline. The
platform preserves their position and label rather than fabricating content.

**Why are quizzes ungraded?**
Coursera does not expose official answer keys or grading metadata to downloads. Quizzes are
shown for self-review with the real questions and options only.

**How do I get quizzes for an older archive?**
Run a missing-resource sync for the course (course page action or
`dl_coursera --quiz --sync-missing <slug> --cookies <file> --outdir <archive>`). Only absent
quiz/reading files are downloaded; existing files and progress are kept.

**Why does Launch Lab not work?**
Labs need the optional `docker-compose.labs.yml` service, a matching token in
`data/app/labs-token` and `LABS_TOKEN`, a reachable `OFFLINE_PLATFORM_LABS_URL`, and a rescan
after notebooks were added. Runtime `pip install` or dataset downloads inside notebook cells
fail offline unless pre-provisioned.

**Can I use it on my phone?**
The Android and iOS companion app sources are in `src/android/` and `src/ios/`; build the APK/IPA
yourself. They sync selected lessons for offline playback and reconcile progress with the
server.

**Can I browse it remotely?**
Put a TLS reverse proxy with authentication in front of port 8484, or use the paired-device
token support for API clients. Do not port-forward the raw container port. Web browsers
cannot sign device-key challenges yet.

## Development and contributing

**Which branches/versions are supported?**
`main`; releases are tagged `vX.Y.Z`. See `SECURITY.md` for vulnerability reporting.

**Is the UI translated?**
Partially: the navigation/account shell has English, Simplified/Traditional Chinese, Spanish,
Portuguese and French. See `docs/community/TRANSLATIONS.md` for status and how to contribute
translations.

**Where can I start contributing?**
Read `CONTRIBUTING.md`, then pick an item from `docs/community/GOOD_FIRST_ISSUES.md`.

# GitHub launch checklist and announcement plan

For the project owner. Nothing on this page is posted automatically.

## Repository presentation

- [x] README.md rewritten with overview, verified features, real screenshots, quick install,
      supported environments, configuration, troubleshooting, updating, backup/restore,
      security, legal usage, roadmap, contributing, community, license.
- [x] Badges backed by repository configuration: MIT license, Platform CI workflow, GitHub
      Release (shows the latest published release), Docker Compose (points to Quick install),
      GitHub Issues.
- [x] CONTRIBUTING.md, CODE_OF_CONDUCT.md (Contributor Covenant 2.1), SECURITY.md, CHANGELOG.md.
- [x] Issue templates: bug report, feature request, installation problem, documentation
      improvement, plus `config.yml` linking to Discussions and security reporting.
- [x] Pull-request template covering what/why/how tested, database migration and upgrade
      impact.
- [x] `.env.example`, root `docker-compose.yml`, `CONTRIBUTING.md` and docs for the quick install.
- [ ] Complete `LICENSE.txt` copyright line (currently `[year] [fullname]`) — owner action.
- [x] Push the release-preparation commits to `main` and confirm Platform CI and Security
      scan are green. Done: `37cc631..c086885` and `02ade88` pushed; Platform CI run
      `50586929244` success, Security scan run `50587048317` success on `02ade88`.
- [x] Update the repository description and topics (applied during release preparation:
      description `Self-hosted learning platform for organizing online courses, studying
      offline, and tracking learning progress.`; topics `course-downloader`, `coursera`,
      `docker`, `e-learning`, `education`, `elearning`, `fastapi`, `jellyfin`,
      `learning-management-system`, `offline-learning`, `open-source`, `plex`, `python`,
      `react`, `self-hosted`).
- [x] GitHub Discussions enabled (already enabled on the repository). Current categories:
      Announcements, General, Ideas, Polls, Q&A, Show and tell. Mapping to the planned
      categories: General Discussion → General, Installation Help → Q&A, Feature Requests →
      Ideas, Showcase → Show and tell, Development → General (or Q&A), Announcements →
      Announcements. GitHub's API does not expose category creation, so custom renaming
      (for example "Installation Help") requires the web UI; the default categories already
      cover every planned topic.
- [ ] Create the GitHub Release `v1.2.0` from `docs/releases/v1.2.0.md` after the owner
      approves the tag push (see "Publishing gates" below).
- [ ] Decide whether to rewrite git history to remove the earlier `live_investigation/`
      captures (see `docs/LEGAL-AND-CONTENT-USAGE.md`).

## Publishing gates (require explicit owner approval)

1. **Tag `v1.2.0` and image push.** Pushing the tag triggers
   `.github/workflows/publish-container.yml`, which builds amd64/arm64 images and pushes
   `ghcr.io/freemindtrader/coursera-offline-platform` with tags `1.2.0`, `1.2`, `sha-<short>`
   and `latest`. PyPI publishing on tags is disabled in `publish.yml` (manual dispatch only)
   until the package identity is decided; see `docs/LEGAL-AND-CONTENT-USAGE.md`.
2. **Promotional posts.** Review each draft below against the released commit before posting.
   Do not post while the LICENSE copyright line is still a placeholder if that matters to you.

## Announcement order (suggested)

1. GitHub Release `v1.2.0` published.
2. GitHub Discussions announcement in Announcements category.
3. `r/selfhosted` (weekday morning, US time) — see [REDDIT_SELFHOSTED_POST.md](REDDIT_SELFHOSTED_POST.md).
4. `r/opensource` a few days later — see [REDDIT_OPENSOURCE_POST.md](REDDIT_OPENSOURCE_POST.md).
5. Show HN on a weekday morning — see [HACKER_NEWS_POST.md](HACKER_NEWS_POST.md). Be ready to
   answer technical questions and acknowledge limitations.
6. Dev.to article — see [DEVTO_ARTICLE.md](DEVTO_ARTICLE.md).
7. Product Hunt — only after the release has been stable for a while and the LICENSE line is
   complete; see [PRODUCT_HUNT_DESCRIPTION.md](PRODUCT_HUNT_DESCRIPTION.md).
8. Short demo video — script in [YOUTUBE_DEMO_SCRIPT.md](YOUTUBE_DEMO_SCRIPT.md).

## Media assets

- Screenshots: `docs/screenshots/web/library.png` (hero), `course-overview.png`,
  `lesson-video.png`, `lesson-reading.png`, `ibm-ai-workflow-quiz.png`, `current-learning.png`,
  `downloads.png`, `settings.png`, plus Android captures.
- The r/selfhosted and Product Hunt drafts refer to these images; the owner should re-capture
  or blur them if the course excerpts are a concern (see `docs/LEGAL-AND-CONTENT-USAGE.md`).
- Verify every link and install command against the committed release before posting.

## What not to claim

- Do not claim DRM circumvention, grading, certificates, official Coursera affiliation or
  redistribution rights.
- Do not describe Unraid, TrueNAS SCALE, macOS Docker or Windows Docker Desktop as verified —
  they are untested or expected-only.
- Do not describe the i18n work as complete; only the navigation/account shell is translated.

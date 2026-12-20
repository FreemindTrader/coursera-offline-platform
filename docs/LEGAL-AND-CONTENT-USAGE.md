# Legal and content-usage review

This document records the copyright, platform-policy and licensing considerations reviewed
during release preparation (2026-12-20). It is a factual engineering record, not legal
advice. The project owner decides open questions; nothing here claims that owning an account
authorizes permanent retention or redistribution of course material.

## 1. What the repository ships

- **Software only**, under the MIT License (`LICENSE.txt`). The license covers this
  software and does not grant rights to course content, trademarks or third-party materials.
- No course archives, videos, subtitles, transcripts, readings, quiz pages, datasets, answer
  keys, cookies, session tokens or personal databases are tracked in the current tree.
- Real UI screenshots under `docs/screenshots/` show the running application. They contain
  small visible excerpts of the owner's own courses (titles, lesson names, quiz prompts,
  reading text) and are used to document the interface.
- The downloader source is derived from `FLZ101/dl_coursera` (MIT) with attribution in the
  README and `pyproject.toml`. `dl_coursera/resource/bundle.zip` is the downloader's own
  asset bundle, not course material.

## 2. How content is obtained and handled

| Behavior | Implementation | Rights / policy note |
|---|---|---|
| Listing enrollments and downloading courses | Uses the user's own Coursera session cookies against the same course APIs and media URLs a signed-in browser uses. | Requires an account the user is entitled to use. Locked or account-restricted items are reported unavailable. |
| DRM / access controls | None implemented; no decryption, token forging or paywall bypass. | Out of scope by design (see `docs/community/ROADMAP.md`). |
| LTI notebooks | Fetched only from the authorized `onDemandLtiDescriptions` endpoint for items the account can access; items returning 403 stay unavailable. | Only `.ipynb` URLs returned to the signed-in account are downloaded. |
| Quizzes | Downloaded quiz pages are parsed into questions and options for ungraded self-review. | Coursera does not expose answer keys; no answers are fabricated or inferred. |
| Reading narration audio | Downloaded when present in the authorized reading payload and optionally aligned with generated subtitles. | Stored locally with the archive only. |
| Reading HTML | Sanitized and served with a restrictive Content-Security-Policy in a sandboxed iframe. | Stored locally; scripts and remote resources are stripped. |
| Cookies | Written to a local file under the user's data directory; never logged, returned by the API or sent anywhere except Coursera. | Treated as a secret; `.env`, cookies and databases are git-ignored. |
| Telemetry / third-party services | None. Outbound requests go to Coursera only (enrollments, downloads, quiz pages, authorized LTI notebooks, cover images). | Local-first by design. |
| Media export | Local Jellyfin/Plex-style export of the user's archive. | Local output only; no sharing or publishing feature. |

## 3. Open items and compliant alternatives

| Item | Concern | Proposed compliant approach | Status |
|---|---|---|---|
| **Tracked screenshots contain course excerpts** (`docs/screenshots/*.png`) | The screenshots document the real UI but display titles, quiz prompts and reading text from the owner's courses. Distributing them is a limited excerpt of third-party course content. | Owner to confirm these are acceptable for demonstration, or re-capture the README hero images using openly licensed demonstration content (for example a Creative Commons course) and/or crop or blur course text. Existing screenshots are not fabricated. | **Open — owner decision** |
| **History contains earlier `live_investigation/` captures** | Commits before `a9bb89f`/release-preparation tracked subtitle/transcript captures under `live_investigation/`. They were removed from the current tree and git-ignored, but remain reachable in history. | Remove the captures from history with `git filter-repo` and a coordinated force-push if the owner wants them gone from GitHub; otherwise accept that history is public and document it. History rewriting is not done automatically. | **Open — owner decision** (force-push required) |
| **`LICENSE.txt` still has `[year] [fullname]`** | The MIT grant text is present but the copyright line is an unfilled template. Left unchanged because the process does not overwrite an existing license without owner approval. | Owner fills in `Copyright (c) <year> <name>` (for example `2026 Freeman Lin`) in a small commit. | **Open — owner action** |
| **`pyproject.toml` still identifies the upstream PyPI package** (`name = "dl_coursera"`, upstream author and `FLZ101` URLs) | Publishing a fork to PyPI under the upstream name `dl_coursera` (via `publish.yml` on a `v*` tag) would conflict with the upstream project's PyPI ownership or, if ever configured, publish divergent code under the same name. | Automatic PyPI publishing on tags has been disabled in `publish.yml` (manual dispatch only) until the package identity is decided (e.g. rename to a distinct distribution name or keep it local-only). Container images on ghcr.io use this repository's own namespace and are unaffected. | **Mitigated — package rename still open** |
| **Coursera Terms of Use and bulk downloading** | Coursera's Terms of Use may restrict automated access, retention beyond enrollment, or redistribution. The project cannot determine each user's contractual position. | README and legal section state that users must have the right to access and retain material, that account ownership does not authorize redistribution, and that downloaded material must not be committed or shared. Downloader operates only on content the signed-in account can already access; no access-control bypass. | **Documented — external terms govern** |
| **Internal course artifacts in docs** | Root investigation reports describe the owner's own archived courses (slugs, counts, lesson IDs). Slugs and counts are metadata, but owners may prefer to keep them private. | Acceptable as factual engineering records; no media, transcripts or answers are included. Review before posting promotional links if desired. | **Accepted** |
| **Trademark use ("Coursera")** | The project name and README refer to Coursera. | README and FAQ state the project is independent and not affiliated with or endorsed by Coursera; no Coursera logos are used as project branding. | **Documented** |
| **GPL-3.0 evaluation reference (`courseradl/coursera-dl-gui`)** | A local evaluation of a GPL-3.0 project was recorded in engineering notes (`docs/engineering/KNOWN-ISSUES.md`). No code from it was imported into this MIT repository. | Keep the boundary: adopt ideas only; do not copy GPL-3.0 code into this repository without an explicit relicensing decision. | **Documented** |

## 4. Repository hygiene rules for contributors

- Never commit downloads, archives, subtitles, transcripts, notebooks, datasets, quiz pages,
  cookies, tokens, `platform.db`, `.env` files or personal screenshots.
- Test fixtures must be synthetic or openly licensed; real course captures stay outside git.
- Do not add DRM circumvention, paywall bypass, access-control bypass, shared-cookie features
  or content-redistribution features.
- Questions about licensing or content removal: open an issue without posting private data,
  or use the private reporting path in [SECURITY.md](../SECURITY.md).

## 5. Summary for the public README

The user-facing version of these points is the **Legal and content usage** section in
[README.md](../../README.md).

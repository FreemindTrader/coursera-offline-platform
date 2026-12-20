# Release process

Releases follow semantic versioning (`MAJOR.MINOR.PATCH`) from the existing tags (`v1.0.0`,
`v1.1.0`, next prepared: `v1.2.0`). Additive features and backwards-compatible fixes bump the
minor or patch version; breaking CLI/API/archive changes bump the major version.

## 1. Preparation (maintainer)

1. Ensure `main` is green: Platform CI, Security scan and iOS Build (if `ios/` changed).
2. Run the local suites and record actual results:
   - `python -m unittest discover -s test -t .`
   - `cd offline_platform/backend && python -m unittest discover -s tests -t .`
   - `cd offline_platform/frontend && npm test && npm run build`
3. Write release notes under `docs/releases/vX.Y.Z.md` and add a `CHANGELOG.md` entry that
   separates shipped features from fixes and states upgrade steps and known limitations.
4. Bump the version: `dl_coursera/__init__.py` (`__version__`) and
   `offline_platform/backend/app/config.py` (`APP_VERSION`).
5. Update `docs/engineering/TASK-STATE.md` with the verification evidence.

## 2. Approval gates

- **Local commits and pushing to `main`:** allowed when the owner has authorized the work and
  validation passed. Never force-push or rewrite history.
- **Tag / GitHub Release / container image push:** requires explicit owner approval.
  Publishing is automated by workflows triggered by a version tag:
  - `.github/workflows/publish-container.yml` → `ghcr.io/freemindtrader/coursera-offline-platform`
    with immutable version tags plus major.minor, sha and latest (for `v*` tags).
  - `.github/workflows/publish.yml` → PyPI package (`dl_coursera`). It is **manual
    dispatch only**: the distribution name belongs to the upstream project, so tag-triggered
    PyPI publishing stays disabled until the package identity is decided (see
    `docs/LEGAL-AND-CONTENT-USAGE.md`).
- **Promotional posts** (`docs/community/` drafts): require owner review; nothing is posted
  automatically.

## 3. Publishing a release (after approval)

```bash
# annotated tag on the validated commit
git tag -a v1.2.0 -m "Coursera Offline Platform v1.2.0"
git push origin v1.2.0
```

Then create the GitHub Release from the tag using `docs/releases/vX.Y.Z.md`, verify the
workflows complete, and confirm the immutable image tag exists:

```bash
docker pull ghcr.io/freemindtrader/coursera-offline-platform:1.2.0
```

## 4. Post-release verification

- Check `/api/health` reports the released version.
- Verify a fresh `git clone` + `docker compose up -d --build` reaches a healthy container.
- Verify upgrade from the previous release preserves courses and progress.
- Record results in `docs/engineering/TASK-STATE.md` and update the release notes if anything
  differed.

## 5. Rollback

If a release is found broken: keep the tag immutable for auditability, mark the GitHub Release
as pre-release or yank it from PyPI if needed, publish a patch release with the fix, and record
the incident in `docs/engineering/KNOWN-ISSUES.md`. Never move an existing tag.

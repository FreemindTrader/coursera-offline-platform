# Security Policy

## Supported versions

Security fixes are made on the `main` branch and included in the next tagged release. Use the
latest release or the current `main` branch; older tags are not maintained separately.

## Reporting a vulnerability

Please report security issues privately through GitHub's private vulnerability reporting:

- https://github.com/FreemindTrader/coursera-offline-platform/security/advisories/new

Include the affected version/commit, deployment method (Docker Compose, manual, NAS), a
description of the impact and reproduction steps. **Do not** include Coursera cookies,
session tokens, personal data or downloaded course material; redact logs before sending.
Please do not open a public issue for an undisclosed vulnerability.

You can expect an acknowledgement and a coordinated fix; please allow reasonable time before
public disclosure.

## Security model and deployment guidance

- **Local-first data.** The platform reads a local course archive and stores state in a local
  SQLite database. It does not send telemetry or contact services other than Coursera (for
  enrollments, downloads, quiz pages, authorized LTI notebooks and cover images).
- **Coursera credentials.** Cookies are written to a file under the git-ignored/persistent data
  directory and are never logged or returned by the API. The optional interactive login uses
  Playwright and is not installed in the Docker image; use cookie import under
  **Settings → Advanced** in containers. Protect the data directory: anyone who can read
  `CourseraCookies.txt` can act as your Coursera session.
- **Network exposure.** The Docker Compose files publish port 8484 on all host interfaces for
  LAN access. With `OFFLINE_PLATFORM_DEVICE_AUTH=1` and
  `OFFLINE_PLATFORM_DEVICE_AUTH_LAN_TRUST=1` (default), clients on private/loopback networks are
  trusted without a token — anyone on the same network can browse courses and change settings.
  Do not expose port 8484 or JupyterLab port 8888 directly to the public internet. Use a
  TLS-terminating reverse proxy with your own authentication for remote access. Setting
  `LAN_TRUST=0` requires device tokens on the LAN, but web browsers cannot sign device
  challenges yet (only the Android app can).
- **JupyterLab.** The optional labs service uses token authentication and binds to loopback by
  default. If you bind it to a LAN address, keep the token secret and never bind publicly.
  Notebooks can execute arbitrary code; only open notebooks you trust.
- **Untrusted input.** Downloaded reading HTML is sanitized and served with a restrictive CSP
  in a sandboxed iframe. All file paths derived from the database or requests are checked
  against allowed roots. Course metadata, archives and notebook contents are still
  third-party data — inspect before importing archives from untrusted sources.
- **Secrets hygiene.** `.env`, cookies, databases, virtual environments and local captures are
  git-ignored. CI runs a gitleaks secret scan on pushes and pull requests; Trivy scans
  dependency manifests on a scheduled/ advisory basis.
- **Known limitations.** Single-user SQLite database; no multi-tenant isolation. See
  [docs/engineering/KNOWN-ISSUES.md](docs/engineering/KNOWN-ISSUES.md) and
  [docs/development/platform-known-issues.md](docs/development/platform-known-issues.md).

## Out of scope

- Vulnerabilities that require the attacker to already control the host, the Docker daemon, or
  the data directory.
- Coursera account restrictions or copyright/content removal requests. For content or
  trademark concerns, open a normal issue without posting private data.
- Issues in third-party dependencies are reported upstream; Dependabot keeps manifests
  updated.

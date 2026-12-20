# Feedback collection process

The project aims to turn feedback into reproducible reports and tested fixes, not to collect
vanity metrics.

## Channels

| Channel | Use for | Response expectation |
|---|---|---|
| [GitHub Issues](https://github.com/FreemindTrader/coursera-offline-platform/issues) | Bugs, installation failures, documentation gaps, concrete feature requests | Triaged with labels; reproduced or asked for missing logs |
| [GitHub Discussions](https://github.com/FreemindTrader/coursera-offline-platform/discussions) | Usage questions, troubleshooting, showcase, design discussions | Community and maintainer replies |
| GitHub private vulnerability reporting | Security issues | See [SECURITY.md](../../SECURITY.md) |
| Pull requests | Code and documentation contributions | Reviewed against the PR template |

## Triage flow

1. **Intake:** new issues get a type label (`bug`, `installation`, `documentation`,
   `enhancement`) and, where suitable, `good first issue` or `help wanted`.
2. **Reproduce:** confirm version (`/api/health`), deployment method, OS and logs (with secrets
   redacted). Ask for a minimal reproduction when the archive or environment matters.
3. **Prioritize:** release-blocking defects (data loss, security, broken install on a supported
   path) first; then regressions; then enhancements matching the roadmap.
4. **Resolve:** fix with a test where practical, update docs/`docs/engineering`, close with the
   commit/release reference.
5. **Learn:** recurring questions become FAQ entries, recurring defects become tests or
   `KNOWN-ISSUES.md` entries; roadmap candidates are updated in
   [ROADMAP.md](ROADMAP.md).

## What to include

- Value of `version` from `/api/health` and the deployment method.
- Exact command and redacted output.
- Whether the archive was created with `--quiz` / `--sync-missing`.
- Device/browser for UI issues.

## What not to send

Cookies, session tokens, personal data, screenshots with private information, or downloaded
course content. Reports containing these will be edited or removed.

## Reporting local study data

Do not attach `platform.db`, archives or notebook workspaces publicly. Describe the structure or
synthetic reproduction instead.

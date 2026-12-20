## What changed

<!-- A concise description of the change and the affected paths. -->

## Why it changed

<!-- The problem, issue link or use case this solves. -->

## How it was tested

<!-- Commands run and results. Report skipped checks honestly. -->

```text
# example
python -m unittest discover -s test -t .      -> Ran 112 tests, OK (skipped=2)
cd offline_platform/backend && python -m unittest discover -s tests -t . -> Ran 164 tests, OK
cd offline_platform/frontend && npm test && npm run build
```

## Checklist

- [ ] No cookies, tokens, credentials, personal data or downloaded course content are included.
- [ ] Documentation updated if behavior, configuration or deployment changed.
- [ ] `docs/engineering/` (DECISIONS / TASK-STATE / KNOWN-ISSUES) updated if relevant.
- [ ] I did not force-push or rewrite shared history.

## Database migrations

<!-- Does this change modify the database schema? Describe backward compatibility. -->

- [ ] No schema change
- [ ] Additive/compatible schema change in `init_db()` (existing data preserved)
- [ ] Requires manual migration (explain below)

## Impact on existing installations

<!-- Does upgrading affect existing archives, progress, settings, env vars, ports or volumes? -->

- [ ] No impact
- [ ] Impact described below (upgrade steps, deprecations, configuration changes)

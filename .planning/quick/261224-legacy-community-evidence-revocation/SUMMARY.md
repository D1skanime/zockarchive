---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Legacy community-evidence withdrawal compatibility summary

The scan-time projection now checks both the canonical semantic key and the
pre-normalization provider-spelling alias against supplied withdrawals. New
evidence still persists only the canonical key; the catalog retains the
submitted provider namespace as provenance. Malformed stored legacy evidence
fails closed instead of becoming a suggestion.

Verification passed: focused `uv run python -m compileall` with bytecode under
`/tmp`, scoped `trunk fmt`, scoped `trunk check --no-fix`, and `git diff
--check`. No tests, runtime, browser, provider, database, Docker, NAS,
Portainer, or deployment action ran.

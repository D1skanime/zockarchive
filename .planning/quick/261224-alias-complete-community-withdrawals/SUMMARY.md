---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Alias-complete community withdrawals summary

The scan-time catalog projection now compares a supplied withdrawal against
the canonical evidence key and every pre-normalization semantic key accepted
for the internal provider. This keeps a retraction effective across both
`screenscraper` and `ss` provenance transitions without rewriting provenance
or treating the aliases as independent evidence.

Verification passed: focused `uv run python -m compileall` with bytecode under
`/tmp`, scoped `trunk fmt`, scoped `trunk check --no-fix`, and `git diff
--check`. No tests, runtime, browser, provider, database, Docker, NAS,
Portainer, or deployment action ran.

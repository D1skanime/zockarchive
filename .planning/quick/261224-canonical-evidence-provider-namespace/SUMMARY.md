---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Canonical community evidence provider namespace summary

`stable_evidence_key()` now uses the canonical scan-provider namespace in its
semantic key material. Catalog imports still store the submitted provider
spelling as provenance, but otherwise identical `screenscraper` and `ss`
evidence now receives one key and cannot count as two independent proofs.

Verification passed: focused Python `compileall` with its bytecode cache under
`$TMPDIR`, scoped `trunk fmt`, `trunk check --no-fix`, and `git diff --check`.
No tests, runtime, browser, provider, database, Docker, NAS, or deployment
actions ran.

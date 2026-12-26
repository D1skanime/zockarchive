---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Phase 85 review findings summary

Resolved BL-01 through BL-03 and WR-01. Community evidence now accepts only
catalog namespaces with a scan consumer, preserving external `screenscraper`
provenance while resolving it through internal `ss`. Validity timestamps use
canonical UTC RFC3339 seconds, active suggestions are bounded by one UTC clock,
and the next boundary is part of the cache token. Portable evidence rejects
trimmed POSIX, Windows, UNC, and `file:` paths. A personal learning candidate
now suppresses community evidence only for the same normalized context and
provider when its target differs.

Verification: focused Python `compileall`, scoped `trunk fmt` and
`trunk check --no-fix`, plus `git diff --check` passed. No tests, runtime,
browser, database, provider, Docker, NAS, or deployment actions ran.

---
phase: 91
plan: "02"
status: complete
---

# Bounded case reads

Implemented permission-filtered case pages, problem counts, detail, bounded
candidate evidence, existing local-link references and paginated observation
and daily-summary reads. Period and model membership use daily aggregates;
last-scan filtering and matching observation counts retain exact observation
identity. Cases without candidate evidence are separate from unavailable facts.
Incomplete source provenance is excluded from restricted-user reads, and
missing evidence is not reported as zero. Offsets and page sizes are bounded.

Scoped Trunk passed. The actual read paths were measured on disposable synthetic
PostgreSQL and MariaDB baselines; see `91-MEASUREMENTS.md` for counts and limits.
No human browser review or test suite was performed.

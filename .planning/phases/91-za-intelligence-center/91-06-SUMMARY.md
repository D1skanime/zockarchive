---
phase: 91
plan: "06"
status: complete
---

# Retention, measurements and documentation

The bounded 90-day diagnostic-payload compaction preserves latest case facts,
observation identities, exact timestamp/model keys and daily counts. Case
history labels compacted details unavailable. Time and model membership use the
indexed daily summary, while last-scan matching uses individual observations.
Updated backend/frontend architecture and the operator workflow.

`91-MEASUREMENTS.md` records actual small synthetic PostgreSQL and MariaDB
migration, list, detail, daily-summary, compaction and aggregate-refresh
measurements, statement counts and plan/index observations. Restricted-user
joins, concurrent scans, realistic growth and large-scale capacity are not
established. No 100k/500k run was made.

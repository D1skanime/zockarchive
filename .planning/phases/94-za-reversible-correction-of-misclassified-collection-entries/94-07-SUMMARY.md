---
phase: 94-za-reversible-correction-of-misclassified-collection-entries
plan: "07"
subsystem: catalog
tags: [concurrency, visibility, follow-up]
requires: ["94-06"]
provides: ["bounded follow-up contract", "additional PostgreSQL note evidence"]
affects: ["future reversible catalog correction"]
tech-stack:
  added: []
  patterns: ["fail-closed coverage", "transaction-owned row locks"]
key-files:
  created: [".planning/phases/94-za-reversible-correction-of-misclassified-collection-entries/94-FOLLOWUP-CONTRACT.md"]
  modified: ["docs/BACKEND_ARCHITECTURE.md"]
key-decisions:
  - "Incomplete coverage blocks correction and suppression."
completed: 2026-12-31
---

# Phase 94 Plan 07: Bounded isolation evidence and follow-up contract

Commit `0840aba23` records the transaction, reader and writer limits and the
requirements for later preview, confirmation, recovery and safe reversal.

On disposable PostgreSQL 16 Alpine at READ COMMITTED, separate sessions invoked
the actual decorated `create_rom_note`, content-only `update_rom_note` and
`delete_rom_note` against a held correction fence. Each hit a 300 ms lock timeout
and succeeded after holder commit and after holder rollback. The synthetic
schema contained a ROM and populated note, and substituted those ORM models;
it was not a full application schema or HTTP integration. The temporary script
is `$TMPDIR/za94-plan7-note-pg.py`. The container was stopped. Setup mistakes
in the temporary script were corrected before the reported run.

Prior wave evidence is retained with its stated limitations. MySQL, actual
public search/count/collection/download/asset entry points, privileged scan
read integration, complete writer families, pre-fence repeatable-read snapshots,
full schemas and cross-resource recovery remain unverified. Neither guard is an
activation hook today; a future implementation must invoke and satisfy them.
The follow-up must not enable correction until those gaps are closed. This plan
does not establish the full protection requested by the original action.

`PYTHONPYCACHEPREFIX="$TMPDIR/za94-plan7-cache" .venv/bin/python -m compileall
-q backend/handler backend/endpoints` and `git diff --check` passed. Commit hook
checks passed. No permanent tests, browser, external service, real catalog, NAS
or deployment were used. Wave reporting and Storybook counting are owned by
the orchestrator.

## Deviations from Plan

The requested full dialect, writer and reader matrix was not executed or proven.
The existing guard remains closed and the handoff identifies unsupported cases
instead of asserting complete protection. PostgreSQL evidence above is narrow;
it is not a substitute for those required integration probes.

## Self-Check: PASSED

The follow-up contract and architecture document exist, and commit `0840aba23`
exists on the job branch.

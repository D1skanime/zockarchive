---
phase: 93
plan: "05"
subsystem: scanner-review
tags: [inventory, review, idempotency, authorization]
requires: ["93-01", "93-02", "93-03", "93-04"]
provides: ["actor-bound inventory API", "local structural review commands"]
affects: ["93-06"]
tech-stack:
  added: []
  patterns: ["mapping-bound capability", "durable idempotency ledger"]
key-files:
  created: ["backend/handler/scan_folder_review.py", "backend/endpoints/scan_folder_review.py", "backend/models/scan_folder_review_request.py"]
  modified: ["backend/main.py", "docs/BACKEND_ARCHITECTURE.md"]
key-decisions:
  - "Structural choices are local and do not decide identities or regions."
  - "Directory decisions require a fresh inventory before activation."
completed: 2026-12-30
---

# Phase 93 Plan 05: Structural review API

Protected, paginated inventory and local structural decision endpoints now bind
requests to an actor, mapping, revision, scope, classifier and inventory generation.

## Implementation

Commit `c2340d407` registers the `tasks.run` API, returns inventory cases and
candidate pages, and supports collection, single game, later and revocation.
The server revalidates the selected directory and its observed ancestors before
acceptance. Grouping conflicts reject unsafe collection or single-game choices.
Directory decisions remain provisional until the next inventory validates the
subtree. Mutations serialize per actor and mapping, and a durable request-key
ledger prevents a repeated command from creating another decision event. A
decision changes the watermark and requires a fresh inventory. The response
explicitly marks identity and region conflicts as not evaluated. A file scope
retains the selected file and uses its parent inventory. Source and decision
data remain local. The generated TypeScript models were produced from the local
OpenAPI export; unrelated generated models were preserved.

## Checks performed

- Python 3.13 compilation for backend handlers, models and endpoints, scoped
  Trunk, staged whitespace check and commit hook: passed.
- SQLite in-memory migration 0204 upgrade and downgrade: passed.
- Local OpenAPI export and an isolated check for all three registered paths and
  the stale-evidence HTTP 409 mapping: passed. The first export attempt lacked
  local runtime configuration; the successful export used a temporary base path.
- Frontend typecheck passed with `NODE_OPTIONS=--max-old-space-size=4096`; the
  default heap attempt ran out of memory. No tests or suites were run.
- The resumed review validation was observed with a synthetic doubled listing:
  41 directory levels of 20 pages each completed over 52 requests. An isolated
  SQLite probe verified a reduced per-actor quota and expired-run cleanup; the
  revised migration upgraded and downgraded on SQLite. Scoped Trunk and Python
  compilation passed after the change. These probes do not establish NAS or
  multi-dialect concurrency behavior.

## Limitations and integration

- Authorization, request-key races, actual filesystem mutation, decision reuse,
  revocation and multi-dialect concurrency have not been exercised end-to-end.
  Plan 06 must integrate and exercise the real user flow. No browser, NAS,
  provider, deployment or production data was accessed.
- Identity and region conflicts are not evaluated by this structural service;
  clients must present that state and cannot treat it as an all-clear. Existing
  catalog overlap protection remains the publication boundary.
- Each review command validates at most 16 listing pages, persists its position
  and returns `pending` until the client repeats the identical command and key.
  The ledger limits each actor to 1,000 keys and deletes up to 100 keys attached
  to expired or removed inventories per new admission. Existing keys remain
  replayable while their inventory is valid. The filesystem is not atomic and
  can change after a paged check; a single-game subtree requires subsequent
  inventory validation before reuse.
- Case effect lists are limited to 50 existing descendant cases and report
  truncation. A decision is not a bulk identity confirmation. Storybook and wave
  report generation remain the orchestrator's responsibility; this plan adds no
  visible component.

## Deviations from Plan

The idempotency requirement required an additional local model and migration.
No new tests were added before human UAT. Full runtime authorization and stale
case verification were not claimed by the limited OpenAPI/error mapping probe.

## Self-Check: PASSED

The named service, endpoints and migration exist; implementation commit
`c2340d407` exists on the job branch.

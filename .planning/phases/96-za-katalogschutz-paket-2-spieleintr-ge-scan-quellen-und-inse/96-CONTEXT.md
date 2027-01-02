# Phase 96: Catalog protection package 2 - Context

**Job ID:** 270102-22d4
**Gathered:** 2027-01-02
**Status:** Ready for planning

<domain>
## Phase Boundary

Protect participating game entry, quick scan, retry, finalization, source identity and missing-row insert paths using the existing catalog transaction and physical identity contract. Phase 94 establishes the lock and visibility foundation; Phase 95's 95-READER-HANDOFF.md assigns these writer gaps to this package. Inventory existing behavior honestly. This is package 2 only.
</domain>

<decisions>
## Implementation Decisions

- The real quick scan must wait on affected identity, reread current state after the lock, and neither overwrite stale data nor reinsert the same identity. Cover rollback, retries, competing missing-row inserts and explicit conflicts. Independent sources must not acquire a global lock.
- Both existing guards stay closed; packages 3 through 6, activation, correction preview/execution/undo, UI and release are deferred.
- No NAS writes, full scans, shared catalog writes, external services, browser, new permanent tests or full suites. Existing targeted checks and isolated integration probes are allowed per-wave. Human performs browser UAT later.
- Before wave 1 run one small check of the isolated dev test profile, database and reproducible small uniquely identified source. Document actual evidence and limitations.
- Provide isolated fixtures and deterministic synchronization for real quick-scan UAT, comparing IDs, source, counts and values before and after controlled catalog transaction for overwrite and duplicate cases.
- Each plan includes documentation acceptance and Storybook wave rules: visible components and their stories in the same plan, full page story in its assembly wave. No UI is in this phase. Count each wave using the required tool; document results.
- Every plan gets a fresh executor and prior wave reports. Each wave records commands, outcomes, dependencies, outstanding cases and Storybook section. Follow repository decomposition policy.
- Technical choices are agent discretion within these constraints; existing user decisions constitute the discussion context.
</decisions>

<code_context>
## Existing Code Insights

Phase 94 lock order is scan operation, platform, roots/mappings, identity scope, ascending ROM IDs and dependent rows. Existing platform and root locks may serialize independent sources and are not proof of source-local concurrency. `roms_core.add_rom`, `scan_rom_identification.py`, and `rom_source_identity_handler.py` have separate read, publication and identity transactions. A missing identity row cannot itself be locked. The physical identity is storage root, device and inode. Inspect all actual callers before choosing the fence.
</code_context>

<specifics>
## Specific Ideas

Use synthetic Game Boy collection `DE - Version` with a few files and an existing single game, only in isolated test data. Record safe evidence without resolved environment values. Phase 95 reader handoff is bounded evidence, not permission to open guards.
</specifics>

<deferred>
## Deferred Ideas

Packages 3-6, production enablement and correction UI and workflow belong to separate assignments.
</deferred>

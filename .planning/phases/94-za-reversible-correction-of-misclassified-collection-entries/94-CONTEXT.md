# Phase 94: Reversible correction of collection entries

## Decisions

- D-01: Use the existing mapping-bound inventory, candidates, source identities, catalog and permissions. Preview identifies the parent, unambiguous children, existing individual games and unresolved conflicts. Source and catalog evidence are revision-bound and revalidated before explicit confirmation.
- D-02: Preserve the entire original entry, metadata, media, history and user relationships for reversal. Reuse proven exact individual games; do not create duplicates or transfer game-specific data without proven identity. Ambiguity is manual; multidisc groups remain intact. Never activate the destructive legacy promotion.
- D-03: Durable idempotent execution and reversal must handle interruption, restart, partial failure and repetition. Reversal refuses to overwrite later changes. NAS access is read-only, and no actual user catalog correction is authorized.
- D-04: No live external services, full scan, full suites, new tests before acceptance, browser, deployment, merge or release. Small isolated technical probes and existing relevant checks at wave boundaries are allowed. Human performs browser acceptance with isolated sample.
- D-05: Every changed visible component has a story in its own plan and the real view has an Im Einsatz story in its composition wave. Run the story counter after every wave and record actual results in WAVE-N-CHECKS.md. Each plan is executed by a fresh gsd-executor. Follow code-size and domain-documentation rules.

## Existing work and boundary

Phase 93 shipped hierarchical inventory and conservative overlap protection. `inspect_folder_conflicts` deliberately reports a parent overlap as conflict. `scan_collection_finalize._promote` calls `CatalogLifecycleHandler.remove_from_catalog`, deleting the parent and arranging media cleanup; its audit is not a reversible correction. The 93-05 draft is unimplemented preliminary work, not an execution record. `FolderInventoryRun` carries binding, generation and completeness, and `FolderInventoryWork` carries subtree digests. ROM incarnation and updated_at exist, but related rows need their own complete revision evidence. No existing correction or rollback is claimed.

## Deferred

Folder-context learning, reference comparisons and trained model candidate are separate follow-ups. No NAS full scan or user-data migration based merely on folder names.

## Planning blocker

The independent plan check found that the drafts do not establish a complete visibility boundary, atomic publication point, crash-state recovery, or serialization of concurrent relation inserts. `roms_query_filters.get_roms_query` and `za_roms_loading` construct separate queries, while direct `select(Rom)` consumers exist outside both. `RomUser`, `CollectionRom`, saves, states, and component and media relations need explicit mutation and insertion coverage; locking only the parent and comparing its timestamp does not establish that coverage. The five preliminary drafts are not executable plans. First establish and verify shared catalog visibility and a transactionally enforced ROM and relation mutation boundary, then implement the requested reversible correction against those contracts. This is a proposed split, not an implemented feature or a verified safety claim.

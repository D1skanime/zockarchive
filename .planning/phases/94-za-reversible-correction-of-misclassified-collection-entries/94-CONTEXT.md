# Phase 94: Catalog safety foundation for later correction

**Job:** 261231-021c. This phase is assigned to this job in `.planning/ki-run/261231-021c.json`.

## Decisions

- D-01: Scope is only the narrowly necessary catalog visibility and transactional protection for affected ROM, user, media and file relationships. Preserve all present behavior and do not change real data. Do not implement correction, preview, rollback or activate suppression.
- D-02: Establish explicit contracts for the follow-up: complete visibility across catalog entry points, stable locked evidence, and serialization of inserts, updates and deletes including indirect relationships. All paths that cannot uphold a contract must fail closed before a future correction may use it.
- D-03: Document actual readers, writers and tables before design. Include ORM and bulk SQL, asynchronous workers, overlapping scans, associations and indirect components. A parent timestamp, existing-row locks or a read-only digest alone is not a phantom-insert fence.
- D-04: Use synthetic isolated data only. No new permanent tests before UAT, full suites, browser, live providers, NAS mutation, deployment, merge or release. Existing targeted checks and temporary concurrency probes are permitted. Record actual evidence and limits at every wave.
- D-05: Each plan uses a fresh gsd-executor, reads earlier wave reports, follows code-size and documentation rules. Count Storybook after each wave; document nothing visible when applicable. No interface change is intended.

## Existing evidence

`roms_query_filters.get_roms_query` and `za_roms_loading.with_details` / `with_simple_details` independently construct queries. `roms_core` has direct ID reads; other direct reads include `roms_query_results`, `stats_handler`, `collections_handler`, `download_manifest_creation` and `scan_folder_conflicts`. Inventory must distinguish public visibility reads from privileged internal evidence and scan conflict reads.

Known writers include `roms_core.add_rom`, `roms_query_indexes` (ROM user and file), `collections_handler` (bulk CollectionRom), `roms_files_sync`, `roms_components_notes`, `roms_media`, `catalog_lifecycle_handler` and scan write fences; this is a starting point, not an exhaustive inventory. `RomUser` and `CollectionRom` do not provide a universal parent revision, and existing scan version tracking does not cover all related mutations. Relations include RomFile, TrackMeta, RomMetadata, RomNote, RomUser, CollectionRom, Screenshot, Save, State, owned/local media, components and indirect children. Include incoming sibling links and source identities. Phase 93's legacy promotion deletes the parent and is not a correction implementation.

## Deferred

The separate follow-up owns correction preview, explicit confirmation, preservation and reversal, recovery, API, UI and its own acceptance. Do not start it here. Folder-context learning and model work remain separate.

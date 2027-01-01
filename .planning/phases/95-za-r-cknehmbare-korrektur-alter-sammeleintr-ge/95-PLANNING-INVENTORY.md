# Planning inventory for the narrowed foundation

This inventory records identified starting points, not complete coverage or
verified protection. Phase 94's evidence remains authoritative within its
stated limits. Both guards remain closed.

## Readers

`catalog_visibility.public_catalog_predicate` returns true, while
`require_catalog_suppression_coverage` always raises. Existing wiring includes
`roms_core`, `roms_query_filters`, `za_roms_loading`, collections, statistics,
manifest and download readers, play sessions and authorization dependencies.
Owner checks also occur in save reads and sync, states, collections and download
transfers. Physical ROM, filesystem identity, scan conflict and scan reads have
separate responsibilities and must remain physical. Redis paths in
`roms_files_media` and `roms_query_results` depend on an unrestricted predicate;
other HTTP and cache paths are not yet fully audited. Phase 94 quicks
`270101-0tv`, `270101-18f`, `270101-2m4` and wave evidence cover only the
cases and substitutions recorded there.

## Writers and insertions

The ROM fence guard always raises and has no production caller. Known open
questions include `download_archive_sets_handler.replace`, which acquires the
archive set before its ROM unlike create/import; `roms_query_indexes` bulk
presence and missing operations, which need sorted owner locks and current
revalidation; `download_transfer_session_lifecycle` manifest-first ordering and
transfer-history and cleanup mutations without an apparent owner fence; and
`download_manifest_creation` persistent manifest insertion without an evident
parent fence. Determine whether each relation is part of later correction or
undo evidence before adapting its actual outer transaction boundary. Existing
Phase 94 probes do not establish these paths. Further indirect writers,
cascades, all callers and missing-row creation still require a complete audit.

## Database and evidence limits

The strict fence admits a clean active READ COMMITTED transaction, locks
existing ROM IDs individually in ascending order and uses current locking
reads. Its version checks are syntax gates, not proof. Phase 94 has bounded,
partly substituted PostgreSQL 16 and MariaDB 11.3 evidence; MySQL, full schema,
earlier caller locks and all callers are not established. Insert serialization
must use mapping/source identity and root scope before any existing ROM lock;
a nonexistent ROM row cannot be locked. Cross-host file writers and direct
SQL remain outside the cooperating database contract. Filesystem and database
changes are not an atomic unit.

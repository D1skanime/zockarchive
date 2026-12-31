---
quick: 261231-gmn
status: complete
---
# Post-acceptance regression repair

- Restored the v2 adapter import boundary and classified only the two local folder-decision POST routes as database control-plane actions. Updated the 18 scan-locale digests after comparing each locale with `main`: each has 63 added keys and zero altered or removed prior keys. Existing complete-digest assertions remain active.
- Corrected a real mapped soundtrack-cover bug: the persisted logical path is resolved relative to the already authorized handler root before opening. Out-of-scope paths are rejected. Extracted the publication helper to stay within code-size limits; four focused path tests cover mapping root, nested mapping and escape rejection.
- Corrected storage enforcement inventory links to actual moved implementations, and recovery tests to instrument the moved directory-entry function. Updated test fixtures to use valid mapping identities and real, bounded read-only inventory inputs. Worker RQ tests still exercise real queue, worker, database and inventory. The new-platform scenario asserts the already-existing mapped platform is skipped, with no provider request or catalog mutation.
- Legacy collection tests now construct previously validated promotion intent directly for internal historical-finalization coverage while explicitly asserting that new public promotion admission remains blocked. No automatic legacy split is enabled. Corrected raw SQL identity-change tests to update the source key consistently with the identity constraint.
- Verification: four affected frontend files, 54 tests passed; frontend typecheck passed. Isolated MariaDB runs: 28 selected cases passed, four actual RQ cases passed, 28 provider/locale cases passed, a further 62 directly affected media/worker cases passed and 18 inventory/authorization cases passed. Some cases overlap between targeted runs; no full suite was run. The disposable harness reported cleanup and unchanged fixture source. Initial failing diagnostics and their causes preceded these results. Trunk checked changed code; Python/SQLAlchemy emitted existing mapper warnings.
- No new human UAT, live external provider, NAS write, merge or release. Previously accepted UAT evidence remains valid; ki-run owns the next regression gate.

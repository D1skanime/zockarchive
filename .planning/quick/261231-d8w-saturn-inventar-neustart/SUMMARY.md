---
quick: 261231-d8w
status: complete
---
# Inventory admission after a revoked decision

- Read-only Dev inspection on mapping 12 revision 1 validated the exact Saturn scope as an existing directory through the actual `_scope` STAT path. The database reported four unexpired pending runs for the actor and mapping, all for the target scope: watermarks 0, 2, 2 and 5. The latest mapping decision event was 5. The admission code counted all four and rejected a fresh run at `MAX_ACTIVE_RUNS=4`; the generic endpoint mapped this to `inventory_refresh_required`. Thus three decision-invalidated runs exhausted the concurrent admission limit. The watermark of a newly admitted run is computed afresh; the old watermark was not reused for it.
- Admission now counts only pending or revalidating runs with the current revision, binding, classifier and decision watermark. Valid capabilities still count against the same four-run limit, stale capabilities remain rejected by review/continuation/publication checks, and the global persisted-row quota and expiration cleanup remain in force.
- Isolated SQLite probe used the actual `create_run` and review handler with synthetic ORM rows, simulating the observed 0/2/2/5 watermarks: a new run was admitted with watermark 5; four current runs still rejected the next; an old review capability remained rejected. Mapping health was substituted only in the review probe. Targeted Trunk and Python compilation passed. No new tests, testsuite, full scan or Dev database writes were performed.
- Human UAT on Dev `6bb32f9f3` established the folder actions are visible at 390px and desktop. A pre-existing select mirror still extends document scroll width; the operator excluded a broader redesign. Prior UAT remains valid. The exact Saturn inventory restart remains to be checked on the centrally deployed committed version, without starting a scan.

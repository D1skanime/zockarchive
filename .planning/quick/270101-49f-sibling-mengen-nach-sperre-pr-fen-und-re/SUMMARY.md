---
phase: quick
plan: 270101-49f
status: complete
---

# Summary: sibling scope and review scope

The review correctly observed that the originally requested preview, correction and undo are absent. The human subsequently and explicitly split the work, assigning only the catalog and transaction foundation to job `261231-021c`. Phase 94's context and follow-up contract already reflect that decision; the verification report now records the scope distinction explicitly. The unavailable promotion and HTTP 409 do not implement the deferred correction.

`lock_main_sibling_update` now rereads the sibling set with `FOR UPDATE` after platform and sorted ROM owner locks and raises `CatalogFenceUnavailable` before the user write when membership differs. `sibling_roms` is a view derived from ROM identity metadata, not an independently inserted association. Existing cooperating ROM creation, update and deletion paths lock the platform; direct external SQL bypassing that scope remains outside the guarantee. The database transaction must be rolled back and retried on conflict.

With isolated synthetic databases on a private internal Docker network, MariaDB 11.3.2 and PostgreSQL 16 each passed: a stable sibling set; a separate committed insertion between initial read and ROM locking, injected by a wrapper around the real owner-lock function; rejection of the changed set; rollback preserving user flags; and a fresh read including the new sibling. Independent additional probes observed `NOWAIT` refusal of an overlapping platform lock and two serialized main-sibling switches leaving exactly one winner. A full seven-identifier view equivalent to the migration's matching expression accepted the locking query on both databases. The integration probes use reduced tables and do not exercise the HTTP endpoint or all external writers. Temporary containers and networks were removed.

Scoped Trunk passed. No permanent tests or test suites were added or run. This backend change was not inspected in a browser: project-specific instructions reserve Dev browser UAT to the operator and prohibit a separate browser harness, and no isolated UAT fixture was retained. The prior human UAT remains evidence only for its original revision; the orchestrator should check the main-sibling control on the current revision with isolated data. Central regression and final approval remain outstanding.

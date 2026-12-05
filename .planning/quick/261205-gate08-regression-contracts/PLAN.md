---
quick_id: 261205-gate08-regression-contracts
title: Repair Phase 59 full-regression contracts after UAT
status: in_progress
created: 2026-12-05
scope: phase59-regression-contracts
depends_on:
  - 261205-phase59-post-uat-logic-tests
---

# Gate 08 regression contracts

1. Classify every Gate 08 failure family against main and the Phase 59 contract:
   a product compatibility defect, an extracted-but-equivalent test seam, or a
   test/config fixture that became stale. Preserve behavioural assertions and
   explain each locale baseline adjustment by its exact changed keys.
2. Reproduce the real persisted legacy IGDB URL-only inventory boundary, then
   make the shared response contract accept legacy URLs alongside new native-ID
   entries without generating IDs, deleting images, or weakening role safety.
   Cover detail, update and scan serialization plus legacy URL suppression and
   retained-media refresh.
3. Reconcile v2 source-contract tests, locale snapshots, scan test stubs, and
   IGDB extraction expectations with the shipped component/module boundaries.
   Add direct composable coverage where a source-text assertion previously
   covered an extracted interaction.
4. Obtain an independent review of the compatibility and test changes. Resolve
   actionable findings, run only directly affected frontend and backend tests
   through the repository's isolated runners, record actual outcomes, update
   STATE, and commit the focused repair. The authoritative full regression
   remains the ki-run acceptance gate.

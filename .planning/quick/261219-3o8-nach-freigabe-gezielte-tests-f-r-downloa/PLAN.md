---
quick_id: 261219-3o8
status: complete
job_id: 261218-2915
---

# Nach Freigabe: gezielte Download- und Handbuchtests

## Scope

Live-UAT is accepted. Add only direct logic tests for the accepted manual
category lifecycle and prepared-download selection rules. Do not simulate
clicks/mouse actions, add snapshots, or alter accepted product behavior.

## Plan

1. Add backend endpoint tests for assigning and explicitly removing a catalog
   manual: verify exact arguments, persisted override, source preservation,
   inline document delivery, and missing-member error behavior.
2. Add direct FilesTab navigation-composable tests for the persisted
   `unassigned` override, successful manual reassignment, and its error path.
3. Add direct prepared-download selection-logic tests for ready-only group
   toggles, partial selection, and start payloads without UI event simulation.
4. Run only these new/directly affected tests and their targeted static checks;
   record results in SUMMARY and state, then commit.

## Acceptance

- Tests execute handlers/composables/endpoints directly and assert arguments,
  state transitions, and failure paths.
- No click, mouse, render-snapshot, or unrelated full-suite tests are added.
- Accepted behavior and visual output remain unchanged.

---
quick_id: 261221-phase80-test-lint-repair
job_id: 261220-881c
phase_dir: .planning/phases/80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un
status: complete
---

# Phase 80 test lint repair

## Scope

Replace the explicit `any` in the accepted connection-recovery test fixture
with the smallest precise heartbeat-store shape. Keep the established test
behavior and assertions unchanged.

## Verification

Run only the directly affected connection-composable test and the focused
Trunk check for that file, then record the Quick completion and commit.

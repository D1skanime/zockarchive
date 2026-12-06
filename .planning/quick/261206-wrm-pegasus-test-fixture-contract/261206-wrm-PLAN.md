---
quick_id: 261206-wrm
title: Complete the Pegasus ROM test double for Libretro media
status: complete
job_id: 261205-f3bf
---

# Quick Task: Complete the Pegasus ROM test double

The full MariaDB regression found nine Pegasus asset-collection failures. The
runtime model now has nullable `libretro_metadata`, but the generic `Rom`
`MagicMock` did not define it. Its implicit mock value was treated as a media
path and correctly rejected by the storage path guard.

<tasks>

<task type="auto">
  <name>Model nullable Libretro metadata in the shared Pegasus test double</name>
  <files>backend/tests/utils/test_pegasus_exporter.py</files>
  <action>Add the production-default `None` for `libretro_metadata` to `_mock_rom`. Preserve the existing safe-relative-path guard and all asset assertions.</action>
  <verify><automated>uv run --project backend python backend/tools/phase34.py backend tests/utils/test_pegasus_exporter.py -q</automated></verify>
  <done>The asset tests use a faithful ROM shape and valid candidate paths continue to be asserted.</done>
</task>

<task type="auto">
  <name>Record the regression fixture correction</name>
  <files>.planning/quick/261206-wrm-pegasus-test-fixture-contract/261206-wrm-SUMMARY.md, .planning/STATE.md</files>
  <action>Record the MagicMock path cause, focused MariaDB evidence, and test-only scope.</action>
  <verify><automated>git diff --check</automated></verify>
  <done>The test fixture and GSD records are ready for an atomic commit.</done>
</task>
</tasks>

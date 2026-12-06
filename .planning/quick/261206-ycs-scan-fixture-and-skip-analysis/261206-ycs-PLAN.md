---
quick_id: 261206-ycs
title: Repair the scan count fixture and classify reported skips
status: complete
job_id: 261205-f3bf
---

# Quick Task: Repair scan count fixture and classify skips

The stopped third full gate reported a detached storage mapping and a skip total
of 19. Do not start another full gate. Revalidate only the reported scan case,
the nine listed skips, and previously repaired Libretro and Pegasus contracts.

<tasks>

<task type="auto">
  <name>Use the production mapping-read contract in the scan-count test</name>
  <files>backend/tests/endpoints/sockets/test_scan_inventory_count.py</files>
  <action>Reload the mapping through `MappingReadContext` before constructing `FSRomsHandler`, so its select-in-loaded storage root is available after the fixture transaction closes. Retain requested-ROM counting assertions.</action>
  <verify><automated>uv run --project backend python backend/tools/phase34.py backend tests/endpoints/sockets/test_scan_inventory_count.py::test_scan_total_counts_only_requested_rom_ids -q</automated></verify>
  <done>The exact MariaDB-CI test no longer accesses a detached lazy relationship.</done>
</task>

<task type="auto">
  <name>Classify and verify the reported skip matrix without widening execution</name>
  <files>.planning/quick/261206-ycs-scan-fixture-and-skip-analysis/261206-ycs-SUMMARY.md, .planning/STATE.md</files>
  <action>Run only the seven deliberately superseded external-denial tests and two RVZ fixture-conditional tests. Record their names and reasons, explain the duplicated failed-shard count, and cite the existing targeted Libretro and Pegasus evidence.</action>
  <verify><automated>Run exactly the nine skipped node IDs through the disposable Phase-34 MariaDB runner.</automated></verify>
  <done>All reported skip causes are classified without adding skips, changing baselines, or triggering a full regression.</done>
</task>
</tasks>

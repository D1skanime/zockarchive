---
quick_id: 261206-kpc
title: Correct the Phase 60 Libretro 404 regression contract
status: complete
job_id: 261205-f3bf
---

# Quick Task: Correct the Libretro 404 test contract

The full MariaDB regression found one new Phase 60 test failure. A Libretro
listing 404 is intentionally represented as `None`, which distinguishes a
provider failure from a confirmed empty listing and preserves existing media.

<tasks>

<task type="auto">
  <name>Align the direct diagnostic assertion with the retained-media contract</name>
  <files>backend/tests/adapters/test_scan_provider_diagnostics.py</files>
  <action>Keep the provider-unavailable warning assertion intact, but assert `None` from the Libretro 404 fetch path rather than the empty-list fallback used by providers whose unavailable result is raised from the coroutine.</action>
  <verify><automated>uv run --project backend python backend/tools/phase34.py backend tests/adapters/test_scan_provider_diagnostics.py::test_libretro_404_listing_becomes_provider_unavailable_warning -q</automated></verify>
  <done>The direct test proves both the retained-media `None` result and the provider-unavailable warning.</done>
</task>

<task type="auto">
  <name>Record the regression correction</name>
  <files>.planning/quick/261206-kpc-libretro-404-test-contract/261206-kpc-SUMMARY.md, .planning/STATE.md</files>
  <action>Record the failing assertion, focused runner result, and no-product-code scope.</action>
  <verify><automated>git diff --check</automated></verify>
  <done>The focused test correction and GSD records are ready for an atomic commit.</done>
</task>
</tasks>

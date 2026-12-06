---
quick_id: 261206-jdn
title: Add direct regression tests after Phase 60 UAT approval
status: complete
completed: 2026-12-06
phase_extension: 60
---

# Quick 261206-jdn Summary

After the approved Phase 60 Live UAT, direct regression tests now cover the
accepted provider, selected-ROM, and Scan Settings contracts without changing
product code.

## Coverage

- Libretro listing 404 becomes an existing `ProviderUnavailable` warning and
  does not cache a false empty result. A real empty listing remains a cached
  no-match, while a failed optional title listing preserves the box-art result.
- A selected-ROM scan reports only selected IDs and does not inspect, mark
  present, reconcile missing ROMs or firmware, or checkpoint unselected
  entries.
- Scan Settings covers load success/failure, dirty/reset, save payload/success,
  save error retention, leave/unload behavior, and listener cleanup.
- The extracted Settings form consumes the parent form through direct emitted
  model bindings, preserving permission, media, toggle, and export-state
  propagation without click, pointer, mouse, or snapshot tests.

## Targeted verification

```text
uv run --project backend python backend/tools/phase34.py backend \
  tests/handler/metadata/test_libretro_handler.py \
  tests/adapters/test_scan_provider_diagnostics.py \
  tests/endpoints/sockets/test_scan_inventory_count.py \
  tests/endpoints/sockets/test_scan.py -q
```

Passed through the existing disposable Phase-34 MariaDB target (exit 0).

```text
cd frontend && npm run test -- \
  src/v2/views/Settings/ScanSettings.test.ts \
  src/v2/components/Settings/ScanSettingsForm.test.ts
```

Passed: 2 files, 10 tests.

No full suite, browser/UAT rerun, provider request, or product-code change was
performed. Team4S Storybook work does not apply: this is a ZA job and the
tested Settings component is not a new primitive.

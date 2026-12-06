---
quick_id: 261206-kpc
title: Correct the Phase 60 Libretro 404 regression contract
status: complete
completed: 2026-12-06
---

# Quick 261206-kpc Summary

The full MariaDB gate reported one new failure in the Phase 60 Libretro 404
test. The test expected `[]`, but the service deliberately returns `None` for
an unavailable listing so callers retain prior media instead of treating the
failure as a confirmed empty inventory.

## Change

- Corrected the direct test expectation to `None`. Its full assertion still
  proves the `metadata_provider_unavailable` warning is recorded.

## Verification

```text
uv run --project backend python backend/tools/phase34.py backend tests/adapters/test_scan_provider_diagnostics.py::test_libretro_404_listing_becomes_provider_unavailable_warning -q
```

The disposable Phase-34 MariaDB target passed 1 test with 0 failures and 0
skips. No product code, broad suite, provider request, browser, or persistent
runtime resource changed.

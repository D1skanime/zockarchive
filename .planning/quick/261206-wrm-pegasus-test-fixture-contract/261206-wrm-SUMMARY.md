---
quick_id: 261206-wrm
title: Complete the Pegasus ROM test double for Libretro media
status: complete
completed: 2026-12-06
---

# Quick 261206-wrm Summary

The full MariaDB regression reported nine Pegasus asset-collection failures.
The shared `Rom` `MagicMock` lacked the nullable `libretro_metadata` property
introduced for durable Libretro title screens. Its automatic mock value was
treated as a candidate path, and the existing safe-relative-path guard
correctly rejected it.

## Change

- Added the model-default `libretro_metadata=None` to the shared Pegasus ROM
  test double. Existing path guard and asset-role assertions are unchanged.

## Verification

```text
uv run --project backend python backend/tools/phase34.py backend tests/utils/test_pegasus_exporter.py -q
```

The disposable Phase-34 MariaDB target passed 26 tests with 0 failures and 0
skips. No product code, broad suite, provider request, browser, or persistent
runtime resource changed.

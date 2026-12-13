---
quick_id: 261213-usb
job_id: 261213-26a4
status: complete
completed: 2026-12-13
commits:
  - 345bb774f
---

# Quick Task 261213-usb: Separate Overview Collection Meanings

## Result

The review finding was confirmed. Provider metadata collections remain directly
after game modes as approved. When personal ZA collections also exist, their
tile row now uses the existing localized `rom.manage-collections` label and a
top separator, so the two collection meanings are no longer adjacent,
identically labelled rows.

No metadata, collection links, tile behavior, provider data, or layout outside
that row changed.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed with existing CSS `:deep`, third-party `eval`, and
  chunk-size warnings.
- `git diff --check` passed.

No test suite, browser automation, provider call, data/media mutation,
container, merge, push, or release action occurred. The project browser rule
keeps final live browser inspection with Root.

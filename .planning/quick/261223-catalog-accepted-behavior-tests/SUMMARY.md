---
id: 261223-catalog-accepted-behavior-tests
title: Add direct regression coverage for accepted catalog behavior
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Summary

Added direct post-UAT regression coverage without changing product behavior.

- Backend resolver coverage verifies all 18 supported UI locales, manual versus
  catalog versus provider priority, English fallback source priority, explicit
  local hiding, and separate `zh-CN` and `zh-TW` resolution.
- Backend package coverage verifies a reviewed local export can be validated as
  a complete manifest plus JSONL shard package, rejects missing or modified
  shards, and rejects a signature that does not match the configured public
  key.
- Protected endpoint coverage verifies activate and rollback delegate the
  chosen generation unchanged, preserve visible namespace/trust/source data,
  return a conflict for an unusable generation, and reject a DLC link using
  only the component target.
- Frontend composable coverage verifies the visible adapter presents catalog
  text before a provider and manual English fallback, keeps Chinese regions
  separate, and still lets an exact local description win.

No Storybook files were added. This is ZockArchive rather than Team4S, and no
new primitive or reusable base component is part of this test-only change.
The existing feature components retain their scoped CSS unchanged.

## Verification

- `npm run test -- --run src/v2/composables/useManualDescription/index.test.ts`
  passed, 11 tests.
- Isolated Phase 34 backend harness ran only
  `tests/handler/test_metadata_catalog_resolution.py` and
  `tests/handler/test_metadata_catalog_package_export.py` and
  `tests/endpoints/test_metadata_catalog.py`, 28 passed.
- `npm run typecheck`, focused `trunk fmt`, focused `trunk check`, and
  `git diff --check` passed.

The first targeted backend run revealed two test assumptions that disagreed
with the documented source order, not a product defect. The tests now model
the established local English base priority for `en-GB` and `en-US`, and the
existing size-before-digest validation order for a changed shard.

## Commit

`0275f69ae test: Katalog-UAT-Verhalten absichern`

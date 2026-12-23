# Quality-Gate TS2741 Fixture Repair – Summary

**Date:** 2026-12-21
**Status:** Complete

## Cause

The regenerated OpenAPI contract makes `DownloadOrderResponse.platform_name` mandatory. Three pre-existing, explicitly typed frontend fixtures did not provide that field, so `vue-tsc --noEmit` stopped with TS2741.

## Implementation

- Added the representative `platform_name: "PC"` value to the existing `order`, `orderFor`, and `standardOrder` fixture builders.
- Kept the generated response type mandatory and retained every existing behavioral assertion; no test was added, weakened, or removed.

## Verification

- `cd frontend && npm run typecheck` — passed.
- No Vitest or other test suite was run, as required before live acceptance.

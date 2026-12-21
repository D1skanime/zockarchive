# Independent review findings, Community Metadata Catalog - Summary

**Date:** 2026-12-21
**Status:** Complete with UAT adapter limitation

## Review findings resolved

- The ROM detail projection now calls the shared catalog resolver through the
  accepted-link and active-generation fence. Its bounded response reports the
  effective description, source, requested/resolved locale, catalog identity,
  and catalog revision. The v2 overview consumes catalog-origin text from that
  projection rather than implementing another catalog resolver.
- Curation draft creation reuses an existing draft for the same namespace and
  exact ROM or component target before allocating an identity.
- Generation responses and the Metadata Sources settings UI now expose the
  release namespace, source label, and local or official trust level before an
  activation action.

## Verification

- Regenerated the OpenAPI contract from an isolated temporary backend schema
  export, retaining only contract files changed by these schemas.
- `trunk fmt` and `trunk check` passed for all changed production files.
- `cd frontend && npm run typecheck` passed.
- No test or test suite was added or run before live acceptance.

## Browser UAT

The required central command `ki-run uat 261221-5ec6` was attempted and refused
with `Diese Aktion ist aus einem KI-Auftrag heraus gesperrt.` The immediate
follow-up `ki-run status` kept job `261221-5ec6` in `nachbesserung`. No raw
Compose command, alternate runtime, browser harness, or external metadata
request was used as a workaround. The root UAT must use the existing ZA Dev
stack to inspect Metadata Sources and a linked ROM detail response.

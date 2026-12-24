---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 01
status: complete
wave: 1
---

# Plan 85-01 Summary

## Outcome

Personal metadata-learning evidence now retains compatible provider-qualified
targets for one ROM context. Provider corrections revoke only the corrected
provider target, while an explicit ROM unmatch remains the only complete
context withdrawal.

## Implementation

- Replaced the exact-link uniqueness contract with platform, normalized source
  context, provider, and provider ID. Alembic revision
  `0172_provider_qualified_learning_links` reconstructs the derived link
  projection from active confirmations that have no recorded retraction.
- Added a matching semantic candidate uniqueness contract. The migration clears
  only derived candidate rows, invalidates the model-state version, and lets
  the repository rebuild from the retained event ledger. It neither changes
  ROM metadata nor revives inactive or explicitly retracted events.
- Scoped a manual provider correction to the same platform, ROM, normalized
  context, and provider. It records a retraction event for the displaced target
  and leaves confirmations from other providers intact. Explicit whole-ROM
  unmatch continues to retract every active confirmation for that ROM context.
- Deduplicated candidate and ranker projections by platform, context, provider,
  and provider ID, so repeated imports and duplicate files cannot inflate local
  evidence. A multi-provider exact context intentionally fails open for the
  current single-target consumer instead of silently picking a provider.
- Confirmed the existing manual-match capture already records only form fields
  explicitly supplied by the operator. Automatic matches and unselected fields
  therefore remain outside personal learning evidence.
- Updated backend architecture documentation with provider-qualified lifecycle,
  independence, retraction, and source-fact boundaries.

## Verification

- `PYTHONPYCACHEPREFIX=<temporary directory> uv run python -m compileall ...`
  passed for the changed model, migration, learning modules, and manual-match
  module.
- `trunk check` for all plan-owned backend and documentation files passed with
  no issues. Trunk applied its normal formatting to the new migration and noted
  that migrations are ignored by the repository's mypy configuration.
- `git diff --check` passed.

No tests were added or run. No database, provider, network, Docker, browser, or
runtime action was performed, as required before live UAT.

## Follow-up boundaries

- Plan 85-02 owns provider-aware transfer and scan-consumer behavior. The
  current exact-link reader fails open when a context has multiple retained
  provider targets, avoiding an arbitrary provider selection.
- The reported unselected Steam persistence defect is outside this plan's
  evidence capture boundary. Plan 85-04 owns the backend mutation/provenance
  investigation and correction.

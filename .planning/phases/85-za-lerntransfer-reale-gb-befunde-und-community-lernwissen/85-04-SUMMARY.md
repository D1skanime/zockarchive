---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 04
status: complete
wave: 4
---

# Plan 85-04 Summary

## Outcome

Manual provider selection is now authoritative. An IGDB external-game reference
can no longer silently persist a Steam ID while an operator saves an IGDB match.
The v2 match surface keeps provider IDs, platform IDs, media origins, and
provider-specific descriptions separate.

## Implementation

- Traced the reported Steam persistence path to `build_igdb_rom`: manual
  provider enrichment merged the returned IGDB result into the update payload,
  including IGDB's `steam_id` external-game reference. The builder no longer
  returns that cross-provider ID for persistence. A selected Steam ID remains
  owned by the submitted form field; automatic scans retain their independent,
  configured Steam enrichment path.
- Kept learning confirmation limited to submitted provider fields and documented
  the manual versus scan authority boundary in the Steam normalization and scan
  application owners.
- Updated the v2 list and grid match details to show each selectable provider
  namespace and ID, the candidate platform ID, and independent ScreenScraper
  and Steam description variants when both exist. It does not merge identities,
  covers, or descriptions. The existing `SearchRom` API contract and generated
  types were unchanged.
- Stopped the local result adapter from presenting one of two available provider
  descriptions as a universal summary. Existing translated labels were reused,
  so locale files did not require new keys.
- Updated backend architecture documentation with the verified mutation chain,
  separate scan policy, source-fact semantics, and the distinction between the
  confirmed Jurassic Park conflict and the still-untraced Monopoly/Montezuma
  observations.

## Verification

- `PYTHONPYCACHEPREFIX=<temporary directory> uv run python -m compileall
  endpoints/roms/manual_match.py handler/metadata/igdb_rom_builder.py
  handler/metadata/steam_merge.py handler/scan_metadata_application.py` passed.
- `npm run typecheck` passed.
- `npm run build` passed. It retained pre-existing Vite warnings for legacy
  `:deep`, chunk size, and a dependency's direct `eval`.
- `python3 src/locales/check_i18n_locales.py` and
  `python3 src/locales/check_i18n_sorted.py` passed.
- Focused `trunk check` passed after its normal formatting fixes, and
  `git diff --check` passed.

No tests were added or run. No browser, provider, runtime, database, Docker,
NAS, deployment, or OpenAPI-generation action was performed.

## Follow-up boundaries

- The current search contract has only a numeric platform ID, not a platform
  label. The UI deliberately exposes that existing identity signal without
  extending the frozen API.
- Provider descriptions are shown side by side only when both ScreenScraper and
  Steam variants are already present. Correcting an underlying provider fact
  remains the existing provider-specific metadata workflow.

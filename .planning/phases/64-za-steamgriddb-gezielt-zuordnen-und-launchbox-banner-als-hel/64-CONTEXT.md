# Phase 64: SteamGridDB matching and LaunchBox Banner Heroes - Context

**Gathered:** 2026-12-08
**Status:** Ready for planning
**Mode:** Autonomous, requirements supplied by the release owner

## Job Binding

This GSD context belongs to ki-run job `261208-5742`. The tracked mapping
`.planning/ki-run/261208-5742.json` binds `job_id` `261208-5742` to
`phase_dir` `.planning/phases/64-za-steamgriddb-gezielt-zuordnen-und-launchbox-banner-als-hel`,
which is this Phase 64 directory.

<domain>
## Phase Boundary

Make SteamGridDB an independently searchable, availability-aware manual match
provider and map only actual LaunchBox `Banner` catalog assets to the existing
optional Hero role. The change extends the established provider and owned-media
lifecycle. It does not infer a match, replace selected media, change a user's
existing provider associations, scan the library, or contact external providers
during validation.
</domain>

<decisions>
## Implementation Decisions

### SteamGridDB matching
- SteamGridDB appears as an accurately named filter with an enabled state based
  on the existing provider heartbeat/configuration state.
- Name searching returns its own provider-qualified candidates even when every
  other metadata provider has no result. ID lookup accepts only SteamGridDB's
  native game ID.
- Selecting an unambiguous candidate stores the real `sgdb_id` and preserves
  all other provider IDs, metadata, names, and media selections. No fuzzy
  automatic match, provider-ID replacement, or platform/remake/edition guess
  is introduced.
- Empty, disabled, invalid-ID, and provider-failure paths remain explicit and
  leave the current association unchanged.

### LaunchBox Banner projection
- Only the documented LaunchBox image type `Banner` projects to `url_heroes`.
  `Fanart - Background` remains artwork and `Clear Logo` remains logo.
- Banner candidates pass through the existing provider inventory, suppression,
  duplicate, quota, provenance, and optional-selection rules. They never become
  an active Hero implicitly and no candidate is invented when LaunchBox lacks
  one.
- Normal scan and explicit media refresh retain their current additive,
  bounded behavior, including an honest terminal outcome when no candidate is
  available.

### Demon's Souls and evidence
- Diagnose only a reproducible current state after confirming the actual
  development catalog. Do not alter this user's associations, delete media,
  rescan a library, or add a title-specific code path.
- Use existing stored fixtures, harnesses, or current catalog data. Do not make
  live metadata-provider requests during verification.
- Before live UAT, add no tests and run no test suite. Required evidence is
  scoped lint, frontend typecheck, and build. Human browser review is reserved
  for the supplied UAT notes.

### Documentation and scope
- Update responsible provider projection and search documentation in the same
  change. New tests and Stories wait for an explicit post-UAT instruction.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `SGDBBaseHandler` already exposes native-ID lookup and provider-media
  normalization. The manual search endpoint and `SearchRomSchema` already carry
  `sgdb_id` and `sgdb_url_cover`.
- `MatchRomDialog.vue` owns source filters, result filtering, and the existing
  deliberate classic match mutation path.
- `launchbox_provider_media` is the single LaunchBox role projection consumed
  by scan identification and explicit media refresh. The established
  `retain_provider_media_inventory` lifecycle protects active/uploaded media,
  duplicate identity, suppression, and quotas.

### Established Patterns
- Backend schemas own transport contracts. Frontend provider filters expose
  unavailable sources as disabled rather than silently omitting them.
- Provider-media roles are projected before entering the shared owned-media
  inventory, never written directly to selected assets.

### Integration Points
- `backend/endpoints/search.py` is the independent SteamGridDB discovery path.
- `frontend/src/v2/components/Dialogs/MatchRomDialog.vue` presents the source
  filter and submits the chosen classic match.
- `backend/handler/metadata/provider_media_projection.py` is the canonical
  LaunchBox role mapper.
</code_context>

<specifics>
## Specific Ideas

- The observed PS3 Demon's Souls entry has current IGDB, ScreenScraper, and
  LaunchBox IDs. It is a diagnostic reference only, never a special case.
- Preserve the existing Hero layout and its 1.8 second transition introduced by
  the predecessor phase.
</specifics>

<deferred>
## Deferred Ideas

- Motif recognition and new Hero layout concepts.
- Post-acceptance tests and Storybook coverage.
</deferred>

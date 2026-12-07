# Phase 62: ZA Heroes, controlled media import, and LaunchBox association - Research

**Researched:** 2026-12-07
**Domain:** Owned-media role migration, bounded provider reconciliation, v2 game-detail presentation, and conservative provider matching
**Confidence:** HIGH for repository integration points, MEDIUM for the one-time legacy classification rule

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Hero lifecycle and detail presentation
- Heroes are a separate media subtab and stored role, never an alias for artwork,
  background, cover, screenshot, or logo. Existing owned-media, upload, permission,
  deletion, suppression, selection, placement, and preview paths must be reused.
- SteamGridDB hero candidates appear as the wide detail-header banner. The independently
  selected existing page background stays visible below it; the logo, left cover, and
  actions stay in their present hierarchy. The Diablo IV reference is the visual target:
  orange portal hero above, existing figures/campfire background below, and a soft
  transition rather than a black band.
- Plan and implement independent Hero/background crop or focus placement using existing
  placement capabilities where possible. Do not silently crop a background merely to
  make room for a hero. Account for desktop and mobile variants.
- Static and animated Heroes are retained through import, persistence, previews,
  selection, game-header rendering, and reload. Verify actual SGDB media formats;
  never flatten animation to a still. Playback is decorative and muted, has no player
  chrome, respects reduced motion, and provides loading/error fallbacks without
  breaking current animated backgrounds or logos.
- Migrate the earlier Hero-as-Artwork association deliberately, without duplicate files,
  asset loss, or damage to active background references. Legacy role reassignment must
  not become a quota bypass.

### Automatic provider-media policy
- Across all selected automatic providers, each game and media role (cover, screenshot,
  artwork, logo, hero) admits at most ten provider-owned files. User uploads, active
  choices, historic over-cap inventories, and foreign existing media remain protected;
  no blind cleanup or replacement is allowed.
- A new game or newly certain ROM association makes one initial additive import. Later
  fast scans may fill only missing provider slots. A role already at ten or more
  provider files is skipped. Candidate shortage legitimately results in fewer than ten.
  Unidentified games never receive substitute provider results.
- Shared initial-import, explicit refresh, legacy-cover, and legacy-screenshot paths use
  the same roles and quota policy. A metadata-only refresh never imports media, and the
  existing media-refresh UI remains the deliberate route for media work. Limits above
  ten are out of scope.
- Suppressed or deleted candidates are never reintroduced. Known provider IDs are skipped
  before download. Content duplicates from different IDs/providers are not retained twice;
  fetching a genuinely new ID for content comparison is permitted. Concurrent scans must
  not exceed the role limit.
- Only deliberately enabled/configured providers contribute candidates. Fill underrepresented
  selected providers first per role, then fall back to others if needed; choose suitable
  candidates randomly inside a provider. Never delete retained images to enforce a quota.

### LaunchBox and conservative provider association
- Keep the current LaunchBox integration and search mechanisms. Explicit media refresh
  must project LaunchBox covers and screenshots as well as artwork/logos, and must prove
  free-slot import behavior.
- Adding or changing one provider association preserves other correct provider IDs.
  Provider-filter and specific/all selection semantics must either support genuine
  exclusivity or state their actual behavior clearly in the UI.
- Diablo IV must never retain or recreate ScreenScraper 291010, which is Diablo II.
  Matching must distinguish II, III, and IV. An uncertain or absent result stays
  unassociated, rather than carrying a previous unsafe association forward.
- Unlinking a provider excludes its retained source URLs and inventory from future fetches,
  including manual-source discovery. It does not remove uploads or other-provider media.
  Existing wrong saved media require explicit, explainable treatment, never mass deletion.

### Provenance, feedback, and manual scope
- Existing cards and badges show provider provenance for cover candidates and user uploads.
  Unknown legacy provenance remains honestly unknown. Refresh outcomes distinguish added,
  present, suppressed, duplicate, missing association, and provider failure. The dialog
  action label follows the selected metadata/media mode.
- First inspect the intermittent manual viewer and its dependencies read-only. Include a
  manual correction only if it is small and isolated. Do not claim a permanent PDF defect:
  the same PDF later rendered after initial 300x150 canvas sizing. The wrong Diablo II
  manual source originated from the removed incorrect ScreenScraper ID, not confirmed
  LaunchBox data.
- Preserve manual replacement and user files. Clearly name local download versus cloud
  source reimport; do not let cloud reimport silently restore a removed unsafe source.
  A larger viewer/import/association redesign becomes a separate follow-up proposal.

### Evidence and delivery constraints
- Use existing architecture/components and update domain and architecture documentation.
  Keep the phase to at most eight executable plans, with waves and dependencies.
- Before human UAT, do not add or modify tests, stories, browser harnesses, or run test
  suites. Required technical evidence is scoped typecheck, lint, and build only. Do not
  contact external metadata services, except at most one unavoidable request reported
  explicitly. No deployment, production/NAS, Team4s, merge, or push action is authorized.
- Independent plan review precedes production code. The final verification must be honest
  about deferred tests and human UAT, with separate lists for changed behavior and
  refactored behavior expected to remain visually unchanged.

### the agent's Discretion

No separate discretion section was recorded.

### Deferred Ideas (OUT OF SCOPE)

- A non-trivial manual viewer/import/association overhaul is a later dedicated job.
- Post-UAT tests and Storybook stories are intentionally deferred until a later explicit
  ki-run instruction after human acceptance.
</user_constraints>

## Project Constraints (from AGENTS.md)

- Work only in the canonical Linux checkout and preserve unrelated worktree changes. Do not deploy, access NAS data, restart Team4S, or alter Team4S. [VERIFIED: AGENTS.md]
- New UI belongs in `frontend/src/v2/`, reuses existing primitives/composites, follows the v2 focused skills, and preserves the backend-owned API contract. [VERIFIED: CLAUDE.md]
- A role/schema API change requires migration, backend-schema ownership, regenerated frontend types when the OpenAPI contract changes, and current architecture documentation. [VERIFIED: CLAUDE.md]
- Do not create or run tests, Storybook, browser harnesses, containers, databases, or external-provider calls before live UAT. Only scoped typecheck, lint, and build are permitted evidence. [VERIFIED: 62-CONTEXT.md]
- Avoid further growth of legacy monoliths and record any unavoidable production file beyond 500 logical lines with a decomposition review. [VERIFIED: CLAUDE.md]

## Summary

Phase 61 already provides the correct single publisher for provider-owned media: retained actual-origin inventories flow through `refresh_provider_media_inventories`, durable suppression is read before download, and `get_active_provider_media_by_role` plus locked reconciliation enforce the ten-item limit for cover, screenshot, artwork, and logo. Hero is absent from each of those role enumerations and from the database check constraint, so a first-class Hero requires one additive role migration and propagation through every existing role-qualified seam rather than an artwork alias. [VERIFIED: `backend/models/rom/_shared.py`; `backend/alembic/versions/0155_active_owned_logo_candidates.py`; `backend/handler/metadata/provider_media_refresh.py`; `backend/handler/database/provider_media_inventory.py`]

SteamGridDB's typed service already exposes paginated Hero candidates, but the response type currently omits an animation type and restricts MIME typing to PNG, JPEG, and WebP. The planner must preserve the original downloaded bytes and returned MIME in owned storage, extend the typed provider record only after fixture/cassette inspection, and use an HTML media element for animated assets instead of the static image-only card/header paths. No live SGDB request is needed. [VERIFIED: `backend/adapters/services/steamgriddb.py`; `backend/adapters/services/steamgriddb_types.py`; `backend/handler/metadata/sgdb_handler.py`; `backend/handler/metadata/provider_media_refresh.py`]

LaunchBox currently projects only `Fanart - Background` and `Clear Logo` into the shared inventory despite its handler already producing cover and screenshot URLs. Extending that projector is the narrow fix for media refresh. Separately, the generic ROM update path preserves unmentioned provider IDs but fetches a changed ScreenScraper ID without a title-safety gate and can remove old provider legacy files when any ID changes. Association and unlink work must therefore clear only the unlinked origin's retained inventory and unsafe source fields, preserve unrelated provider IDs and uploads, and reject title-series ambiguity before persisting an association. [VERIFIED: `backend/handler/metadata/launchbox_handler/media.py`; `backend/handler/metadata/provider_media_projection.py`; `backend/endpoints/roms/__init__.py`; `62-CONTEXT.md`]

**Primary recommendation:** Plan no more than seven executable plans: role/schema and migration, provider discovery/admission/deduplication, legacy migration, v2 Hero tab and header composition, LaunchBox projection plus association safety, feedback/provenance/manual read-only assessment, then docs/typecheck-lint-build verification. Keep all imports in the existing publisher and all UI mutations in the existing owned-media lifecycle. [VERIFIED: repository inspection; `62-CONTEXT.md`]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Hero role, selected-Hero reference, migration, suppression, quota and deduplication | Database / Storage | API / Backend | `RomOwnedMedia` is role-keyed persistent state; provider reconciliation owns the locked publication boundary. [VERIFIED: `backend/models/rom/_owned_media.py`; `backend/handler/database/provider_media_inventory.py`; `backend/handler/metadata/provider_media_refresh.py`] |
| Hero candidate discovery and retained provider inventory | API / Backend | Database / Storage | SGDB/LaunchBox adapters normalize provider data before the shared retained-inventory publisher. [VERIFIED: `backend/handler/metadata/sgdb_handler.py`; `backend/handler/metadata/provider_media_projection.py`; `backend/handler/metadata/rom_media.py`] |
| Hero banner, fallback, reduced motion, previews and subtab | Browser / Client | API / Backend | The v2 detail view owns presentation; its detailed-ROM response supplies owned content URLs and canonical refresh state. [VERIFIED: `frontend/src/v2/views/GameDetails.vue`; `frontend/src/v2/components/GameDetails/MediaTab.vue`; `backend/endpoints/responses/rom_detail.py`] |
| LaunchBox cover/screenshot projection and refresh feedback | API / Backend | Browser / Client | Projection, identity, retained snapshots, and outcome classification must be authoritative server behavior; the dialog only starts the explicit media operation. [VERIFIED: `backend/handler/metadata/provider_media_projection.py`; `backend/endpoints/sockets/scan_media.py`; `frontend/src/v2/components/Dialogs/RefreshMetadataDialog.vue`] |
| Conservative provider association and unlink | API / Backend | Browser / Client | The protected update endpoint owns provider ID persistence and source cleanup; metadata edit/match controls must accurately represent its semantics. [VERIFIED: `backend/endpoints/roms/__init__.py`; `frontend/src/v2/components/EditRom/MetadataIdSection.vue`; `frontend/src/v2/components/MatchRom/MatchRomProviderFilter.vue`] |

## Standard Stack

| Module / library | Purpose | Required approach |
|---|---|---|
| Existing `RomOwnedMedia` catalog and Alembic | Durable role/origin/state, selected pointers and cross-dialect schema evolution | Add Hero to the existing enum and check constraint through a migration patterned after the logo migration. [VERIFIED: `backend/models/rom/_owned_media.py`; `backend/alembic/versions/0155_active_owned_logo_candidates.py`] |
| Existing provider publisher | Provider inventory normalization, suppression, bounded admission, download and locked reconciliation | Extend all role maps with Hero; do not add another downloader or quota table. [VERIFIED: `backend/handler/metadata/rom_media.py`; `backend/handler/metadata/provider_media_refresh.py`] |
| Existing v2 media composites and `useReducedMotion` | Accessible selected-media UI and route-persisted subtabs | Extract a focused Hero composable/subtab and header banner component instead of expanding Artwork or GameDetails into a monolith. [VERIFIED: `frontend/src/v2/components/GameDetails/MediaTab.vue`; `frontend/src/v2/components/GameDetails/ArtworkSubtab.vue`; `frontend/src/v2/composables/useReducedMotion.ts`; `CLAUDE.md`] |

**Installation:** No package installation is required. [VERIFIED: repository inspection]

## Architecture Patterns

### System Architecture Diagram

```text
configured, identified providers
        |
        v
provider-specific role projection (SGDB Hero, LaunchBox Cover/Screenshot/Artwork/Logo)
        |
        v
retained actual-origin inventory ---- unlink removes only its origin snapshot/source
        |
        v
role normalization -> suppression + active rows -> role capacity <= 10
        |                                          |
        |                                          +-> lock-time capacity recheck
        v
content identity comparison -> owned-media reconciliation -> selected Hero pointer
                                                            |
                                                            v
 MediaTab Hero management -> GameDetails Hero banner -> static img or muted video fallback
                                      |
                                      +-> independent existing background remains below
```

### Pattern 1: Add a real role end-to-end

Add `HERO` wherever role-specific validation currently enumerates Cover, Screenshot, Artwork, and Logo: enum, database constraint migration, upload/reconcile allowance, provider keys, retained inventory, quota grouping, response schema, selected reference, role-specific UI, and documentation. The existing logo addition demonstrates that changing only the Python enum is insufficient because `romownedmediarole` is an explicit database check constraint. [VERIFIED: `backend/models/rom/_shared.py`; `backend/alembic/versions/0155_active_owned_logo_candidates.py`; `backend/handler/database/roms_media.py`; `backend/endpoints/roms/media.py`]

### Pattern 2: Provider-wide bounded, additive admission

Keep full per-provider snapshots, aggregate only configured/identified provider origins, remove suppressed and known active candidates before I/O, deduplicate content after retrieval when identity is new, then admit only unused capacity. The current code has candidate-ID deduplication and a lock-time role capacity recheck, but it does not model source-content equality across different provider IDs and its random global ordering does not explicitly favour underrepresented enabled providers. Implement those policies inside the shared admission layer so scan, explicit media refresh, and legacy paths cannot diverge. [VERIFIED: `backend/handler/metadata/provider_media_refresh.py`; `backend/handler/database/provider_media_inventory.py`; `backend/handler/database/provider_media_suppression.py`; `62-CONTEXT.md`]

### Pattern 3: Migration by evidence, never by broad artwork reclassification

Only migrate a legacy artwork row to Hero when its retained provider identity and inventory establish that it is an SGDB Hero. Update the existing row in place so paths, provider identity, suppression history, and any active background placement remain inspectable; do not clone files. If a background placement refers to the row, preserve that artwork/background behavior or leave the row as artwork rather than silently changing the active background. A migrated Hero must count as an existing Hero candidate for quota. [VERIFIED: `backend/models/rom/_owned_media.py`; `backend/handler/database/roms_media_placements.py`; `backend/handler/metadata/rom_media.py`; `62-CONTEXT.md`]

### Pattern 4: Header presentation separates Hero from background

Render the selected Hero in a dedicated header-area component and keep `useBackgroundArt` driven by existing background placements. Use a normal `<img>` for static Hero media and a muted, looped, playsinline `<video>` only for supported animated video MIME, with poster/loading/error fallback to the existing layout. Reduced motion must stop decorative playback without replacing or mutating the selected Hero. Do not reuse `GameHeader`'s title-logo image path as Hero presentation. [VERIFIED: `frontend/src/v2/views/GameDetails.vue`; `frontend/src/v2/components/GameDetails/GameHeader.vue`; `frontend/src/v2/composables/useBackgroundArt.ts`; `frontend/src/v2/composables/useReducedMotion.ts`; `62-CONTEXT.md`]

### Pattern 5: LaunchBox only supplies an associated, actual-origin inventory

`launchbox_provider_media` should turn the already associated handler result into Cover, Screenshot, Artwork, and Logo candidates. It must not independently search or infer a game during a media-only refresh. The existing handler already returns `url_cover`, `url_screenshots`, and typed image metadata, while the current projector discards the first two. [VERIFIED: `backend/handler/metadata/launchbox_handler/media.py`; `backend/handler/metadata/provider_media_projection.py`; `backend/endpoints/sockets/scan_media.py`]

## Runtime State Inventory

| Category | Items found | Action required |
|---|---|---|
| Stored data | `rom_owned_media.role` has an explicit check constraint; rows can carry legacy SGDB Hero-as-Artwork identity, placements, provider snapshots, suppression tombstones, and selected-logo/cover pointers. [VERIFIED: `backend/models/rom/_owned_media.py`; `backend/alembic/versions/0155_active_owned_logo_candidates.py`; `backend/handler/metadata/rom_media.py`] | Add a reversible Hero role migration and a narrow, idempotent data migration. Preserve rows/files and do not reinterpret unknown artwork. |
| Live service config | Enabled metadata sources and LaunchBox availability are configuration/heartbeat controlled. [VERIFIED: `backend/handler/metadata/launchbox_handler/handler.py`; `frontend/src/v2/components/Dialogs/RefreshMetadataDialog.vue`] | Respect the current selected/enabled provider set; no service reconfiguration. |
| OS-registered state | None, verified by scope inspection. [VERIFIED: repository inspection] | None. |
| Secrets/env vars | SGDB and LaunchBox configuration is consumed by existing services; values were not read. [VERIFIED: `backend/adapters/services/steamgriddb.py`; `backend/handler/metadata/launchbox_handler/handler.py`] | No secret change, and do not record values. |
| Build artifacts | Generated frontend OpenAPI types contain owned-media role unions. [VERIFIED: `frontend/src/__generated__/`; `CLAUDE.md`] | Regenerate only if response/request contracts add Hero fields. |

## Common Pitfalls

1. **Role added only in Python.** The database role constraint rejects a new role until migrated, and endpoint/database role allow-lists can still reject it. Mitigation: search every `RomOwnedMediaRole` allow-list and use the logo migration as the cross-dialect template. [VERIFIED: `backend/alembic/versions/0155_active_owned_logo_candidates.py`; `backend/handler/database/roms_media.py`; `backend/endpoints/roms/media.py`]
2. **Hero migration damages a background.** Artwork is currently placement-eligible and Hero must not be an accidental background alias. Mitigation: migrate only provider-proven SGDB Heroes and audit each selected placement before changing a row. [VERIFIED: `backend/handler/database/roms_media_placements.py`; `62-CONTEXT.md`]
3. **Concurrent scans overfill slots.** Admission is initially computed outside publication, so the locked reconciliation closure remains mandatory and must include Hero. Mitigation: retain the final active-role capacity recheck and report capacity as present rather than a failure. [VERIFIED: `backend/handler/metadata/provider_media_refresh.py`; `backend/handler/database/provider_media_inventory.py`]
4. **Different provider IDs duplicate identical bytes.** Current identity is provider/native-ID (or URL hash), not content hash. Mitigation: after a new candidate download, compare validated bytes/content hash with active owned media before persisting, retain one canonical row, and classify the other as duplicate without deleting protected prior media. [VERIFIED: `backend/handler/metadata/rom_media.py`; `backend/models/rom/_owned_media.py`; `62-CONTEXT.md`]
5. **LaunchBox refresh silently omits covers/screenshots.** The handler computes both but the projector currently returns empty lists for them. Mitigation: extend only the projector, then use the common admission/publisher. [VERIFIED: `backend/handler/metadata/launchbox_handler/media.py`; `backend/handler/metadata/provider_media_projection.py`]
6. **Wrong ScreenScraper continuation returns after unlink.** The generic update path can fetch a supplied changed ID and legacy manual source depends on provider metadata. Mitigation: remove the unlinked origin's retained inventory/source URLs, preserve other provider state, and make title-series confidence explicit before saving a new association. [VERIFIED: `backend/endpoints/roms/__init__.py`; `backend/endpoints/roms/manual.py`; `62-CONTEXT.md`]
7. **PDF viewer fix becomes a scope expansion.** The current viewer keeps heavy panels mounted specifically to avoid remount freezes, and the reported symptom is intermittent initial sizing. Mitigation: inventory its lifecycle read-only first; include only a demonstrably isolated fix. [VERIFIED: `frontend/src/v2/components/GameDetails/MediaTab.vue`; `frontend/src/v2/components/GameDetails/PdfViewer.vue`; `62-CONTEXT.md`]

## Don't Hand-Roll

| Problem | Do not build | Use instead | Why |
|---|---|---|---|
| Provider media storage or deletion | A Hero-specific folder/API/tombstone model | Existing owned-media routes, storage, suppression and reconciliation | They already enforce permissions, relative paths, optimistic versions and durable provider deletion. [VERIFIED: `backend/endpoints/roms/media.py`; `backend/handler/database/roms_media.py`; `backend/handler/database/provider_media_suppression.py`] |
| A second provider scanner | A direct LaunchBox or SGDB refresh UI request | Retained inventories plus `refresh_provider_media_inventories` | One publisher is required for quota, suppression, and concurrency invariants. [VERIFIED: `backend/handler/metadata/provider_media_refresh.py`; `62-CONTEXT.md`] |
| Header animation controls | A custom player with transport UI | Native muted decorative image/video element with reduced-motion handling | The product decision forbids player chrome and Hero animation must remain non-interactive decoration. [VERIFIED: `62-CONTEXT.md`] |

## Documentation Consequences

- Update the owned-media and provider capability sections in `docs/BACKEND_ARCHITECTURE.md` for Hero, all five quota roles, content-duplicate handling, LaunchBox Cover/Screenshot projection, association/unlink safety, and migration behavior. [VERIFIED: `docs/BACKEND_ARCHITECTURE.md`; `CLAUDE.md`]
- Update `docs/FRONTEND_ARCHITECTURE.md` for the Hero subtab/header component, static/animated fallback, independent background layering, and media-refresh feedback if those contracts change. [VERIFIED: `docs/FRONTEND_ARCHITECTURE.md`; `CLAUDE.md`]
- Add concise domain comments only at the new migration/admission and Hero presentation responsibility boundaries. Do not add historical phase comments. [VERIFIED: `CLAUDE.md`]

## Validation Architecture

The repository has backend pytest and frontend Vitest infrastructure, but the locked Phase 62 boundary forbids authored/modified tests and all test-suite execution before human UAT. Therefore no Wave 0 tests, stories, browser harness, or external provider exercise may be planned or executed now. [VERIFIED: `backend/tests/handler/metadata/test_rom_media.py`; `frontend/src/v2/components/GameDetails/MediaTab.test.ts`; `62-CONTEXT.md`]

| Evidence allowed before UAT | Scope |
|---|---|
| Frontend typecheck | Changed TypeScript/Vue contracts only. [VERIFIED: `CLAUDE.md`; `62-CONTEXT.md`] |
| Lint | Changed source and documentation files only. [VERIFIED: `CLAUDE.md`; `62-CONTEXT.md`] |
| Production build | Frontend build after type/API updates. [VERIFIED: `CLAUDE.md`; `62-CONTEXT.md`] |

**Deferred post-UAT coverage:** role migration and retention, quota fill/full/concurrent behavior, underrepresented-provider selection, suppression and content duplicates, SGDB static/animated persistence and fallback, LaunchBox free-slot Cover/Screenshot/Artwork/Logo import, provider unlink/manual-source exclusion, and Diablo IV versus Diablo II negative matching. These must use fixtures/mocks, never repeated live provider search. [VERIFIED: `62-CONTEXT.md`]

## Security Domain

| ASVS area | Applies | Control |
|---|---|---|
| V4 Access control | Yes | Reuse protected owned-media and ROM update routes; Hero selection/deletion/upload inherits the existing ROM permission scope. [VERIFIED: `backend/endpoints/roms/media.py`; `backend/endpoints/roms/__init__.py`] |
| V5 Input validation | Yes | Retain HTTPS candidate normalization, image-size limit, safe labels and relative owned paths. [VERIFIED: `backend/handler/metadata/rom_media.py`; `backend/handler/metadata/provider_media_refresh.py`; `backend/models/rom/_shared.py`] |
| V8 Data protection | Yes | Do not log provider URLs or secret configuration, and retain only owned controlled storage paths in responses. [VERIFIED: `62-CONTEXT.md`; `backend/endpoints/responses/rom_detail.py`] |

## Open Questions

1. **Which historic artwork rows are provably SGDB Hero rows?**
   - Known: current SGDB media is retained by provider/native ID and former Hero mapping used Artwork. [VERIFIED: `backend/handler/metadata/sgdb_handler.py`; `backend/handler/metadata/rom_media.py`; `62-CONTEXT.md`]
   - Resolution: plan an idempotent migration that joins the retained SGDB Hero inventory by native ID; leave unmatched rows unchanged and record count/outcome without provider URLs. [RECOMMENDATION]
2. **What animated formats occur in stored SGDB Hero fixtures/cassettes?**
   - Known: current type model declares static/animated only for grids and MIME excludes GIF/video. [VERIFIED: `backend/adapters/services/steamgriddb_types.py`]
   - Resolution: inspect existing repository fixtures/cassettes and storage validator support without live traffic; extend typed contract from evidence, then select `<img>` or `<video>` by persisted MIME. [RECOMMENDATION]
3. **Can the manual correction stay small?**
   - Known: `MediaTab` retains the manual panel mounted to avoid parser-remount freezes, while the reported 300x150 first canvas was intermittent. [VERIFIED: `frontend/src/v2/components/GameDetails/MediaTab.vue`; `62-CONTEXT.md`]
   - Resolution: read-only dependency/lifecycle assessment is a bounded plan task; defer if the fix reaches viewer/import/association redesign. [RECOMMENDATION]

## Sources

### Primary

- Repository source: `backend/handler/metadata/provider_media_refresh.py`, `backend/handler/database/provider_media_inventory.py`, `backend/handler/metadata/rom_media.py`.
- Repository source: `backend/handler/metadata/launchbox_handler/`, `backend/handler/metadata/provider_media_projection.py`, `backend/endpoints/roms/__init__.py`.
- Repository source: `frontend/src/v2/views/GameDetails.vue`, `frontend/src/v2/components/GameDetails/MediaTab.vue`, `GameHeader.vue`, `ManualSubtab.vue`, and `PdfViewer.vue`.
- Locked decisions: `62-CONTEXT.md`.

## Metadata

**Confidence breakdown:**
- Existing publisher and quota integration: HIGH, directly traced in the current checkout.
- Hero migration: MEDIUM, the required target is locked but legacy rows need inventory-backed classification.
- LaunchBox projection and association risks: HIGH, directly traced in handler/projector/update code.
- Animation format specifics: MEDIUM, typed source supports Hero endpoint but fixture-based format confirmation remains a plan task.

**Research date:** 2026-12-07
**Valid until:** implementation begins, or 30 days for stable repository evidence.

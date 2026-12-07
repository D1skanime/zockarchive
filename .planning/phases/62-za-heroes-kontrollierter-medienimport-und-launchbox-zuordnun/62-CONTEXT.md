# Phase 62: ZA Heroes, controlled media import, and LaunchBox association - Context

**Gathered:** 2026-12-07
**Status:** Ready for planning
**Source:** Job 261207-60f7, locked human decisions

<domain>
## Phase Boundary

Introduce Heroes as a first-class owned-media role, preserve the separate game
background and existing cover/logo/action layout, and make automatic provider-media
admission role-wide, additive, bounded, provenance-aware, and safe under concurrent
scans. Repair the existing LaunchBox media projection and conservative provider
association behavior. Manual handling is only included when a small, isolated
correction is demonstrated; a larger manual lifecycle change is explicitly deferred.
</domain>

<decisions>
## Implementation Decisions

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
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/adapters/services/steamgriddb.py` and its typed hero endpoints already discover
  SteamGridDB heroes.
- Existing provider-media reconciliation and owned-media lifecycle provide durable media,
  provenance, suppression, uploads, deletion, and active-placement mechanisms.
- `frontend/src/v2/components/GameDetails`, `MediaTab`, `RefreshMetadataDialog`,
  `MatchRom`, and `EditRom` provide the current UI integration surfaces.
- The existing LaunchBox handlers and metadata-ID editor are the required association path.

### Established Patterns
- Backend schemas own API contracts; generated frontend types must be refreshed only if
  contract changes demand it.
- v2 pages compose feature components and existing R primitives. Existing media cards,
  badges, tabs, dialogs, and translated feedback are reused.
- Provider work is additive and runs through owned-media publication rather than direct
  filesystem mutation.

### Integration Points
- SteamGridDB candidate normalization, provider-media admission/publication, and current
  scan/refresh orchestration are the backend integration boundary.
- Game-detail media presentation and metadata refresh/match dialogs are the frontend
  integration boundary.
</code_context>

<specifics>
## Specific Ideas

- `tasks/za-heroes-diablo-vorschau.png` is the approved Diablo IV header composition.
- `tasks/za-20261207-launchbox-diablo-live-uat.md` records the successful Diablo IV
  LaunchBox 418344 mapping and the required empty-ID update regression.
- `tasks/za-20261207-diablo-handbuch-uat.md` records the manual investigation boundary.
</specifics>

<deferred>
## Deferred Ideas

- A non-trivial manual viewer/import/association overhaul is a later dedicated job.
- Post-UAT tests and Storybook stories are intentionally deferred until a later explicit
  ki-run instruction after human acceptance.
</deferred>

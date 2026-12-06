# Phase 60: ZA: Provider-Medien vollständig und einzeln verifizieren - Context

**Gathered:** 2026-12-05
**Status:** Ready for planning

<domain>
## Phase Boundary

Make explicit media refresh additive and origin-aware for every selected,
configured provider. Reuse the existing provider adapters, retained inventory,
owned-media reconciliation, uploader and v2 media UI. Correct only proven role
projection gaps, especially Libretro title-screen persistence, without treating
logos as screenshots or backgrounds. Record truthful provider capability and
evidence boundaries for the complete provider matrix.

Phase 59 and commits `92fc0270d`, `4135db4ff`, and `7b9855d22` are starting
evidence, not automatic acceptance. Their current implementation must be
preserved where correct and changed only where the data-flow audit proves a
remaining gap.

## Authoritative Job Binding

This phase is bound to ki-run job `261205-f3bf`. The authoritative manifest
is `.planning/ki-run/261205-f3bf.json`; its required, relative `phase_dir` is
`.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren`.
The manifest mapping is the source of truth for this job-to-phase association
and must remain identical to this context.
</domain>

<decisions>
## Implementation Decisions

### Refresh and ownership
- An explicit media refresh consults every selected eligible provider even when
  that provider has a retained inventory. Existing inventory remains the
  failure fallback and is never cleared merely to force discovery.
- Provider responses are identity-confirmed, accumulated by actual provider,
  then reconciled through the existing owned-media boundary. A failure, empty
  response, or unavailable provider is isolated to that origin.
- New candidates are additive. Provider-identity-and-role suppressions,
  uploads, active cover/background choices, and the one-or-none active logo
  remain authoritative.

### Roles and sources
- ScreenScraper fanart is artwork and wheel/wheel-hd is a logo. LaunchBox
  `Fanart - Background` is artwork and `Clear Logo` is a logo, using its
  existing Metadata.xml/index/CDN architecture only.
- Libretro Named Snaps are screenshots, Named Titles are title screens, and
  Named Logos are logos. No Logo or Title source may silently enter screenshot
  or background candidates.
- ES-DE gamelist fanart and marquee keep their existing local parser semantics.
  A marquee is not promoted to a title logo without an existing compatible
  role.
- Providers which are identity, platform-logo, proxy, disabled, unconfigured,
  or cover/screenshot-only sources must be documented as such. No unsupported
  artwork or logo role is invented.

### Evidence and safety
- Do not call external providers from this job. Evidence is explicitly marked
  as response, retained/cache, fixture, code-only, disabled, or blocked.
- ScreenScraper infrastructure health and authenticated account/media access
  are separate facts. A green infrastructure check is not a successful
  authenticated media request; no credentials are changed or exposed.
- The briefly requested isolated test environment was explicitly withdrawn on
  2026-12-06. Do not create a stack, container, database, volume, migration,
  or tokenized test target for this phase. The existing ZA-Dev service may be
  checked read-only through normal app and API health paths, but destructive
  pytest routes must not target its real library.
- Automated provider-media regression remains open: the known backend targets
  require the withdrawn isolated database contract. Browser checks belong to
  Root. No external provider probe, browser automation, production/NAS access,
  credential change, or invented live result is permitted.

### Review and completion
- An independent plan review is required before product changes, with material
  findings incorporated and the plan version recorded.
- An independent code review is required after implementation. Documentation
  includes architecture responsibility and a per-provider capability/evidence
  matrix. The handoff waits for human browser UAT, with no merge, push, or
  release.

### the agent's Discretion
- Choose the smallest existing compatible persistence path for title screens
  after tracing its scanner and media-publication contract.
- Split implementation into no more than eight dependency-ordered plans and
  use the repository's existing provider error and optimistic-write handling.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/endpoints/sockets/scan_media.py` hydrates selected provider media,
  retains per-origin inventories, and invokes shared reconciliation.
- `backend/handler/metadata/rom_media.py` provides retained-inventory,
  candidate identity, suppression, and owned-media reconciliation contracts.
- `backend/handler/metadata/provider_media_projection.py` already projects
  ScreenScraper and LaunchBox roles without a second media pipeline.
- `backend/handler/metadata/{libretro_handler,gamelist_handler,ss_media}.py`
  keep source-specific media categories separated before publication.

### Established Patterns
- Provider responses must confirm their source identifier before they replace
  retained metadata.
- Provider errors are caught per origin, log only their class, and preserve
  other retained inventories.
- Owned-media discovery is keyed by provider, native provider-media identity,
  and role, which preserves user deletion suppression across refreshes.

### Integration Points
- Media-only scans use `_hydrate_media_urls()` followed by
  `refresh_provider_media_inventories()`.
- Normal scan metadata is finalized through retained provider inventories and
  uses the same reconciliation boundary.
- Existing title-screen publication uses the configured `TITLE_SCREEN` media
  role and must be traced before any Libretro projection is added.
</code_context>

<specifics>
## Specific Ideas

- The human supplied an isolated provider matrix and requires each source to
  be documented separately, including its source and evidence class.
- LaunchBox public HTML must never be represented as live-tested when only
  local or cached bulk metadata was inspected.
- Existing schema and suppression compatibility from `4135db4ff` and
  `7b9855d22` must remain intact.
</specifics>

<deferred>
## Deferred Ideas

- Fresh upstream-provider confirmation, browser appearance and interaction,
  and the currently blocked automated regression targets remain open. Root
  owns the existing Dev browser UAT after it verifies the served branch and a
  usable library; this agent must not label UAT ready before that handoff is
  confirmed.
- Adding unsupported roles to identity-only or platform-only providers is out
  of scope.
</deferred>

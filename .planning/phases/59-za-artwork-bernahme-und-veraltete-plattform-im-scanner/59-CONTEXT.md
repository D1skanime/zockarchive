# Phase 59: ZA: Artwork-Übernahme und veraltete Plattform im Scanner - Context

**Gathered:** 2026-12-04
**Status:** Ready for planning
**Source:** Authorized ki-run task `za-20261204-artwork-provider-scanner-platforms-gsd.md`

## Job binding

- **Job ID:** `261204-05fc`
- **Phase directory:** `.planning/phases/59-za-artwork-bernahme-und-veraltete-plattform-im-scanner`
- **GSD lifecycle:** The authorized work completed the `discuss`, `plan`,
  `execute`, and `verify` lifecycle in this Phase 59 directory. This binding
  records provenance only and does not add or reinterpret product decisions.

<domain>
## Phase Boundary

Reconcile the scanner's selectable platforms with the authoritative corrected
platform, library, and mapping state. Extend the existing provider-owned media
flow so normal scans retain provider artwork separately from screenshots, and
make supported, correctly typed provider imagery available through the current
owned-media, upload, suppression, placement, authorization, and publication
architecture. Logos are first-class media candidates: several candidates may
exist, while zero or one active logo is atomically selected for each game.

The phase must not introduce a second scanner, downloader, crawler, media
pipeline, invented image source, production-data access, or a general rename
repair. It must retain manually deleted provider media, user uploads, selected
covers/backgrounds/placements, and explicit active-logo choices.
</domain>

<decisions>
## Implementation Decisions

### Scanner platform authority
- Trace the stale scanner option end-to-end through API, database query, cache,
  store, and selector before changing it. Reproduce a corrected mapping and
  prove the selection after reload and refresh.
- Derive options from the existing authoritative platform, library, and mapping
  contract. Do not hide or special-case the CPS3 label and do not exclude a
  valid empty platform without an existing domain rule.
- A currently existing, correctly mapped CPS3 platform remains selectable and
  scan-capable. No production record is changed or claimed as evidence.

### Provider media roles and scan reconciliation
- Make the normal scan use the shared provider-owned media lifecycle and retain
  IGDB artwork independently of screenshots. Do not assume prior observations
  are the complete root cause until the actual flow is traced.
- Map only image types demonstrably supplied and permitted by each supported
  provider to their correct roles. Preserve concrete provider provenance for
  artwork and screenshots instead of generic technical source labels.
- Steam's existing cover/screenshots and SteamGridDB's existing grid/cover
  behavior remain supported. Additional artwork, hero/background, or logo
  support requires a documented real provider field plus its applicable terms.
- Missing, empty, and failed provider responses are safe and retryable. Repeat
  scan, refresh, and assignment are idempotent and additive.

### Logos and active placement
- Reuse the established provider discovery, owned-media storage, upload,
  rights, deletion/suppression, candidate-preview, selection, and removal
  mechanisms. Never construct a parallel logo pipeline.
- Persist and display multiple logo candidates per game, retaining transparency.
  A game has at most one active-logo relationship, and no active logo is valid.
  Changing it is atomic.
- An active logo replaces the prominent title in the game-detail header only.
  Without it, the textual title is the fallback; the name remains available in
  cards, search, and screen-reader semantics.
- Logo candidates can never be assigned as screenshots, artwork, or a
  background. Do not expose a background-placement action for logos.
- Automatic scan/refresh/import may add non-suppressed candidates but may not
  replace an explicit active-logo choice. Removing the active logo restores the
  textual header fallback.

### Test maintenance and acceptance sequence
- Repair the four known scanner test mocks only at the extracted
  `scan_mapping_inventory` seam, preserving their domain assertions. Inspect
  `current_checkpoint_command` behavior before doing so. Do not add exceptions,
  skips, or disable mapping checks.
- Before human UAT, do not create new tests or run complete test suites. Use
  targeted existing affected tests only where the authorized task requires
  maintenance, then typecheck, lint, build, and the regular ki-run regression.
- Browser verification belongs to the human Dev-UAT. Prepare concise desktop
  and mobile instructions, including a separate list for visual-only component
  substitutions where applicable.

### the agent's Discretion
- Choose focused schema, adapter, handler, and UI extraction boundaries that
  retain one media source of truth and meet the repository decomposition rule.
- Choose documented provider limits and the smallest safe migration compatible
  with all supported database dialects.
</decisions>

<canonical_refs>
## Canonical References

### Prior media and scan contracts
- `.planning/phases/51-za-medien-bei-bestehender-zuordnung-nachladen-und-bewusste-l/51-CONTEXT.md` - provider-owned additive reconciliation and suppression contract.
- `.planning/phases/51-za-medien-bei-bestehender-zuordnung-nachladen-und-bewusste-l/51-RESEARCH.md` - previous media lifecycle evidence.
- `.planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-CONTEXT.md` - scanner/UI and owned-media boundaries.
- `.planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh/57-CONTEXT.md` - current scanner reconciliation restrictions.
- `.planning/phases/58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene/58-CONTEXT.md` - completed bounded rename scope, not to re-open.

### Authorized task evidence
- `/home/d1sk/ki-run/tasks/za-20261204-artwork-provider-scanner-platforms-gsd.md` - full assignment and binding logo decision.
- `/home/d1sk/ki-run/tasks/za-20261204-gate07-four-scan-test-failures-analysis.md` - approved scanner-test seam analysis.
- `/home/d1sk/ki-run/tasks/za-20261204-beta23-test-exception-approved.md` - test-maintenance constraints.
- `/home/d1sk/ki-run/tasks/za-20261204-prod-beta23-ps3-scan-monitor.md` - already accepted PS3 UAT evidence.
</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- Phase 51's `refresh_provider_owned_media`, provider candidate discovery,
  persistent suppressions, and publication boundary are the existing provider
  media ownership path.
- Existing scan components, platform selectors, metadata adapters, and ROM media
  management are the sole UI and backend integration surfaces.

### Established Patterns
- Endpoint layers authorize and delegate lifecycle work to handlers; scanner and
  media publication retain immutable source-storage boundaries.
- User-managed media choices outrank additive provider reconciliation.

### Integration Points
- Research and planning must identify the exact scanner platform-query, cache,
  store, and selector modules; the exact IGDB normal-scan and retained-media
  path; and the active game-detail header/media management surfaces.
</code_context>

<specifics>
## Specific Ideas

- The reported stale option is `Capcom Play System3`, but a real corrected CPS3
  platform must remain usable. The name is evidence, never a hard-coded filter.
- Official provider API fields and licence/usage terms must be checked before
  adding types. Research requests must not invoke provider APIs or crawl them.
</specifics>

<deferred>
## Deferred Ideas

- Tests and Storybook interaction assertions for newly accepted behavior are
  written only after explicit human UAT approval. The requested Storybook
  updates in this phase cover already affected display stories as allowed by the
  task and must not expand into app-wide component work.
</deferred>

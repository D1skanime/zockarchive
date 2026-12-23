# Phase 84: Automatic initial selection of existing game media

**Gathered:** 2026-12-23
**Status:** Ready for autonomous planning
**Mode:** The human supplied complete decisions, no further product decision is open.
**ki-run job:** `261223-d4e0`
**Phase binding:** `.planning/ki-run/261223-d4e0.json` binds this job to `.planning/phases/84-za-automatische-erst-auswahl-vorhandener-spielmedien`.

<domain>
## Phase Boundary

On a ROM's first valid identification, or its first confirmed manual metadata assignment, automatically activate suitable media already in the existing owned-media catalog. This is a placement and active-reference policy, not a second media system or a reason to download media.

The real Dev library remains untouched. ROM7077, *The Addams Family*, already has confirmed IGDB14208, ScreenScraper3187 and LaunchBox18273 mappings; preserve its original-name learning data and corrections. ROM7078, *Asterix*, has only an open search preview and is not confirmed. The remaining NAS correction work remains paused.
</domain>

<decisions>
## Locked Implementation Decisions

- On the first qualifying event select one suitable Hero and Logo when present, up to five Screenshot placements exclusively from `screenshot` media, and up to five Background placements from a duplicate-free deterministic mix of `artwork` and `screenshot`. Include both background categories when available. A screenshot may be in both surfaces. Fewer candidates are valid.
- Candidates are active, valid, same-ROM owned media with compatible role/surface. Tombstoned, suppressed, foreign, invalid and stale candidates are excluded. Preserve Hero animation and transparent Logo rendering. Keep all current fallbacks.
- Existing manual choices never change. A deliberate empty role must remain empty through repeated scan, refresh, provider change and mapping. Hero, Logo, Screenshots and Backgrounds are independent.
- Add the smallest backwards-compatible persistent per-role initialization/provenance state. A null pointer is insufficient. Do not backfill or infer historical clears. Existing populated selections are conservative manual authority once encountered. Existing games are not bulk-filled; legacy unknown provenance changes only at an explicit first-identification or first-confirmed-manual-assignment transition.
- Reuse the existing global catalog, provider admission, suppression, ownership, optimistic placement setters and scan/manual-match flows. The existing maximum remains ten unique provider images per category across all providers. Active selection is separate and must not trigger download or unlimited media requests.
- Use existing Dev and Portainer configuration only. Do not create a database, game, test container, browser/UAT harness or modify NAS. Do not call external providers. Root performs browser UAT.
- Before Live UAT, do not add or execute any tests, including guard or pixel tests, despite the original feature brief. Tests are deferred until ki-run explicitly requests them after human acceptance. Evidence is lint/typecheck/build or backend compile only.
- Update architecture documentation. There is no visible UI change requiring Storybook. No merge, push, release or deployment is authorized.
</decisions>

<code_context>
## Confirmed Existing Lifecycle

- `RomOwnedMedia`, `RomOwnedMediaPlacement`, `RomOwnedMediaRole` and `RomOwnedMediaSurface` are the sole parent catalog. `RomMediaPlacementMixin` owns locked placement plus active Logo/Hero references.
- `handler/metadata/provider_media_refresh.py` owns bounded provider admission and publication. `endpoints/sockets/scan_media.py` refreshes retained provider inventories. `scan_metadata_*` owns regular identity application. `endpoints/roms/manual_match.py` owns post-persistence manual-match effects.
- Provider deletion is a durable suppression. Removing a placement currently is not a durable hide flag, so Phase 84 must introduce explicit role initialization intent rather than treating null as intent.
</code_context>

<deferred>
## Deferred

- Automated feature tests for caps, category eligibility, mixed backgrounds, scarcity, duplicates, existing/manual-cleared selections, repeated scan, independent roles, animated Heroes and transparent Logos require explicit post-UAT authorization.
- Browser verification, provider requests, new UAT fixtures and paused NAS corrections remain Root or later work.
</deferred>

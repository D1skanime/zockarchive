# Phase 52: ZA Scan UX, serial-aware recovery, and branded browser delivery - Context

**Gathered:** 2026-11-27
**Status:** Ready for planning, explicitly bound to authorized ki-run job 261127-4490

<domain>
## Phase Boundary

Improve the existing ZockArchive scan, catalog lifecycle, manual matching, shared browser download, and missing-cover paths without creating parallel scanners, matching engines, cleanup workers, download queues, archive engines, or cover pipelines. Source-ROM files remain immutable. The phase covers a legible responsive scan configuration, compact or hyphenated PS3 serial recognition, exclusion-aware catalog removal and fresh reimport, stale-version recovery after a new scan and manual match, standard Firefox delivery of selected folder members with preserved paths, and stable blue ZA fallback artwork.
</domain>

<decisions>
## Implementation Decisions

### Scan configuration
- Use existing v2 selection controls and primitives. Desktop configuration may become wider; mobile uses the available width without horizontal overflow.
- Separate platform and metadata-provider selection visually. Selected items show names, optional logos, selected count, and understandable all/none state rather than tooltip-only symbols.
- Disabled or unconfigured providers remain recognizably unavailable. Menus stay usable after scrolling, with keyboard, touch, focus, and both themes preserved.

### Serial-aware matching
- Reproduce the PS3 Uncharted case from filesystem name through provider candidate selection before changing matching behavior.
- Treat official Sony serials in compact, hyphenated, bracketed, and mixed-case forms as serials, preserving the original name and path while preparing a title search term.
- Do not broadly remove numbers or four-letter words. Preserve platform binding, existing PS1/PS2/PSP/Switch behavior, title numbers, discs, editions, and region signals.

### Catalog removal and reimport
- With exclusion enabled, remove only active catalog state and durably record an exact exclusion identity. Failed exclusion persistence must not be reported as complete or represented only by local frontend state.
- With exclusion disabled, remove old active metadata, provider associations, and ZA-owned media references so a later scan imports fresh metadata and media. Retain only independently protected save, state, and play-session identity data.
- Preserve existing per-image suppression for a continuing ROM. A full catalog removal must not accidentally preserve obsolete provider media or tombstones for its new incarnation.
- Reuse the retained-identity and ownership-cleanup lifecycle. Old asynchronous cleanup must be generation-safe, never deleting newly imported or shared resources.

### Manual match conflicts
- Treat missing automatic PS3 matching and later optimistic-version conflicts as distinct failures.
- A stale client version after a completed/new scan may refresh the canonical ROM and retry only while preserving the user's selected match. Never overwrite a genuine competing update.

### Standard browser downloads
- Keep the shared PC/console manifest and browser queue. Standard browser delivery of selected folder members must preserve safe relative paths, preferably through existing authorized ZIP support, instead of flattening filenames.
- The eligibility threshold remains based on full game size, not selected size. ISOs and PKGs remain single files. Partial selections are allowed but are not described as complete games.
- Existing auth, manifest/version validation, selected-member behavior, extended-mode capability checks, streaming limits, ZIP64, and path safety remain authoritative.

### Brand placeholders
- Extend the common active placeholder resolver, reusing the ZA blue background vocabulary and tokenized palette. Generate stable per-name variations with a calm text zone and no animation.
- Preserve meaningful recognized/unmatched state differences without pretending that a missing provider cover exists. Do not replace real provider covers, uploads, or chosen covers.

### Verification and acceptance order
- Before live acceptance, run only typecheck, lint, build, and allowed isolated runtime evidence. Do not add or execute new tests or full suites.
- The human performs browser UAT. Record concise browser checks for desktop/mobile and themes, and report asynchronous physical cleanup honestly.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ScanViewContent.vue` already uses the platform selector and ZA selection primitives; `Scan.css` owns its layout.
- `CatalogLifecycleHandler`, `RetainedCatalogIdentity`, `OwnedCleanupIntent`, and catalog cleanup tasks own detached user data and asynchronous owned-resource cleanup.
- The metadata base handler and IGDB, ScreenScraper, and Moby adapters share Sony serial handling.
- `MatchRomDialog.vue` already retains `consoleExpectedVersion` and has provider-media conflict recovery.
- `useBrowserDownloadQueue`, manifest endpoints, `AuthorizedZipSource`, `preflight_mapped_downloads`, and `resolve_cached_zip` are the common download/ZIP path.
- `covers.ts`, `BrandBackgroundVariant.vue`, and `BackgroundArt.vue` provide the active fallback and ZA brand vocabulary.

### Established Patterns
- Backend endpoint layers delegate business behavior to handlers and retain immutable external-source guarantees.
- v2 uses R primitives, semantic tokens, translated strings, scoped responsive CSS, and shared composables.
- Owned media cleanup is intent-driven and may complete after the catalog HTTP response.

### Integration Points
- Scan configuration: `frontend/src/v2/components/Scan/`.
- Metadata matching: `backend/handler/metadata/` and scan/provider adapters.
- Catalog removal: `backend/endpoints/roms/`, `backend/handler/database/catalog_lifecycle_handler.py`, and cleanup processing.
- Manual matching: `frontend/src/v2/components/Dialogs/MatchRomDialog.vue` and ROM metadata endpoint contracts.
- Browser delivery: `frontend/src/v2/components/GameDetails/`, `useBrowserDownloadQueue`, and ROM manifest/download endpoints.
- Fallback artwork: `frontend/src/v2/utils/covers.ts` and active default-asset consumers.
</code_context>

<specifics>
## Specific Ideas

- The supplied scan screenshots demonstrate the readability problem but do not prove a missing CSS minimum width. Measure the running container and breakpoints before settling layout details.
- Isolated fixtures must cover the documented removal/reimport and large PS3-folder cases. They must not touch the real library, NAS, permanent stacks, or production database.
- Default artwork should look like different stable crops of the existing blue ZA background with a soft beam, not coloured RomM blobs or invented game covers.
</specifics>

<deferred>
## Deferred Ideas

- A permanent archival history of deleted game metadata is not requested.
- Storybook stories and automated behavioral tests for the accepted changes follow only after human acceptance.
- A large app-wide primitive refactor is out of scope. Any necessary local conversion remains smaller than the product change.
</deferred>

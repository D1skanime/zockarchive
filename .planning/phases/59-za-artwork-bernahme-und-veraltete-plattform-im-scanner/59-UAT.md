# Phase 59 Dev-UAT and Regression Record

## Scope and policy

This record covers the approved pre-UAT evidence for scanner platform
projection, provider-owned artwork/logo candidates, and the active detail-header
logo. It does not claim human Dev-UAT, a provider response, browser evidence,
production/NAS access, deployment, or Team4S changes.

Before human approval, Phase 59 permits only the four existing scanner mock
repairs and their targeted rerun. New deterministic tests, a complete test
suite, provider probes, and browser automation remain post-UAT work.

## Pre-UAT technical record

| Check | Actual command or evidence | Outcome |
| --- | --- | --- |
| Canonical scanner seam | `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 900 tests/endpoints/sockets/test_scan.py -k 'TestIdentifyPlatformQuickPcComponents or MarksMissingBeforeScan or EmitsRestoredRoms' -q` | Passed: 6 passed, 110 deselected. The isolated runner confirms only the existing assertions after `handler.scan_mapping_inventory.current_checkpoint_command` is patched. |
| OpenAPI generation | `cd frontend && npm run generate` | Blocked in the current job checkout: the configured `http://127.0.0.1:3344/openapi.json` endpoint was unavailable (`ResolverError: fetch failed`). The previously generated contract remains committed; no local backend was started because this stage does not authorize a runtime change. |
| Typecheck | `cd frontend && npm run typecheck` | Passed. |
| Locale parity and ordering | `cd frontend && python3 src/locales/check_i18n_locales.py && python3 src/locales/check_i18n_sorted.py` | Passed: all 17 language directories are complete and sorted. |
| Production build | `cd frontend && npm run build` | Passed. Existing Lightning CSS `:deep` and dependency `eval`/chunk-size warnings were emitted; no build failure occurred. |
| Scoped format and lint | `trunk fmt --no-fix backend/tests/endpoints/sockets/test_scan.py docs/BACKEND_ARCHITECTURE.md docs/FRONTEND_ARCHITECTURE.md` and `trunk check --no-fix ...` | Passed: format reported no issues, and check reported no new issues with one existing issue. `trunk fmt --check` is not supported by the installed Trunk version, so the non-mutating documented equivalent was used. |
| Isolated migration upgrade/downgrade | `python3 backend/tools/phase34.py schema --dialects mariadb,mysql,postgresql` | Blocked on the initial MariaDB downgrade in existing migration `0144_rom_scan_version_transitions`: `ix_rom_version_transition_lookup` cannot be dropped while required by a foreign key. No Phase-59 migration changed and no fix is claimed. |
| Regular ki-run regression | `ki-run gate za` not invoked | Deferred by policy: the available gate exposes `quick`/`full` modes, but the active job policy does not establish that `quick` avoids a prohibited complete suite. |

## Changed-behavior Dev-UAT

### Root Dev-UAT feedback, 2026-12-04

The root browser review passed the scanner projection and multi-logo candidate
flow on Hades 43, including active-logo persistence, header-only rendering,
clear-to-title fallback, and the mobile transparent-image preview. It found a
blocking media-refresh lifecycle failure: the dialog remained pending and a
later refresh write left the detail's `updated_at` stale, so normal logo
selection and deletion correctly returned 409. It also found English
implementation-storage wording and an Artwork title for a logo preview.

The follow-up routes the single-ROM media action through the durable scan
operation, refreshes the canonical ROM after every terminal state, and keeps
real concurrent 409 responses protected. Retest one normal configured Dev
media refresh on Hades 43, wait for its visible terminal result, then select
and delete a root-created logo candidate. Confirm the operation result is
explicit for completed, warning, failed, and permission cases, while provider
errors or empty results preserve the current user selection. On desktop and
390px mobile in light theme, confirm the concise German copy and that the
shared viewer says Logo for a logo and Artwork for artwork.

Use a normal configured non-production Dev fixture only. Record the ROM/platform,
action, result, visible provider/upload provenance, and whether the provider
returned media, an empty catalog, no access, or a failure. Do not access
production/NAS, deploy, or invoke a provider outside the normal configured Dev
workflow.

### Individual provider retest ledger, 2026-12-05

Run each selected provider separately in the normal media-refresh dialog. A
completed operation with retained inventory is not proof of a fresh upstream
response. The outcome must state one of `fresh response`, `retained/cache`,
`code-only`, `disabled`, or `blocked`.

| Provider | Supported candidate roles | Current evidence and retest boundary |
| --- | --- | --- |
| IGDB | cover, screenshot, artwork | Isolated Dev refresh retained inventory. Fresh upstream response is unproven; it has no title-logo producer. |
| Steam | cover, screenshot | Isolated Dev refresh retained inventory. It does not produce artwork or title logos. |
| SteamGridDB | grid cover, hero artwork, logo | Isolated Dev refresh retained inventory. Verify concrete provider labels and suppression without treating cache reuse as fresh API evidence. |
| ScreenScraper | box cover, screenshot, fanart artwork, wheel/wheel-hd logo | The selector can be green while authenticated account/media requests fail. `infraInfos` only checks infrastructure; record 403/no access as blocked and preserve prior candidates. |
| LaunchBox | Fanart - Background artwork, Clear Logo logo | Existing public bulk/index and local image adapter only. Do not live-crawl public HTML or claim a disabled source responded. |
| Libretro | box cover, Named Snaps screenshot, Named Logos logo | Code-proven role mapping. Named Titles remain separate and never become screenshot/background candidates. Use an eligible local fixture only after approval. |
| ES-DE gamelist | local fanart and marquee fields | Parser-only/local semantics. Do not claim every layout has either field or turn marquee into a title logo. |
| MobyGames, RetroAchievements, Flashpoint, HowLongToBeat, Hasheous, Playmatch, TGDB | Existing roles only | No new artwork/logo role is inferred. Missing key, disabled selector, identity-only data, platform-logo-only data, or proxy data must be recorded honestly as blocked/unsupported. |

For a selected eligible source with retained media, introduce no manual database
cleanup. Refresh it normally and confirm that a genuinely returned extra role is
added through the same owned-media list, a failure preserves the old inventory,
and suppressed items, uploads, placements, and the active logo stay unchanged.

1. Correct a stale platform mapping, reload, then refresh Scan. Confirm the
   stale unmapped option disappears while a real mapped CPS3 platform with zero
   ROMs remains selectable and scan-capable.
2. Run a normal configured scan/refresh for an IGDB game with artwork. Confirm
   artwork is not displayed as a screenshot and that screenshot/artwork cards
   show concrete source provenance.
3. In the Media tab, on desktop and mobile, upload at least two transparent
   logos, preview them, select one, clear it, and delete the active candidate.
   Confirm only the GameDetail header title changes, its textual fallback
   returns, and cards, search, and accessible naming retain the game title.
4. Delete/suppress a provider logo, refresh or scan again, and confirm it stays
   suppressed. Confirm refresh never replaces an explicitly selected logo or
   other selected media.
5. Exercise no-permission, empty, and failed provider states. Record the exact
   visible message and preserve the current selected media state.

## Visual-only review

- Inspect the title/logo fallback, transparent-logo readability, spacing, and
  provenance labels in both light and dark themes.
- Repeat the logo-card and header inspection on narrow mobile and desktop
  layouts. Verify that no background or gallery-placement control is offered
  for logos.
- Assess keyboard focus, pointer controls, and screen-reader naming for the
  selected logo and the textual title fallback. These observations require
  human Dev-UAT and are not yet recorded as passed.

### Evidence to record for every changed-behavior step

- Fixture identity, ROM and platform, plus whether the result followed reload,
  refresh, upload, selection, clear, deletion, or scan.
- Visible provider or upload provenance, response class (`media`, `empty`,
  `no access`, or `failed`), and the exact message for an unsuccessful state.
- The before/after selected-media state when testing suppression or repeated
  refresh, so an unchanged user choice is distinguishable from an empty result.

## Post-UAT work

After explicit human Dev-UAT approval, create and run the deferred deterministic
scanner, IGDB/SGDB role, provenance, suppression, and active-logo lifecycle
coverage named in `59-VALIDATION.md`. No live provider call or click simulation
is part of that follow-up.

## Closure handoff, 2026-12-05

The branch retains commit `92fc0270d`, which added provider-refresh and role
projection changes after the original Phase 59 plan review. It is preserved for
the follow-up job, not treated as accepted provider remediation. Its evidence is
limited to focused static checks and Root's earlier retained-inventory browser
observations. It has no independent review, no focused backend regression for
the new data flows, and no fresh upstream-provider proof.

The next job must create a dedicated GSD phase before changing this area. Its
plan and independent review must cover retained inventory plus a newly returned
candidate, origin-local provider errors, deletion suppression across identity
changes, uploaded/active-media preservation, SS/LaunchBox/local role projection,
Libretro title/logo separation, provenance, and the ScreenScraper infrastructure
heartbeat versus authenticated account/media status. It must then run the
approved focused backend tests and record fixture, cached, blocked, and actual
upstream evidence separately.

This job makes no further provider change, does not run a complete regression,
and does not claim browser verification. Root Dev-UAT and the later `ki-run
accept` regression remain the required gates before any merge or push.

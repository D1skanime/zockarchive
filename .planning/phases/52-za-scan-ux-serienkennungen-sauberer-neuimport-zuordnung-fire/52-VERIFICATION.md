---
phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire
verified: 2026-11-27T14:22:07Z
status: partial_runtime_evidence
score: 20/20 must-haves verified statically
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 20/20
  gaps_closed:
    - "Frontend typecheck diagnostics from the required manifest attachment contract"
    - "Phase 52 migration fork and unsafe generic PS3 serial matcher"
    - "Stale scan-replacement retry payload and planning-artifact whitespace"
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "Run the changed scan configuration and catalog-recovery flows in a browser."
    expected: "The responsive, accessible UI and lifecycle feedback match the stated contracts."
    why_human: "The isolated browser runtime rendered the desktop Scan page after Vite hydration, but did not complete the mobile/theme, interaction, or placeholder matrix."
  - test: "Download a selected nested PS3 or PC folder in Firefox through the normal isolated application harness."
    expected: "Firefox receives one attachment whose ZIP entries preserve the selected safe relative paths."
    why_human: "A retained isolated Firefox ZIP receipt proves the selected-folder archive path, but the remaining visual and lifecycle matrix is incomplete."
---

# Phase 52: Scan UX, catalog recovery, matching, downloads, and placeholders - Verification Report

**Phase Goal:** Make scanning and catalog recovery understandable and reliable: show a legible responsive scan configuration, recognize PS3 serial-suffixed titles, support clean exclusion-aware catalog removal and fresh reimport, recover valid manual matches from stale versions, preserve selected PS3/PC folder structure for standard browser downloads, and replace active generic cover art with stable ZockArchive brand placeholders.

**Verified:** 2026-11-27T16:18:00Z  
**Status:** partial_runtime_evidence
**Re-verification:** Yes, after final static-gate and code-review repairs

## Goal Achievement

The roadmap has no `success_criteria` array. I therefore checked all 20 plan-frontmatter truths, covering every one of the six Phase 52 requirement IDs. This report treats implementation and wiring as evidence, not the eight SUMMARY claims.

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Administrators can see platform/provider choices, counts, and all/partial/none state without hovering. | ✓ VERIFIED (static) | `ScanViewContent.vue` renders localized headings, count summaries, provider names, and selection labels from live `useScanView` refs. |
| 2 | Unavailable providers remain visible with reason and cannot be selected. | ✓ VERIFIED (static) | Provider `disabled` state is passed to `ZASelect`; rows render the reason and use the primitive's item props. |
| 3 | Scan configuration remains responsive and retains selection while scanning. | ✓ VERIFIED (static) | `Scan.css` uses `html[data-bp]` breakpoints; the component binds its existing selection refs and only locks the configuration card. |
| 4 | Recognized PS3 serial spellings produce a title term without source identity mutation. | ✓ VERIFIED (static) | `prepare_ps3_serial_title_term()` now permits only documented official PS3 prefixes, is PS3-gated, and keeps a serial-only term non-empty. |
| 5 | PS1/PS2/PSP/Switch and ordinary title matching retain their behavior. | ✓ VERIFIED (static) | The helper is gated by each provider's PS3 id; existing PS1/PS2/PSP/Switch branches remain before/after it. |
| 6 | Exclusion removal commits an exact identity or does not claim success. | ✓ VERIFIED (static) | Transactional handler persists `CatalogScanExclusion`; endpoint returns per-item outcomes; dialog removes local items only after committed results. |
| 7 | Clean removal clears active metadata/media but retains protected user identity. | ✓ VERIFIED (static) | Existing lifecycle cleanup path remains the owner, with Phase 52 exclusion added before that path rather than replacing it. |
| 8 | Later cleanup cannot delete a new or shared incarnation. | ✓ VERIFIED (static) | Existing `OwnedCleanupIntent`/retained identity guards remain wired into `CatalogLifecycleHandler`; Phase 52 does not bypass them. |
| 9 | The destructive dialog explains source safety and exclusion versus clean reimport. | ✓ VERIFIED (static) | `DeleteRomDialog.vue` uses localized source-unchanged, retained-value, and future-scan-exclusion strings. |
| 10 | Gallery state changes only after server acknowledgement; failure retains dialog state. | ✓ VERIFIED (static) | `await romApi.deleteRoms`, committed-item filtering, and the failure return retain the dialog and choice. |
| 11 | API distinguishes a completed scan replacement from a competing update. | ✓ VERIFIED (static) | Durable `RomVersionTransition` provenance plus `scan_replaced_version()` require an exact completed scan and current canonical version; `0144` now follows `0143` in one migration chain. |
| 12 | Clients get a bounded typed safe-retry classification, not permission to retry all conflicts. | ✓ VERIFIED (static) | `RomVersionConflictDetail` is limited to `scan_replaced_version`; frontend recovery checks the 409 code and exact canonical version. |
| 13 | A scan replacement refreshes data, preserves choice, and retries at most once. | ✓ VERIFIED (static) | `MatchRomDialog` calls `recoverScanReplacement()` once, rebuilds the retry payload from the fetched canonical ROM, and carries forward only the chosen candidate/cover. |
| 14 | A genuine conflict leaves the match dialog open and does not overwrite it. | ✓ VERIFIED (static) | Non-classified conflicts throw to the error path, which sets localized error feedback and does not call `closeDialog()`. |
| 15 | Standard selected-folder delivery is one authorized ZIP attachment with safe member destinations. | ✓ VERIFIED (static) | `get_download_manifest_attachment()` preflights persisted members and resolves one cached ZIP; the standard queue clicks `manifest.standard_delivery.download` once and rejects an attachment-less compatibility fixture before changing queue state. |
| 16 | Manifest ownership, visibility, snapshot/mapping validation, ZIP limits, and traversal rejection remain authoritative. | ✓ VERIFIED (static) | Route checks owner/visibility/status; preflight validates mapping context, stat evidence and normalized destination; existing capability ZIP cache consumes authorized descriptors. |
| 17 | ISO/PKG and full-game eligibility behavior remains unchanged. | ✓ VERIFIED (static) | The new attachment route is additive; manifest creation and enhanced per-member transfer paths remain intact. Runtime regression confirmation is pending UAT. |
| 18 | Standard mode shows size/paths and does not present a partial selection as a complete game. | ✓ VERIFIED (static) | `DownloadSelectionDialog` derives selected member paths and bytes; queue hands the server attachment to the browser. |
| 19 | Fallback art is stable, token-derived, state-distinct, and does not replace actual art. | ✓ VERIFIED (static) | `covers.ts` deterministically derives data-URI SVGs from `colorBrand`; `CoverPlaceholder` remains the existing no-image branch. |
| 20 | Documentation and UAT evidence distinguish completed automation from pending human acceptance. | ✓ VERIFIED (static) | Both architecture documents describe the owners; `52-VALIDATION.md` explicitly records partial/blocked/pending evidence. |

**Score:** 20/20 must-haves statically verified. This score is not browser, runtime, or UAT acceptance.

### Required Artifacts

| Artifact group | Expected | Status | Details |
| --- | --- | --- | --- |
| Scan view and CSS | Readable responsive scan configuration | ✓ VERIFIED | Both plan artifacts exist, are substantive, wired into `Scan.vue`, and use the active `useScanView` data flow. |
| Sony serial helper and metadata adapters | PS3-only provider search preparation | ✓ VERIFIED | `sony_serials.py` exists; IGDB, MobyGames, and ScreenScraper import and use the helper with their PS3 identifiers. |
| Catalog model, migration, lifecycle handler, filesystem filter, response schema | Durable exclusion and clean reimport | ✓ VERIFIED | All five Plan 03 artifacts exist and the endpoint, transaction, and both scan enumeration/count reads connect them. |
| Delete dialog and ROM API | Acknowledged catalog removal | ✓ VERIFIED | The globally mounted dialog awaits the typed API response and consumes generated request/response types. |
| Version-transition model, migration, scan fence, ROM endpoint/schema, generated contract | Bounded stale-version classification | ✓ VERIFIED | Provenance recording flows from ROM write paths to the expected-version endpoint branch and generated `RomVersionConflictDetail`; the final migration graph is linear. |
| Match dialog and recovery composable | One safe replay | ✓ VERIFIED | The dialog imports and calls the focused composable, which refreshes canonical state, rebuilds from it, and rejects every other conflict. |
| Manifest handler, endpoint, response schema | Mapping-bound ZIP delivery | ✓ VERIFIED | Preflight produces `AuthorizedZipSource` entries and endpoint uses the existing cached ZIP capability path. |
| Browser queue, download dialog, cover resolver, architecture docs | User-facing delivery and placeholder contract | ✓ VERIFIED | All are substantive and wired to their live consumers, generated manifest field, and shared cover component; the optional compatibility field cannot falsely mark a queue handed off. |

### Key Link Verification

| From | To | Status | Details |
| --- | --- | --- | --- |
| Scan view | `useScanView` provider/selection refs | ✓ WIRED | Live refs supply summaries and select controls. |
| Scan CSS | `html[data-bp]` breakpoint contract | ✓ WIRED | Static source has `md-and-down`, `lg-and-up`, and `xs` selectors. The SDK regex error is a malformed plan pattern, not a missing selector. |
| IGDB/MobyGames/ScreenScraper | `sony_serials.py` | ✓ WIRED | Imports and PS3-gated calls found in all provider paths. |
| ROM endpoint | Catalog lifecycle handler | ✓ WIRED | Protected removal endpoint forwards exclusion intent and serializes outcomes. |
| Lifecycle/filesystem handler | catalog lifecycle model | ✓ WIRED | Transaction write plus shared `get_roms`/`count_roms` exclusion read path found. |
| Delete dialog | ROM API | ✓ WIRED | Awaited `deleteRoms()` call and committed response processing found. |
| ROM expected-version endpoint | generated conflict type and recovery composable | ✓ WIRED | Backend emits the typed 409; generated type is consumed by the composable. |
| Match dialog | `PATCH /roms/{id}` | ✓ WIRED | The SDK did not see the pattern in the dialog because it lives in the imported recovery composable; manual trace confirms dialog -> composable -> typed 409 -> refresh -> one update retry. |
| Attachment endpoint | existing ZIP cache | ✓ WIRED | Uses authorized sources and `_resolve_capability_cached_zip()`. |
| Browser queue | manifest attachment URL | ✓ WIRED | One `anchor.href = manifest.standard_delivery.download` handoff. |
| Cover placeholder | `coverPlaceholderArt` | ✓ WIRED | Computed art URL uses the shared resolver. |

### Data-Flow Trace (Level 4)

| Artifact | Data variable | Source | Status |
| --- | --- | --- | --- |
| Scan view | platform/provider selections | `useScanView` reactive state | ✓ FLOWING |
| Delete dialog | committed removal IDs | `POST /roms/remove-from-catalog` typed response | ✓ FLOWING |
| Match recovery | canonical ROM/version | typed 409 detail then `romsStore.refreshRom()`, then a fresh retry payload | ✓ FLOWING |
| Browser queue | `standard_delivery.download` | generated manifest returned by backend serializer | ✓ FLOWING |
| Cover placeholder | art URL | `name`/`identified` props through shared resolver | ✓ FLOWING |

### Isolated Runtime Evidence (Quick task 261127-uat-runtime-evidence)

The disposable Phase 34 application was started with only token-labelled SQL,
Redis, runner, and temporary nginx resources. It used a generated account and a
synthetic PS3 source tree; neither Team4S, port 3000, a NAS, nor a permanent
ZA stack was touched. The retained, sanitized evidence directory is
`$TMPDIR/pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence`.

| Runtime fact | Result | Evidence |
| --- | --- | --- |
| Source fixture | 575 members including the required PS3 disc/SFO/EBOOT paths, nested and duplicate-basename paths, Unicode and zero-byte members | `phase52-runtime.json`: 4,294,985,632 logical bytes; 2,347,008 physical bytes; the large member is explicitly sparse. |
| Real app scan and preparation | PS3 mapping, scan, and whole-folder preparation completed in the isolated ZA app | preparation returned HTTP 204; the generated folder manifest reported 576 members and 4,295,087,516 bytes. |
| Standard attachment | A selected eight-member manifest returned HTTP 201; its attachment returned HTTP 200 and one capability-cached ZIP | `phase52-standard-zip-receipt.json`; archive has 8 entries, no missing or extra paths, no SHA-256/content mismatch, and `zipfile.testzip()` completed cleanly. |
| Firefox standard delivery | Firefox logged into the isolated app, opened ROM detail and the 576-member selection dialog, selected four nested PS3 members, received one browser download, and saved it as a ZIP | `phase52-firefox-standard-zip-receipt.json`: 4 entries, no missing/extra paths, no SHA-256/content mismatch, and a clean ZIP integrity check. |
| Firefox full PS3 delivery | Firefox used the normal standard-download UI for the complete synthetic folder game and received one ZIP64 attachment larger than 4 GiB. | Retained isolated evidence `pgdp34-92d5eb48184245a4a6030a02d92af224-n0aa6hao/evidence/phase52-firefox-full-zip-integrity.json`: 4,295,221,176 archive bytes; 576 extracted source entries; zero missing/extra paths, size mismatches, and SHA-256 mismatches. The source measures 4,295,087,516 logical bytes and 2,449,408 physical bytes, explicitly distinguishing the sparse source from the extracted allocation. |
| Exclusion removal | The active PS3 ROM was removed with exclusion enabled; the real subsequent scan completed and did not recreate that ROM | `phase52-exclusion-runtime-receipt.json`: removal HTTP 200, completed scan, then subject GET is 404. |
| Fresh removal/reimport | A distinct synthetic PS3 folder imported as ROM 3, was removed without exclusion, then returned as a new ROM 4 after a completed real scan | `phase52-fresh-reimport-runtime-receipt.json`: removal HTTP 200, `exact_exclusion_committed: false`, fresh ID differs from removed ID. |
| Competing stale update | A deliberately stale expected version against current ROM 4 returned HTTP 409 from the isolated backend rather than an AttributeError/500 | temporary authenticated request receipt: `PUT /api/roms/4` with an old version produced 409. |
| Dark branded fallback, desktop/mobile | Firefox rendered the dark game-detail view with deterministic blue SVG no-cover art at 1440×900 and 390×844. The mobile receipt waits for the heading, `r-v2-dark`, and a visible SVG data URI rather than a timer. | `phase52-dark-placeholder-desktop.png`; `phase52-dark-placeholder-mobile-final.png` and `.json` (`dark`, `gameVisible`, and `fallbackDataUri` true). |
| Real-cover control | The same Firefox mobile detail flow loaded a non-data-URI JPEG resource control after the fallback check. | `phase52-real-cover-control-mobile.png` and `.json`: `realCoverLoaded: true`, 1920×1920 natural dimensions. |
| Delayed cleanup fencing | A pending exact cleanup from real catalog removal was deliberately delayed through a completed PS3 reimport, then processed by the registered cleanup task. The old intent completed while retaining fresh and shared live references. | `phase52-delayed-cleanup-fencing.json`: completed reimport, fresh incarnation, cleanup 1/0 completed/failed, and all fresh/shared/reference-preserved predicates true. |

This proves the real application manifest/cache attachment, the final Firefox
`download` event, and extracted ZIP integrity path. The temporary Playwright
driver used DOM activation for virtualized checkbox inputs only after a regular
locator exposed that the input was outside the viewport; the real Vue change
path then generated HTTP 201 manifest and HTTP 200 attachment requests.

The first runner invocation records `passed: false` because its idempotent
account setup attempted to recreate the already seeded generated account and
received 403. A later authenticated login with that existing generated account
succeeded; this is evidence of a harness setup detail, not a production login
failure. An initial large-inventory deadline was repeated once and resolved by
the controlled fixture's directory layout; no product timeout or budget was
changed.

### Behavioral Spot-Checks

The quick task ran no repository test suite. `npm run typecheck` and
`npm run build` passed for the download-feedback change (with the established
`:deep`, third-party direct-`eval`, and chunk-size build warnings). Runtime
checks above are limited to the exact facts recorded. Exclusion, fresh
reimport, stale-version, dark placeholder and delayed cleanup-fencing facts
have isolated evidence; provider payload and the broader Scan-selector matrix
remain outside these particular runtime receipts.

The temporary proxy was also exercised at desktop and mobile viewports for
`/scan`. Firefox authenticated successfully, but that route remained blank:
the Vite client reported a request-aborted/current-user error after the proxy
received the application's websocket traffic. Temporary nginx Upgrade and
`/ws/` forwarding were both added and reloaded, without changing the product,
but did not make the route render. These blank screenshots are retained only
as failure diagnosis, not as scan UX proof.

### Fresh Direct-Vite Browser Diagnostic

A second token-scoped Phase 34 run used no external nginx and one application
start only. Its retained root is
`$TMPDIR/pgdp34-e962c35367fa4c54b3d7a0aa3b3d3197-nep0x50s`, with its isolated
Compose project and path listed in `$TMPDIR/ki-uat-keep.txt`. In Firefox at the
runner-owned direct Vite address, a visible generated-account form submission
returned `POST /api/login` HTTP 200 and the subsequent `GET /api/users/me`
returned HTTP 200. The real setup-folder discovery loaded in the browser; the
four missing platform choices were visibly selected, and the complete
CSRF-protected assignment returned HTTP 200.

The initial direct `/scan` navigation waited ten seconds, reloaded once, and
captured `evidence/phase52-fresh-final-scan-desktop.png`; it was still blank at
that point. A bounded 45-second repeat then reached `document.complete` after
roughly 20 seconds and rendered the real desktop Scan page; its screenshot is
`evidence/phase52-scan-wait-45s.png`, with safe dynamic-import timing receipts
alongside it. The initial blank state was therefore slow Vite hydration on the
VM, not a proxy, setup, or backend-route failure. The page exposed one genuine
Scan-scope defect, the untranslated `settings.scan-priority.selected` key.
Commit `d33dbd2a3` adds the locale entry and commit `5f59878db` corrects the
lookup to that entry. With those two commits applied only to the retained
temporary runner checkout, bounded Chromium runs rendered the Scan route at
1440 by 1000 and 390 by 844. Both sanitized receipts record
`has_selected: true` and `has_unresolved_key: false`; their screenshots visibly
show `0 selected` rather than either `settings.scan-priority.*` literal. The
visible User Interface theme picker also changed the runner to the dark theme.
Its following Scan navigation reached a mapping-required state rather than the
configuration card, so that dark screenshot is only theme-transition evidence,
not dark Scan acceptance. Provider payload interaction and branded placeholders
remain unproven. The fresh run is retained with no production data,
credentials, NAS content, or permanent stack mutation.

### Probe Execution

**SKIPPED.** No Phase 52 probe script is declared or present.

### Requirements Coverage

| Requirement | Source plans | Status | Evidence |
| --- | --- | --- | --- |
| SCAN-UX-52 | 52-01 | ✓ SATISFIED statically | Scan selection rendering, responsive CSS, and live selection wiring. |
| SERIAL-52 | 52-02 | ✓ SATISFIED statically | PS3-gated serial extractor used by all three metadata providers. |
| CATALOG-52 | 52-03, 52-04 | ✓ SATISFIED statically | Transactional exclusion/lifecycle flow and non-optimistic dialog consumer. |
| MATCH-52 | 52-05, 52-06 | ✓ SATISFIED statically | Durable provenance, typed 409, exact refresh check, bounded replay. |
| DOWNLOAD-52 | 52-07, 52-08 | ✓ SATISFIED statically | Authorized ZIP endpoint and one standard browser attachment handoff. |
| PLACEHOLDER-52 | 52-08 | ✓ SATISFIED statically | Shared deterministic token-derived resolver remains behind the no-cover branch. |

`REQUIREMENTS.md` has no entries or traceability rows for these six Phase 52 IDs. They are therefore **orphaned in the global requirements ledger**, although each is declared by the roadmap and its plans. This is a planning-traceability warning, not evidence that the runtime implementation is absent.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- |
| `frontend/src/v2/composables/useBrowserDownloadQueue/index.test.ts` | 166-185 | Existing standard-mode assertion still expects three member anchors and transfer observations. | ⚠️ Warning | It now typechecks through the explicit compatibility contract, but it is not behavioral evidence for the new one-attachment path and was not modified or run by instruction. Update it in the permitted post-UAT test phase. |

The prior migration fork, generic serial matcher, stale retry payload, incomplete typecheck, and `52-07-SUMMARY.md` whitespace warning are closed. The final Phase range is clean under `git diff --check`. No unreferenced `TBD`, `FIXME`, or `XXX` marker was found in the reviewed Phase 52 production files.

### Human Verification Required

## Neu/geändert

1. **Scan configuration**

   **Test:** As an administrator, open Scan at desktop and xs widths in dark and light themes. Inspect platform/provider labels, all/partial/none counts, unavailable-provider explanations, and keep a selection while a scan is running.

   **Expected:** No horizontal overflow, labels are understandable without hover, unavailable providers cannot be selected, and the selected values remain intact.

2. **PS3 serial matching**

   **Test:** Scan or manually match controlled PS3 names containing compact, hyphenated, bracketed, and mixed-case official serial suffixes.

   **Expected:** Candidate lookup uses the title without the serial while the source filename and path remain unchanged; a PS1/PS2/PSP/Switch control still follows its old behavior.

3. **Catalog removal and reimport**

   **Test:** Remove one game with future-scan exclusion enabled and another with it disabled. Exercise a persistence failure if the normal isolated harness permits it, then rescan.

   **Expected:** Source files remain untouched. Excluded identity does not return; non-excluded identity returns as a fresh catalog incarnation without obsolete provider media/tombstones; failure keeps the dialog open and does not remove the gallery item.

4. **Manual match conflict recovery**

   **Test:** Cause one completed scan to replace a displayed ROM version before a manual match, then separately cause an unrelated competing update.

   **Expected:** The former refreshes and retries the retained choice exactly once; the latter remains open with visible error feedback and does not overwrite the other update.

5. **Firefox folder delivery**

   **Test:** In Firefox, select nested PC and PS3 folder members through the normal isolated app harness and download in standard mode.

   **Expected:** Exactly one ZIP attachment arrives; its entries equal the selected safe relative paths, retain nesting, and contain no traversal/extra files.

6. **Branded fallback covers**

   **Test:** View identified-without-cover and unmatched items in both themes, alongside items with a provider/user/chosen cover.

   **Expected:** Each fallback is static, stable, visibly ZA-blue, and semantically distinct; real artwork remains unchanged.

## Nur umgestellt, muss aussehen wie vorher

1. **Existing universal input owners**

   **Test:** Navigate scan selectors and dialogs with mouse, touch, keyboard, and gamepad, including long menus and xs dialog layout.

   **Expected:** Existing `ZASelect`/`ZADialog` focus, Escape, scroll, and gamepad behavior still works; no focus is stranded.

2. **Existing download modes**

   **Test:** Compare enhanced download behavior and ordinary ISO/PKG download behavior to the pre-Phase-52 flow.

   **Expected:** Enhanced mode remains per-member with progress/recovery; ISO/PKG stays a direct single-file path; full-game eligibility stays authoritative.

3. **Asynchronous cleanup boundary**

   **Test:** Observe a normal catalog removal through its owned-cleanup completion state without touching source storage.

   **Expected:** The UI reports only the committed catalog operation. It does not claim physical cleanup early, and cleanup cannot remove a reimported/shared resource.

### Known Limitations

- `npm run typecheck` now passes with zero diagnostics, and `npm run build` passes. The build retains pre-existing `:deep`, third-party direct-`eval`, and chunk-size warnings.
- The isolated application harness produced and Firefox saved an extracted nested-ZIP receipt. Remaining matrix rows below remain separate and unproven unless explicitly stated.
- No product tests, full suites, Storybook, deployment, NAS access, or source-ROM mutation were run by this verifier. The authorized isolated Firefox runtime steps are recorded above.
- The pre-existing standard-queue test assertion still describes the replaced per-member handoff. It needs a post-UAT test update before a later test-suite gate can serve as evidence for one-attachment behavior.
- The retained isolated receipt `phase52-scan-replaced-version.json` proves the
  actual completed-scan replacement conflict (`409`, `scan_replaced_version`,
  canonical version) without treating a generic stale response as equivalent
  evidence. The previously outstanding dark-placeholder and delayed
  cleanup-fencing matrices are recorded above; synthetic files never prove an
  RPCS3 boot.

### Gaps Summary

No observable Phase 52 product truth is absent or unwired in the final static source review. The final frontend typecheck, production build, scoped static checks, migration-head review, and diff check pass. The phase cannot pass yet because its acceptance contract deliberately reserves visual, universal-input, conflict, real manifest ZIP, Firefox, and cleanup behavior for human UAT. This is an **Escalation Gate**: a developer must complete the two UAT lists and decide how to obtain the blocked isolated ZIP receipt. The unrun stale standard-queue assertion must be reconciled before using the future test suite as one-attachment behavior evidence.

---

_Verified: 2026-11-27T16:18:00Z_  
_Verifier: the agent (gsd-verifier)_

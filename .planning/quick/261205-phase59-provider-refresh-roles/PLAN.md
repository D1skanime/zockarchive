---
quick_id: 261205-phase59-provider-refresh-roles
title: Correct provider refresh freshness and role-specific media inventories
status: complete
created: 2026-12-05
scope: phase59-provider-uat-feedback
depends_on:
  - 261204-phase59-uat-refresh-and-media-ui
  - 261205-phase59-uat-line-limit
---

# Repair verified provider refresh and role-projection gaps

## Confirmed UAT evidence

Root's isolated Dev refreshes prove operation acceptance and retained inventory
reuse, not fresh upstream responses. Source inspection confirms that
`_hydrate_media_urls()` suppresses IGDB, Steam, and SGDB retrieval when a
same-origin retained inventory exists. It also confirms existing ScreenScraper
fanart/wheel and LaunchBox Fanart/Clear Logo fields are not projected into the
owned-media inventory, while Libretro treats Named_Logos and Named_Titles as
screenshots. ScreenScraper's green selector only checks `infraInfos`; its
separate authenticated account endpoint returned 403, so it is not evidence of
working media credentials.

No external request, credential change, production access, browser automation,
new test, or test suite is authorized. Root performs the browser retest.

## Execution plan

### Task 1: Refresh selected provider inventories without discarding fallback

**Files:**

- `backend/endpoints/sockets/scan_media.py`
- `backend/endpoints/sockets/scan_rom_identification_media.py`
- `backend/handler/metadata/provider_media_projection.py`
- `docs/BACKEND_ARCHITECTURE.md`

**Action:** On an explicit normal media-only refresh, request each selected and
eligible provider even when it already has a retained inventory. Keep that
inventory until a valid source response is received; a provider failure or
denied/empty response remains origin-local and never deletes another origin,
suppression row, upload, active logo, or selected placement. Preserve native
provider IDs and the existing conservative URL fallback. Keep only legitimate
roles from each source and reconcile through the existing owned-media path.

**Done:** A selected eligible source can add newly available media during a
normal refresh while retained data remains the safe fallback for errors.

### Task 2: Project existing ScreenScraper and LaunchBox art/logo fields

**Files:**

- `backend/endpoints/sockets/scan_media.py`
- `backend/endpoints/sockets/scan_rom_identification_media.py`
- `backend/handler/metadata/provider_media_projection.py`
- `docs/BACKEND_ARCHITECTURE.md`

**Action:** Reuse provider-native existing responses: ScreenScraper fanart as
artwork and wheel/wheel-hd as logo; LaunchBox Fanart - Background as artwork
and Clear Logo as logo. Attach those sources to the existing persisted
actual-origin inventory and normal owned-media reconciliation, rather than
creating a crawler, uploader, or UI path. Respect disabled/no-access states
and retain their current inventory. Do not infer a title logo from a platform
logo or unrelated URL naming.

**Done:** SS/LaunchBox media is role-correct when the configured normal
provider response contains it, with concrete source provenance and existing
suppression/ownership semantics.

### Task 3: Keep local provider roles distinct and record limits

**Files:**

- `backend/handler/metadata/libretro_handler.py`
- `backend/handler/metadata/gamelist_handler.py`
- `docs/BACKEND_ARCHITECTURE.md`
- `.planning/phases/59-za-artwork-bernahme-und-veraltete-plattform-im-scanner/59-UAT.md`

**Action:** Emit Libretro screenshot, title-screen, and logo fields separately
so a Named_Logo cannot enter screenshots or a background. Preserve existing
local gamelist semantics and classify fanart/marquee only when the parser
provides those fields, without promising unsupported layouts. Document that SS
selector health validates infrastructure only, while media authentication is
an independent outcome. Add focused regression coverage only after explicit
human UAT approval, per the active test policy.

**Done:** Local/provider role boundaries are explicit, supported-source limits
are truthful, and Root has a precise individual-provider retest ledger.

### Task 4: Run permitted static checks and hand off truthful UAT evidence

**Files:**

- `.planning/quick/261205-phase59-provider-refresh-roles/PLAN.md`
- `.planning/quick/261205-phase59-provider-refresh-roles/SUMMARY.md`

**Action:** Run syntax/type/lint checks and `git diff --check`, commit only
this correction and its Quick artifacts, and preserve unrelated planning
edits. Record each provider as actual response, retained/cache, code-only,
disabled, or blocked. Do not call sources or claim Root browser observations.

**Done:** The branch is ready for Root's desktop/mobile individual-provider
UAT, with no fabricated provider coverage claim.

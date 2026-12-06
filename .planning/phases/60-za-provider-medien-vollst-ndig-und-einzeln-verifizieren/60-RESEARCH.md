# Phase 60 Research: Provider media verification

## Current-state inventory

`92fc0270d` changed `_hydrate_media_urls()` from a missing-inventory-only
lookup into an explicit selected-source lookup. It now confirms each response
against its provider identifier, merges successful origins, and keeps retained
inventories after an origin-local exception. This satisfies the refresh
freshness premise without inventory deletion. `4135db4ff` and `7b9855d22`
retain legacy IGDB data and native candidate identities, respectively.

The remaining code-path gap is Libretro `url_title_screens`: the adapter emits
it when `SCAN_MEDIA` enables `TITLE_SCREEN`, but the common provider inventory
has only cover, screenshot, artwork, and logo roles. It therefore cannot be
silently mapped into owned-media candidates without changing the shared role
model. Existing scanner publication already has a separate `TITLE_SCREEN`
resource path for ScreenScraper and gamelist data. The implementation must use
that existing path or keep title screens in its source metadata until the
shared model has a real compatible role. It must never coerce them to
screenshots, artwork, or logos.

## Provider capability matrix

| Provider | Supported game roles in current architecture | Evidence class | Boundary |
| --- | --- | --- | --- |
| IGDB | cover, screenshot, artwork | adapter and retained inventory | no game-logo producer |
| Steam | cover, screenshot | adapter and retained inventory | no artwork/logo producer |
| SteamGridDB | grid cover, hero artwork, logo | adapter and retained inventory | response may be retained/cache |
| ScreenScraper | box cover, screenshot, fanart artwork, wheel/wheel-hd logo | adapter code; account response blocked | auth/media 403 is distinct from health |
| LaunchBox | Fanart - Background artwork, Clear Logo logo | Metadata.xml/index/CDN code/cache | public HTML not live-tested |
| MobyGames | cover, screenshots | code only, key unavailable | no artwork/logo producer |
| RetroAchievements | cover, screenshots, achievement badges | code only, key unavailable | badges are not game logos |
| Flashpoint | existing cover URL | disabled | `Logos` URL segment is not role proof |
| HowLongToBeat | cover and completion metadata | disabled | no artwork/logo producer |
| Hasheous | identity/proxy plus existing image data | disabled | preserve proxied source identity |
| Playmatch | identity proxy | disabled | no native game art/logo producer |
| ES-DE gamelist | local cover, screenshot, fanart, marquee, title screen | local parser code | no universal local-layout claim |
| Libretro | box cover, Named Snaps screenshot, Named Titles title screen, Named Logos logo | public adapter code | title screen needs existing dedicated publication path |
| TGDB | platform logo | code only | platform logo is not a game logo |

## Design decision

No second crawler, uploader, store, or UI is justified. Provider candidates
continue to use the existing retained per-origin inventory and owned-media
reconciliation. Dedicated title-screen data follows the scanner's existing
`MetadataMediaType.TITLE_SCREEN` publication contract, not the parent owned
media roles. The implementation is constrained to the smallest adapter-to-
publication bridge that proves enabled and fetched Libretro title screens are
not discarded.

## ScreenScraper health finding

The UI calls `/heartbeat/metadata/ss`, which delegates to
`meta_ss_handler.heartbeat()`. The account-limit preflight and authenticated
media requests call `ssuserInfos.php` and scraper endpoints with credentials.
Infrastructure reachability can therefore be green while account access is
403. The documented state is "infrastructure reachable, authenticated media
blocked", without credential changes or a retry loop.

## Verification boundary

Before human UAT, run only existing focused backend tests that cover the
changed modules and type/lint/build checks. No new test code, browser harness,
full suite, deployment, production/NAS access, or live third-party request is
permitted. The human is the only browser/UAT actor for this job.

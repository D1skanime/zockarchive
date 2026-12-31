<!-- generated-by: gsd-doc-writer -->

# ZockArchive Frontend Architecture

Comprehensive documentation of the current Vue 3 and TypeScript frontend for browsing, enriching, managing, playing, and downloading the ROM and PC-game library.

The optional Community Metadata Catalog is backend-owned. Its v2
administrator surface consumes generated status, activation, trust, and
provenance contracts only. It never receives package bytes, provider JSON,
local paths, or publisher keys. Catalog text follows the documented
local/catalog/provider locale-resolution order in `docs/METADATA_CATALOG.md`.
The ROM overview and description editor consume the backend's effective
projection plus its bounded localized catalog-description map when an active
accepted link supplies it. The same read-only contract is present on an
existing PC component and its DLC detail editor, with a separate visible link
decision and protected rejection control. Their shared resolver applies local,
catalog, and provider priority for the selected locale and English fallback,
so an editor language change remains catalog-aware without exposing package
data. The initial detail-route request carries the active UI locale. A manual
clear commits an explicit null override, awaits the canonical refresh, and then
closes, so the visible fallback changes without a browser reload.
The metadata-catalog administration section distinguishes the manifest from
its required JSONL shards, stops polling when an import reaches a terminal
state, and exposes private curation only when the backend enables it. It
reuses the library-game picker for a concrete target. A draft field stays
excluded until the operator records provenance and explicitly confirms its
publication rights. Local export presents one explicit download control for the
V1 manifest and one for every referenced shard, avoiding browser-blocked
automatic multi-downloads while retaining a reimportable package.

The Community Management route in the settings navigation is available to
users with the catalog read scope and checks the deployment curation gate before
loading data. Its current catalog, coverage, contribution and conflict views
use protected server pages and generated contracts. Conflict/evidence filter controls
and selection status are feature components; the generated API index is split into
bounded barrels by `scripts/split-openapi-index.mjs`, run explicitly after generation. The URL retains the selected
namespace and catalog filters; a coverage cell opens the corresponding missing
language and platform filter. Unavailable background projections can be queued
by a user with write scope. Individual contribution and identity-candidate
decisions use confirmation and expected revisions. Compact and split list/detail
arrangements share one responsive result component. Operators can create a
server-owned filter or explicit selection, change bounded page membership and
inspect a revision-bound preview without transferring the complete set. A confirmed
preview opens the bounded job progress, individual results and guarded undo; the
overview retains the operator's job history. Each conflict can load its recorded
identity facts and an optional local association without treating that association
as a proven impact. Group analysis runs asynchronously without returning member
lists; recipient reach is explicitly unknown. The evidence view separates local
and official catalog generations, shows safe provenance, declared status,
validity and recorded-source counts, and keeps editorial review and local
withdrawal history distinct from training effects. The package tab pages imported version history and recorded switches, and labels
missing historical publisher and switch data unknown. Individual provider-ID
review shows bounded existing group members, requires a reason and binds the
check to the current generation and group revisions. The configured owner can
inspect the selection's revision-bound package comparison, confirm an unsigned
delta or snapshot preparation, follow its background job and download manifest
and shards individually. The withdrawal view offers a separate reviewed delta
for an eligible evidence record. External signing and recipient import remain
separate operator actions.
The existing catalog-generation withdrawal panel can also request a read-only
preview for active evidence when curation is enabled; it distinguishes the
current no-change state from later package activation and does not infer reach.

FilesTab keeps a single-file ROM actionable through its file row without repeating the same file summary above it. For multi-file ROMs, its existing summary remains the aggregate view and folder tabs retain physical relative paths. Its browser and selection composables keep URL-backed folder/component filtering separate from selected-file downloads and clipboard feedback. A root-only list has no duplicate root navigation; when root navigation is useful it is labeled `Hauptordner` in German rather than `.`.

---

## Table of Contents

1. [Overview](#1-overview)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Directory Structure](#3-directory-structure)
4. [Application Lifecycle](#4-application-lifecycle)
5. [Routing & Navigation](#5-routing--navigation)
6. [State Management (Pinia Stores)](#6-state-management-pinia-stores)
7. [API & Data Layer](#7-api--data-layer)
8. [Component Architecture](#8-component-architecture)
9. [Views & Pages](#9-views--pages)
10. [Console Mode](#10-console-mode)
11. [Emulation Integration](#11-emulation-integration)
12. [Theming & Styling](#12-theming--styling)
13. [Internationalization (i18n)](#13-internationalization-i18n)
14. [Real-Time Communication](#14-real-time-communication)
15. [Caching Strategy](#15-caching-strategy)
16. [Utilities & Composables](#16-utilities--composables)
17. [Build & Tooling](#17-build--tooling)
18. [Type System](#18-type-system)

---

## 1. Overview

The frontend is a Vue 3 Composition API single-page application built with Vite and TypeScript. frontend/src/main.ts loads heartbeat, current-user, and configuration data, registers plugins, and mounts PGDP.vue. The active router loads v2 layouts, views, and components. The client calls the backend through Axios at /api and receives live events through Socket.IO at /ws/socket.io/. Backend OpenAPI models are generated into frontend/src/**generated**.

| Area    | Current implementation                                       |
| ------- | ------------------------------------------------------------ |
| Build   | Vite 8, Vue plugin, Vuetify plugin, Tailwind CSS Vite plugin |
| State   | Pinia, focused v2 stores, and composables                    |
| Routing | Vue Router 4 with lazy v2 components                         |
| HTTP    | Axios 1.18.1, frontend/src/services/api/index.ts             |
| i18n    | vue-i18n 11 and locale JSON loaded with import.meta.glob     |
| Runtime | Node.js 24, npm >=11.10                                      |

Legacy stores and services remain as compatibility code. v2 uses them through frontend/src/v2/data/adapters/legacy.

---

## 2. High-Level Architecture

    Browser
      |
      v
    Vue Router
      |--> AuthLayout --> login, setup, registration, password reset
      |--> AppLayout --> navigation, router-view, dialogs, audio, player
                    |--> SettingsLayout --> settings and library tools
      v
    v2 views/components
      |--> composables, contracts, operation builders, useCan
      |--> Pinia stores and legacy adapters
      |--> services/api/* and services/socket.ts
      v
    FastAPI backend and generated OpenAPI models

The v2 contract layer in frontend/src/v2/data/contracts.ts models repositories, mutations, library profiles, operation scopes, policies, permissions, retries, resume, provenance, media, and downloads. frontend/src/v2/data/operations.ts builds explicit scan requests. The shared top navigation and user menu both expose the global download queue; game-local download surfaces remain projections of the same persistent order controller.

### Data flow

1. Bootstrap fetches heartbeat, user, and config.
2. The router applies setup, auth, scope, log-viewer, and title rules.
3. A lazy view reads stores or calls a service module. ROM and DLC guards fetch a DetailedRom when needed.
4. Axios adds x-csrftoken, tracks reachability, and returns generated types.
5. Stores and view state update; Socket.IO updates scans, tasks, permissions, or activity.
6. v2 components render the result using local R-prefixed primitives. Backend authorization remains authoritative.

---

## 3. Directory Structure

    frontend/
    ├── package.json, vite.config.js, vitest.config.ts, playwright.config.ts
    └── src/
        ├── main.ts, PGDP.vue
        ├── plugins/                 # Router, Pinia, Vuetify, i18n, editor
        ├── v2/
        │   ├── layouts/             # AppLayout, AuthLayout, SettingsLayout
        │   ├── router/              # Lazy routes and route inventory
        │   ├── views/               # Active route pages
        │   ├── components/          # Feature UI
        │   ├── composables/         # Input, responsive, media, operations
        │   ├── data/                # Contracts, policies, adapters
        │   ├── lib/                 # R* primitives and stories
        │   ├── stores/              # Gallery, focus, scroll state
        │   ├── styles/, tokens/      # v2 CSS and token source
        │   ├── utils/               # Artwork, route, download helpers
        │   └── workers/             # Download hash worker
        ├── services/api/             # REST services
        ├── services/cache/           # Browser Cache API helper
        ├── services/socket.ts
        ├── stores/                   # Shared Pinia stores
        ├── locales/                  # 18 locale directories
        ├── styles/, types/, utils/
        └── __generated__/            # OpenAPI-generated models

Active v2 component groups include AppShell, Auth, Collections, Dialogs, Gallery, GameActions, GameCard, GameDetails, Home, MatchRom, Platforms, Player, Scan, Settings, shared, and Soundtrack.

`ScanSettings.vue` owns scan-configuration loading, persistence, permissions,
dirty-state handling, and the leave guard. Its Settings-specific
`ScanSettingsForm.vue` composite renders the editable priority, media, and
export controls from that parent-owned form state; it does not create a second
configuration store or API path.

---

## 4. Application Lifecycle

### Startup sequence

main.ts creates the app, registers plugins via frontend/src/plugins/index.ts, loads heartbeat/current user/config in parallel, installs a stale Vite chunk reload guard, installs the router, and mounts #app. The guarded stale-chunk reload is a build-asset recovery branch and remains independent of reachability recovery. AppLayout then installs permission hydration, scan lifecycle, breakpoint attributes, input modality, gamepad/hotkeys, reduced motion, background art, gallery provenance, collection/platform hydration, platform-icon prefetch, and streaming config.

### Request lifecycle

services/api/index.ts creates an Axios client with baseURL /api and a 120-second timeout. It repeats array query parameters, adds x-csrftoken from the romm_csrftoken cookie, and emits backend-online, backend-suspect, and network-quiesced DOM events. Canceled requests are neutral. A response-less non-heartbeat failure or a non-heartbeat 5xx is only suspect evidence, while successful and 4xx responses are online evidence. A 401 removes romm_session, refreshes CSRF, and routes to login with a next path. A CSRF 403 refreshes the token; ordinary 403 responses remain with the caller.

`useServerConnection` is the single shared availability authority. It coordinates interceptor evidence with the existing heartbeat store: one generation-guarded, single-flight heartbeat probe owns global state commits, stale probe results cannot overwrite newer online evidence, and two current failed probes are required before the localized offline banner appears. Only a successful heartbeat after that confirmed outage clears it. That transition refreshes the existing config and current-user stores once, without reloading the document, so selections, open dialogs, and unsaved input remain in the SPA. The app-lifetime coordinator reschedules its timer without overlap and exposes deliberate retry. It does not replace independent authorization, session-expiry, setup-status, setup-route, or stale Vite-chunk recovery paths.

---

## 5. Routing & Navigation

Routes are declared in frontend/src/plugins/router.ts and lazy components in frontend/src/v2/router/routes.ts. routeInventory.test.ts and v2Boot.test.ts verify the v2 route contract.

### Layouts and main routes

AuthLayout owns /setup, /login, /reset-password, and /register. AppLayout owns authenticated / routes. SettingsLayout owns /scan, /upload, /activity, /user/:user, /user-interface, /library-management, /scan-settings, /metadata-sources, /client-api-tokens, /administration, /server-stats, /logs, and /controller-debug. Pair views are /pair and /pair/device.

| Path                                                   | View                                        |
| ------------------------------------------------------ | ------------------------------------------- |
| /                                                      | v2/views/Home.vue                           |
| /platforms                                             | v2/views/PlatformsIndex.vue                 |
| /platform/:platform                                    | v2/views/Gallery/Platform.vue               |
| /platforms/:platformId/storage                         | v2/views/Storage/PlatformStorageMapping.vue |
| /search                                                | v2/views/Gallery/Search.vue                 |
| /collection/:collection and virtual/smart variants     | v2/views/Gallery/Collection.vue             |
| /rom/:rom                                              | v2/views/GameDetails.vue                    |
| /rom/:rom/dlc/:component                               | v2/views/PcDlcDetails.vue                   |
| /rom/:rom/ejs, /ruffle, /stream                        | v2 player views                             |
| /scan, /upload, /activity                              | v2 library-tool views                       |
| /user-interface, /library-management, /scan-settings   | v2 settings views                           |
| /metadata-sources, /client-api-tokens, /administration | v2 settings views                           |
| /server-stats, /logs, /controller-debug                | v2 settings views                           |

ROM and DLC guards accept only decimal safe integers and fetch the parent ROM when it is not current. GameDetails handles ROM-to-ROM param navigation because Vue reuses the component instance. Legacy /console paths explicitly redirect to v2 destinations.

### Guards and permissions

Login, setup, reset-password, register, and pair are auth-exempt. Unauthenticated users are sent to login with the destination. SHOW_SETUP_WIZARD sends users to setup, except that an authenticated administrator with authoritative completed setup status may leave the completion page despite a stale heartbeat. Route scopes are checked for client tokens (me.write), scan and library management (platforms.write), upload (roms.write), administration (users.write), and logs (logs.read). Logs 404 when DISABLE_LOGS_VIEWER is enabled.

---

## 6. State Management (Pinia Stores)

Pinia is registered in frontend/src/plugins/pinia.ts. Core stores include auth/config/heartbeat for session and server state; roms/platforms/collections for catalog state; scanning/tasks/activity for operations; download/upload/streaming/playing/soundtrackPlayer for transfers and playback; galleryFilter for platform, genre, theme, franchise, collection, company, rating, region, language, player count, tags, providers, statuses, favorites, saves, states, soundtrack, missing, and verification; galleryView/language/navigation/notifications for UI; permissions/permissionGroups for grants and admin groups; pcAutomation for the review queue; and v2 stores for gallery, focus, and scroll state.

Gallery multi-select fields support any/all/none logic. VueUse localStorage persists settings.theme, ui.currentView, settings.boxartStyle, scan providers, hash-matcher switches, and metadata locale. Server data is fetched explicitly and stored.

---

## 7. API & Data Layer

### Services

frontend/src/services/api contains rom.ts for ROM detail, filters, matching, descriptions, owned media, manuals, soundtrack, notes, downloads, catalog removal, and PC metadata/media candidates; platform.ts and storage.ts for platform/filesystem/storage roots, browsing, mapping, previews, and removal consequences; config.ts for binds, versions, exclusions, scan settings, and browser downloads; identity.ts, user.ts, and permissions.ts for auth, users, scopes, groups, and hidden entities; downloadTransfers.ts for enhanced sessions; save.ts, state.ts, screenshot.ts, firmware.ts, and streaming.ts for user assets and playback; and task/activity/play-session/client-token/device-auth/export/sgdb/pcAutomation modules for jobs, sessions, tokens, pairing, exports, covers, and PC review.

Types come from frontend/src/**generated**, generated by npm run generate from the backend OpenAPI endpoint. After generation, run `node scripts/split-openapi-index.mjs` from `frontend/` to keep the export barrels bounded.

### Scan, storage, and mappings

Scan.vue loads filesystem platforms and metadata capabilities, persists provider and metadata-locale choices, and calls useLibraryOperation. It retains ownership of scan execution, settings, permissions, and the live platform log. Wide Scan layouts place the configuration and actions beside the active platform log, while narrow layouts keep them in normal document order to avoid covering form controls during a scan. ScanLiveProgress owns vertical scrolling for expanded platform rows, while ScanPlatform's virtual scroller grows to its complete row height; this leaves every streamed game reachable from the outer log. On phones, the log reserves the fixed bottom-navigation height so its final row remains visible. The Home and Scan storage readiness checks read completed-setup direct assignments first and validate only their active platform mappings, so deliberately excluded folders are not queried as missing mappings and cannot block scans with another healthy active mapping. Library Management entry links target `?tab=direct`, whose Platform folders tab is the completed-setup assignment surface. ScanPlatform.vue owns platform panels; useScanLifecycle and stores/scanning.ts provide global live progress. `useScanResultCoverArt` keeps `ScanPlatformRow` on `useCoverArt`'s local and approved URL fallback contract, including procedural placeholders only when neither source is usable. The current scan socket projection supplies a selected owned cover through its authorized content URL, so the live log agrees with the library and detail cover selection without fetching every row or reviving suppressed media. Scan request and mutation identifiers use `v2/utils/uuid.ts`: it prefers `Crypto.randomUUID()` and otherwise derives RFC 4122 v4 values from `Crypto.getRandomValues()`, so ordinary HTTP LAN origins retain secure entropy without weakening browser security.

The scan-operation endpoint is authoritative for the compact operation snapshot. `useScanOperationStatus` polls that snapshot without result rows, while `useScanOperationResults` owns the URL-backed name, platform, and outcome query for the optional explorer. The explorer requests one server-authoritative, current-attempt page at a time and replaces, rather than appends, its rendered page after navigation. A filtered empty result page retains the terminal operation cause and safe next action when that cause is not attributable to one game, so filtering cannot conceal a failed overall run. Game-scoped failures remain ordinary, filterable result rows. `OperationStatusPanel` owns the compact status communication, including distinct operation and Windows-inventory counts, while the closed-by-default results disclosure defers its first fetch and releases its page when closed. This keeps a large operation bounded in the browser and preserves Scan.vue's scan-form and settings responsibilities.

The scan configuration constrains its grid and wraps long folder names and paths so folder review remains usable at narrow widths. `FolderStructureReview` presents mapping-bound inventory cases and local structure choices; it does not resolve game identities or regions. `useScanFolderReview` owns the inventory capability, paging and idempotent decision request. Pending validation continues with the same request key, while a stale response requires a fresh inventory. The backend enforces authorization and source boundaries; cancellation discards the client snapshot and requires reloading it.

The partial inventory count is the number of listed entries, not a completion
percentage. During freshness validation the review also shows the number of
validated or explicitly deferred directories against the fixed total.

On the Scan page, selecting one mapped platform exposes `ScanFolderPanel` to scan-capable users. Its relative path is rooted at the selected mapping; an empty path selects the platform root. Inventory displays provisional counts and one candidate page at a time. A selected quick scan carries that exact inventory run and generation with the selected scope. A stale admission keeps the path and requires explicit inventory refresh. The older PC collection-promotion dialog remains a separate path and is not a legacy correction workflow. Candidate navigation retains at most 100 previous page cursors in memory. Identity and region remain separate from structural decisions, and protected catalog conflicts are reported by the operation with mapping-relative paths and a reason instead of offering automatic correction. The results identify affected sources without offering a metadata retry for the conflict.

Choosing “Later” excludes the case subtree from the current inventory only.
The panel retains that inventory and explains that other validated games remain
eligible; refreshing starts a new inventory and revisits the deferred folder.

An owned-content verifier timeout is server-confirmed before the status view
labels it. The overview exposes its dedicated counter, and an actionable result
shows the known platform and game only when the backend durably associated the
rejected proof with that ROM. The terminal operation remains failed, while
completed result rows remain available for inspection.

LibraryManagement.vue exposes direct Platform folders, generic folder mappings, excluded, and missing tabs. DirectGamesFolderMappingsSection is the completed-setup administrative entry point at `Settings -> Library Management -> Platform folders` for direct child dispositions and the library-root reachability status. It waits for the reactive `useCan("app.admin")` grant before loading the bounded `/setup/folders/assignments` projection and `/setup/status` health authority, coalesces concurrent loads, and invalidates stale permission-era responses. Its two-column view keeps one platform selector per direct child, including the fixed `Nicht scannen` action, and retains local changes plus the response status/detail alongside a failed row so an administrator can retry without re-entering selections. It submits its complete selection through the existing setup assignment endpoint, so an excluded child can become a platform mapping without a reset. Multiple distinct rows may select the same platform because the backend persists each direct folder independently, while duplicate or overlapping physical paths remain conflicts. FolderMappingsSection reads generic internal storage mappings, but excludes current direct-child paths and platforms before requesting legacy mappings. This keeps the durable platform or excluded state in its single Platform-folders-tab authority, prevents an excluded child from being misrepresented as an automatic mapping, and avoids treating its intentional lack of a mapping as an error. It is distinct from ExcludedSection, which manages config-file scan filters. The storage administration surface is intentionally absent from Library Management, while internal storage mappings and scan coordination remain backend-owned. FolderMappingsSection, ExcludedSection, and MissingGamesSection render the remaining tools. PlatformStorageMapping.vue uses storageApi to load roots/mappings, browse relative folders, test/save mappings, refresh previews, and inspect removal consequences. It checks useCan("app.admin"). The frontend presents backend results; filesystem authorization remains backend-owned.

The v2 setup flow renders each direct Games folder in SetupStepPlatforms. Its platform ZASelect enables the primitive's built-in, case-insensitive text filter and provides the translated fixed "Do not scan" action through ZASelect's pinned action contract. That action remains above filtered platform rows, is available to pointer and listbox keyboard selection, and renders as the selected disposition in the folder row. Completing setup accepts either a platform assignment or this durable exclusion; only active mappings are passed into later scans. The confirmed completed-admin view exposes its Scan transition as a native action button, so pointer, keyboard, and controller activation use the same click path. Confirmed completed administrator status remains authoritative for leaving the setup route.

Changing an already active direct mapping to another platform is a deliberate two-save recovery: the Games tab first records the existing supported `Nicht scannen` disposition, which stops future scans for that folder without deleting, moving, retagging, or otherwise changing catalog entries. The administrator is responsible for any required catalog cleanup, then reloads the authoritative state, selects the replacement platform, saves it, and explicitly starts a later scan. Neither save infers a platform nor starts a scan.

ZASelect remains a single public primitive exported from `v2/lib/forms/ZASelect/index.ts`. Its public props, emits, slots, and exposed field methods are composed from typed item, selection, and floating-menu state modules. `ZASelectActivator.vue` owns field and selection presentation together with the scoped field stylesheet, while `ZASelectMenu.vue` owns the teleported listbox and its pinned action; this keeps the DOM-owning component responsible for field borders, dimensions, hover, and focus styling. The complete activator, including its chevron and empty field space, follows the same pointer and keyboard opening path; clear and per-item removal controls stop propagation deliberately. Consumers that must keep a multi-selection legible, such as Scan platforms and metadata providers, opt into `selectedList` for separated named rows with one removal action per item rather than a crowded chip run or an ambiguous global clear action. Internal modules do not depend on feature state, so setup-specific labels and exclusions enter only through the primitive contract.

### Gallery flow

Gallery views combine roms, platforms, galleryFilter, galleryView, URL/query composables, GalleryShell, GameCard/GameListRow, selection/actions, and virtualized helpers. Genre and theme values become ROM query/filter parameters.

---

## 8. Component Architecture

Views are route orchestrators. Feature components own tabs, dialogs, uploads, and emits. Reusable primitives are in frontend/src/v2/lib; shared UI is in frontend/src/v2/components/shared. AppLayout mounts AppNav, BackgroundArt, BottomNav, GlobalDialogs, SoundtrackMiniPlayer, optional DebugOverlay, and CrtOverlay.

`ZAComboboxField` and `ZATable` remain their directories' only public primitive
facades and continue to be exported through their existing local and `@v2/lib`
barrels. `ZAComboboxField.vue` owns the public props and emit, native attribute
forwarding, root DOM and ARIA, Floating UI placement, delayed blur, focus
restoration, and document pointer lifecycle. Its local `useComboboxField`
composable owns controlled chip and suggestion state, while the private input
and suggestion components render focused fragments through typed callbacks.
Those children use relative local imports and must not be imported by features.

`ZATable.vue` keeps the generic public props, sort and row-click emits, named
slots, DOM roles, template and scoped CSS. Its local `useZATable` composable
owns derived grid and row values, sort emission, responsive presentation state,
and the one-time entry-animation lifecycle. The composable is intentionally not
exported from a barrel, so consumers retain the established table component
contract without depending on its internal state implementation.

The v2 Storybook catalog is German-only and keeps two complementary ways to
find a component: the existing kind-first groups (`Grundelemente`,
`Formulare`, `Struktur`, `Daten`, `Menüs`, `Overlays`, `Medien`, `Player`,
`Geteilt`, and `Marke`) and the second-level discovery labels
`Grundbaustein` or `Zusammengesetzt`. `Im Einsatz` is reserved for complete,
page-context examples. Composite entries derive their `Besteht aus:`
description and Storybook links from the typed composition inventory, so the
documentation identifies actual direct primitive dependencies instead of a
manually maintained copy. `Marke/ZA-Hintergrund/Glasreflexion B` is the
grandfathered Phase 39 hierarchy exception and remains at that exact location.
It retains its asset, controls, reduced-motion contract, and login-card
behavior.

`Im Einsatz/Scan/Auswahlfelder` composes the live `PlatformSelect`,
`ScanProviderChip`, and `ZASelect` contracts. Its regular and compact stories
keep review focused on the shared field boundary, keyboard-capable activator,
readable selected rows, and targeted removal behavior without creating a
second Scan selector implementation.

`frontend/scripts/check-storybook-catalog.ts` also inventories every static
visible text candidate emitted from v2 story sources. The ledger in
`frontend/scripts/storybook-language-decisions.json` records its file, source
line, category, text, and review result. It covers catalog names, descriptions,
visible story data and controls, template attributes, text nodes, interaction
steps, and bound visible attributes. Bound attributes are recorded as explicit
runtime-source decisions. The check fails for an added or changed candidate,
or for stale or duplicate ledger entries, until the ledger is corrected.
Entries marked `proper-name` retain a
specific scope and rationale, rather than using file-wide exemptions.
`npm run storybook:catalog` executes this real-catalog validation and the
frontend workflow runs it after Vitest, so CI cannot accept an unreviewed story
text change.
The explicit ledger remains the completeness mechanism. A deliberately weak
English-signal scan also rejects suspicious entries marked `german`, requiring
a renewed manual decision rather than treating that heuristic as language
proof.

Library components reuse ZA primitives instead of native controls whenever a
matching primitive exists. `npm run v2:maintainability` rejects unsupported
native `button`, `input`, `select`, and `textarea` elements below
`src/v2/lib`; narrowly scoped semantic exceptions are documented in
`frontend/docs/v2-lib-native-control-exceptions.md`. The exception list is
part of the primitive contract, not a general allowlist.

PlatformsIndex.vue uses PlatformTile and list rows. Gallery/Platform.vue uses PlatformHead, GalleryShell, toolbar/filter, virtual rows, card/list modes, selection, and scan actions. GameDetails.vue composes CoverColumn, GameHeader, actions, and detail tabs. Its Game Download surface consumes generated, persisted backend readiness and classification data, rather than inferring access from PC or PS3 identity. `DownloadSelectionDialog.vue` renders only nonempty prepared category groups, initially collapsed. It preselects ready main-game members only, exposes a direct group checkbox beside the disclosure plus individual toggles without forcing an installer set, keeps partial selections visible, and submits only selected bounded opaque IDs to the existing manifest route. Pending members state that preparation is still running instead of inventing progress; structure-bound main games show the browser-transfer limitation while explicit individual files remain selectable. Every member has a separate edit link that closes the dialog and routes to the same file in `FilesTab`; it never changes manifest selection or queue state. Existing PC and PS3 download and manifest paths remain available under their established backend contract. Further platforms require the backend's inclusive 4 GB whole-source approval, while smaller or unknown-size sources retain ordinary direct downloads. `FilesTab.vue` uses the same member category projection for folder navigation, manual assignment and the only category editor. Its row pencil and checkbox batch action call the existing persisted override API; explicit Unassigned differs from reset-to-detection, source content stays immutable, and a refreshed detail contract is the shared authority for Files and Download. `DownloadManager.vue` and `DownloadOverview.vue` remain consumers of the existing persistent controller: the overview groups entries by game, collapses details by default, displays each entry's prepared category and honest browser-handoff state without claiming native browser completion. Removing an entry or a game only updates queue history and never deletes source files or cancels browser-owned work. PcComponents.vue opens the existing selection dialog, manager, and queue for that bounded whole-source action, while its existing PC component and archive-set paths remain separate. PcDlcDetails.vue resolves a parent ROM and kind dlc component, then renders PcDlcDetail, PcDlcFiles, PcDlcMediaTab, and PcDlcNotesTab. PcDlcMediaTab uses the shared vertical pill `ZATabNav`; items can declare reciprocal tab and panel IDs, and the primitive supports orientation-aware Arrow, Home, and End navigation for keyboard and gamepad input. `GameActionBtn` and `ZATabNav` keep their large-screen size ladders in focused sibling stylesheets: the components own interaction and markup, while `gameActionScale.css` and `tabNavScale.css` preserve the shared scale-token geometry. GlobalDialogs is emitter-driven; detail interactions use GameActions, MoreMenu, DownloadSelectionDialog, DownloadManager, MatchRomDialog, RefreshMetadataDialog, and DeleteRomDialog.

---

The Files category editor preserves two separate persistence operations:
selecting Unassigned writes that explicit category, while **Use automatic
detection** sends `reset_to_detected` and removes only the manual override.
Both operations refresh the same backend-owned category projection.

`catalogPath.ts` keeps Files and Media projections aligned with persisted
manifest members. It accepts both platform-prefixed catalog paths and legacy
file paths rooted at `fs_name`, so an operator-assigned catalog manual appears
in the existing Manual viewer without copying its original source file. A
persisted `unassigned` decision takes precedence over a legacy file category
or a `Manual/` folder: FilesTab presents that source file under
`Nicht zugeordnet` and offers the existing manual-assignment action again.

The selection dialog passes its desktop width as a numeric local primitive
value, so the shared dialog retains its viewport-controlled mobile behavior.
Its focused footer composite keeps the desktop summary/actions aligned and
stacks the summary with full-width actions on extra-small viewports.
Queue game groups use one `ZACollapsible` surface with its built-in disclosure;
the surrounding plain card only aligns the separate group-history action.

The Game Download capability is server-owned: a complete persisted inventory is
eligible at an inclusive 4 GB aggregate size or with more than 20 downloadable
members. The selection dialog can show the persisted inventory while individual
new or changed members are still preparing, but starts only ready selected
members. Standard delivery can report preparation and browser handoff, but it
does not claim browser completion or invent per-file progress.

## 9. Views & Pages

### Home and platform browsing

Home.vue uses CardRow and v2 home adapters. Platform, Search, and Collection views share gallery infrastructure for card/list modes, cover ratios, alphabetical navigation, selection, virtualized rows, URL-synchronized filters, and hover background art. Theme and genre filtering is implemented in galleryFilter.ts.

### ROM detail

AppNav owns the viewport-wide navigation strip and its shared centered content frame. At height-qualified wide tiers, the root-owned navigation scale changes both its frame and chrome dimensions, including its reserved height, brand, tabs, and account control, so every route keeps the same alignment. GameDetails.vue owns its own local scale tier, the 900px two-column versus stacked head geometry, readable text measure, gallery capacity, and tab placement. Its cumulative wide tiers each reassign the local frame width from the same central base width and active scale, keeping 2400px and 3400px detail frames aligned with AppNav. GameHeroHead and GameHeroBanner own focused sharp Hero composition with the viewport-wide blurred continuation. CoverColumn owns the fixed CSS Hero-logo frame and cover relationship, while GameHeader owns the equivalent no-Hero title-position frame. Both frames contain arbitrary artwork proportions without JavaScript measurement. The support rail derives its clearance from the same scaled cover and logo-frame tokens, so controls remain below the cover without DOM geometry measurement. GameDetailTabRow selects the mounted neighbour presentation beside or after the tab rail; PrevNextNav remains the single owner of neighbour ordering, routing, disabled states, and labels.

GameDetails.vue uses a shared desktop two-column detail grid: the left rail contains the scaled cover and its supporting metrics, play-time and related-game content, while the right column owns the persistent `?tab=` tab row, its separator, panel, and previous/next navigation. This single grid boundary keeps the cover, tabs, content, and lower page-art start aligned. Below the explicit 900px detail boundary, the Hero, logo or title, cover, metadata/actions, tabs, and neighbours return to logical stacked document order. The typed resolveDescription contract combines local descriptions, the backend's bounded catalog variants, and provider candidates in the documented locale priority. A persisted IGDB English summary is the first provider candidate only when the ROM has an IGDB identity, so manual text still wins and unrelated scalar legacy summaries stay hidden. OverviewTab.vue and PcDlcDetail.vue are normal user-facing surfaces: they render only the resolver-selected description, including an English fallback when selected, or the established empty-description state. OverviewTab also displays the bounded local catalog-link decision. Administrators can reject an accepted link through the protected API, while rejected and ambiguous links remain visibly unlinked and never select a candidate automatically. OverviewTab owns the Overview-only four-group metadata presentation, while AgeRatingBadges owns presentation-only visibility of the final deduplicated rating sequence: `badges.slice(0, 2)` stays visible and `badges.slice(2)` is mount-gated behind its accessible disclosure. This preserves source order, category association, provider logos, tooltips, alt text, and text fallback without changing provider or manual resolution, metadata persistence, API boundaries, or locale catalogs. MediaManagementCard is the shared owned-media catalog card: responsive galleries use it for a single preview, provenance, placement states, and compact actions, with `contain` for complete artwork and logo assets while Hero previews retain their cover treatment. HeroFocusPreview mounts only after its card's edit-focus action and keeps its focus save/reset lifecycle isolated from the catalog preview. Logo catalogs and carousel slots contain complete assets without changing the active header-logo placement. The existing `pc-components` tab retains its route, permissions, and download machinery while its `rom.game-downloads` label presents Download. LocalizedDescriptionEditor.vue is the explicit metadata-management surface and intentionally retains provider and fallback provenance alongside its editing, loading, empty, and error states. Tabs cover overview, metadata/providers, files/downloads, media, saves/states, achievements, notes, patcher, related games, screenshots, artwork, soundtrack, and PC components.

Owned-media catalog grids preserve readable preview sizes at the existing ultrawide breakpoints by capping their calculated columns. The cap applies only to Artwork, Logo, and Hero catalogs, so tablet and phone grids retain their measured defaults while each role keeps its existing complete-image and focus-editor contracts.

The Overview Similar games section is controlled by the persisted, per-account
`showSimilarGamesOutsideLibrary` UI setting from `useUISettings`. An absent
stored value defaults to `true`, preserving the established provider-card view.
Once the active account is known, its synchronized preference is authoritative:
the readiness flag prevents a local-storage value from another account, or an
uninitialized value, from mounting an external card. Settings, backend
architecture, and generated API types do not change for this feature.

`useSimilarGameLibraryResolution` is the single ownership boundary for Similar
games. It deduplicates ordered IGDB IDs and uses the existing authorized
metadata-provider lookup as proof that a ROM is accessible to the current
account. Its result per source entry is pending, confirmed local with a ZA ROM
ID, confirmed absent, or lookup error. `RelatedGamesGrid` and
`RelatedGameCard` consume the resolved local target, so Similar cards do not
repeat a per-card lookup. In enabled mode, the first six provider-ordered
entries retain their existing external destination when no local target is
confirmed. In disabled mode, only confirmed local entries remain, in provider
order, and the list is limited to six only after filtering. Therefore a local
match after the sixth source item can appear, while pending, absent, and error
entries cannot expose an external card. If no local card remains, OverviewTab
mounts neither the Similar games heading nor its grid.

### PC and DLC

The DLC media UI intentionally has no DLC manual or soundtrack tab. Its Cover
entry remains separate from artwork, while both parent and component media
offer Active backgrounds and Active overview images. These views aggregate
screenshot and artwork placements by owner and surface, retain their persisted
order, identify the origin, open the shared gallery, and remove only a
placement. The main-game manual experience remains unchanged.

PcComponents exposes parent-game components. PcDlcDetails loads the parent and selects the requested DLC or expansion. `PcCoverMediaTab` is the shared visible composite for retained owner-scoped Cover candidates. It keeps the parent original source separate from uploads, uses the shared gallery for previews, and accepts validated animated GIF/WebP candidates without flattening them. Its main-game and component target adapters carry the response-owned origin and provider fields so each candidate states provider or upload provenance. The retained parent original has no response provenance and is explicitly labelled as an unknown legacy source, never inferred from a URL, path, filename, or provider ID. When a main-game owned Cover is selected, `GameDetails` deliberately sends the hero to `/api/roms/{romId}/media/{mediaId}/content` instead of a generated `path_cover_*` derivative. When no owned candidate is active, the legacy hero continues to read its stored `path_cover_l` assets path, whose GIF/WebP suffix now matches the validated raw source bytes. When a DLC has `active_owned_cover_media_id`, `PcDlcDetail` resolves only that component-owned `cover` and uses `/api/roms/{romId}/pc-components/{componentId}/media/{mediaId}/content`; it uses component-local static media only when no active owned Cover exists. This keeps the visible hero equal to the selected catalog item and retains GIF/WebP animation after reload without exposing an owned resource path or borrowing a parent/sibling candidate. The detail hero never uses an overview placement as a cover override. `ActiveMediaPlacementManager` is the shared feature composite behind the parent and component Active backgrounds and Active overview images tabs. It presents a source-labelled ordered surface catalog with placement-only removal and shared carousel preview. A required awaitable refresh callback carries mutations through the parent version update, preserving owner boundaries and current component state.

The MediaManagement catalogue renders the productive `MediaTab` and `PcDlcMediaTab` with synthetic owners rather than a copied page shell. Both owner types expose dedicated Active backgrounds and Active overview images views, while cover/poster selection remains separate from artwork.

### Scan and library management

Scan.vue supports discovery, metadata-only, media-only, hash, update, and complete operation choices. It exposes catalog providers plus Hasheous and Playmatch gates, persists choices, displays platform statistics, and builds requests with preview, retry, cancellation, resume, separate UI/metadata locales, and fileMutation false. A single-ROM media refresh keeps its terminal provider-media summary visible in the dialog: successful publication uses a success state, while an unavailable catalog or publication failure remains a warning after the action button becomes available again. A blocked or failed operation also remains in the dialog as an error with its safe source or provider category, rather than disappearing with the in-flight button state.

### Media, saves, states, and downloads

MediaTab includes Cover, manual, screenshots, artwork, Heroes, Logos, Active
backgrounds, Active overview images, and soundtrack. The two active-media tabs
provide the ordered placement view for both screenshots and artwork, so Artwork
does not repeat selected backgrounds as an inert second gallery. LogoSubtab is
a URL-persisted peer surface with its own role-local `useOwnedMediaMutation`
context and the existing `useLogoMedia` API lifecycle. It supports multiple
logo candidates with zero or one active logo, but no background or overview
placement actions. A logo has concrete
upload/provider provenance, never exposes background or gallery-placement
actions, and its version conflict recovery refreshes the canonical detail.

HeroSubtab uses the same owned-media lifecycle as the other role-local tabs,
including upload, suppression, deletion, provider/upload/unknown provenance and
canonical conflict recovery. Editors can set a durable Hero focus point by
clicking its contained preview and can reset it to the renderer default. The
marker is visible before saving, every write uses the existing protected
versioned mutation and canonical refresh, and users without edit permission do
not receive mutation controls. Its Hero-specific labels describe upload,
selection, focus, and active-Hero removal, while WebP and WebM previews remain
animated.

`GameHeroBanner` measures a renderable image or supported muted looping inline
WebM and provides its intrinsic dimensions to `GameHeroHead`. The head derives a
bounded stage from that ratio, capped by viewport height and the first-screen
reservation, rather than using a fixed full-width height. The sharp media layer
uses `contain` and the stored focus pair, or the 50%/30% default, for both images
and video. A non-interactive, soft blurred copy of the same source fills only the
remaining stage edges. When a height-qualified wide layout expands the outer
composition frame, the intrinsically sized media frame retains the side fade so
it follows the visible art rather than the wider frame. This preserves the artwork
composition while allowing the stage to narrow when its height reaches the cap. Failed, removed, and absent Hero
media reserve no stage.

Hero title/logo, platform metadata, and primary actions use one local soft
contrast field. The selected page background begins below the stage, where it is
subdued and blurred, rather than competing with the Hero in the header. The
route-specific navigation treatment is translucent glass for readable controls,
not a full-width dark band. Watcher cleanup, Hero loss, route changes, and
disposal restore the normal selected-background policy. Reduced motion still
keeps the first selected background and disables only rotation.
The media-refresh result is backend-classified and URL-free; frontend transport
never reclassifies candidates. Browser UAT and fixture-backed tests remain the
post-acceptance coverage boundary.

GameHeader renders an active logo only in the detail title position through the
authorized content URL. Its image alternative remains the game title; a failed,
cleared, or absent logo renders the textual title instead, while cards, search,
and the rest of the accessible detail metadata continue to use the title. The
header shares the Hero's single local contrast field for readable title,
metadata, and actions. Previous/next navigation and persistent desktop metrics
stay outside the artwork in the tab row and support rail. Headers without a Hero
keep the normal document-flow layout without a full-width backdrop band.

Single-ROM media refreshes use the durable scan-operation lifecycle and reload
the canonical ROM after every terminal state before later media mutations use
its version. `useRefreshMetadataDialog` owns the dialog's provider preferences,
emitter lifecycle, and scoped scan request, while `RefreshMetadataDialog` only
renders that state. Their backend-classified terminal summary remains visible in
the refresh dialog after the operation as well as being announced by the snackbar.
Artwork and logo previews each use ZACarousel with a title that follows their
role.

MediaTab has manual, screenshots, artwork, Logos, and soundtrack subtabs. Its
owned-artwork and logo mutations share `useOwnedMediaMutation`, which owns
local upload progress and locking, API-error presentation, expected-version
409 recovery, confirmation-compatible deletion, and canonical refresh. The
role-specific composables retain their API calls and policy boundaries. Artwork
may still manage its own background and overview placements. LogoSubtab never
offers either placement. Deleting provider artwork uses the same protected
owned-media route and confirmation as uploads: the server remains responsible
for authorization, placement cleanup, durable provider suppression, and the
canonical response. Tabs and actions use existing focusable primitives in
native DOM order, v2 tokens, and `data-bp` responsive rules. Storybook and
behavioral coverage for this extraction are deferred until explicit post-UAT
authorization. ManualSubtab uses a single `vue3-pdf-app` PDF pipeline and the
existing Markdown viewer. The viewer owns its library-wired local manual
download control, while its cloud action emits to ManualSubtab, whose existing
ROM API mutation owns the server-side source re-fetch. These actions are
intentionally distinct: downloading reads the stored local PDF and re-fetching
requests the configured server-side source. Re-fetch eligibility remains
`canEdit && !!rom.url_manual`, so unlinking a provider source cannot reactivate
a stale source. Cache-busted URLs and manual-ID-and-update-time remount keys
remain unchanged. PdfViewer owns the focused document context and delegates
right-stick scrolling and X/Y zoom to the existing v2 input mechanisms only.
Its active-context signal disables the GameDetails panel scroller, so exactly
one scroll container responds while the PDF owns focus. D-pad, left stick, and
A continue through native focused toolbar controls. First or middle page paint,
navigation, zoom, return from a tab or modal, remount/reload, delayed loading,
and desktop/mobile rendering are human-UAT evidence, not static lifecycle
claims. ScreenshotsSubtab
delegates provider and personal/community screenshot actions to one
useScreenshotManagement instance. The composable retains separate
provider-media and personal-gallery IDs, current-resource useCan scopes,
own-user guards and danger confirmation. Provider deletion copy describes
durable exclusion from scans and manual refreshes; no separate hide or restore
action is exposed. One provider lane includes placement, deletion confirmation
and explicit refresh; manual IGDB matches retain their image inventory so this
refresh can reconcile screenshots and artwork after legacy URL fields have
been consumed. A 409 response reconciles once without replaying mutations.
Canonical getRom results commit through setCurrentRom and update only while
the route/user generation is current, preserving gallery and detail updates
without stale navigation writes. Uploads use one local in-flight batch guard
and the existing gallery upload service/progress store. Complete uploads reset
progress only after a current canonical refresh; partial/all failures retain
records and report settled counts and server detail. Obsolete completions
cannot reset progress, notify or write state. Newly observed own-gallery IDs
are exposed without changing order. Equal filenames retain the service's
existing filename-keyed progress limitation. ScreenshotManagementCard is a
presentation-only feature composite with discriminated provider, mine and
community items. Provider and personal IDs have separate key namespaces. Its
preview and footer actions are separate controls. Screenshot cards use the
same transparent bg-elevated surface as SettingsSection bodies; the sticky
upload toolbar combines a cloud/title control and secondary hint on softly
brand-tinted settings glass, with a gentle dashed border, local backdrop blur
and a restrained hover/drag tint. Opaque overlay-panel tokens are reserved for
overlays. Footer actions use visible icon-and-caption labels, violet overview
and blue background accents, and an outlined danger treatment for deletion. No
separate hide action is exposed. Footer actions retain the 44px touch-target
minimum independently of the most recent input modality, including
compatibility mouse events after touch. Community exposes preview only, and
provider placement order is displayed from one while stored zero-based
positions and ordering remain unchanged. Placement buttons retain crown and
landscape identity glyphs in both states. Selection adds a small decorative
check and stronger localized translucent accent/frame; unselected actions use
a quieter tint. Captions wrap within the shared optical sizing and spacing
family. ScreenshotsSubtab keeps a single overlay ZADropzone around the full
gallery, including its first sticky toolbar. The toolbar calls open; only the
files event enters the lifecycle upload handler. The screenshot inner scroller
owns desktop sticky top zero. On sm-and-down its local overflow becomes
visible and its dropzone uses natural height, so the existing document scroller
owns sticky below --r-nav-h. MediaTab and the default/Overview ScreenshotsTab
contracts remain unchanged. Responsive columns measure the actual gallery
width and existing wrap-grid navigation treats each visible, enabled native
button as its own spatial cell, including upload, provider refresh, previews
and footer actions. It measures responsive visual rows, keeps the existing
native keyboard handling and excludes disabled or layout-hidden controls
through the shared navigation contract. Inline actions await canonical
settlement and rendering before restoring a native button focus lost through
disabling, using the same action or a surviving local fallback. Restoration is
bound to the ROM generation and authenticated identity, yields to subsequent
pointer/focus interaction, and leaves confirmation dialogs in control while
open. Each source retains its loaded order and exact URL sequence in
ZACarousel; source-keyed selection survives canonical replacements and closes
if the active item disappears. Closing restores the invoking preview or a
surviving toolbar control. Before uploads the subtab captures the visible card
key and viewport offset in the actual scroll owner; after confirmed new IDs
and current settlement/render it compensates only measured displacement,
abandoning restoration after user scroll, entity-generation or scroll-owner
changes. New confirmed personal IDs are marked without taking focus.
DOM/lightbox state remains in the subtab; ArtworkSubtab displays scraped/owned
art; SoundtrackPanel initializes its local playlist before any computed
playback state reads it, then plays selected local soundtrack files through the
existing authorized ROM-file content route after its canonical selection
refresh has rendered. The same scanned top-level soundtrack directory remains
a manifest-backed extra component, so local playback never replaces the normal
per-file game-download flow. SaveDataTab uploads, lists, deletes, downloads,
and changes visibility for saves and states through save.ts and state.ts.
DownloadSelectionDialog shows selected safe relative paths and their selected
size without relabeling a partial selection as complete. It creates the
bounded manifest only from opaque selected IDs. In standard mode,
useBrowserDownloadQueue hands every immutable `archive_member` or
`original_companion` entry to the browser separately through its authorized,
version-bound original-file URL. It never packages members into an attachment
or exposes raw transfer parts or reconstruction instructions. A browser cannot
guarantee that a source-relative subdirectory is recreated at the destination.
attachment. Browser completion and checksum verification remain unobservable.
Enhanced mode keeps the File System Access capability check, per-member
transfer sessions, destination-preserving writes, progress, cancellation,
retry and resume behavior. A backend-approved `ready` known-size file or
folder source creates one opaque, server-resolved manifest for the bounded
whole-source action. A `preparable` source follows that same action, but only
the authorized manifest POST may prepare its verified inventory; the browser
never receives or infers source paths, members, hashes, size eligibility, or a
preparatory manifest. Existing PC and PS3 single-file delivery remains
unchanged. Unsupported enhanced-mode browsers fall back to the standard
attachment flow. Sources below the server-owned eligibility boundary or
without complete size evidence remain on their established ordinary download
path. Metadata lookup and local-media review remain in their dedicated
metadata and media panels, not in Game Download. downloadHash.worker.ts keeps
hashing off the main thread.

`AppLayout` hydrates the durable download-order store once for the signed-in
user. `DownloadOverview` is the single projection for both `/downloads` and
game details, while `useBrowserDownloadQueue` claims and hands off one selected
original file at a time. It composes the queue from `ZACard`, `ZACollapsible`,
`ZAList`, `ZAListItem`, `ZATag`, `ZAAvatar`, `ZAIcon`, and `ZABtn`: its bounded
game cards use the persisted platform display name and initials only when no
existing cover is part of the order contract. The projection distinguishes a browser handoff, a
server-observed send, stale state and failure from local completion. It never
turns repeated server attempts into local byte progress, verified storage or a
browser-controllable pause/cancel operation. A retry is always scoped to the
affected original file. Persisted enhanced records remain compatibility-only;
they are shown as requiring their former capability rather than offered as a
standard alternative.

Standard folder-download attachments are streamed ZIP64 files. They preserve the
persisted manifest's relative paths, including a single selected folder member,
and must be unpacked after browser download. The server representation supports
known-length conditional range requests and resume; this does not promise
direct-folder output in standard mode. Enhanced mode remains the separately
capability-detected File System Access route. Browser completion and checksum
confirmation remain explicitly unobservable.

`useOwnedMediaRefresh` owns settlement of the existing `romApi.refreshOwnedMedia`
request and provider-media 409 canonical recovery for one ROM. `MatchRomDialog`
and `RefreshMetadataDialog` retain their distinct feedback, dialog lifecycle and
retry state. A single-ROM refresh awaits settlement before showing success and
closing. On a retryable 409 it reloads and replaces the canonical ROM before
clearing its in-flight guard, then shows the server detail through the shared
snackbar. This preserves the optimistic version after snapshot persistence, so
the administrator can retry the same request. UAT verifies a same-ID refresh, a new provider item,
a deleted provider URL alias, manual-media preservation, retry after failure,
and visible partial or error feedback.

Visual uploads classify the middleware's pre-body 413 and the endpoint's
post-multipart 413 as the same `media_too_large` response and show the localized
10 MiB limit; invalid content, storage errors, and actual 409 catalog conflicts
remain distinct. Successful explicit media refreshes install their returned
canonical ROM in the ROM store, the displayed detail and the dialog payload before success feedback
or close. Provider-media refreshes summarize the server's URL-free outcome counts for added, present, suppressed, duplicate, missing association, and provider failure. The same summary is reconstructed from persisted scan counters after a single-ROM media-only operation. Metadata-only operations remain separate and do not publish provider media. A changed manual match that persists metadata but receives the owned
media publication 409 reloads that same canonical ROM before retry, retains its
selected candidate, and reports the server detail as a partial result rather
than full success.

`MatchRomDialog` exposes SteamGridDB as an availability-aware provider filter.
Its results are explicit native provider candidates, not automatic associations:
choosing a SteamGridDB source updates only that provider ID and keeps the
existing name, metadata, selected media, and other provider links intact.
Both grid and list detail layouts expose a SteamGridDB candidate's native ID
and canonical provider-game URL. The provider does not supply platform, release
year, or edition metadata through this search contract, so the dialog does not
invent those distinctions.

The dialog retains usable manual-match results when one provider fails and
shows the affected provider as a warning above the grid or list. This is
distinct from the empty-result state. `matchSearchResults` keeps localized
ScreenScraper and Steam descriptions as a presentation concern, while native
provider IDs and cover selection remain unchanged.

Catalog matches separate the confirmed game identity from provider-ID and cover
choices. Grid and list details show every platform-filtered provider ID on the
candidate, preselect learned exact or suggestion candidates, and leave `open`
candidates unchecked for operator review. Cover selection is independent. An
unchecked candidate keeps an existing provider link, while a checked candidate
replaces only that provider link. SteamGridDB remains cover-only.

A manual-match retry after a server-confirmed scan replacement rebuilds its
payload from the freshly fetched canonical ROM. It replays only the explicit
candidate and cover selected in the dialog, preventing pre-scan metadata from
overwriting fields produced by the completed scan.

`coverPlaceholderArt` in `v2/utils/covers.ts` is the single fallback resolver
for absent artwork. It produces a static, name-stable data URI from the ZA blue
glass token exports, keeps a calm central title zone, and retains separate grid
and question-mark marks for identified-without-cover and unmatched ROMs. Cover
consumers call it only after real selected, provider, or uploaded artwork is
absent, so the generated fallback never impersonates a real cover.

---

### PC save folder backups

SaveDataTab's PC-only SaveBackupsPanel manages owner-scoped ZIP archives through
saveBackup.ts. Its one large launcher opens SaveBackupDialog for click, individual
file drops, and folder drops. SaveBackupDialog preserves browser-provided relative
paths, accepts individual files or folder selection, and captures a manually entered
Windows restore path, prefilled only from the most recent saved backup. SaveRestoreDialog
explains manual restoration, copies or edits that path, and downloads the archive.
The shared isPcPlatform resolver limits this workflow to Saves. PC games therefore do
not expose emulator-state navigation or upload controls, while console and emulator
games retain their existing Saves and States subtabs.

## 10. Console Mode

The old console application is not mounted as a separate runtime. /console URLs redirect to v2 home, platform, collection, ROM, or emulator destinations and routeInventory.ts records those redirects. Controller interaction remains part of v2 through useGamepad, useInputModality, useGlobalHotkeys, focus restoration, grid navigation, right-stick scrolling, and /controller-debug.

---

## 11. Emulation Integration

/rom/:rom/ejs, /rom/:rom/ruffle, and /rom/:rom/stream lazy-load the v2 player views. They use ROM data, v2/utils/emulatorjs.ts, play-session and streaming services, and save/state dialogs. services/api/streaming.ts handles capabilities, claim/release, save-and-exit, volume, mute, save-state, and load-state. Ruffle declarations are in frontend/src/types/ruffle.d.ts.

---

## 12. Theming & Styling

frontend/src/styles/themes.ts defines Vuetify dark, light, and auto themes. useThemeMode combines settings.theme with prefers-color-scheme. `frontend/src/v2/tokens/index.ts` is the v2 public token entry point, while its cohesive color palette groups live in `frontend/src/v2/tokens/colors.ts`; generated CSS is `frontend/src/v2/styles/tokens.css`. v2 uses CSS custom properties for colors, statuses, surfaces, borders, spacing, radii, typography, focus, overlays, and responsive dimensions. The shared blue-glass vocabulary, including glass tint/shadow and auth glass variants, is defined there for both themes; components consume semantic variables instead of local color literals.

useBreakpoint mirrors values to html[data-bp]. AppLayout reserves top and mobile bottom navigation safe-area space; AuthLayout bounds auth cards on phones; SettingsLayout removes its sidebar on small screens and supports fill mode for logs. Input modality distinguishes keyboard, pointer, touch, and gamepad. Reduced motion is mirrored as r-v2-reduced-motion. BackgroundArt uses two layers and a dwell before cross-fading.

---

## 13. Internationalization (i18n)

frontend/src/locales/index.ts creates a non-legacy vue-i18n instance with en_US locale and fallback. JSON is dynamically discovered and grouped by namespace. The current locale directories are en_US, en_GB, fr_FR, de_DE, bg_BG, cs_CZ, hu_HU, it_IT, ja_JP, ko_KR, pl_PL, pt_BR, ro_RO, ru_RU, es_ES, tr_TR, zh_CN, and zh_TW. English, German, and French are first-class locales.

Namespaces include activity, collection, common, emptyStates, gallery, home, login, logs, patcher, platform, play, rom, scan, settings, setup, and storage. language.ts matches browser locales exactly, then by language prefix, otherwise en_US. LocalizedDescriptionEditor.vue normalizes locale identifiers, selects the active locale, resolves manual/provider/fallback text, and saves a ROM or PC component description with expected_version. localeParity.test.ts checks storage.administration in every locale; the Python scripts check locale parity and sorted keys.

Administrative language selection uses `useSystemLanguage` to synchronize the existing shared scan-language priority through the v2 config adapter, with permission and compare-and-set checks. Personal-only users change their own interface preference. `useMetadataMatchLanguage` captures language and candidate ownership for search and confirmation; the server remains authoritative for provider text.

`useDescriptionEditor` owns an exact entity/locale draft and its expected version. Display fallback never becomes a manual draft. Dirty drafts survive provider refresh and failed saves; locale switching is guarded while dirty or saving. Cancel restores the draft baseline without saving; the dialog currently stays open and can be closed using its X button. This is an accepted live-UAT limitation, not a completed close-on-cancel behavior.

---

## 14. Real-Time Communication

services/socket.ts creates a Socket.IO client at /ws/socket.io/ with websocket and polling transports. useSocketEvent and feature installers consume it. useScanLifecycle updates scanning state for scan start/progress/completion/failure. Task and activity views consume live job/session state. Permission hydration can refresh on permissions:changed. REST and heartbeat remain the primary reachability/session signal. AppLayout installs scan lifecycle globally so the navigation indicator and Scan view share one store.

---

## 15. Caching Strategy

Pinia retains active user, platform, collection, ROM, scan, task, permission, and streaming state. services/cache/index.ts wraps the browser Cache API and services/cache/api.ts provides the compatibility helper. usePlatformIconCache prefetches platform icons. useBrowserDownloadQueue retains browser queue/verification state; downloadHash.worker.ts avoids main-thread hashing. localStorage persists theme, gallery mode, box-art style, scan providers, hash switches, and metadata locale. main.ts handles stale Vite chunks with one guarded reload. Views refresh ROM or transfer/session lists explicitly after mutations.

`useSimilarGameLibraryResolution` keeps a focused in-memory cache only for
successful local and confirmed-absent IGDB lookups, scoped to the active
account. Concurrent IDs share one in-flight request, which prevents duplicate
metadata-provider calls within a displayed Similar-games list. Lookup failures
are not cached as absence, preserving error/retry semantics. Every refresh
captures the current game, account, preference, and preference-readiness
generation; a response whose capture is stale is discarded before reactive
state changes. This protects route, account, and setting changes from
overwriting the current view or leaking an external card into the disabled
view.

---

## 16. Utilities & Composables

Product display identity and repository links belong to the dependency-free
`src/v2/config/project.ts` module. Router default/error titles and
`usePageTitle` fallbacks consume its product name; meaningful route and game
titles remain unchanged. Reactive detail titles update as fetched data or route
parameters change, and teardown never restores an obsolete title. Keep stores,
router, API clients and application initialization out of this config so build
tooling and browser startup can safely share it.

The domain shared composite `components/shared/ProjectBrand.vue` presents the
transparent artwork through auth and about variants. Small WebP derivatives
retain actual alpha in the exterior and internal dark negative spaces. The
transparent masters are overlay-transparent.png and mark-transparent.png.
The emblem is the single ZA monogram shaped as a gamepad, with its D-pad
and face buttons; it has no rear server or stacked-frame motif.
Navigation pairs a 128 by 88 px emblem with native 22 px theme-colored
ZockArchive text in a 104 px navigation bar. Extra-small screens and medium
desktops keep only the emblem. It never places a complete logo beside another copy of its
emblem. AuthCard owns the shared login/register/reset/setup
frame; the labelled Home link hides redundant brand artwork from assistive
technology. The pairing QR remains unmodified, with
product identity outside its encoded area.
VersionTag, AboutDialog and NewVersionBanner share `projectReleaseTagUrl`.
Only semver-valid running builds query the canonical latest-release API;
development and other non-semver builds deliberately make no release lookup.
A valid build treats a 404 as the normal not-yet-published state, staying
hidden without a console error while other failures remain observable. It
preserves its age and dismissal rules.
About links current documentation to repository docs and labels the retained
RomM community link as upstream.

Localized product copy uses invariant ZockArchive spelling in the existing locale
values, including the retained `about-romm` and `upload-to-romm` keys. The
`config/project-locales.test.ts` contract covers all eighteen locales against a
tracked pre-rebranding normalized-value digest fixture. It protects every key,
placeholder, plural branch, HTML fragment and non-brand wording; intentional
future translation edits must explicitly update the affected baseline digest.
Collection deletion uses its existing translation directly. Static scan and
platform/storage confirmation fallbacks consume PROJECT_NAME and preserve the
distinction between catalog or mapping removal and deleting original files.

The application bootstrap filename remains `src/PGDP.vue` for compatibility.
Approved public artwork is stored in `public/assets/zockarchive/`; `index.html`
owns the approved 16px/32px PNG favicon and Apple-touch declarations, while
`public/favicon.ico` packages those same approved favicon sizes for default
browser requests. `site.webmanifest` is the sole install-manifest owner: it
declares only the approved `android-chrome-192x192.png` and
`android-chrome-512x512.png` assets with the token-derived `#123c78` theme and
`#f3f7fd` background colors. VitePWA generates the service worker but has its
manifest generation disabled, so it cannot inject a competing manifest link.
`AppShell/BackgroundArt.vue` owns selected-cover cross-fades and applies the
shared `r-v2-za-glass-background` fallback when no cover is selected. The
layout preloads and decodes an incoming image in the inactive A/B layer before
starting its 1.8-second opacity transition, so an unavailable target cannot
replace the current artwork with a flash. Game
Details gives both shared layers a lower rendering area anchored to the shared
detail grid, after the Hero stage when one is renderable. The background
boundary is measured from that grid rather than from a viewport-sized Hero or a
negative overlap. `GameHeroHead` owns the measured Hero stage and header
composition, while `GameDetails` owns the common cover/support and tab/panel
grid. The sharp renderer and blurred continuation are non-interactive, so they
cannot reserve extra layout space or intercept actions. Selected page art begins
below the stage and is subdued there; no selected game art competes with the
Hero above the boundary.

On desktop the cover keeps its shared 270px token width and projects over the
lower Hero edge without crossing the tab row or panel. The header keeps title,
metadata, logo, and primary actions in the local contrast field, while
previous/next navigation is aligned with the right-column tabs. On mobile the
stage, cover, header, support information, tabs, and panel stack in document
flow without clipping. The mobile Status action retains the existing sheet-based
access to completion, rating, and difficulty: activate Status (not More) to
expose its `GameMetricsSections` after the status controls. No-Hero details use
the same grid and background boundary without a rectangular or full-width dark
header band. The selected desktop game logo can occupy up to 2.7 times the
`4xl` token height (about 35 percent above its earlier limit), while `contain`
and the header-column width preserve its aspect ratio; mobile deliberately keeps
the earlier two-token limit.
All other routes and no-Hero details retain the default fallback lifecycle. In
the dark theme it
marks image-bearing layers and their overlay separately, so game art keeps more
detail while ZA glass, login, device-pair and empty-route
fallback layers retain their established treatment throughout a cross-fade.
The `Marke/ZA-Hintergrund/Spielbilder` Storybook group compares distinct bright
and dark sample art, the fallback-only state, and an interactive game-art to
ZA-glass transition.
The same token-driven CSS background is used by login and device-pair shells.
It replaces the inherited RomM SVG backgrounds with Glasreflexion B: cyan and
sparingly light-cyan bands from the approved ZA logo palette move with
composited opacity and transforms over nine and eleven seconds. The
`r-v2-reduced-motion` setting freezes those bands without removing the static
background. The background intentionally ignores `prefers-reduced-motion` to
retain the historic ZA animation behavior. `BrandBackgroundVariant.vue` provides
the one matching Storybook review story, `Marke/ZA-Hintergrund/Glasreflexion B`,
with German preview-only controls for `ZA-Reduzierte Bewegung` and
`Animationsgeschwindigkeit` from 0,5× through 2×. Those controls do not alter
runtime settings. The retired `auth_background.svg` and Gecko static SVG have
no remaining runtime owner and are removed.

Authentication, setup and pairing cards consume the shared `auth-glass` token
family. It provides a light translucent blue-glass surface with dark readable
text in light theme, and a blue-black glass surface with light readable text in
dark theme. AuthLayout raises placeholder contrast to the secondary-text token;
the existing field focus and semantic error/warning owners remain unchanged.
Provider artwork and license attribution retain their upstream identity.

Important v2 composables include useCan, useLibraryOperation, useProviderResolution, useManualDescription, useGameDetailsMedia, useBackgroundArt, useBackgroundAudio, useCoverArt, useWebpSupport, useBreakpoint, useResponsiveColumns, useInputModality, useGamepad, useGridNav, useRightStickScroll, useGallerySelectionInput, useGlobalHotkeys, useThemeMode, useReducedMotion, useCrtMode, useFullscreenPref, useGalleryFilterUrl, useGalleryViewModeUrl, useTileSearchUrl, useGalleryProvenance, usePageTitle, useServerConnection, useSnackbar, useConfirm, useSocketEvent, useScanLifecycle, useBrowserDownloadQueue, and usePlaySession. v2/utils covers route-query validation, artwork, collection covers, player helpers, ROM verification/status, download manifest paths, provider labels, CSS checks, and input helpers. frontend/src/utils contains form-data, task, cover, and IndexedDB helpers.

---

## 17. Build & Tooling

Run commands from frontend:

| Command                    | Purpose                                                                                                                                                                         |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| npm run dev                | Vite dev server, normally port 3000                                                                                                                                             |
| npm run build              | Build tokens and production bundle                                                                                                                                              |
| npm run preview            | Serve the production build                                                                                                                                                      |
| npm run build:tokens       | Generate v2 token CSS                                                                                                                                                           |
| npm run typecheck          | vue-tsc without emit                                                                                                                                                            |
| npm run v2:maintainability | v2 maintainability check                                                                                                                                                        |
| npm run generate           | Generate OpenAPI models                                                                                                                                                         |
| npm run test               | Vitest once                                                                                                                                                                     |
| npm run test:watch         | Vitest watch mode                                                                                                                                                               |
| npm run test:ui            | Vitest UI                                                                                                                                                                       |
| npm run storybook          | Storybook on port 6006                                                                                                                                                          |
| npm run storybook:build    | Build Storybook. Standard: `docker exec pgdp-dev sh -c 'cd /app/frontend && npx storybook build -o /tmp/storybook-static'`, which keeps root-owned host dependencies untouched. |
| npm run storybook:test     | Storybook play tests                                                                                                                                                            |
| npm run test:e2e           | Playwright tests                                                                                                                                                                |
| npm run test:e2e:ui        | Playwright UI mode                                                                                                                                                              |

Before JavaScript starts, `index.html` renders centered ZockArchive text and
the initial title. It links exactly one manifest, `public/site.webmanifest`.
`node --import tsx scripts/check-project-manifests.ts <output-directory>` checks
the emitted HTML link, absence of a VitePWA-generated competing manifest,
product identity, approved Android icon list and token-derived colors. Start
URLs, scope, display and service-worker/cache identity are preserved.

package.json declares Node 24, npm >=11.10, and npm@11.13.0. vite.config.js defines @ and @v2, Vue/Vuetify/Tailwind/VitePWA/mkcert plugins, browser-derived CSS targets, PWA support, and proxies for /api, /ws, /netplay, and /openapi.json. DEV_PORT defaults to 5000; HTTP dev uses 3000 and DEV_HTTPS uses 8443. ROM resources are ignored by the watcher.

vitest.config.ts uses happy-dom, globals, vitest.setup.ts, Vuetify inlining, and src/test globs. Tests are colocated with v2 features; Storybook composes every lib story and runs its play/a11y coverage. The Storybook catalog check validates the German taxonomy, inventory-derived composition declarations, and generated docs targets after a Storybook build. Playwright is separate. Repository checks also use trunk fmt and trunk check.

---

## 18. Type System

@ aliases frontend/src and @v2 aliases frontend/src/v2. frontend/src/**generated** is produced from the backend OpenAPI schema. Services use generated types such as DetailedRomSchema, PcComponentSchema, StorageRootSchema, PermissionGroupSchema, SaveSchema, and StateSchema. Custom types are in types/emitter.d.ts, main.d.ts, rom.d.ts, user.d.ts, and ruffle.d.ts. v2/data/contracts.ts defines operation/repository contracts; MatchRom/types.ts and ControllerDebug/types.ts define feature contracts.

---

## Appendix: Key Design Patterns

1. Lazy route imports isolate auth, gallery, detail, settings, and player chunks.
2. Layout-owned chrome keeps navigation, dialogs, background art, audio, permissions, input, and scan lifecycle consistent.
3. Store hydration plus explicit refetch supports direct navigation and mutation refreshes.
4. URL-persisted tabs and filters make detail, media, save/state, settings, and gallery state deep-linkable.
5. Route and component checks supplement backend authorization.
6. Operation requests carry scope, providers, locales, provenance, retry/resume, and file-mutation capabilities.
7. Media UI distinguishes local files, provider media, owned media, community assets, and private assets.
8. Tokens, breakpoints, reduced-motion classes, input modality, and safe-area spacing define responsive v2 presentation.

### Owned product identity browser validation

The rebranding browser gate composes the existing disposable setup, scan and login fixtures with the real API and worker. It checks branded auth/navigation/about surfaces in both themes across every responsive boundary, plus actual invitation registration and protected mapped-file bytes. The shared static-preview helper and existing project-brand suite separately cover synthetic gamepad activation, semantic brand text and source/release links on built output. Synthetic input does not prove physical controller acceptance. The populated production proof separately checks the actual local EmulatorJS loader and runtime against an owned generated cartridge.

### Original cover removal and animated uploads

### Download-order lifecycle

`AppLayout` owns one authenticated download-order lifecycle. It hydrates the
Pinia store once per user, clears it on logout and resynchronizes canonical
server orders after reconnect. Game detail and `/downloads` only project that
store, so navigation never creates a second controller or start claim. The
shared projection shows file status once, rather than repeating a single
file's native handoff on its enclosing order. An inactive entry can be
dismissed through the same store from either projection; it resynchronizes the
user-scoped server list and never attempts to affect a browser download.

The UI separates server observation and browser handoff from local browser
facts. Native downloads end at an honest handoff boundary, so reloads do not
leave a zero-byte entry falsely shown as actively downloading. The order claim
is closed as retryable with the browser outcome explicitly unknown. Existing
enhanced records remain visible for compatibility but receive no new controls
or workflow. The wrapper does not change the browser's native-download
persistence boundary.

The shared `PcCoverMediaTab` offers deletion for retained parent-ROM source
covers as well as owned candidates. Original-source removal uses the versioned
`media/cover/original` endpoint, requests confirmation, and reloads the owner
catalog. Candidate deletion keeps its existing owner-scoped endpoint. The
cover file picker explicitly accepts `.apng` alongside GIF, PNG, JPEG and WebP;
server-side content validation remains authoritative. Animated uploads retain
original bytes, and the detail hero resolves the selected candidate content URL
rather than displaying a static preview derivative.

### Intelligence review

The Intelligence Center route is defined in `v2/router/intelligenceRoute.ts`;
its view is resolved through the shared V2 route component registry.

The V2 Intelligence Center uses the existing settings navigation and ZA
primitives. The queue keeps search, platform, date, model, status and problem
group filters on the server; pages contain at most 50 or 100 cases. The browser
holds only the current page and a server-owned selection reference. A separate
bounded preview precedes confirmation, and the result distinguishes reservations
from conflicts. Opening the existing manual-match dialog and retracting an
existing local learning link retain their established permission and mutation
contracts. Case details distinguish active local evidence, unavailable evidence,
compacted diagnostic history and daily scan-evaluation counts. The list/detail
layout collapses on narrow screens. Scan history, quality and model management
remain later-stage navigation placeholders; no illustrative metrics are live.

The library scan folder panel browses the selected platform mapping in bounded pages. The selected relative scope binds the inventory preview and scan; changing platform or scope clears the preview, and changing platform also clears stale-inventory state. A failed folder listing blocks inventory until it is retried. The storage browser remains read-only.

# Reader and cache inventory

Execution reconciliation: see `95-READER-HANDOFF.md` and WAVE-2 through
WAVE-8-CHECKS for actual bounded observations and open limits. The tables below
retain the original inventory language; their "not run" statements describe the
initial planning stand, not the later wave results. Music track and facet
predicate coverage was corrected and rechecked in Quick `270101-opu`.

Inventory at the current Phase 95 planning stand. This is a source inspection,
not runtime evidence or an exhaustive audit. Both coverage guards remain closed.
The initial activity, streaming and netplay findings triggered the Plan 01
revision gate. Revised plans assign streaming to 05, netplay to 06 and activity
to 07, subject to the independent plan review. The rows below remain untested
until their assigned plans perform the stated isolated observations.

## Additional public and cached readers

| Entry point and storage | Current boundary | Required isolated observation / owner |
| --- | --- | --- |
| `endpoints/activity.py:get_all_activity` and `get_rom_activity` call `ActivityHandler.get_all_active` / `get_active_for_rom`, then `_visible_activity`. `activity:user:{user_id}:{device_id}` holds ROM ID, name and cover for 90 seconds; `activity:rom:{rom_id}` indexes members for 120 seconds. `device_heartbeat` and `endpoints/sockets/activity.py` write and broadcast activity. | `_visible_activity` only checks a caller's hidden platform/ROM lists, and bypasses even that for admins or empty lists. It never checks `public_catalog_predicate` against cached ROM IDs. A cache entry existing before a future restriction can therefore be returned unchanged. Heartbeat's `get_rom` checks current visibility only at creation/refresh, not when an older cache entry is read. Socket `activity:update` emits the serialized entry. Normal production predicate is currently true; this finding does not claim a present production suppression leak. | Add reviewed ownership for REST, socket and cache consumption. With invented entries for ROM 11 and 12, warm before a restricted predicate excludes 12; authorized admin and non-admin REST reads must omit 12, preserve 11 and existing personal permissions; inspect socket delivery and already-issued events separately. Physical recovery must retain both ROMs. A policy decision may be needed for already-delivered events; no activation until covered. Not run. |
| `endpoints/streaming.py:claim_session`, `list_sessions`, `_get_session`, `_resolve_owned_session`, `release_session`; `romm:streaming:session:{container-key}`. | The six-hour Redis entry contains `rom_id`, `rom_name`, owner and claim time, with TTL refreshed by control operations. Initial claim uses `get_rom` and `assert_rom_visible`. On a later conflicting claim, HTTP 409 returns the cached `rom_name` and time to the claimant without checking the old ROM; admin-only `list_sessions` also returns the cached name. `_resolve_owned_session` checks ownership but does not recheck catalog visibility, and backs volume, mute, save-state, load-state and save-and-exit. `release_session` checks ownership separately. A drain marker deliberately lacks ROM identity. | Relevant ROM-derived cache, not covered by plans 02–06. Review owner and intended treatment of pre-existing sessions on a visibility transition, including safe release/drain semantics and whether control operations must stop. Isolated fake Redis, no broker: warm ROM 12, inject restriction, exercise conflict response, admin list, owner/other-user operations and ROM-less drain marker; ensure ROM 11 and current unrestricted behavior remain intact. Not run. |
| `frontend/src/v2/views/Player/EmulatorJSPlayer.vue` sets `EJS_gameID = romRef.value.id` and calls `/api/netplay/list?game_id=...`; `endpoints/netplay.py:get_rooms` reads `handler/netplay_handler.py:get_all`, Redis hash `netplay:rooms`. Socket `open_room` accepts `extra.game_id` and writes that hash; `join_room` retrieves the room by session ID. | The v2 list caller explicitly passes the ROM ID, so existing matching rooms are relevant to catalog visibility. `get_rooms` requires `ASSETS_READ`, matches `str(room.game_id)` to requested game ID and returns room/player metadata without a ROM lookup. Socket room `game_id` is client-supplied with `default` fallback, so it is not intrinsically a validated ROM identity; do not assume every stored value resolves to a ROM. Socket join by session ID checks password/capacity, not ROM visibility. The repository frontend does not establish how the bundled emulator constructs the socket `open-room` payload; this remains unverified. | Assign public list and socket lifecycle ownership before activation. With fake Redis room for ID 12, restricted list must not expose its room; normal ID 11 and permitted existing behavior must remain. Exercise direct socket join to a pre-existing room and malformed/default IDs with substituted socket/server state, no network or emulator. Establish whether and how trusted binding is required before changing socket behavior. Not run. |

## Planned reader families and evidence still required

Each row is a trace lead, not a finding that the listed implementation is wrong.
Actual isolated calls and permission/serialization checks remain open.

| Public entry or underlying reader | Existing ownership | Required synthetic case |
| --- | --- | --- |
| `endpoints/roms/listing.py:get_roms` to `roms_query_filters.get_roms_query`, `roms_query_results.get_roms_scalar`, `get_rom_count`, `with_char_index`, `get_rom_id_index`; `roms_core.get_rom`, `get_rom_simple`, `get_roms_by_ids` | 02 | IDs 11/12 unrestricted versus 11 under injected restriction; detail, search, count, index; physical readers return both. |
| `collections_handler.with_roms`, `get_collection`, `get_collections`, `get_virtual_collection_rom_ids`; `endpoints/collections.py`; `stats_handler.get_roms_count`, `get_total_filesize` | 03 | `with_roms` filters membership and refreshes previously loaded relationships under restricted policy; virtual IDs filter existing owners but retain missing owners. Endpoints retain ownership/public checks and caller-hidden filtering. Counts use the public predicate; size uses related-owner visibility. Synthetic SQLite evidence in WAVE-3-CHECKS.md covers 11/12, 2/30 versus 1/10, empty and virtual collections, missing owner, physical reads and private collection. Auth middleware, supported dialects and other stats methods remain open. |
| `auth/dependencies.py:assert_rom_visible`; `saves_read.get_saves`, `get_save`, `get_saves_summary`; `states.get_states`, `get_state`; `sync.negotiate_sync` | 04 | Owned assets for 11/12, denied other user, and permitted ROM-less assets. Compare restriction and normal visibility. Identifiers/download routes require explicit tracing. |
| `download_manifest_access_handler.get_manifest`, `get_transfer_manifest_member`; `download_manifest_access.transfer_manifest_member`, `transfer_manifest_plan_entry`; `download_transfers.list_download_transfers`, `get_download_transfer`; `roms/media.get_media`, `get_media_content` | 05 | Existing manifests/transfers and isolated dummy media for 11/12, deny 12 after policy injection and retain authorization. Orders and existing tokens require independent tracing. |
| `za_roms_loading.with_details`, `with_simple_details`; `play_sessions_handler.get_sessions`, `get_total_play_time` and public play-history caller | 06 | Sessions for 11/12, durations 7/13, unrestricted 20 versus restricted 7; verify missing-ROM history. |
| `roms_query_results.get_roms_by_fs_name`, `get_roms_by_filesystem_identity`, `get_physical_roms_scalar`; `scan_folder_conflicts.inspect_folder_conflicts`, `scan_platform_identification`, `scan_platform_counts`, `scan_folder_retry_resume`, `scan_collection_finalize` | 02 for shared query boundary; scan callers remain unchanged | Physical readers must retain 11 and 12 under injected restriction. Workers use these physical paths to match existing source identities, recover work and finalize; they are not public projections. They do not establish coverage of all scan operations. |

`endpoints/play_sessions.py:get_play_sessions` explicitly supplies `public_only=True`
to `play_sessions_handler.get_sessions` and serializes `PlaySessionSchema`.
The handler's total-time function has no production caller found by the scoped
repository search. Plan 06 still checks it as a shared aggregate boundary.
`roms/lookup.py` metadata and hash lookups call `get_rom_by_metadata_id` and
`get_rom_by_hash`, both decorated with `za_roms_loading.with_details`, owned by
06; validate actual filtered lookups with the 11/12 fixture. Normal list/search,
ID and feeds use `get_roms_scalar` or the ROM query, owned by 02.

`saves_read.get_save_identifiers` and `states.get_state_identifiers` project only
owned IDs and filter non-null owners through `is_public_catalog_rom`;
`download_save` and `download_state` additionally apply owner/public-file and
resolved ROM/platform visibility. These belong to 04's asset boundary; exercise
the actual endpoints before treating them as evidenced. `screenshots.py` direct
download first checks owner or public sharing then calls `assert_rom_visible`,
owned by 04; ROM detail's gallery is reached after public ROM loading. Existing
music paths include `music.resolve_track_ids` with `public_only=True`, and
`get_music_tracks` / `get_music_facet`; Phase 94's visibility quicks apply only
within their recorded cases and do not establish all endpoint/permission cases.
`sync.get_sync_sessions` and `get_sync_session` serialize `SyncSessionSchema`,
which has device/user, counts and free-form error message but no explicit ROM ID;
`negotiate_sync` emits per-ROM operations and belongs to 04. Whether an error
message can contain identifying data was not established and remains open.
`download_transfers.list_download_orders` applies user, hidden-platform and
catalog checks before serialization; single order uses
`download_order_serialization.load_visible_download_order` and
`assert_rom_visible`. Confirm the whole order/transfer path in Plan 05.

## Catalog derived caches

`roms_shared._filter_values_cache_version` reads `filter_values:ver`, default 0;
`_filter_values_redis_key` uses `filter_values:{schema}:{cache_key}:v{version}`;
the shared key set is `filter_values:keys:v{version}`. `with_char_index` uses
`char_index:{cache_key}:v{version}` and `get_rom_id_index` uses
`rom_id_index:{cache_key}:v{version}`. These three paths only read and populate
their cache when `public_catalog_is_unrestricted()` is true. All write through
`_store_versioned_cache`, which WATCHes the version and skips an old version or
a `WatchError`. `invalidate_filter_values_cache` increments the version and
deletes keys recorded for the old version. Invalidation callers found in
`endpoints/roms/mutations.py`, `user_mutations.py`, `catalog_removal.py`, and
`endpoints/sockets/scan_platform_execution.py`. Commit ordering, in-flight
cache population during an open transaction and rollback are not established
by this source trace; Plan 02 owns those isolated observations. Cache keys in
other domains need classification before the inventory can be closed.

## Inherited evidence and exclusions

Phase 94 `94-VERIFICATION.md` and `94-FOLLOWUP-CONTRACT.md` retain selected
visibility evidence from quicks 270101-0tv, 270101-18f and 270101-2m4, including
their synthetic policies and partial substitutions. It is not exhaustive HTTP,
cache or production schema evidence. Phase 93 supplies mapping-bound inventory,
not correction. No Phase 94 result opens either guard. Writers, inserts and
cross-database protection belong to packages 2–6 and remain outside this job.

## Open inventory work

The preceding source traces are bounded to identified paths and do not prove
that every alternate route, background job or cache has been found. Each owner
must stop for independently reviewed plan revision upon discovering another
relevant unowned path. In particular, inspect the provenance of sync error text,
all relevant cache families and dependent authorization/serialization in the
assigned plans. No synthetic runtime probe has been executed for this inventory.
# Wave 5 outcome

The assigned manifest, transfer, media and streaming readers were observed as
described in `WAVE-5-CHECKS.md`. The manifest plan-entry query now joins its
own manifest. Restricted streaming responses revalidate cached names while
preserving session controls and drain markers. Order-attempt mutation responses,
in-flight tokens and policy-transition concurrency remain activation blockers.
The earlier inventory entries below preserve the initial findings, not the
current outcome.

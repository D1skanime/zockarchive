---
quick_id: 261201-bpj
status: in_progress
---

# Repair scan-result cover rendering

## Scope

Repair the live `/scan` row so it renders the same currently approved cover
state as the library and detail surfaces. This is a presentation and projection
repair only. It must not select media, revive tombstoned media, reset
suppression, download provider content, or alter scan execution.

## Evidence and decisions

- `ScanPlatformRow.vue` only reads `path_cover_small`, therefore it ignores
  the established `url_cover` fallback.
- The scan socket serializes `SimpleRomSchema` from a current lightweight ROM
  hydration. Its cover URL must be projected from the already-selected active
  owned cover before serialization, rather than exposing an owned path.
- An active, eligible owned cover is authoritative. A stored but unselected
  owned cover is not a fallback and remains untouched. The legacy URL fallback
  remains applicable only when no selected owned cover exists.
- The existing current-ROM socket event is the bounded projection boundary;
  no per-row detail fetches or result-page N+1 queries are introduced.

## Tasks

1. Reuse the ROM media-selection contract while projecting the scan socket
   payload, so an active eligible owned cover becomes the authorized content
   endpoint URL and legacy/suppressed media cannot override it.
2. Make the scan row use the existing cover fallback semantics, including the
   provider URL fallback, while retaining its identified/unmatched placeholder
   only for genuinely missing artwork.
3. Update architecture documentation and record the quick-task outcome.
4. Run only allowed static/import checks, inspect the final diff independently,
   then commit the coherent repair.

## Acceptance criteria

- A selected active owned cover displays when legacy cover paths are empty.
- A ROM with no selected owned cover can use its existing approved `url_cover`.
- Tombstoned or operator-suppressed media is never selected or revived.
- No media mutation, provider request, scan, database reset, or browser run is
  performed by this task.

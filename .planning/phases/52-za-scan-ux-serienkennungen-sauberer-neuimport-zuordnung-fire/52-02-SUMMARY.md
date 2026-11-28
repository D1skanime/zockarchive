---
phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire
plan: 02
subsystem: metadata
tags: [ps3, sony-serials, igdb, mobygames, screenscraper]
requires: []
provides:
  - "Platform-gated PS3 Sony-serial title preparation shared by all metadata providers"
affects:
  - "52-08 architecture documentation consolidation"
tech-stack:
  added: []
  patterns:
    - "Prepare provider-only PS3 title terms without mutating filesystem identity"
key-files:
  created:
    - backend/handler/metadata/sony_serials.py
  modified:
    - backend/handler/metadata/igdb_handler.py
    - backend/handler/metadata/moby_handler.py
    - backend/handler/metadata/ss_handler.py
key-decisions:
  - "Recognize only bounded four-letter/five-digit Sony serial grammar on the PS3 provider branch."
  - "Keep existing PS1, PS2, PSP, Switch, platform predicates, game-type filtering, and fallback paths unchanged."
patterns-established:
  - "Filename-derived query preparation is provider-only; stored source names and paths remain immutable."
requirements-completed: [SERIAL-52]
duration: 8 min
completed: 2026-11-27
---

# Phase 52 Plan 02: PS3 serial-aware metadata matching Summary

**Shared, platform-gated PS3 Sony serial preparation now gives IGDB, MobyGames, and ScreenScraper the same title term without altering the filesystem source name or path.**

## Performance

- **Duration:** 8 min
- **Started:** 2026-11-27T12:37:00Z
- **Completed:** 2026-11-27T12:45:25Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- Added a narrow shared extractor for compact and hyphenated, mixed-case, four-letter/five-digit Sony serials, including immediately adjacent bracket or delimiter cleanup.
- Applied it only to PS3 search terms in IGDB, MobyGames, and ScreenScraper, before each provider's existing normalizer and unchanged platform-bound search path.
- Preserved the legacy PS1, PS2, PSP, Switch, title-number, disc, edition, and region behavior.

## Isolated Evidence

The following disposable local command used the same pure filename helper delegated by `fs_rom_handler.get_file_name_with_no_tags`, then invoked the new shared helper with each provider's existing PS3 platform ID. It made no provider request, used no library, NAS, database, or permanent stack, and did not mutate source identity.

```sh
cd backend && uv run python -c 'from models.base import compute_file_name_no_tags; import runpy; prepare = runpy.run_path("handler/metadata/sony_serials.py")["prepare_ps3_serial_title_term"]; sources = ("Uncharted 2 - Among Thieves bCeS-00509.iso", "Uncharted 2 - Among Thieves [BCES00509].iso", "Uncharted 2 - Among Thieves (BCES-00509).iso"); [print({"source": source, "tag_stripped": (term := compute_file_name_no_tags(source)), "igdb_ps3_term": prepare(term, platform_id=9, ps3_platform_id=9), "moby_ps3_term": prepare(term, platform_id=81, ps3_platform_id=81), "screenscraper_ps3_term": prepare(term, platform_id=59, ps3_platform_id=59)}) for source in sources]; print({"ps2_unchanged": prepare("Final Fantasy X SCUS-97184", platform_id=8, ps3_platform_id=9)})'
```

Sanitized result: all three PS3 paths produced `Uncharted 2 - Among Thieves`; bracketed trailing serials were already removed by the existing tag-stripper, and the compact inline serial was removed by the shared helper. The PS2 control stayed `Final Fantasy X SCUS-97184`. Static inspection confirms every prepared IGDB term still flows through its existing `normalize_search_term()` and `_search_rom()` game-type/fallback sequence, while MobyGames and ScreenScraper retain their existing normalizers and platform-bound searches.

## Task Commits

1. **Task 1: Extract a narrow platform-gated Sony serial preparation helper** - `5c254bd13` (fix)
2. **Task 2: Capture narrow serial-path evidence without altering source identity** - documented in this summary

## Files Created/Modified

- `backend/handler/metadata/sony_serials.py` - PS3-only provider search-term preparation.
- `backend/handler/metadata/igdb_handler.py` - uses the helper before the unchanged IGDB search and fallback path.
- `backend/handler/metadata/moby_handler.py` - uses the same helper on its PS3 search path.
- `backend/handler/metadata/ss_handler.py` - uses the same helper on its PS3 search path and names its PS3 platform ID.

## Decisions Made

- No PS3 serial index or provider bypass was added. The existing search, platform predicate, game-type filter, and fallback remain authoritative.
- The helper receives a platform ID and only changes recognized PS3 terms, so non-PS3 Sony names and unrelated strings stay unchanged.
- The architecture documentation handoff is explicit: Plan 52-08 must describe this shared provider-only title-preparation owner and the immutable source-name invariant.

## Verification

- `git diff --check` passed.
- `cd backend && trunk check handler/metadata/sony_serials.py handler/metadata/igdb_handler.py handler/metadata/moby_handler.py handler/metadata/ss_handler.py` passed with no new issues (two pre-existing issues reported by Trunk).
- The isolated command above passed with the documented compact, bracketed, hyphenated, mixed-case, and non-PS3 control outputs.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

Directly importing the full filesystem handler outside application startup required unavailable runtime configuration and then exposed an existing package-import cycle. The evidence therefore invoked its exact pure delegate, `compute_file_name_no_tags`, in a disposable local process. This preserved the planned isolated evidence boundary and did not require runtime, configuration, or source changes.

## Known Stubs

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 52-08 can consolidate the architecture documentation for the shared helper and immutable-name contract.
- Human UAT remains responsible for live provider candidate/ranking confirmation; no external provider calls or browser automation were authorized before acceptance.

## Self-Check: PASSED

- Found the shared helper and this summary on disk.
- Found Task 1 commit `5c254bd13` in the repository history.

---
*Phase: 52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire*
*Completed: 2026-11-27*

# Phase 77: Download preparation, file groups and queue - Context

**Gathered:** 2026-12-18
**Status:** Ready for planning
**Source:** Final human requirements, approved interactive sketch, and the 2026-12-18 code analysis.

## ki-run Job Binding

**Job ID:** `261218-2915`
**Phase directory:** `.planning/phases/77-za-downloadvorbereitung-dateigruppen-und-warteschlange`

This phase is the sole GSD discuss, plan, execute, and verify record for the
job. The machine-readable companion binding is
`.planning/ki-run/261218-2915.json`.

<domain>
## Phase Boundary

Prepare persistent, per-file source evidence and download classification during
the existing scan lifecycle. The download dialog must read those stored facts,
show only present groups, permit independent group and file selection, and add
only the selection to the existing persistent browser-download queue. The queue
is grouped by game and communicates only honest browser handoff states.

Do not create another scanner, hashing subsystem, download engine, server-side
archive builder, desktop client, installer, or product data inferred from the
sketch. Existing source-version, block-evidence, component, manifest, scanner,
and queue contracts remain authoritative.
</domain>

<decisions>
## Locked Product Decisions

- Scan and detected file changes prepare only new or changed source versions;
  unchanged large files reuse existing source evidence. Download opening and
  clicking never start a complete source-evidence pass.
- Classify from persisted components and structural manifest markers, never only
  from size, member count, or an arbitrary directory. Standalone ISO/NSP/XCI,
  archives, and small same-directory setup EXE/BIN groups remain browser-ready.
- Structure-bound main games report an honest browser limitation and recommend a
  pre-packed operator archive. Explicit individual files remain downloadable.
- Dialog groups are Main game, Updates/Patches, DLCs, Expansions, OST/Soundtrack,
  Manual, Artbook/Extras, and Unassigned. Empty groups are absent. Main-game
  content is selected by default, additions are not. No EXE/BIN selection is
  forced.
- Group headers show total count, total size, and selection count. They are
  initially collapsed. Individual names and sizes are available after expansion.
- Manual categorization persists across scans. A PDF marked manual also appears
  through the existing manual/media surface without copying or refetching it.
- The existing queue/controller remains the sole queue authority. It groups
  entries by game; additions merge without duplicate entries or overwriting old
  entries. Users can remove one entry, one game group, or clear eligible history.
  Native downloads have no fabricated progress, local completion, or checksum
  state.
</decisions>

<specifics>
## Acceptance Examples

- Cronos ROM38 exposes setup EXE and six BIN files as selectable main-game
  members, isolated OST files, and an artbook PDF.
- PS3 ROM133 detects `PS3_DISC.SFB`, `PS3_GAME/PARAM.SFO`, and `USRDIR/EBOOT.BIN`
  as a structure-bound main game while preserving explicit member downloads.
- A GameCube ISO, a Switch single file with DLC/patch/OST, a main-game archive,
  a structured PC game, all eight group kinds, independent expansions, and
  file-change cases are covered by the implementation contract.
- The approved sketch defines dialog and queue hierarchy only. It contains
  illustrative names, packages, and progress, none of which are product data.
</specifics>

<verification>
## Pre-UAT Verification Boundary

Before human UAT, run typecheck, build, lint or compilation checks only. Do not
add tests, run test suites, use browser automation, or contact external
metadata services. Root performs browser UAT on desktop, wide, tablet, and
mobile. Documentation must describe the persisted preparation and UI flow.
</verification>

---
status: human_needed
---

# Phase 57 Verification

## GSD lifecycle binding

The completed GSD lifecycle for the following existing job binding is recorded
without re-running or reclassifying historical work:

- `job_id: 261203-eb68`
- `phase_dir: .planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh`

`57-CONTEXT.md` is the discuss record, `57-01-PLAN.md` through
`57-08-PLAN.md` are the planned wave/dependency records, and the matching
per-plan `57-*-SUMMARY.md` files record execution. This verification record is
the verify step. The canonical job-to-phase mapping remains
`.planning/ki-run/261203-eb68.json`; this documentation correction does not
claim new product verification.

## Completed technical evidence

- `frontend/npm run typecheck` passed.
- Scoped `trunk check` passed for changed backend, frontend, documentation, and planning files. It reported one pre-existing issue outside this change.
- `frontend/npm run build` passed. Existing `:deep`, dependency `eval`, and chunk-size warnings remain non-blocking.
- The GameDB-PS3 release asset and GPL-3.0 text were fetched once from its public release/source URLs. No metadata provider call was made.
- No tests, browser harness, Docker, production data, or external metadata service were used before UAT.

## Verified contracts

- PS3 folder scans read at most 64 KiB of `PS3_GAME/PARAM.SFO` through the current mapping-scoped read capability. A recognized SFO Title-ID is used for one exact ScreenScraper request; an SFO/path disagreement becomes a scan warning and does not silently select either release.
- GameDB-PS3 is a local, attributable title fallback after an exact request misses. It has no provider adapter, artwork path, background update, or catalog merge authority.
- The shared download capability retains its existing central `size >= 4 GB OR member count > 20` predicate and existing manifest/ZIP flow.
- Dreamcast flat archives group only a same-extension, consecutive Disc 1..N set with the same complete base text. Tracks remain physical files. Existing separate historic records are retained as missing rather than destructively merged.
- When an existing Disc-1 catalog ROM gains a proven complete Dreamcast disc
  set, the grouping marker makes the ordinary scan rebuild its combined
  `RomFile` inventory. The canonical Disc-1 row remains the only active
  catalog game, with each source archive individually selectable/downloadable;
  an older Disc-2 row is marked missing by normal inventory accounting and is
  neither merged nor reported as a resolved active duplicate.
- A single physical file has one actionable Files-tab row and no duplicate summary or root-only navigation. Multi-file groups retain their aggregate summary and individual member rows.

## Human UAT

### Neu/geändert

1. Scan a PS3 folder containing valid `PS3_GAME/PARAM.SFO` with `BCES01693`. Confirm the exact result is regional, its existing media imports normally, and a filename disagreement appears as a conflict rather than changing it.
2. Scan `Resident Evil - Code - Veronica (Germany) (Disc 1) (Track 1).zip` together with `Resident Evil - Code - Veronica (Germany) (Disc 2).zip`. Also repeat from a pre-existing Disc-1-only catalog row. Confirm one active game presents both downloadable archive members and a rescan does not create another active entry. An older Disc-2-only catalog row must remain visibly missing/historical, not be described as a solved duplicate.
3. Open a single-ZIP Files tab. Confirm the ZIP remains selectable and downloadable but filename, size, and checksums are not repeated above it. Confirm a multi-file game still has its aggregate summary and that useful root navigation says `Hauptordner`.
4. Check an eligible non-PC inventory with 21 files below 4 GB opens the existing Game Download dialog, while 20 does not. Confirm the standard action hands the browser one ZIP with total size/count and does not claim browser completion.

### Nur umgestellt, muss aussehen wie vorher

1. Existing PS3 filename-only lookup, unknown/invalid ID fallback, manual matching, user-confirmed metadata, and intentionally separate regional editions, desktop and mobile.
2. Existing PC, single-file, selected-member, enhanced folder, and ordinary small-ROM downloads, desktop and mobile.
3. Dreamcast single-disc files, incomplete/nonconsecutive disc sets, different regions, revisions, extensions, and existing historical duplicate rows.

## Known pre-UAT evidence gaps

- Tests and Storybook coverage are deferred by the project rule until explicit post-UAT instruction.
- Browser behavior, provider response variants, rate-limit/offline handling, manual conflict presentation, real-library rename/reassociation, and the persisted Dreamcast Disc-1-to-combined-inventory transition require human UAT. No global provider-coverage claim is made from the local index.

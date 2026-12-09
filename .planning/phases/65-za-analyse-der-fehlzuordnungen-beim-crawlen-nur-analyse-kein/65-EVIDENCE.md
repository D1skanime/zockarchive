# Phase 65: Evidence ledger

**Collected:** 2026-12-09
**Boundary:** source-tree inspection and read-only SQL against the running permanent
`pgdp` development database. No provider request, test, browser, scan, database
write, or product-code change was performed.

## Reproducibility and data limits

The database schema was read via `information_schema`; all data measurements used
`SELECT` statements. Queries used the database container's existing local client
configuration without revealing a connection string, account, password, or any
environment value. The relevant tables are `roms`, `platforms`,
`scan_metadata_retries`, and `scan_operation_items`.

The permanent stack is a small development fixture, not a labelled truth set:

- `roms`: 48 records, 7 with none of the persisted primary provider IDs.
- `scan_metadata_retries` records provider outcomes but not candidate lists,
  scores, losing candidates, or human selection attribution.
- `scan_operation_items` has 102,647 skipped rows, plus completed rows, but its
  rows are operation events rather than a durable per-ROM decision log.
- The database has no actor, chosen-candidate, score, source-query, or
  `manual_match` column for a provider-ID change. `roms.updated_at` and
  `manual_metadata` change for many unrelated edits. Consequently a past human
  correction cannot be inferred reliably from permanent data. The API path is
  manual (see `backend/endpoints/roms/__init__.py:1716-1890` and
  `backend/endpoints/roms/manual_match.py:18-51`), but it does not persist an
  audit record distinguishing it from scanner writes.

## Current decision inventory

| Source location | Input to association | Method and threshold | Tie / uncertainty behavior |
| --- | --- | --- | --- |
| `backend/handler/metadata/metadata_search.py:83-104` | provider search title | lower-case, `_` to space, optional leading/comma article removal, punctuation collapse, accent stripping | normalization only |
| `metadata_search.py:150-196` | shared provider candidate names | `strsimpy.jaro_winkler.JaroWinkler.similarity`, default minimum 0.75 | first strictly greater score wins; equal scores keep earlier provider result; below threshold returns `(None, 0.0)` |
| `igdb_handler.py:145-147,157-239,284-345` | filename/tag or platform-filtered query | exact `(igdb-N)` tag fetch first; otherwise shared Jaro-Winkler. `EXACT_MATCH_SCORE=1.0` makes a prefix-superset candidate unacceptable unless exact | first name per indexed key wins; after initial result it can widen search; accepts best non-prefix candidate even below 1.0 once shared threshold passes |
| `moby_handler.py:99-130,154-246` | `(moby-N)` tag or title | exact ID first, then shared Jaro-Winkler at 0.60, optional split title | duplicate title retains lower Moby ID; no candidate below threshold |
| `ss_handler.py:91-126,239-395` and `ss_scan_state.py:34-48` | ScreenScraper filename tag, PS3 serial path, then title | exact ScreenScraper ID/serial when available; otherwise shared Jaro-Winkler at 0.75, optional split title | ignores `notgame`; duplicate display name retains smaller ID; no match below threshold |
| `steam_handler.py:97-139,200-246` | filename without tags | compact-title split, then shared Jaro-Winkler at 0.85 over app results; detail fetch validates app | candidates are popped in score order until a valid detail response; no explicit score-gap guard |
| `sgdb_handler.py:159-220` | candidate names | shared Jaro-Winkler at 0.98 | duplicate names retain smaller SGDB ID; first passing candidate returns; provider error becomes no result |
| `flashpoint_handler.py:235-300` | UUID tag or title | UUID exact match, otherwise shared Jaro-Winkler at 0.75 | no candidate below threshold |
| `hltb_handler.py:424-492` | title/platform | shared Jaro-Winkler at 0.85 | no candidate below threshold |
| `libretro_handler.py:75-136` | title/platform asset listing | shared Jaro-Winkler at 0.80 | no candidate below threshold |
| `ra_handler.py:149-274` | `(ra-N)` tag or content hash | exact RA ID first, then hash lookup | no title-fuzzy fallback in this path |
| `gamelist_handler.py:481-...` | gamelist entry | source-file identity, not fuzzy title scoring | absent entry is no result |
| `launchbox_handler/handler.py:72-255` | title/platform source entry | provider/source-specific lookup; manual candidate search is exposed at `:257-...` | no universal fuzzy threshold in ZA wrapper |
| `pc_match_handler.py:74-122,173-234` | explicit review query or local component path | collects reviewable candidates. Automatic DLC association only where exactly one related IGDB candidate remains | base candidates are not auto-persisted; DLC filters require exact related IGDB or valid Steam parent relation |
| `pc_match_handler.py:26,276-455` | PC/DLC title and Steam candidate | `difflib.SequenceMatcher.ratio()` threshold 0.90 for Steam DLC and reviewed PC title; additionally validates Steam type and parent ID | returns only if exactly one validated candidate, otherwise `None` |
| `scan_metadata_primary_providers.py:53-239` and `scan_metadata_pipeline.py:240-336` | scan filename plus existing IDs, hash/playmatch hints, provider selection | dispatches provider paths; an existing ID on update is re-fetched by ID, otherwise names are supplied to providers | disabled/not-selected/ineligible provider is not invoked, so no-result does not mean provider search failure |
| `endpoints/roms/__init__.py:1669-1890` | administrator submitted provider IDs | ID-specific provider fetches before persistence | invalid/unavailable ID leaves existing data or clears only on explicit unmatch; no learned mapping persisted |

`backend/endpoints/search.py:52-270` is different: it returns parallel manual
search candidates, keyed by source and ID. It deliberately does not make an
automatic association.

## Read-only measurements

### Coverage and absence

The following SQL shape measured coverage:

```sql
SELECT COUNT(*) FROM roms;
SELECT COUNT(*) FROM roms
WHERE igdb_id IS NULL AND ss_id IS NULL AND moby_id IS NULL
  AND steam_id IS NULL AND launchbox_id IS NULL AND sgdb_id IS NULL
  AND ra_id IS NULL AND hasheous_id IS NULL AND tgdb_id IS NULL
  AND flashpoint_id IS NULL AND hltb_id IS NULL AND libretro_id IS NULL;
```

Result: 48 total, 7 with no persisted primary provider ID. By platform those
seven are six PS3 records and one Windows record. They include deliberate
development/reconciliation names such as `KI57ce Rename Baseline BCES00065` and
`KI57ce Rename After Catalog Delete BCES00065`; these are not evidence of an
incorrect title decision. Four non-synthetic-looking PS3 titles and one Windows
title have no provider ID, but the data alone cannot tell whether the provider
was unavailable, not selected, or returned no candidate.

`scan_metadata_retries` has one direct no-match record for an unassigned ROM:
ScreenScraper reported `no_match` for `Resistance - Fall of Man`. The remaining
six unassigned records have no retry row, so source-delivered-nothing cannot be
claimed for them.

Across the full fixture, distinct-ROM retry outcomes were:

| Provider | matched | no_match | not_invoked |
| --- | ---: | ---: | ---: |
| gamelist | 0 | 15 | 1 |
| IGDB | 14 | 1 | 12 |
| SteamGridDB | 13 | 1 | 12 |
| ScreenScraper | 7 | 10 | 12 |
| Steam | 13 | 4 | 13 |
| Libretro | 0 | 0 | 15 |
| LaunchBox | 0 | 0 | 1 |

These are provider attempts, not mutually exclusive incorrect game decisions.

### Input-pattern exposure

The following source-name proxies were counted with `REGEXP` over
`roms.fs_name_no_tags` (or `roms.fs_name` for release marker): 11 records have
a numbered token, 3 have edition terms (`Definitive`, `Remaster`, `Remastered`,
`Game of the Year`, `GOTY`, or `Special Edition`), and 1 carries a release-group
or version marker (`RUNE`, `CODEX`, `RELOADED`, `FLT`, or `vN`). These are
exposure counts, not errors. The fixture visibly includes correct matches for
`God of War II`, `Diablo IV`, `Age of Empires II Definitive Edition`, and
`Uncharted 3 ... Game of the Year Edition`, so the label itself is insufficient
to classify a misassignment.

### Cross-provider corroboration

The IDs persisted together can corroborate a title only after a provider has
already associated it. Of 48 ROMs, 40 have two or more of IGDB, Steam, SGDB,
LaunchBox, ScreenScraper, MobyGames, or RA IDs. The overlap counts are IGDB plus
Steam 14, IGDB plus SGDB 37, and IGDB plus ScreenScraper 9. The code currently
uses some direct corroboration only in narrow paths: scan pipeline may use
PlayMatch/Hasheous-supplied IGDB IDs (`scan_metadata_primary_providers.py:77-113`)
and PC DLC validates Steam parent relationships (`pc_match_handler.py:276-455`).
It does not calculate a general confidence score from these overlaps, nor use an
IGDB Steam ID as an automatic primary-title confirmation.

## Local RapidFuzz comparison

RapidFuzz was used only through a disposable `uv run --with rapidfuzz --with
strsimpy` invocation. No repository dependency was installed or changed. The
five query/candidate groups were based on names present in the fixture or its
visible ambiguity classes.

| Query | Key candidate | strsimpy Jaro-Winkler | RapidFuzz Jaro-Winkler | SequenceMatcher | RapidFuzz ratio |
| --- | --- | ---: | ---: | ---: | ---: |
| `Diablo` | `Diablo II` / `Diablo IV` | 0.956 / 0.956 | 0.933 / 0.933 | 0.800 / 0.800 | 0.800 / 0.800 |
| `Diablo II` | `Diablo IV` | 0.985 | 0.956 | 0.889 | 0.889 |
| `Age of Empires II Definitive Edition` | exact edition punctuation variant | 0.995 | 0.995 | 0.986 | 0.986 |
| `Uncharted Drakes Fortune BCES00065` | `Uncharted: Drake's Fortune` | 0.909 | 0.926 | 0.800 | 0.800 |
| `Castlevania Belmonts Curse RUNE` | `Castlevania: Belmont's Curse` | 0.950 | 0.953 | 0.881 | 0.881 |

The highest candidate did not change in this five-group sample. The important
result is that both Jaro-Winkler implementations rate close sequel variants far
above the current general threshold (0.75), while the `SequenceMatcher`/RapidFuzz
ratio is lower but still cannot decide `Diablo II` versus `Diablo IV` without
token semantics. RapidFuzz can consolidate implementations and improve speed,
but the sample does not justify treating it as an accuracy fix on its own.

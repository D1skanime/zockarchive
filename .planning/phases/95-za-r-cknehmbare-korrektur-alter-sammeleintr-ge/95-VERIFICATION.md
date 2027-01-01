---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
verified: 2027-01-01T17:59:53Z
status: passed
score: 5/5 must-haves verified
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/5
  gaps_closed:
    - "Virtual collection aggregate and cover readers now have bounded isolated evidence."
    - "Independent review of the package plans has been documented."
    - "Ordinary virtual collection group and cover behavior is restored."
  gaps_remaining: []
  regressions: []
---

# Phase 95 verification

**Goal:** Identify, cover and demonstrate readers and caches needed by the later reversible correction using small isolated data, retain ordinary visibility and keep both guards closed.
**Verified:** 2027-01-01 at `55842cd8c` plus the pending plan review and architecture documents. Re-verification after gap closure.
**Status:** passed for the bounded package 1 scope. Packages 2–6 and the separate correction API and UI remain future work.

## Observable truths

| Truth | Status | Evidence |
| --- | --- | --- |
| Identified reader and cache paths have bounded observations or justified exclusions | VERIFIED, bounded | Waves 2–8, the reader handoff and Quick `270101-otq` document synthetic reader and cache cases. Virtual list, identifiers, detail, counts, covers and filtered membership were exercised with SQLite. Real Redis, supported dialects, concurrent publication, netplay identity and write paths remain activation blockers. |
| Restricted synthetic activity projection and emission checks current catalog visibility | VERIFIED, bounded | REST and socket updates call `activity_rom_visible`, which uses the public ROM loader. Quick `270101-otb` adds an identity-free `activity:invalidate` on restricted or deleted clears and a frontend refresh handler. Its publisher probe uses mocked dependencies; concurrent policy changes and recipient authorization remain open. |
| Ordinary visibility remains unchanged | VERIFIED, bounded | Group threshold and cover selection use the catalog predicate, while personal exclusions filter membership. This matches the original behavior for existing members; the resumed isolated probe records a three-member group, one personally hidden ROM, two displayed IDs and the original cover selection. Missing-owner orphan handling differs and is limited to inconsistent membership data. |
| Production catalog policy remains unrestricted and both coverage guards remain closed | VERIFIED | `public_catalog_predicate` returns SQL true; `require_catalog_suppression_coverage` and `require_catalog_correction_fence_coverage` unconditionally raise. |
| Reader/cache handoff and independent plan review exist | VERIFIED | `95-READER-HANDOFF.md` records fixture limits, cache keys and follow-up order. The added package 1 section in `95-PLAN-REVIEW.md` documents the independent checks and their disposition. |

**Score:** 5/5. The coverage claim is bounded by explicit limits and does not authorize suppression.

## Artifacts and wiring

All eight plan-declared artifacts exist and contain substantive wave evidence or inventory. Actual plans reference the matrix even though the SDK's literal context-to-matrix link check did not find a reference. Activity visibility is connected indirectly through `activity_rom_visible` and the public ROM loader. Music track and facet queries use the shared public predicate. The download observation and finish handlers now call `load_visible_download_order` before mutation; Quick `270101-ouv` demonstrates precheck ordering with stubbed dependencies, not transaction-level atomicity.

`get_virtual_collection(s)` limits groups and covers by the catalog predicate, then applies caller exclusions to membership. The resumed SQLite probe in Quick `270101-otq` covers the corrected personal group threshold and synthetic catalog restriction. As on main, a personally hidden ROM can still contribute a cover; personal exclusions do not protect cover paths. No UI component was added; the activity store now listens to the invalidation event and reloads its authorized projection.

## Behavioral checks and probes

Source and diffs were inspected at the revision above. No `.sh` probe is declared in the plans. The recorded isolated Python probes were not repeated because the operator requires retaining valid wave evidence and rerunning only open cases; the individual Quick and Wave documents provide their actual commands, outputs and substitutions. Wave 2 reproduced stale cache fill if invalidation precedes database commit. Future writer/integration packages must prove actual publication ordering and failure handling. This report does not infer real Redis or supported-dialect coverage from FakeRedis/SQLite.

No browser, service, production data, NAS, permanent tests or suite was used for this verification. There is no independently usable correction flow in this backend-only package.

## Requirements and deferred boundaries

All plans declare `270101-ac35-FOUNDATION`; it is mapped by the roadmap but no matching definition was found in `.planning/REQUIREMENTS.md`. Package 2 owns ROM/scan/source/insert fences; package 3 collection and user-relationship writes; package 4 file/component/media writes; package 5 asset and operational-history writes; package 6 cross-database integration and handoff. The correction API and v2/Storybook/isolated UAT remain separate assignments. Transition races, untrusted netplay room identities, real Redis, supported dialects and all writers/inserts remain explicit activation blockers. No guard may be opened on this report.

## Anti-patterns and human verification

The targeted scan found no `TBD`, `FIXME` or `XXX` in modified production files. No new visible component or independently usable UI flow was delivered. Human acceptance of the later correction flow belongs to the UI assignment.

## Gap summary

The original virtual reader gap and missing recorded review have been addressed. The group threshold and cover selection regressions were corrected. The result is bounded reader evidence, not permission to enable suppression; the remaining activation blockers are recorded above.

_Verifier: independent GSD verifier_

# Phase 83: ZA catalog developer seed cleanup and realistic Root UAT fixtures - Context

**Gathered:** 2026-12-22
**Status:** Ready for planning
**Mode:** Autonomous continuation of the human-approved job
**Job:** `261221-5ec6`
**Job binding:** `.planning/ki-run/261221-5ec6.json` → this phase directory

<domain>
## Phase Boundary

Job `261221-5ec6` continues the metadata-catalog work on the same branch.
This phase supplies a safe, developer-only, reproducible catalog UAT basis:
it inventories and removes only the four human-confirmed legacy fixture ROMs,
then supplies idempotent realistic dev seeds, simulated files, fictional
catalog fixtures, and Root's browser-UAT instructions.

The phase is part of this job, not a new catalog project or a generic seed
framework. It must retain real titles and personal metadata, including every
unlisted ROM and local override.
</domain>

<decisions>
## Implementation Decisions

### Data safety and runtime

- Preserve every unlisted real title and private value. Only the confirmed
  legacy fixture ROMs `7070`, `7072`, `7073`, and `7074` may be removed, after
  a retained-DEV backup and reference inventory.
- Use developer-only, idempotent seeds with stable domain identifiers; normal
  product installation must never seed catalog test records or call providers.
- Use real game titles only with checked identifiers, tiny clearly simulated
  local files, and original German/English fixture text with explicit fixture
  provenance and rights confirmation.
- Do not reset a retained database, create a parallel stack, change Portainer,
  access a NAS, publish data, or run browser automation. Root owns the
  temporary Portainer curation flag and all browser UAT.

### UAT coverage

- Fixtures must let Root exercise a main game, an independently linked DLC,
  locale switching, a local override, update/delta/tombstone, ambiguity,
  rejection, rollback, and export-to-reimport without provider traffic.
- Document precise Root click paths and durable fixture locations. Existing
  UAT observations remain evidence only for their already-observed parts; no
  human UAT is claimed by this phase.
</decisions>

<code_context>
## Existing Code Insights

- Phase 81 supplies the catalog data model, importer, resolver, conservative
  link integration, and basic fixtures.
- Phase 82 supplies the owned-storage import and protected operator UI.
- Existing isolated seed helpers are references only; this phase must attach
  to the established developer bootstrap path and must not make test data part
  of a normal installation.
</code_context>

<specifics>
## Acceptance Focus

- A retained Dev database is repaired conservatively and a fresh developer
  bootstrap reconstructs the same safe fixture data without hard-coded DB IDs.
- Root can use the visible operator flow with complete fictional packages and
  documented, realistic catalog cases.
</specifics>

<deferred>
## Deferred Ideas

- Public submissions, hosting, publication, a production seed, or any change
  to Portainer's central configuration remain outside this phase.
</deferred>

---

*Phase: 83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix*
*Context captured from the human-approved continuation of job 261221-5ec6 on
2026-12-22.*

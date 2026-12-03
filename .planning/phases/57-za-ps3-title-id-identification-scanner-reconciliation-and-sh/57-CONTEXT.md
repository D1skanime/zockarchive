# Phase 57: PS3 Title-ID identification, scanner reconciliation and shared download eligibility - Context

**Gathered:** 2026-12-03
**Status:** Ready for planning

## Job Binding

This GSD context belongs to the following ki-run job and existing Phase 57
directory. The canonical mapping is preserved in
`.planning/ki-run/261203-eb68.json`.

- `job_id: 261203-eb68`
- `phase_dir: .planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh`

<domain>
## Phase Boundary

Make PS3 folder identification prefer a validated, conflict-aware Title-ID from
trusted local evidence, beginning with `PARAM.SFO`, then reuse the existing
Sony-index and ScreenScraper/media/cache paths. Preserve regional identity and
controlled manual matching. Extend the existing shared game-download
eligibility from its inclusive 4,000,000,000-byte boundary to the same
central predicate with `complete inventory file count > 20`. Make the existing
standard ZIP flow communicate the real preparation and browser handoff state.

The work also audits rename/rescan identity recovery as a regression and only
implements a narrowly evidenced reconnection improvement. It must never merge
catalog entries based on a similar name or a Title-ID alone. GameTDB and RPCS3
remain explicitly out of scope.
</domain>

<decisions>
## Implementation Decisions

### PS3 identity authority
- Normalize and validate only recognised PS3 Title-ID forms from trusted local
  evidence. For folder games, `PARAM.SFO` is preferred over directory and
  filename hints.
- Preserve all independently observed evidence and surface disagreements as a
  controlled conflict. Do not invent a serial or silently override one source.
- An exact serial result is authoritative for that attempt and must not be
  replaced by a subsequent fuzzy title result. Missing, invalid, ambiguous, or
  failed exact resolution follows the established fallback/manual path.
- Keep release identity, provider record IDs, title text, and regional edition
  distinct. Do not auto-merge regional, disc/digital, source-distinct, or
  intentionally separate copies.

### Provider and metadata boundary
- Build the local PS3 GameDB-style Title-ID index through the established Sony
  index architecture. The approved GPL-3.0 compliance work includes license
  text, attribution, traceable source revision, and required source offer; do
  not assume rights beyond the documented upstream terms.
- Reuse ScreenScraper's existing `serial_number` request path, quotas, cache,
  candidate selection, media import, suppression, and manual-confirmation
  protections. Do not introduce another provider or media pipeline.
- One folder contributes one deduplicated serial lookup, with bounded negative
  caching and existing rate-limit/offline failure behavior. No external
  metadata service may be repeatedly probed during scans.
- Public source and license claims must be documented with sanitized evidence.
  The requested pre-analysis paths are absent from this checkout, so they are
  unavailable evidence rather than a basis for an assumed provider response.

### Scanner identity and renames
- Treat scanner source reconciliation separately from metadata matching.
- Reuse the existing logical-path, missing-state, complete-hash, reconnect, and
  mapping-recovery mechanisms. A rename may update an existing record only
  when existing identity evidence proves the connection.
- A PS3 folder without sufficient historical hash evidence remains an explicit
  unresolved conflict, not an automatic merge. Existing duplicates are reported
  separately from duplicate prevention and no production catalog cleanup occurs.

### Shared download eligibility and presentation
- Define one server-owned predicate used by scan inventory, API capability,
  manifest authorization, and UI: known complete source inventory and
  (`size >= 4_000_000_000` or downloadable member count `> 20`). Exactly 20
  below the size boundary does not qualify; 21 does.
- Count all downloadable nested members of the complete game inventory, never
  selected items, directories, or one largest file. Unknown, stale, or partial
  inventory never fabricates a count or grants eligibility.
- Preserve PC, single-file, permissions, ZIP64/block/range delivery, enhanced
  folder-download, partial-selection path preservation, and ordinary direct
  download behavior.
- Improve the existing standard ZIP UI only: show total bytes/member count and
  truthful preparation and browser handoff states, with no false 0-byte
  per-file progress or unobserved browser-completion claim.

### Dreamcast multi-disc and files view
- Group only releases proven to belong together by existing multi-disc/archive
  evidence. Disc number, track number, region, edition, archive structure, and
  file format remain distinct facts; a matching provider title is insufficient.
- A grouped game keeps every source file selectable and downloadable through
  the existing component/manifest flow. Scans and renames must be deterministic
  and idempotent, retaining existing catalog, media, and user state.
- Simplify a single-file files view without removing its actual downloadable
  row. Product-facing root navigation calls `.` the main folder or omits the
  redundant control where the existing navigation contract allows it.

### Verification boundary
- Before human UAT, run no tests and no browser harness. Use only relevant
  typecheck, lint, and build gates. Record provider/live-response evidence
  honestly and never call third-party metadata services in loops; at most one
  necessary live lookup is permitted for this job.
- Update the responsible architecture and provider documentation. Defer new
  automated tests and Storybook stories until explicit post-UAT instruction.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `handler/metadata/sony_serials.py` already validates PS3-looking Sony serials
  for provider title cleanup; `MetadataHandler` already owns Sony cache-index
  lookup for other Sony platforms.
- `ScreenScraperService.get_game_info()` already supports `serial_number` and
  `SSHandler` owns quota/rate-limit state, candidate selection, media extraction,
  and sensitive URL handling.
- `scan_folder_download.py`, `filesystem/folder_download.py`, response
  serialization, manifest endpoint, and `useGameDownloadDetails` form one
  existing download inventory/capability/delivery path.
- `scan_mapping_identity_recovery.py`, scan missing-state synchronization, and
  exact complete-hash reconnect methods are the existing reconciliation seams.

### Established Patterns
- External source content is read-only, and catalog/metadata/media state is
  owned by ZA.
- ScreenScraper calls are globally rate-limited and scan-scoped; shared-download
  capability is evaluated from persisted inventory rather than a frontend guess.
- The standard browser route delegates one ZIP attachment to the browser while
  enhanced environments retain the established folder route.

### Integration Points
- PS3 local-evidence extraction joins scan discovery before metadata matching;
  normalized identity enters the existing provider-handler selection rather than
  a parallel resolver.
- Eligibility must be consumed identically by scan preparation, detailed-ROM
  serialization, manifest creation, and Game Details download components.
</code_context>

<specifics>
## Specific Ideas

- `BCES01693` is required input evidence. Several independently evidenced
  regional/serial families must be used, without inferring a name from memory.
- The production example is Last Rebellion, ROM 93, PS3, 5,580 files and 2.83
  GB. It qualifies through member count only, but production data must not be
  changed to prove it.
- Beta21 standard ZIP behavior was accepted in production only for its stated
  flow. Resume and Chrome/File System Access are not accepted evidence here.
</specifics>

<deferred>
## Deferred Ideas

- GameTDB provider integration, including cover/metadata retrieval, is deferred.
- RPCS3 compatibility enrichment is deferred.
- Post-UAT focused tests and affected Storybook stories are deferred until the
  job is explicitly returned after human acceptance.
</deferred>

# Phase 58: ZA: PS3 scan aborts and duplicate catalog entries after rename - Context

**Gathered:** 2026-12-03
**Status:** Ready for planning

## ki-run Job Binding

**ki-run job: 261203-57ce**

The canonical phase directory for this job is
`.planning/phases/58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene`.
The authoritative binding remains
`.planning/ki-run/261203-57ce.json`.

<domain>
## Phase Boundary

Repair the two independent, evidenced PS3 optional-PARAM.SFO scan failures and
make a future ordinary same-mapping child-directory rename retain one safe logical
catalog identity. The work must reuse the existing capability, inventory,
reconciliation, provider, and projection boundaries. It must not mutate production,
create another scanner, or merge identities from titles, provider IDs, title IDs,
or name similarity.
</domain>

<decisions>
## Implementation Decisions

### Optional PS3 evidence reads
- Keep the 64 KiB PARAM.SFO bound and use the established authorized read capability,
  including its bounded stream contract rather than `ReadCapability.read(size)`.
- Treat only an absent optional PARAM.SFO target as absent evidence and continue through
  the normal filename/title-ID/metadata fallback.
- Propagate permission, mapping-version, root, policy, and safety failures so scan
  diagnostics retain their security meaning.
- Validate valid, absent, malformed, oversized, conflicting, denied, and stale-mapping
  cases through the real mapping/capability integration path.

### Rename identity and reconciliation
- Reuse existing inventory or mapping identity evidence and bound any extra work to
  the affected directory. Do not rehash large folders without an existing contract.
- Reconcile a proven rename to the prior logical row and preserve its user state,
  manual links, media, and explicit media-deletion state.
- Persist a rename-surviving source identity for mapped directory entries before a
  later rename is expected. A current directory may rebind only to the one prior
  catalog row carrying that exact recorded identity. Use descriptor-derived source
  identity from the existing bounded inventory contract, scoped to the same storage
  root; do not treat path text, metadata, file names, sizes, hashes, or scan state
  as identity. If the source cannot supply this identity, or the stored record is
  absent, conflicting, or non-unique, do not rebind.
- Keep different editions, regions, different contents, equal metadata titles, and
  ambiguous copies separate. Ambiguity is non-destructive, never an auto-merge.
- Handle the already-created missing/active Dev pair safely as well as future renames;
  retain genuinely missing games. The existing 7068/7069 pair has no historical
  source identity and must not be auto-merged. Its catalog projection must expose
  7069 as the active physical variant and 7068 as a historical missing entry, never
  as two active physical variants.

### Scope and verification
- Preserve the accepted PS3 multi-disc grouping and per-disc download behavior.
- Do not regress shared downloader eligibility for large games or inventories with
  more than twenty files, nor provider behavior for other platforms.
- Use the supplied Dev fixture and regular scan operation only after excluding an
  active competing scan. Do not contact external metadata services live.
- Before live UAT, implement no new tests. Verify by targeted existing checks,
  typecheck/lint/build, and documented Dev retest results.

### the agent's Discretion
Select the smallest coherent existing reconciliation extension and documentation
location after inventorying the established contracts.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `FSRomsHandler.read_ps3_param_sfo` already constructs an authorized logical path.
- `ReadCapability.binary_file()` exposes the safe descriptor-backed stream needed for
  bounded reads, while `read()` intentionally has no size argument.
- `scan_metadata_context` already converts optional PS3 evidence into the common title
  ID decision path.
- Existing database reconciliation and scan inventory tests establish missing-state and
  content-proven rename behavior.

### Established Patterns
- Storage maps OS access errors to typed storage exceptions and callers classify them
  at the appropriate semantic boundary.
- Scan identity deliberately requires strong evidence rather than metadata similarity.
- External source storage remains read-only and all path access flows through a mapping
  capability.

### Integration Points
- `backend/handler/filesystem/roms_handler.py` owns authorized PS3 sidecar reads.
- Scan metadata context and catalog reconciliation own identity selection and persisted
  `missing_from_fs` state.
</code_context>

<specifics>
## Specific Ideas

The supplied Dev evidence records a 105-byte renamed PS3 directory, missing optional
PARAM.SFO, old row 7068 marked missing and new row 7069 active after a regular scan.
Production log observations separately show the `ReadCapability.read(size)` contract
failure. These are evidence, not authorization to change production state.
</specifics>

<deferred>
## Deferred Ideas

None. Provider account HTTP 403 remains separately documented and is not attributed to
either evidenced scan abort.
</deferred>

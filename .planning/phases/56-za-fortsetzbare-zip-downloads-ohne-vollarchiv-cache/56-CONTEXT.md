# Phase 56: ZA: Fortsetzbare ZIP-Downloads ohne Vollarchiv-Cache - Context

**Gathered:** 2026-12-02
**Status:** Ready for planning

## Job Binding

This context belongs to ki-run job **261202-852c**. Its sole bound phase is
`.planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache`, as
recorded in `.planning/ki-run/261202-852c.json` with `job_id` `261202-852c`
and the same `phase_dir`. All Phase 56 discussion, planning, execution and
verification artifacts are evidence for this job only.

<domain>
## Phase Boundary

Extend the existing immutable manifest and standard browser ZIP delivery path so a
normal browser can resume a selected PS3 folder archive without a materialized
whole-archive cache. The result must preserve the existing large-game eligibility
gate and the enhanced File System Access downloader. It must not alter production
sources, promise direct folder output in unsupported browsers, or add a second
downloader.
</domain>

<decisions>
## Implementation Decisions

### Delivery contract
- **D-01:** Standard delivery remains a downloadable ZIP/ZIP64 attachment followed
  by client-side extraction. Firefox and handheld browsers use this standard path.
- **D-02:** The existing enhanced folder downloader remains the only direct-folder
  path, capability-detected and unchanged in meaning. No browser-independent
  automatic folder extraction/output is promised.
- **D-03:** Retain the existing inclusive known-total-size threshold for shared
  large non-PC games, including the current 4 GB eligibility behavior.

### Resume integrity and lifecycle
- **D-04:** Resume must be based on a deterministic, uncompressed ZIP/ZIP64 byte
  layout, strong ETag, Content-Length, Range and If-Range semantics. The plan must
  prove how local headers, data offsets, data descriptors if any, CRC32, central
  directory, ZIP64 records, ordering, timestamps and archive comment are fixed.
- **D-05:** A response can only serve bytes from the immutable selected manifest
  snapshot. A changed, removed, expired, revoked, foreign or inaccessible source
  returns a controlled failure. Bytes from separate snapshot revisions must never
  be joined.
- **D-06:** A range is valid only while the manifest lifecycle and exact archive
  representation remain valid. Define explicit 200, 206, 412 and 416 responses,
  including If-Range fallback/rejection behavior, without source-path disclosure.
- **D-07:** Long downloads and service restart behavior must be explicitly bounded
  by the persisted manifest contract. Do not silently promise resumes beyond
  authorization or manifest lifetime.

### Resource boundaries
- **D-08:** Do not write or retain a whole ZIP, and do not reread prior archive
  gigabytes merely to serve a later offset. The stream must be backpressure-aware,
  use bounded memory, and close descriptors promptly after aborts.
- **D-09:** Reverse proxy configuration must not be made to buffer a complete
  archive. Any proxy caveat is documented honestly.

### Evidence and acceptance
- **D-10:** Technical verification uses only an isolated synthetic PS3 fixture:
  PS3_GAME/USRDIR, PS3_DISC.SFB, nested directories, many small non-zero-content
  files, and at least one individual file over 4 GB. Compare original and
  extracted relative paths, sizes, and cryptographic hashes.
- **D-11:** Measure time to first byte, resident memory and temporary/durable disk
  use. Demonstrate resume offsets including offsets beyond 4 GB, no archive file,
  and no full prefix reread before resume. Exercise changed source, expiry and
  concurrent requests.
- **D-12:** Before live UAT, do not create or run new automated tests. The allowed
  pre-UAT evidence is targeted typecheck/lint/build plus non-browser protocol and
  isolated synthetic measurements. Browser resume in Firefox and Chromium must be
  reported as verified only if genuinely run; otherwise it remains UAT work.

### the agent's Discretion
- Determine whether the existing manifest schema can durably carry the exact ZIP
  representation, or whether a minimal persisted revision/format contract is
  required.
- Choose fixed safe ZIP metadata and a seek/index representation only if it avoids
  full archive materialization and linear prefix reads.
</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing download delivery
- `backend/handler/download_manifest_delivery.py` - current selected-manifest ZIP
  attachment delivery entry point.
- `backend/utils/streaming_zip.py` - current streaming ZIP implementation and
  resource behavior to extend rather than duplicate.
- `backend/handler/database/download_manifest_preflight.py` - manifest validity
  and ZIP-source authorization boundary.
- `backend/handler/database/download_manifests_handler.py` - persisted manifest
  lifecycle and source-change handling.
- `backend/endpoints/download_manifests.py` - authenticated public endpoint and
  HTTP response contract.
- `backend/handler/filesystem/download_manifest_transfer.py` - snapshot evidence
  and source identity patterns used by direct transfers.

### Existing browser paths
- `frontend/src/v2/composables/useBrowserDownloadQueue/index.ts` - standard
  browser queue and enhanced folder-download selection.
- `frontend/src/v2/components/GameDetails/PcComponents.vue` - existing manifest
  creation and downloader selection surface.

### Prior decisions and documentation
- `.planning/phases/55-za-wiederholte-katalogentfernung-medienbereinigung-und-katal/55-CONTEXT.md` - Phase 55's no-full-archive streaming boundary.
- `.planning/phases/52-za-scan-ux-serienkennungen-sauberer-neuimport-zuordnung-fire/52-CONTEXT.md` - PS3 folder-download and browser fallback decisions.
- `docs/BACKEND_ARCHITECTURE.md` - backend download, authorization and storage
  architecture to update with the final contract.
</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `stream_authorized_zip` already receives authorized manifest sources and streams
  the standard attachment without retaining a complete archive.
- `DownloadManifest` and its members already own user scope, source identity,
  snapshot validity, expiry and source-change transitions.
- The folder component and v2 queue already select standard versus enhanced
  delivery without a parallel browser downloader.

### Established Patterns
- Source access is descriptor/capability bound and source paths must not enter
  public contracts.
- Public transfers use opaque manifest/member identifiers and controlled HTTP
  failures.

### Integration Points
- The authenticated manifest delivery endpoint is the only standard ZIP endpoint
  to extend. It must delegate archive range calculations to a focused backend
  module rather than grow the delivery handler into a monolith.
</code_context>

<specifics>
## Specific Ideas

The proposed reproducible uncompressed ZIP design is an approach to validate, not
a pre-approved claim of feasibility. Any missing source checksums, ZIP format
limitations, browser limitations, or unacceptable preparation cost must be stated
plainly with concrete alternatives.
</specifics>

<deferred>
## Deferred Ideas

No desktop-client installation, cross-browser direct-folder output, production
game-data change, main merge, release or beta publication is in this phase.
</deferred>

---

*Phase: 56-ZA: Fortsetzbare ZIP-Downloads ohne Vollarchiv-Cache*
*Context gathered: 2026-12-02*

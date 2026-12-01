# Phase 55: Repeated catalog removal, owned-media cleanup, and catalog duplicate repair - Context

**Gathered:** 2026-12-01
**Status:** Ready for planning
**Mode:** Autonomous, human requirements supplied in the job brief

## Job binding

**Job ID:** `261201-9250`
**Phase directory:** `.planning/phases/55-za-wiederholte-katalogentfernung-medienbereinigung-und-katal`
**Binding manifest:** `.planning/ki-run/261201-9250.json`

## 2026-12-01 scope extension: streamed standard ZIP delivery

Job `261201-9250` additionally requires the existing standard browser-download
path to stream one ZIP or ZIP64 attachment for folder-backed manifest
selections. The existing attachment route preflights authorized manifest
members, builds a complete `ZIP_STORED` archive in ZA-owned cache, and returns
an internal Nginx redirect. That is a full pre-copy, not a compression issue,
and is unsuitable for a 21-GB source.

The implementation must retain the existing manifest, mapping revision,
capability, snapshot and descriptor lifecycle. It must not create a second
queue, resolver, downloader, or platform-specific delivery path. Folder
sources remain ZIP attachments even for a one-member selection; genuine
single-file sources remain direct manifest-member downloads. The output must
retain persisted manifest destination paths, including PS3 directories.

The selected design is a reusable bounded streaming ZIP writer. It writes
standard-library ZIP64 records to a small blocking queue while the HTTP
response consumes chunks. The bounded queue supplies backpressure and avoids
both a complete cache file and a complete in-memory archive. Source access is
closed after normal completion, source failure, or client cancellation.
Preflight failures are still mapped before response headers. A source failure
after headers terminates the response and cannot be reported as a completed
download. Streaming archives have no fixed length or resumable byte ranges;
their route rejects a `Range` request before preflight. Direct raw members
retain their established range support.

The Nginx API proxy already disables request and response buffering. The
configuration will explicitly retain a downstream send timeout suitable for a
long-lived streamed response. UI text must state that normal folder downloads
are ZIP files preserving their folder structure and must be unpacked, while
honestly retaining the lack of browser completion/checksum confirmation.

The requested large synthetic archive, browser, abort, and source-change
proofs are post-UAT regression work under the job's explicit no-test and
no-browser-pre-UAT policy. No production data, NAS, or real download source
will be accessed by this phase.

<domain>
## Phase Boundary

Repair the proven repeated catalog-removal failure without creating a second
cleanup or identity lifecycle. Establish the scan/reimport facts needed to
address the reported catalog duplicates, while preserving the existing
identity resolver, scan write fence, mapping binding, and source-read-only
contract.

The production diagnosis proves that `OwnedCleanupIntent` uses a stable
`catalog:{retained.id}:resource` key while `RetainedCatalogIdentity` is
reused after reconnect. A second removal therefore attempts to insert the
same unique key and fails. The production diagnosis does not prove the
historical sequence for its particular row.

The reported PS3 title pairs are symptom evidence only. They must not be
treated as duplicates based on title, normalized title, or Sony serial text.
No production catalog row, source data, NAS path, database, scan, or media is
modified by this phase.
</domain>

<decisions>
## Locked Decisions

- A cleanup intent is bound to one removal generation of one retained identity.
  The unique key must include that generation; do not remove the unique
  constraint, use blind conflict suppression, reset completed jobs, or delete
  historic intents.
- Retained identity versioning, cleanup-intent lease/version checks, exact
  catalog exclusions, and storage reference protection remain authoritative.
- Existing scan identity is authoritative: exact mapping-aware logical paths
  are checked first, then a uniquely complete hash tuple can reassociate an
  already-missing row. Names, title normalization, and serial normalization
  are not identity or merge rules.
- Existing production code marks absent scan identities before identification;
  the phase must retain this ordering and check it with isolated evidence.
- No automated production cleanup or duplicate merge is allowed. If historic
  correction becomes necessary, only a future preview using existing tools may
  be proposed after evidence identifies exact source identities.
- The existing v2 per-item response contract remains the frontend authority.
  A response containing failures must not remove those items locally or show
  a false overall success.
- Before live UAT, do not add or run automated tests. Permitted evidence is
  static/type/build verification and non-production code inspection. Focused
  automated lifecycle regressions are deferred until human acceptance and an
  explicit follow-up instruction.
</decisions>

<code_context>
## Verified Code Findings

- `CatalogLifecycleHandler._get_or_create_retained_identity` locks and reuses
  an identity, increments `RetainedCatalogIdentity.version` for every later
  detachment, and persists the new active logical/hash snapshot.
- `_add_cleanup_intents` currently inserts the constant resource key
  `catalog:{retained.id}:resource`, producing the proven unique-key failure on
  a later removal of that identity.
- Claims atomically move intents to `processing`, increment each intent's own
  version, lease it for five minutes, and complete/fail only when the expected
  intent version still owns a processing row. This fencing must remain intact.
- `scan_platform_identification` computes the complete source inventory and
  calls `mark_missing_roms` before identification. `scan_rom_identification`
  can then update exactly one missing match by canonical logical identity or
  by a unique complete hash tuple. It does not use parsed display names or
  Sony serial normalization for catalog identity.
- Catalog exclusions use the exact canonical logical path in the same removal
  transaction. The v2 dialog only removes committed items and reports partial
  failures.
</code_context>

<deferred>
## Deferred Work

- Reconciliation of pre-existing production duplicates needs a separately
  reviewed, evidence-backed preview. Similar names and serials are insufficient.
- New automated tests, including synthetic MariaDB lifecycle scenarios, wait
  for post-UAT authorization under the repository testing rule.
</deferred>

# Phase 56 deterministic ZIP64 feasibility record

## Outcome

**GO, conditional on `persisted-capture`.** The current manifest lifecycle can
carry a restart-stable logical ZIP representation, but the present rows do not
carry all evidence required to construct one. Plans 56-02 through 56-06 may
proceed only after the decision gate authorizes a one-time verified source pass
at manifest creation to persist the missing CRC32 and representation fields.

Without that authorization the correct outcome is **STOP**: retain the Phase 55
forward-only attachment response (`Accept-Ranges: none`) and do not claim
archive resume.

This record contains no source paths, game names, or storage mappings.

## Evidence audit

### Existing immutable manifest boundary

`DownloadManifest` persists owner, ROM, expiry, and lifecycle status. Its
components and members persist the selected source relation, destination,
size, SHA-256, quoted strong member snapshot, `mtime_ns`, device, and inode.
`DBDownloadManifestsHandler.create_manifest` locks the selected rows, then
uses the mapping-bound `capture_download_manifest_member` capability to create
that evidence. `get_manifest` expires a valid manifest and rejects members whose
light revalidation detects source change.

Before serving, `preflight_manifest_members` reopens only the active mapping
through `MappingReadContext(mapping.id, mapping.version)`, validates that
context, checks the descriptor's size, mtime, device, and inode against the
persisted snapshot, and closes every preflight descriptor if admission fails.
The direct-transfer lease uses bounded one-mebibyte reads, seeks to the requested
file interval, and releases both descriptor and concurrency slot in `finally`.
These are the appropriate authorization and resource owners for a later archive
interval implementation.

### Current representation is deliberately non-resumable

`manifest_attachment_response` delegates to `stream_authorized_zip`, a
forward-only bounded queue writer. It declares `Accept-Ranges: none`, has no
stable `Content-Length`, and uses the streaming writer rather than a persisted
archive layout. It is therefore not a source for later archive offsets and must
not be retrofitted by replaying a prefix.

The persisted member has no CRC32, archive revision, ordinal, fixed metadata,
or calculated record offsets. `capture_download_manifest_member` currently
fully hashes the source only as SHA-256. Scanner hashing can calculate CRC32 for
some scan products, but `RomComponentManifestMember` and the immutable download
member contract do not persist an authoritative per-member CRC32 for this
purpose. Existing data is consequently insufficient for a restart-stable stored
ZIP representation.

## Approved conditional representation contract

The implementation route is a versioned `ZIP_STORED` ZIP64 representation,
bound to one valid manifest, with exactly one canonical member order. A later
range request must read only intervals that overlap its requested archive bytes.
It may never synthesize or retain a whole archive, nor read a previous archive
prefix merely to reach a later offset.

### Persisted manifest-level facts

Persist on `DownloadManifest` (or an owned one-to-one archive contract row):

- `archive_format_revision`, a fixed supported format identifier;
- `archive_member_count` and `archive_total_size_bytes`;
- an immutable strong archive ETag input digest over the revision and all ordered
  per-entry facts below; and
- the fixed layout policy: stored method, UTF-8 names, fixed DOS timestamp,
  fixed general-purpose flags, fixed external attributes, no data descriptors,
  ZIP64 sentinel and extra-field policy, and empty archive comment.

The ETag is emitted only for this complete persisted revision. A source or
mapping change, expiry, revocation, inaccessible source, or revision mismatch
invalidates the whole representation rather than joining bytes from revisions.

### Persisted ordered-entry facts

Persist one row per selected member, with an explicit unique `ordinal` and the
following immutable facts in addition to existing source identity evidence:

- normalized UTF-8 destination bytes and their encoded length;
- source size and the verified CRC32 captured from that exact source pass;
- `local_header_offset`, `data_offset`, `data_length`, and any fixed local-extra
  length;
- central-directory record offset and length; and
- the manifest-member identity and SHA-256 already bound to source identity.

Ordinals are assigned after the manifest's canonical selection order is fixed,
not by a later database query. Their order is the archive order. The chosen
contract has no data descriptors because CRC32 and sizes are known before the
first response byte.

### Byte layout and length

Each ordinal emits a local file header followed by its UTF-8 filename, required
ZIP64 local extra data, and exactly `size_bytes` source bytes. All entries use
method `ZIP_STORED`; CRC32 and size fields are populated from persisted capture.
Where a field cannot represent the relevant value, its 32-bit field is the ZIP64
sentinel and the required 64-bit value appears in the fixed ZIP64 extra record.

After entry data, emit central-directory records in ordinal order with the same
fixed name, CRC32, size, offset, flags, method, timestamp, attributes, and ZIP64
policy. Finish with ZIP64 end-of-central-directory record, ZIP64 locator, and
the ordinary EOCD record, with an empty comment. The total is the persisted sum
of all record and data lengths. No timestamps, comment, compressor output, or
unordered iteration may influence the bytes.

An interval planner intersects a requested `[start, end]` with fixed record
segments and source-data segments. Fixed record bytes are sliced in memory from
their small deterministic encodings. For a data intersection, a fresh validated
descriptor lease seeks directly to the intersecting member offset and reads only
that bounded length. This survives a service restart because all layout and
source facts are persisted, and it avoids prefix replay and a ZIP cache.

## Capture and lifecycle limits

The sole missing prerequisite is CRC32. At creation, after the existing source
identity checks, the mapping-bound hash capability may make one bounded forward
pass over each selected source to calculate CRC32 while preserving the existing
SHA-256 verification. It must verify the same size, mtime, device, and inode
before and after the pass, then persist the calculated facts transactionally
with the manifest. It writes no ZIP and retains no archive bytes. If that source
pass or persistence cannot complete, creation fails closed and no resumable
attachment is published.

The representation is valid only while its manifest remains `VALID`, the caller
is its owner and may view the ROM, the mapping generation validates, and every
opened descriptor still matches persisted source identity. Manifest expiry,
revocation, source change, mapping invalidation, or a representation-version
mismatch must reject the request before a range body begins. A process restart
does not extend manifest TTL or authorization; it only permits reconstruction of
the already persisted representation.

## Preparation and admission operational contract

`persisted-capture` is deliberately a preparation phase, not hidden attachment
latency. The user-visible click-to-first-byte interval starts with the authorized
selection action and includes selection, authorization, every complete capture
pass, layout/index persistence, archive admission and the first response byte.
An attachment request made after an already completed manifest may separately
report post-manifest response latency, but that number is not click-to-first-byte.

The corrected implementation must bound preparation by explicit configured
request/file/byte deadlines or persist a recoverable preparation state with a
retryable controlled result. It must record preparation duration, index and DB
growth, block size, limiter capacity and cleanup/retention lifetime. A failure,
timeout, changed identity or failed persistence invalidates the incomplete
representation rather than exposing an attachment whose evidence is partial.

Archive admission is also a before-header preparation step. It visits members
sequentially in persisted ordinal order and sends each mapping open, `fstat` and
close through a blocking-worker boundary. It may retain validation scalars but
not an access object per member. The worker closes the active descriptor in
`finally`; the async caller waits for a started worker to finish cleanup on
cancellation before releasing its limiter ownership. This defines a bounded FD
peak independent of member count and avoids NAS I/O on the request event loop.
It does not claim that current code or a historical receipt has already met
this contract.

The selected 4 MiB block is a design value, not an unmeasured universal optimum.
Fresh isolated evidence must justify it against preparation time, NAS-like I/O,
RAM (`block size * queue depth` plus bounded overhead), descriptor peak and
range-read amplification. The required report includes full preparation
click-to-first-byte on the over-4-GiB fixture, separately recorded
post-manifest attachment latency, a controlled slow-source case where feasible,
and index retention/cleanup. No result may substitute an old post-manifest GET
TTFB for these measurements.

## HTTP and client evidence boundary

Plans after this decision must define one full `200`, one current-representation
single-range `206`, controlled invalid-lifecycle or stale-representation `412`,
and unsatisfiable or malformed-range `416` response. `If-Range` may select a
full current response on mismatch only while the manifest remains valid; it must
never combine a stale range with current bytes. Public responses remain opaque
and path-free.

Firefox and Chromium attachment-resume behavior is **live-UAT-only**. This gate
has not run a browser and makes no browser support claim. The unchanged enhanced
File System Access downloader remains the only direct-folder route.

## Unchanged shared-download eligibility

`handler.filesystem.folder_download.SHARED_DOWNLOAD_MINIMUM_SIZE_BYTES` is
`4_000_000_000`. `has_shared_download_single_file` and the response eligibility
helpers use the inclusive `>=` predicate for known non-PC shared-download size;
the preparation flow applies the same boundary through
`scan_folder_download`. The manifest endpoint checks the existing eligibility
before whole-folder creation. This plan changes none of those call sites or the
PC/PS3 exception behavior, and it cannot bypass the predicate.

## Recorded decision

**2026-12-02, job-owner decision: `persisted-capture`.** The job owner approved
one verified mapping-bound source pass at manifest creation to capture CRC32 and
persist the complete representation contract. Subsequent plans may add only this
contract and its deterministic interval delivery. They must fail closed if capture,
persistence, lifecycle validation, or source identity validation cannot complete.

`retain-nonresumable` was not selected. The current Phase 55 forward-only
attachment remains the required controlled fallback for unavailable or invalid
representation evidence.

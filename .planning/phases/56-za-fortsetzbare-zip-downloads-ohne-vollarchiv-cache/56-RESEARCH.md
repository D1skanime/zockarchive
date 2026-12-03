# Phase 56: ZA: Fortsetzbare ZIP-Downloads ohne Vollarchiv-Cache - Research

**Researched:** 2026-12-02
**Domain:** Deterministic, range-addressable ZIP64 representation over immutable manifest sources
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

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

### Deferred Ideas (OUT OF SCOPE)

No desktop-client installation, cross-browser direct-folder output, production
game-data change, main merge, release or beta publication is in this phase.
</user_constraints>

## Project Constraints (from AGENTS.md)

- Work only in the canonical Linux checkout, preserve unrelated worktree changes, and do not touch Team4s, NAS, deployment, or live services. [VERIFIED: AGENTS.md]
- Keep the endpoint thin and place backend business logic in focused handler or utility modules; do not extend a large module monolithically. [VERIFIED: CLAUDE.md, backend-development skill]
- Preserve path-free public contracts, protected routes, visibility and `ROMS_READ` enforcement. [VERIFIED: CLAUDE.md, backend-development skill]
- Any implementation changes require current architecture documentation in the same change. [VERIFIED: CLAUDE.md]
- New runtime modules target 500 logical lines or fewer, and files above 1,000 lines are prohibited absent an explicit exception. [VERIFIED: CLAUDE.md]
- Do not create or run new automated tests before live UAT for this phase. [VERIFIED: 56-CONTEXT.md]
- Browser statements require real browser evidence. The active v2 UI remains the only frontend target. [VERIFIED: CLAUDE.md, 56-CONTEXT.md]

## Summary

The existing attachment endpoint streams an archive through Python `zipfile` to a non-seekable, bounded queue. It correctly avoids a cache and returns `Accept-Ranges: none`, but it has neither a `Content-Length` nor a stable byte representation. Its stream writer uses data descriptors, which are specifically the ZIP mechanism for non-seekable output. It cannot safely implement archive ranges by seeking source files alone. [VERIFIED: repository `backend/utils/streaming_zip.py`, `backend/handler/download_manifest_delivery.py`; CITED: PKWARE APPNOTE 6.3.10]

Use one persisted archive-representation revision per manifest, constructed entirely from already immutable member evidence. Persist a small index of deterministic entry metadata and calculated byte offsets, then synthesize only the requested ZIP byte interval from fixed local headers, source `pread`-style slices, central directory and ZIP64 tail. Do not materialize a ZIP or use the current generic streaming writer for this endpoint. [VERIFIED: repository `DownloadManifestMember` evidence and current source preflight; CITED: PKWARE APPNOTE 6.3.10]

**Primary recommendation:** Add a focused deterministic `ZIP_STORED`/ZIP64 layout module plus a minimal, versioned persisted archive contract bound to one manifest lifecycle, and make the attachment endpoint a strict single-range HTTP representation server. [CITED: PKWARE APPNOTE 6.3.10; CITED: RFC 9110]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Archive layout, CRC and offsets | API / Backend | Database / Storage | The server alone has authorized immutable member evidence and must emit the one selected representation. [VERIFIED: repository manifest model and preflight] |
| Persisted layout revision and lifetime | Database / Storage | API / Backend | A restart-safe representation validator cannot depend on process memory. [VERIFIED: repository persisted manifest lifecycle; ASSUMED] |
| Source descriptor reads and abort cleanup | Database / Storage | API / Backend | Existing mapping capabilities own descriptor authorization and closure. [VERIFIED: repository `download_manifest_preflight.py`, `download_manifest_transfer.py`] |
| Range, ETag and conditional response | API / Backend | CDN / Static | HTTP response semantics belong to the endpoint; proxy must pass through rather than re-buffer. [CITED: RFC 9110; VERIFIED: repository nginx template] |
| Standard attachment download | Browser / Client | API / Backend | The browser consumes one attachment; it must not construct a second folder downloader. [VERIFIED: 56-CONTEXT.md, repository queue] |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---|---|---|---|
| Python standard-library `struct`, `zlib`, `os` | Python runtime | Encode fixed little-endian ZIP records, CRC32, bounded descriptor reads. | No external package is required for this narrow binary format contract. [VERIFIED: repository Python runtime and current `zipfile` use] |
| FastAPI / Starlette streaming response | Existing repository dependency | Send a known-length response body with request headers. | The protected endpoint already uses this response path. [VERIFIED: repository endpoint and delivery handler] |
| SQLAlchemy / Alembic | Existing repository dependency | Persist a manifest-bound representation revision and index if schema persistence is required. | The immutable manifest lifecycle is already modelled here. [VERIFIED: repository model and handler] |

### Supporting

| Library | Version | Purpose | When to Use |
|---|---|---|---|
| Existing `MappingReadContext` and download capabilities | Repository internal | Reopen only authorized source descriptors and revalidate current structural identity. | Every archive request, before emitting any bytes. [VERIFIED: repository preflight and transfer modules] |
| Existing bounded `ConcurrencyLimiter` | Repository internal | Bound simultaneously open source reads. | Archive request admission and per-request source descriptor ownership. [VERIFIED: repository `download_manifest_transfer.py`] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|---|---|---|
| Persisted deterministic layout | Whole-archive cache | A materialized cache makes ordinary Range easy, but violates D-08 and Phase 55's boundary. [VERIFIED: 56-CONTEXT.md, 55-CONTEXT.md] |
| Stored ZIP entries | Deflated ZIP entries | Compression requires a reproducible compressor stream and makes a source-byte to archive-byte seek mapping unavailable without a much larger block index. [CITED: PKWARE APPNOTE 6.3.10; ASSUMED] |
| Precomputed CRC32 from immutable manifest evidence | Recompute CRC for a later range | Recomputing requires reading the complete member prefix or file and breaks the no-prefix-reread requirement. [CITED: PKWARE APPNOTE 6.3.10; VERIFIED: D-08] |

**Installation:** No new external package. [VERIFIED: research conclusion]

## Architecture Patterns

### System Architecture Diagram

```text
Authenticated attachment request
  -> manifest owner, visibility, lifecycle and source revalidation
  -> persisted archive format/revision + calculated layout index
  -> evaluate If-Range, then one byte range
      -> valid current representation: 200 full / 206 slice
      -> invalid precondition, expiry, source change: controlled 412
      -> syntactically invalid or unsatisfiable range: 416
  -> interval planner
      -> fixed local-header / central-directory / ZIP64 bytes from index
      -> only intersecting source data via bounded descriptor reads
  -> backpressure-aware response, cleanup on completion or disconnect
  -> nginx with request and response buffering disabled
```

The ZIP specification orders local header, file data, optional descriptor, central directory, ZIP64 end records and EOCD. The proposed layout deliberately omits descriptors because all size and CRC values are already known before the first byte is sent. [CITED: PKWARE APPNOTE 6.3.10]

### Recommended Project Structure

```text
backend/
├── handler/download_manifest_delivery.py       # thin HTTP-response assembly
├── handler/database/download_manifests_handler.py # lifecycle + persisted contract
├── handler/filesystem/download_manifest_transfer.py # validated, bounded source leases
└── utils/deterministic_zip64.py                # record encoding, layout/index, interval stream
```

Use a new focused utility rather than growing `streaming_zip.py`: its responsibility is a forward-only non-seekable producer, whereas this phase requires a seekable logical representation. [VERIFIED: repository `streaming_zip.py`; ASSUMED]

### Pattern 1: Deterministic stored-entry ZIP64 layout

**What:** Build the archive layout once from a canonical manifest member order and immutable values: normalized UTF-8 destination bytes, `ZIP_STORED`, a fixed DOS timestamp, fixed flags/attributes, precomputed CRC32, size, ZIP64 extra-field policy, no data descriptor, empty archive comment, and fixed archive-format revision. Persist exactly the metadata needed to recompute total length, local-header offset, source-data interval and central-directory offset after a restart. [CITED: PKWARE APPNOTE 6.3.10; ASSUMED]

**When to use:** Only the manifest attachment representation. Direct manifest-member transfers retain their established member snapshot/range protocol. [VERIFIED: repository endpoint contract]

**Critical feasibility gate:** Existing `DownloadManifestMember` persists SHA-256, size, destination and identity evidence, but not CRC32 nor an archive-format revision/index. Therefore the existing schema alone is insufficient for deterministic no-prefix-reread archive resume. Add only the minimal persisted archive revision and per-entry layout/CRC fields, or fail manifest creation when these cannot be captured. [VERIFIED: repository model; ASSUMED]

### Pattern 2: Interval composition, never replay

For `Range: bytes=a-b`, calculate the intersection of `[a,b]` with each fixed record and entry data interval. Emit generated record fragments directly, and seek/read only the corresponding fragment of each selected source descriptor. Do not generate bytes `0..a-1`, even transiently. [CITED: RFC 9110; ASSUMED]

The existing member lease seeks one descriptor to an offset and streams bounded chunks, which is the reusable lower-level read behavior. Archive code needs a multi-entry equivalent that closes every lease on cancellation. [VERIFIED: repository `download_manifest_transfer.py`, `streaming_zip.py`]

### Pattern 3: Representation-bound HTTP conditionals

Define the attachment ETag as a quoted strong hash over an explicit archive-format revision plus manifest ID, ordered member public IDs, destination bytes, sizes, SHA-256 values, CRC32 values and all fixed ZIP metadata. It must change when any output byte could change. Treat a manifest transition, authorization failure, source revalidation failure, or representation mismatch as no current representation, never as a different representation that can complete an old partial download. [CITED: RFC 9110; ASSUMED]

Implement only one `bytes` range per request. Multiple ranges add multipart framing and range-amplification complexity without an acceptance need. [CITED: RFC 9110; ASSUMED]

### HTTP response matrix

| Request state | Response | Required behavior |
|---|---|---|
| No `Range`, valid representation | `200` | Full body, exact `Content-Length`, `ETag`, `Accept-Ranges: bytes`, attachment disposition, `Cache-Control: no-store`, and no source path. [CITED: RFC 9110; ASSUMED] |
| Valid one-range, no `If-Range` | `206` | Exact `Content-Range`, matching length and the same strong ETag. [CITED: RFC 9110] |
| Valid one-range, matching strong `If-Range` | `206` | Same as valid range. Weak ETags are not accepted. [CITED: RFC 9110] |
| Valid range, nonmatching `If-Range`, still valid representation | `200` | Ignore Range and return a new full representation, as RFC 9110 requires. [CITED: RFC 9110] |
| Any `If-Match` mismatch, or expired/revoked/changed/inaccessible representation | `412` | Controlled, path-free failure. This is product policy needed to prevent joining revisions. [CITED: RFC 9110; VERIFIED: 56-CONTEXT.md] |
| Bad syntax, multiple range, suffix range if unsupported, or unsatisfiable range | `416` | Include `Content-Range: bytes */<length>` only when the selected current representation length is safely known; never disclose source details. [CITED: RFC 9110; ASSUMED] |

### Anti-Patterns to Avoid

- **Retrofitting `Range` to the current queue ZIP:** Its data descriptors, dynamically discovered CRC and absent total length mean the same request need not map to the same byte representation. [VERIFIED: repository streaming ZIP; CITED: PKWARE APPNOTE 6.3.10]
- **Use filesystem mtime as archive timestamp:** It lets a source metadata change alter bytes without a clear archive-layout revision. Use one fixed documented timestamp instead. [ASSUMED]
- **Compute CRC at resumed delivery:** This requires a full scan or prefix read, defeating D-08. Capture it while creating the immutable manifest or reject creation. [ASSUMED]
- **Trust browser-native resume as proof:** Browser handling differs and standard attachment resumption must be demonstrated in each claimed browser, not inferred from 206 alone. [VERIFIED: D-12]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---|---|---|---|
| Manifest authorization and source paths | New path resolver or public paths | Existing manifest lookup, visibility guard, mapping-bound capabilities | Prevents foreign access and source-path disclosure. [VERIFIED: repository endpoint and preflight] |
| ZIP compression | A bespoke compression/index protocol | `ZIP_STORED` entries | Stored data permits direct source slices and deterministic offsets. [CITED: PKWARE APPNOTE 6.3.10; ASSUMED] |
| General ZIP writer | A second generic streaming ZIP abstraction | Small fixed-record encoder for the narrowly specified deterministic stored ZIP64 format | General writers hide timestamp, descriptor and ZIP64 choices needed for byte identity. [VERIFIED: current `zipfile` writer behavior; ASSUMED] |
| Range parsing | Permissive ad-hoc parser | A deliberately strict, tested single-byte-range parser based on the existing direct-transfer boundary | Range grammar and status semantics have edge cases. [CITED: RFC 9110; VERIFIED: existing direct transfer] |

**Key insight:** This phase is not "make a stream resumable". It is "publish a stable, finite HTTP representation whose ZIP bytes can be regenerated from immutable source slices." [CITED: RFC 9110; ASSUMED]

## Common Pitfalls

### Pitfall 1: ZIP64 threshold is not just total archive size
**What goes wrong:** A member, local-header offset, central-directory offset or count exceeds classic 32-bit fields, but the generated headers omit required ZIP64 sentinel values and extra records. [CITED: PKWARE APPNOTE 6.3.10]
**How to avoid:** Encode and verify the APPNOTE ZIP64 rules for every entry and archive-level record, and use 64-bit Python integers throughout offset calculations. Force an over-4-GiB synthetic member in evidence. [CITED: PKWARE APPNOTE 6.3.10; VERIFIED: D-10]

### Pitfall 2: Layout varies invisibly
**What goes wrong:** Ordering, timestamps, flags, platform attributes, filename encoding, extra fields or archive comment vary per request and invalidate a partial file under the same URL. [CITED: PKWARE APPNOTE 6.3.10; ASSUMED]
**How to avoid:** Version and persist all byte-affecting choices, include them in the strong ETag input, and have a binary-layout inspection witness. [CITED: RFC 9110; ASSUMED]

### Pitfall 3: Correct HTTP status, mixed archive bytes
**What goes wrong:** The endpoint checks only the manifest row once and reopens changed sources while serving a later range. [VERIFIED: D-05]
**How to avoid:** Revalidate lifecycle, owner, visibility, mapping generation and every intersecting source before response headers. Bind all response bytes to one persisted representation hash. [VERIFIED: repository manifest lifecycle and preflight; ASSUMED]

### Pitfall 4: Descriptor leak or read amplification on abort
**What goes wrong:** A range spanning entries leaves descriptors open after browser cancellation or reads every earlier member while locating the requested offset. [VERIFIED: D-08]
**How to avoid:** Hold only intersecting descriptors, read fixed-size chunks under backpressure, close all leases in `finally`, and instrument source read offsets and open-descriptor count. [VERIFIED: current stream cleanup pattern; ASSUMED]

### Pitfall 5: Proxy masks stream behavior
**What goes wrong:** Application streaming is bounded but nginx buffers it upstream or an infrastructure timeout ends long requests. [VERIFIED: D-09]
**How to avoid:** Preserve existing `/api` `proxy_request_buffering off`, `proxy_buffering off` and 300-second read/send timeouts in the evidence; document that the timeout bounds a continuous connection and a resume remains limited by manifest TTL and authorization. [VERIFIED: nginx template, backend config]

## Code Examples

### Canonical interval planning

```python
# Source: PKWARE APPNOTE 6.3.10 and repository range-lease pattern
def intersect(start: int, end: int, segment_start: int, segment_end: int):
    left = max(start, segment_start)
    right = min(end, segment_end)
    return None if left > right else (left, right)

# Each persisted entry provides: local_header_start, data_start, data_length.
# A matching data slice reads only source_offset = left - data_start.
```

### Strong conditional range flow

```python
# Source: RFC 9110 sections 13.1.5, 14.1 and 14.4
representation = revalidate_manifest_and_layout(manifest_id, user_id)
if if_match and if_match != representation.etag:
    raise controlled_412()
if if_range and if_range != representation.etag:
    return full_200(representation)
start, end = parse_single_range(range_header, representation.content_length)
return partial_206(representation, start, end)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|---|---|---|---|
| Forward-only, descriptor-backed streaming ZIP | Persisted deterministic stored ZIP64 representation with interval serving | This phase | Makes offsets and `Content-Length` calculable without archive materialization. [VERIFIED: current repository behavior; ASSUMED] |

**Deprecated/outdated:**
- The current `stream_authorized_zip` attachment model is correct for non-resumable standard delivery, but must remain separate from the seekable representation path. [VERIFIED: repository code and architecture docs]

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|---|---|---|
| A1 | A persisted per-entry CRC32 and byte-layout contract is the minimal practical way to avoid prefix rereads. | Architecture Patterns | Schema scope or creation cost may require a different bounded index. |
| A2 | Fixed `ZIP_STORED` entries are acceptable for the user-facing standard attachment. | Standard Stack | Archive size can be larger than a compressed archive. |
| A3 | One fixed DOS timestamp, attributes and explicit UTF-8 flag can be chosen compatibly with required browser extraction. | Architecture Patterns | Browser/extractor compatibility needs fixture proof. |
| A4 | Source descriptors can be reopened after preflight and safely seeked for individual archive intervals without changing current storage semantics. | Architecture Patterns | Mapping capability APIs may need a dedicated multi-source lease. |
| A5 | A controlled `412` for lifecycle/source failure plus normal RFC `If-Range` `200` fallback yields the intended no-mixing policy. | HTTP response matrix | Exact product behavior must be locked in endpoint evidence. |

## Open Questions (RESOLVED)

1. **CRC32 capture methodology, disposition: Plan 56-01 feasibility gate, fail closed.**
   - Plan 56-01 must identify one existing capture point that can obtain CRC32 and the immutable source identity under the same mapping authority, then revalidate that identity immediately before persistence. The selected method may use an existing scan-time value or one bounded manifest-creation pass, but it must not calculate CRC while serving a later range. [VERIFIED: D-04, D-08]
   - If Plan 56-01 cannot demonstrate that the capture point has the required pre-capture, post-capture and pre-persist identity checks, the phase stops at the gate. It must not create a resumable representation, substitute a best-effort checksum or defer integrity enforcement to streaming. [VERIFIED: D-04 through D-08]
2. **Persisted index form, disposition: Plan 56-01 feasibility gate, fail closed.**
   - Plan 56-01 must lock one bounded manifest-owned contract before schema work: archive-format revision and strong-ETag inputs, canonical ordinal and destination bytes, CRC32, member sizes, fixed ZIP metadata and enough offsets/lengths or deterministic derivation inputs to render local records, source intervals and the ZIP64 central-directory tail after restart. [VERIFIED: D-04, D-08]
   - If this exact contract cannot be represented with existing ownership/lifecycle boundaries and a cross-dialect migration without source paths, cached ZIP bytes or a parallel manifest, the phase stops at the gate. Plan 56-03 must not guess an index shape or silently weaken restart-safe range delivery. [VERIFIED: repository manifest lifecycle; D-04 through D-08]
3. **Navigated browser attachment resume, disposition: pending external end-of-phase Human UAT.**
   - Firefox and Chromium outcomes remain unverified until the central end-of-phase live UAT separately observes each browser against the isolated synthetic fixture, records headers and final extraction/hash results, and reports any limitation as a result rather than fabricating resume behavior. No browser automation or browser check is part of the implementation plans. [VERIFIED: D-12]

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|---|---|---|---|---|
| Python | Backend format encoder | ✓ | 3.10.12 | Repository target requires Python 3.13+, so do not use this host version as compatibility proof. [VERIFIED: local probe, CLAUDE.md] |
| `uv` | Backend static validation | ✓ | 0.12.3 | — [VERIFIED: local probe] |
| Node.js | Frontend typecheck/build | ✓ | v24.19.0 | — [VERIFIED: local probe] |
| npm | Frontend build | ✓ | 11.17.0 | — [VERIFIED: local probe] |
| Trunk | Scoped lint/format | ✓ | 1.25.0 | — [VERIFIED: local probe] |
| nginx configuration | Proxy behavior review | ✓ | Repository template present | No live proxy behavior is proven by template inspection. [VERIFIED: repository nginx template] |

**Missing dependencies with no fallback:** None for planning. [VERIFIED: local probe]

**Missing dependencies with fallback:** A live Firefox/Chromium UAT environment is not established by this research; it is deferred by D-12. [VERIFIED: 56-CONTEXT.md]

## Validation Architecture

### Test Framework

| Property | Value |
|---|---|
| Framework | pytest (existing backend suite), Vitest (existing frontend suite). [VERIFIED: CLAUDE.md] |
| Config file | Existing repository test infrastructure. [VERIFIED: CLAUDE.md] |
| Quick run command | `cd backend && uv run pytest backend/tests/handler/test_download_manifest_delivery.py` (only after UAT authorization permits tests). [VERIFIED: repository test file, D-12] |
| Full suite command | `trunk check`, plus affected backend/frontend suites when permitted. [VERIFIED: CLAUDE.md, D-12] |

### Phase Requirements → Test Map

No formal requirement IDs are assigned in `ROADMAP.md`; this phase is constrained by D-01 through D-12. [VERIFIED: ROADMAP.md, 56-CONTEXT.md]

| Behavior | Evidence Type | Pre-UAT command or method | Status |
|---|---|---|---|
| ZIP local headers, offsets, CRC, central directory and ZIP64 tail are reproducible | Isolated synthetic protocol measurement | Binary inspector plus two equivalent layout renders, no new test suite. [ASSUMED] | Required |
| `200`/`206`/`412`/`416` and `If-Range` behavior | Non-browser protocol measurement | Authenticated HTTP calls against isolated synthetic fixture, no new automated tests. [VERIFIED: D-11, D-12] | Required |
| >4 GiB resume without prefix replay | Instrumented synthetic measurement | Record source read intervals, TTFB, RSS and temporary/durable disk use. [VERIFIED: D-10, D-11] | Required |
| Extraction equivalence | Isolated fixture | Compare path, size and cryptographic hash after extraction. [VERIFIED: D-10] | Required |
| Firefox/Chromium attachment resume | Live UAT | Only mark verified after genuine browser execution. [VERIFIED: D-12] | UAT |

### Wave 0 Gaps

- [ ] No new automated tests before live UAT. Preserve this as an explicit plan gate, not an omission. [VERIFIED: D-12]
- [ ] Define a disposable synthetic-fixture and measurement script protocol, but do not create or execute it before the phase permits it. [VERIFIED: D-10, D-12]

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---|---|---|
| V2 Authentication | Yes | Existing protected route and manifest owner filter. [VERIFIED: repository endpoint and handler] |
| V3 Session Management | Yes | Existing request identity and lifetime-bound manifest authorization. [VERIFIED: repository endpoint and manifest model] |
| V4 Access Control | Yes | `ROMS_READ`, visibility masking, owner-scoped manifest lookup. [VERIFIED: repository endpoint] |
| V5 Input Validation | Yes | Strict single-range parser, opaque IDs only, controlled errors. [CITED: RFC 9110; VERIFIED: repository patterns] |
| V6 Cryptography | Yes | Existing SHA-256 evidence and a strong ETag derived from byte-affecting representation metadata. Do not invent cryptography beyond standard SHA-256. [VERIFIED: repository evidence; ASSUMED] |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---|---|---|
| Foreign manifest or hidden ROM access | Elevation of privilege | Owner-scoped lookup and existing visibility assertion before any source preflight. [VERIFIED: repository endpoint tests] |
| Path disclosure through errors or ZIP names | Information disclosure | Persisted normalized destination only, opaque public IDs, generic 404/412 response details. [VERIFIED: repository code and endpoint tests] |
| Revision mixing during resume | Tampering | Strong representation ETag, lifecycle revalidation and no range result from a changed source. [VERIFIED: D-04 through D-07; ASSUMED] |
| Range amplification / descriptor exhaustion | Denial of service | Single range only, bounded chunking, existing concurrency limiter, `finally` cleanup. [CITED: RFC 9110; VERIFIED: repository transfer/stream patterns] |
| Proxy archive buffering | Denial of service | Keep nginx buffering disabled and measure disk/RSS in an isolated run. [VERIFIED: nginx template, D-09 through D-11] |

## Sources

### Primary (HIGH confidence)
- [PKWARE APPNOTE 6.3.10](https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT), ZIP local-header, descriptor, central-directory and ZIP64 record rules checked.
- [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html), `Range`, `Content-Range`, `If-Range`, 206 and 416 semantics checked.
- [Python `zipfile` documentation](https://docs.python.org/3/library/zipfile.html), ZIP64 and `ZIP_STORED` behavior checked.
- Repository sources listed in `56-CONTEXT.md`, current manifest lifecycle, descriptor evidence, forward-only ZIP stream, endpoint and proxy configuration checked.

### Secondary (MEDIUM confidence)
- None.

### Tertiary (LOW confidence)
- None. All design choices not established by a source are explicitly tagged `[ASSUMED]`.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, this reuses repository dependencies and adds no package. [VERIFIED: repository inspection]
- Architecture: HIGH for the need for a distinct deterministic representation, MEDIUM for the exact persisted index shape pending scan-evidence inspection. [VERIFIED: repository code; CITED: PKWARE APPNOTE 6.3.10]
- Pitfalls: HIGH, based on current implementation limits, ZIP format specification and HTTP semantics. [VERIFIED: repository code; CITED: PKWARE APPNOTE 6.3.10; CITED: RFC 9110]

**Research date:** 2026-12-02
**Valid until:** 2027-01-01, stable file-format and HTTP specifications; re-check repository state before implementation. [ASSUMED]

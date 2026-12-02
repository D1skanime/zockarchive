---
type: quick
id: 261202-l7r
slug: phase-56-integrity-review-bind-resume-sn
status: planned
scope: phase-56-resume-snapshot-integrity-and-evidence-accuracy
product_code_changes: allowed
files_modified:
  - backend/models/download_manifest.py
  - backend/alembic/versions/0151_bind_download_manifest_archive_snapshot.py
  - backend/handler/database/download_manifest_preflight.py
  - backend/handler/database/download_manifests_handler.py
  - backend/handler/filesystem/download_manifest_transfer.py
  - backend/handler/filesystem/roms_handler.py
  - backend/handler/download_manifest_delivery.py
  - backend/utils/deterministic_zip64.py
  - backend/tools/measure_deterministic_zip64_delivery.py
  - docs/BACKEND_ARCHITECTURE.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md
must_haves:
  truths:
    - "A resumable ZIP representation is served only from a storage-backed immutable source generation that is bound to the persisted manifest; a same-size, same-mtime, same-device and same-inode byte replacement cannot be resumed under the old ETag."
    - "A mapping without an enforceable immutable-generation read capability fails closed for deterministic attachment resume instead of claiming that SHA-256 or descriptor metadata proves an unchanged later source."
    - "An early EOF while a direct member or archive interval still has requested bytes invalidates the affected representation and cannot be recorded as a completed transfer."
    - "Pre-UAT evidence describes only the direct isolated API path that was actually run; proxy buffering/cache behavior remains unmeasured unless a real configured proxy is started and inspected."
  artifacts:
    - path: backend/handler/filesystem/download_manifest_transfer.py
      provides: "Exact-length interval reads and source-generation-bound archive leases"
    - path: backend/handler/database/download_manifest_preflight.py
      provides: "Fail-closed resume admission for a captured immutable source generation"
    - path: backend/alembic/versions/0151_bind_download_manifest_archive_snapshot.py
      provides: "Persistent representation binding for the immutable source-generation contract"
    - path: docs/BACKEND_ARCHITECTURE.md
      provides: "Accurate immutable-generation, EOF and proxy-evidence contract"
  key_links:
    - from: backend/handler/database/download_manifests_handler.py
      to: backend/handler/filesystem/roms_handler.py
      via: "capture and reopen of the same storage-backed immutable generation"
      pattern: "immutable.*generation|snapshot"
    - from: backend/handler/download_manifest_delivery.py
      to: backend/handler/filesystem/download_manifest_transfer.py
      via: "typed early-EOF/source-change failure invalidates lifecycle before completion attribution"
      pattern: "ArchiveManifestSourceChanged|SOURCE_CHANGED"
---

# Quick Plan: Bind Resume to an Enforceable Source Snapshot

## Boundary and non-negotiable conclusion

This Quick addresses CR-01, CR-02 and WR-01 in the Phase 56 review. It extends
the existing downloader and persisted-manifest pipeline only. It does not add a
second downloader, a ZIP cache, a source copy, a browser harness, automated
tests, test fixtures, CI target, production/NAS access, or proxy deployment.

The already captured member SHA-256 remains useful capture evidence and is part
of the representation validator, but it is **not** a safe later-read validator
by itself: recomputing it before a resumed offset would reread the preceding
gigabytes, while a bounded hash cannot detect arbitrary same-metadata mutation.
The implementation must therefore use one exact contract: the mapping's read
capability returns an opaque, storage-provided immutable-generation/snapshot
handle at capture and can reopen that same generation for every later request.
The handle is persisted as opaque identity data, compared by the storage layer,
and never exposed in headers or errors. If the configured storage backend cannot
provide and enforce that contract, deterministic resumable attachment creation
or preflight must fail closed with the existing controlled unavailable/source-
changed lifecycle outcome. Descriptor facts remain a defense-in-depth check,
not the proof of content immutability. This is compatible with service restart,
does not retain descriptors, and avoids both a whole-archive cache and prefix
rereads on resume.

## Tasks

1. **Persist and enforce one storage-backed immutable-generation binding**

   Modify `backend/models/download_manifest.py`, add the narrowly scoped
   `0151_bind_download_manifest_archive_snapshot.py` migration, and update
   `backend/handler/database/download_manifests_handler.py`,
   `backend/handler/database/download_manifest_preflight.py`,
   `backend/handler/filesystem/roms_handler.py`,
   `backend/handler/filesystem/download_manifest_transfer.py`, and
   `backend/utils/deterministic_zip64.py`.

   - Define the smallest mapping-read capability contract that obtains an
     opaque immutable generation at manifest capture and reopens exactly that
     generation for a later member offset. Persist only non-path, non-secret
     identity data needed for this capability and include the captured member
     SHA-256 values plus immutable-generation binding in the deterministic
     archive validator input. Do not use size, mtime, device, inode, CRC32, a
     bounded hash, or a newly materialized source copy as the authoritative
     later-read proof.
   - Keep the existing one capture-time source pass for CRC32/SHA-256. Later
     Range requests must open the captured generation and seek directly to the
     requested member-relative offset. They must not calculate a whole member
     hash, read a prefix, or materialize a ZIP/archive before `206` bytes.
   - Make unsupported mutable filesystem mappings explicitly unavailable for
     the resumable deterministic representation. Preserve existing forward
     streaming or other pre-existing routes only where their own contracts
     already apply, but never emit `Accept-Ranges: bytes` or retain the old
     strong ETag for an unbound mutable source. Capture, preflight, service
     restart, `If-Range`, source removal and source generation mismatch must
     all resolve through the existing controlled lifecycle error path without
     emitting replacement bytes.
   - Update the existing architecture documentation with the precise
     capability boundary, captured SHA-256's role, no-prefix-read property,
     restart behavior and fail-closed limitation. Keep production files within
     repository line limits by extracting a focused capability helper if the
     existing transfer module would otherwise exceed its allowed growth.

2. **Reject premature EOF and preserve lifecycle-attribution correctness**

   Modify `backend/handler/filesystem/download_manifest_transfer.py` and
   `backend/handler/download_manifest_delivery.py`.

   - Make both `DownloadManifestTransferLease.iter_chunks()` and
     `ArchiveManifestTransferLease.iter_chunks()` raise the same typed
     source-change/read failure when `os.read()` returns no bytes while a
     positive remainder is still required. Always close the descriptor and
     release the limiter in `finally`.
   - Ensure the delivery adapter treats this failure as incomplete: invalidate
     the resume representation through the existing manifest lifecycle path,
     avoid `completed=True` or served-transfer attribution, terminate the
     response iterator/connection without a second HTTP status, and leave no
     descriptor open. Do not weaken authorization, range parsing, existing
     `206` semantics, or backpressure behavior.
   - Use the existing isolated manual measurement harness only to exercise the
     controlled early-EOF and source-generation-mismatch paths, including a
     resume-shaped `Range` plus original `If-Range` request. The receipt must
     record redacted status/lifecycle results, exact requested-versus-delivered
     length, no mixed bytes, no prefix source-read interval, and descriptor
     cleanup. It must fail instead of publishing success if any byte-count or
     lifecycle assertion is missing.

3. **Narrow technical evidence to what the isolated run really observes**

   Modify `backend/tools/measure_deterministic_zip64_delivery.py`,
   `docs/BACKEND_ARCHITECTURE.md`,
   `.planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md`,
   and `.planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md`.

   - Remove every claim that the manual direct-API harness inspected or proved
     a proxy cache. It may inspect only the actual isolated application process
     and application-owned temporary/cache locations used by that process,
     recording redacted counts and byte totals. Mark proxy buffering/cache as
     unmeasured in this run, and document the production proxy configuration
     requirement separately without claiming it was exercised.
   - Run the manual synthetic harness after the product change against a fresh
     direct-child `$TMPDIR` root and disposable Compose resources. Publish
     evidence only if it completes successfully, records the immutable-
     generation decision and controlled failures, reports no application-side
     archive retention, and removes all job-owned resources. Do not expose
     paths, IDs, credentials or environment values. If the selected local
     storage cannot supply an immutable-generation capability, publish the
     controlled unavailable result and retain the explicit feature limitation
     rather than fabricating a resumable success.
   - Update factual evidence only after that command. Browser, Firefox,
     Chromium, handheld and enhanced-downloader UAT entries remain pending.

## Verification

- Run only targeted static/build checks for the touched backend code and
  documentation, for example `trunk check` on the changed Python and Markdown
  files plus the project-prescribed typecheck/build commands. Do not create or
  execute pytest, Vitest, Playwright, Storybook, full test suites, guard tests
  or browser automation before live UAT.
- Run the existing isolated synthetic measurement tool once with a fresh
  direct-child `$TMPDIR` root. Inspect its redacted receipt for source-
  generation-bound admission or the deliberate fail-closed limitation, a real
  `Range` plus original `If-Range` mismatch result, an early-EOF controlled
  failure with exact incomplete length, no prefix reread at the >4 GiB offset,
  no app-side retained archive, and successful cleanup.
- Inspect `git diff --check`, `git status --short`, and the intended diff.
  Preserve unrelated worktree changes, especially the pre-existing Phase 56
  research edit. Confirm no secrets, `.env` values, production paths, browser
  claims, test files, source-cache implementation, or proxy-success claims.

## Acceptance Criteria

- A same-metadata byte replacement cannot be served or resumed under the old
  deterministic ZIP ETag. The storage backend either reopens the captured
  immutable generation or the route refuses resumable delivery safely.
- An early EOF cannot be marked complete or attributed as served, and all
  descriptor/limiter ownership is released on that path.
- The manual evidence no longer represents self-created proxy directories as
  inspected proxy behavior. It claims only the direct isolated API and actual
  app-side locations, with proxy verification honestly unmeasured.
- Verification remains limited to targeted checks, build/typecheck and the
  manual isolated protocol measurement. Browser and automated test evidence is
  not claimed before the human live UAT.

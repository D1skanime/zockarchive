# Phase 56: Pre-UAT Technical Evidence

## Current receipt status

The only current evidence run for the verified-block implementation is an
isolated manual harness invocation on 2026-12-02. It created a fresh
non-zero synthetic PS3 fixture with 50 members, including a
4,300,210,176-byte individual member, under a job-owned `$TMPDIR` child.
Both attempts stopped at the disposable-services stage with the sanitized
diagnostic `runtimeerror-disposable services did not become ready`.

Both attempts removed their fixture roots and Compose volumes. No application
process, proxy, NAS path, production data or persistent stack was used or left
running. The browser result remains `not-run`.

## NOT RUN

Because the disposable MariaDB, PostgreSQL and Redis services did not become
ready, this receipt contains no claim for any application protocol behavior.
The following evidence is **NOT RUN** for the current verified-block code:

- manifest capture and its click-to-first-byte preparation time;
- actual index/database footprint, attachment latency, RSS and FD maxima;
- archive extraction and source versus extracted SHA-256 inventory;
- 200, 206, 412 and 416, matching or stale `If-Range`, expiry, rights and restart;
- range reads over 4 GiB, ZIP header/central-directory boundaries, cancellation
  and four-request backpressure;
- equal-size/reset-mtime mutation, missing/truncated blocks, mutation during
  capture, before block read, and after a verified block is buffered;
- direct application temporary/cache inspection and proxy behavior.
- descriptor peak with thousands of selected members during sequential
  off-loop archive admission, including cancellation while a worker is active;
- slow-source responsiveness for a concurrent authorized request, complete
  preparation-plus-first-byte time from selection through the first response
  byte, with attachment-only latency reported separately;
- index retention/cleanup and 21 GiB scalability for the corrected
  persisted-capture contract.

Historical receipts describe an earlier implementation and are deliberately
not reproduced here as acceptance evidence. The current harness is prepared to
measure the listed cases only after its isolated services become ready.

## Contract recorded in code, not runtime proof

The current attachment implementation uses the persisted 4 MiB SHA-256 index:
each requested source block is read in full into a bounded worker buffer,
hashed, closed, and only then sliced to the async response. A mismatch, short
read or mapping failure invalidates the representation. This is static-code
and scoped-lint/compile evidence only, not a replacement for the unavailable
runtime receipt.

The current synchronous admission and all prior receipts predate CR-01/WR-01
implementation. They are historical diagnostics only and must not be reported
as current evidence for bounded descriptor ownership, off-loop preflight,
preparation waiting time or a fresh verified-block delivery result.

## Browser UAT remains pending

Firefox, Chromium and handheld download-manager behavior were not run. Standard
delivery remains a ZIP attachment that the user extracts manually; the existing
capability-detected folder downloader remains separate.

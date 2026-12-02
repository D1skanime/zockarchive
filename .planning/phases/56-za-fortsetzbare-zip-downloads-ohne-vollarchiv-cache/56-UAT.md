# Phase 56 Central End-of-Phase Browser UAT

Status: pending external end-of-phase UAT. This protocol is the only authority
that may change the Firefox or Chromium rows in `56-VERIFICATION.md`.

## Scope and safety

Use the same isolated synthetic PS3 fixture recorded in
`56-PRE-UAT-EVIDENCE.md`, not a production game, NAS path, real library item,
credential, or opaque identifier. Keep captures redacted. The fixture must
contain `PS3_DISC.SFB`, `PS3_GAME/USRDIR`, nested non-empty files, and one
member larger than 4 GiB. Run bounded, isolated requests only.

Historical receipts do not establish protocol observations for the current
verified-block implementation. Before either browser protocol begins, retain a
fresh isolated current-code HTTP receipt. It must record the actual attachment
response and any Range or conditional behavior without treating it as browser
download-manager evidence. Do not infer a browser pass from an HTTP receipt.

## Evidence to retain for each browser

For Firefox and Chromium independently, record:

- Browser version, platform, isolated fixture revision, start/end timestamps,
  and a non-secret attachment identifier.
- The initial attachment response status, quoted strong ETag, `Content-Length`,
  `Accept-Ranges`, and `Content-Disposition` headers.
- The nonzero interruption point. It must be beyond 4 GiB where the browser and
  fixture make that feasible.
- Resume request and response headers, including `Range`, `If-Range`, ETag,
  status, and `Content-Range` when the browser sends or accepts a range.
- A filesystem inspection showing that the server did not create or retain a
  ZIP archive. Do not record actual source-library paths.
- Final ZIP extraction comparison of relative paths, sizes, and cryptographic
  hashes against the fixture inventory.

If a browser declines to resume a navigated attachment, record that behavior as
a failure or limitation. Never fabricate a Range request, an `If-Range` header,
or a successful resume on the browser's behalf.

## Firefox protocol

1. Start the ordinary standard ZIP attachment download from the isolated
   fixture and capture the initial response evidence.
2. Interrupt it after recording a nonzero received point, beyond 4 GiB where
   feasible. Preserve the partial download only as long as needed for the
   isolated check.
3. Ask Firefox to resume through its normal download manager. Capture the next
   request and response and compare the ETag with the initial one. A valid
   browser-driven resume must retain the same strong ETag and use a valid range
   with `If-Range` behavior consistent with the fresh current-code HTTP
   contract.
4. Change or expire the isolated source after interruption, then repeat the
   resume attempt. Confirm the result fails in a controlled way rather than
   joining bytes from revisions. Record the response without source paths.
5. Inspect the server's isolated output area for absence of a materialized ZIP.
   Extract a completed attachment and compare fixture paths, sizes, and hashes.
6. Enter the result in the Firefox row of `56-VERIFICATION.md`, retaining any
   limitation or failed condition verbatim.

## Chromium protocol

1. Repeat the Firefox protocol using Chromium's ordinary standard attachment
   download and Chromium's own download manager.
2. Record Chromium's actual resume choice separately. Firefox evidence cannot
   substitute for Chromium evidence.
3. Enter the result in the Chromium row of `56-VERIFICATION.md`, retaining any
   limitation or failed condition verbatim.

## Direct-folder and fallback preservation

Run these as separate smoke checks. They do not turn standard attachments into
direct folder output.

1. In a browser with File System Access support, select the existing enhanced
   direct-folder path for the isolated fixture. Confirm its existing hierarchy
   and destination selection behavior remain unchanged. This is not an
   attachment-resume result.
2. In an unsupported browser, confirm the fallback remains a standard ZIP
   attachment followed by user-managed extraction. Do not claim automatic folder
   output, and do not introduce a second downloader.

## Completion rule

Mark a browser row passed only after that browser has a real recorded normal
attachment, interruption, resume observation, same-revision evidence,
changed/expired-source result, no-server-archive inspection, and successful
extraction comparison. A declined resume, changed ETag, uncontrolled failure,
or extraction mismatch remains a reported failure or limitation and keeps the
row from passing.

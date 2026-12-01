# Plan 55-04 Summary

## Result

The current standard folder-download path was traced from
`useBrowserDownloadQueue` through the protected attachment endpoint,
mapping-bound manifest preflight and `zip_cache` output. The browser selects
the attachment for multiple members or any folder source, including a
one-member folder selection; a genuine single-file component uses its existing
raw member URL.

The attachment preflight opens authorized `DownloadCapability` descriptors,
checks mapping revision and immutable member identity, then previously built a
complete `ZIP_STORED`/ZIP64 file in owned cache before an internal Nginx
redirect. That full archive write is the evidenced 21-GB disk and delayed
first-byte cause. It is not a compression claim.

The selected replacement is one shared ZIP64 writer with a maximum eight
256-KiB queued chunks. It preserves persisted destinations, performs the
existing boundary checks around each descriptor read, blocks the producer for
slow clients and closes sources on normal, failed and cancelled responses.
Attachment preflight still maps errors before headers. Mid-stream failures
terminate the response. Since the archive has no known final length, its route
does not support byte ranges; direct members remain unchanged.

## Deferred evidence

No browser, test suite, synthetic 4-GB source, real download source, NAS or
production resource was used before UAT. The requested large ZIP integrity,
first-byte, abort and source-change regressions are deferred until acceptance.

# Manual lifecycle assessment

The PDF panel was inspected without opening a browser, mutating a manual, or
contacting a provider. `PdfViewer.vue` mounts `vue3-pdf-app` directly with the
current document URL. The reported first 300x150 canvas followed by a correct
render of the unchanged PDF is therefore consistent with delayed viewer layout
initialization or remount timing, not evidence that the PDF bytes are corrupt.

No isolated correction is proven safe from static inspection. A later manual
viewer task should reproduce the mount sequence with a local fixture, then
make any lifecycle change while preserving the user-upload and primary-manual
compare-and-swap paths.

The existing toolbar download action remains local file download. Its optional
redownload action is a cloud-source reimport and is available only when the
backend reports `url_manual`. Phase 62 clears that source eligibility when the
ScreenScraper association is removed, so an unlinked source cannot be restored
by the cloud action. No user manual or stored file was changed.

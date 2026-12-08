# Phase 63 human UAT and release-review guide

This guide is for human review only. Do not infer release approval from a
checked item. Browser-visible PDF checks cannot be completed by static evidence.

## Evidence and operations review

1. Inspect the full and slim receipts and lifecycle index. Confirm the exact
   tags, distinct digests, amd64 observations, fixture lineage, and owned-only
   cleanup. Confirm that workflow multiarch configuration is not presented as
   arm64 runtime smoke.
2. Confirm that both exact images refused the generated local setup/library
   HTTP probes, that both Beta24 predecessor observations are missing, and that
   no setup, login, library, small-download, update, backup, restore, restart,
   or preservation stage is claimed as passed. Resolve the app-readiness guard
   and obtain a matching predecessor before recording each stage.
3. Review the exact-tag policy and recovery instructions. Confirm that backups
   are version-compatible data recovery points, not code rollback promises, and
   that source-archive preservation follows the separate NAS policy.
4. Confirm that the ScreenScraper credential statement contains no values and
   neither changes scope nor treats the accepted embedded-developer-credential
   condition as a release blocker.

## Human browser UAT for manuals

The approved one-spec local Playwright proof could not start because Docker
Buildx could not write its host activity file. Its redacted failure and
owned-resource cleanup evidence are at
`/tmp/za-261207-6d07-pdf-browser-evidence`; it establishes no browser result.

Later human UAT on 2026-12-08 recorded manual scrolling separately. That
observation does not turn the failed local proof into a browser result and does
not establish controller hardware, the remaining PDF lifecycle checklist, or a
release decision. Root also separately confirmed the Hero/mobile/background
browser flows, including actual intermediate opacity during the 1.8-second
background fade; those observations do not cover the manual-controller path.

1. On desktop and mobile viewports, open a stored local multi-page PDF manual
   and confirm visible first-page and middle-page paint. Focus the document,
   then check normal and enlarged wheel or trackpad scrolling.
2. Use the visible PDF minus and plus controls repeatedly. Confirm the shown
   PDF zoom state changes, reaches its bounds without affecting browser page
   zoom, and leaves page controls usable.
3. Check page navigation and zoom, then return from a different tab and from a
   modal. Remount or reload the detail view and check the manual again.
4. Use a delayed-load case and record whether readiness and layout remain
   usable. These are observations, not a request to replace the file or change
   the viewer pipeline.
5. With a real controller, focus the PDF document and confirm right stick
   scrolls only the document, X zooms out, Y zooms in, D-pad and left stick
   move native focus, and A activates the focused control. Verify that the
   detail page does not navigate in parallel. Hardware acceptance remains open
   until this real-controller check is recorded.
6. Check accessible wording and effects: the viewer download arrow downloads
   the stored local PDF, while the cloud action requests a server-side source
   refresh. They must remain visibly and semantically distinct.
7. After provider-source unlink, confirm that source refresh is unavailable
   unless the existing `canEdit && !!url_manual` boundary is again true. Do not
   claim a provider result or change an identifier while performing this check.

## Release-review sequence

1. Record that independent plan review occurred before product modifications.
2. Review the later independent change review and technical static verification.
3. Review the RVZ and CHD limitations separately, and retain the seven
   deletion cases as superseded by the bounded external-denial matrix.
4. Complete the human browser UAT above and attach factual observations to the
   release decision.
5. The human release owner alone may approve or decline a release. No evidence
   packet, build, receipt, or UAT checklist grants version 1.0 approval.

# Phase 63 Manual Local Assessment

## Scope

This assessment applies a targeted layout-readiness and input-ownership repair
to the existing `vue3-pdf-app` pipeline. It records source-level contract
inspection only, not a browser-visible reproduction or validation.

## Static Contract

- `PdfViewer.vue` keeps the single `vue3-pdf-app` pipeline. Its complete
  `id-config` provides the sidebar, page, zoom, navigation, and download IDs
  required by the library's custom toolbar wiring.
- The PDF download arrow remains the viewer's existing library-wired download
  control. The cloud control emits `redownload` to its `ManualSubtab` parent,
  where the established ROM API mutation owns the server-side source refresh.
- `PdfViewer.vue` observes the viewer flex container and remounts the same
  `VuePdfApp` only after a non-zero layout size. It then sends the library's
  normal resize signal. This prevents a mount while a tab or dialog leaves the
  container at PDF.js's fallback 300x150 measurement, without creating a
  second PDF pipeline.
- The focusable PDF document region owns scroll input only while focused.
  `PdfViewer` forwards that state through `ManualSubtab` and `MediaTab` to
  `GameDetails`, where it disables the outer right-stick scroller. The viewer
  supplies only PDF.js's actual `#viewerContainer` to the existing
  `useRightStickScroll` composable, so the two existing loops receive opposite
  reactive predicates and cannot write both scroll contexts.
- The existing toolbar buttons remain PDF.js's only zoom controls. The viewer
  observes its `scalechanging` event to expose the applied zoom state and
  bounds, and X/Y call those same native controls only while the document owns
  focus. D-pad, left stick, and A retain the existing focused-control path.
- `ManualSubtab.vue` creates the current cache-busted manual URLs from
  `rom.updated_at` and remounts the existing viewers with stable
  manual-ID-and-updated-at keys. This assessment does not change those keys or
  their mount, reload, readiness, timeout, or layout behavior.
- Upload, replacement, refresh, and deletion share the existing pending state.
  Mutations retain the `rom.edit` permission boundary, error notifications,
  deletion confirmation handoff, and refresh-after-mutation behavior.
- Source refresh remains eligible only for `canEdit && !!rom.url_manual`.
  Consequently, provider unlinking cannot make a stale source eligible again.

## Browser Evidence Limitation

The human-approved, single temporary local PDF Playwright proof was attempted
on 2026-12-08. It did not reach a browser: Docker Buildx could not create its
local activity file because `/home/d1sk/.docker/buildx/activity` was mounted
read-only. The exact redacted command log, command receipt, cleanup receipt,
and result are retained outside the repository at
`/tmp/za-261207-6d07-pdf-browser-evidence`. The generated Phase 34 resources
were removed successfully. No local fixture was uploaded and no provider,
user document, or durable stack was accessed.

Consequently, no first- or middle-page paint, wheel/trackpad scroll, zoom,
tab return, remount, reload, delayed layout, desktop/mobile, or simulated
controller routing result is claimed. Physical-controller acceptance remains
separate human UAT. No claim is made about a specific source file,
ScreenScraper ID, or provider result.

## Later Human Observation

The human subsequently recorded a manual-scroll UAT observation on 2026-12-08.
It is kept separate from the failed local proof and confirms neither the
remaining PDF lifecycle cases nor simulated or physical controller operation.

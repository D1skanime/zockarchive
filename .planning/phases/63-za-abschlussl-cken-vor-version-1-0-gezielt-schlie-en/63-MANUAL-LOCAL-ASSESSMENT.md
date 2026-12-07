# Phase 63 Manual Local Assessment

## Scope

This assessment applies a targeted layout-readiness repair to the existing
`vue3-pdf-app` pipeline. The active project policy prohibits agent browser
automation before human live acceptance, so it does not claim a browser-visible
reproduction or validation.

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
- `ManualSubtab.vue` creates the current cache-busted manual URLs from
  `rom.updated_at` and remounts the existing viewers with stable
  manual-ID-and-updated-at keys. This assessment does not change those keys or
  their mount, reload, readiness, timeout, or layout behavior.
- Upload, replacement, refresh, and deletion share the existing pending state.
  Mutations retain the `rom.edit` permission boundary, error notifications,
  deletion confirmation handoff, and refresh-after-mutation behavior.
- Source refresh remains eligible only for `canEdit && !!rom.url_manual`.
  Consequently, provider unlinking cannot make a stale source eligible again.

## Human UAT Evidence Limitation

This phase has a human UAT evidence limitation: no browser-visible lifecycle
reproduction was performed because the active job prohibits agent browser UAT
before live acceptance. The repair targets the measured failure boundary, but
does not establish first-page or middle-page paint, page navigation or zoom,
modal or tab return, remount or reload behavior, delayed loading readiness, or
desktop and mobile rendering. Those runtime observations remain human UAT. No
claim is made about a specific source file, ScreenScraper ID, or provider
result.

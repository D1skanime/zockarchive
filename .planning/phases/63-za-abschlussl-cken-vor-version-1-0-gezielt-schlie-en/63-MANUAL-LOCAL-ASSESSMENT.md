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

## Human UAT Evidence Limitation

`browser-proof: blocked` because no existing individually selectable PDF
Playwright case or safe local PDF seed route exists, while a temporary path
would violate the no-new-harness boundary. The repair targets the measured
failure boundary, but does not establish first-page or middle-page paint,
wheel/trackpad scroll, page navigation or zoom, modal or tab return, remount
or reload behavior, delayed loading readiness, or desktop and mobile rendering.
Controller routing is implemented but neither simulated nor physical hardware
operation was exercised. Those runtime observations remain human UAT. No claim
is made about a specific source file, ScreenScraper ID, or provider result.

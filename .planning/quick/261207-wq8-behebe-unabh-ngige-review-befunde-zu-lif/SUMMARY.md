---
status: complete
quick_id: 261207-wq8-behebe-unabh-ngige-review-befunde-zu-lif
---

# Independent review blocker repair summary

The two manual viewers now share accessible local-download and source-refresh
labels. `PdfViewer` remounts the existing `vue3-pdf-app` only after its flex
container has a usable layout and sends the library resize signal, addressing
the 300x150 hidden-container failure boundary without a second PDF pipeline.

The exact Beta25 full and slim images were started in separate generated,
internal-network Docker projects with a read-only local fixture. Both app
containers refused their local setup and library HTTP probes. Their receipts
record the failed observations, the matching Beta24 predecessor remains
unavailable, and no lifecycle, upgrade, backup, restore, or preservation claim
is made. The runner now waits for the app readiness endpoint and records a
public-safe failed-stage detail.

The approved PDF interaction addendum was independently reviewed before this
implementation. `PdfViewer` now owns a focusable document region, its real
PDF.js scroll container, library-backed zoom state, native zoom controls, and
context-guarded X/Y bindings. The existing `useRightStickScroll` receives
opposite reactive ownership predicates in PdfViewer and GameDetails, so only
the focused PDF or the surrounding detail panel can scroll. The active signal
is reset for manual, subtab, top-level tab, route, remount, and unmount
transitions. The viewer remains one `vue3-pdf-app` pipeline and no test,
Story, provider, or browser harness was added.

`npm run typecheck`, `npm run build`, locale parity, locale sorting, and
`git diff --check` passed. No test or test suite was run. `browser-proof:
blocked` because no existing individually selectable PDF Playwright case or
safe local PDF seed route exists, while a temporary path would violate the
no-new-harness boundary.

## Remaining blockers

- The exact candidate app readiness endpoint is unavailable in the generated
  harness, so the required application lifecycle evidence remains a release
  blocker.
- Human UAT must validate PDF first/middle-page paint, normal and enlarged
  wheel/trackpad scroll, zoom bounds, page controls, tab/modal return,
  remount, reload, delayed loading, desktop/mobile layouts, and real-controller
  X/Y/right-stick behavior. Controller hardware acceptance remains open.

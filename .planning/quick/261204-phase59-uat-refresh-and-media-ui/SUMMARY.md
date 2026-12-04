---
quick_id: 261204-phase59-uat-refresh-and-media-ui
title: Repair Phase 59 Dev-UAT media refresh completion and media wording
status: complete
completed: 2026-12-04
---

# Phase 59 Dev-UAT refresh and media UI correction

Single-ROM media refreshes now use the existing durable scan-operation
lifecycle, then reload the canonical ROM after a terminal operation state.
This preserves the expected-version boundary for later logo mutations instead
of bypassing a real concurrent-update conflict.

## Root cause and correction

- `RefreshMetadataDialog` had a single-ROM media branch that called the direct
  owned-media endpoint and retained the detail snapshot while later worker
  writes changed the ROM version. It now builds the standard media-only scan
  request, closes after acceptance, waits for the persisted operation terminal
  state, reloads the canonical ROM, and shows a localized terminal outcome.
- Media hydration catches an unavailable origin without preventing remaining
  selected origins from being retained and reconciled. A confirmed empty
  provider response persists an empty snapshot for only that origin. Provider
  reconciliation continues origin-by-origin and records warning outcomes for
  the durable operation.
- The shared artwork/logo surface now has concise localized copy. The existing
  `ZACarousel` receives a role-aware title, so a logo preview is labeled Logo
  while artwork remains Artwork.

## Verification

- `cd frontend && npm run typecheck`: passed.
- Locale parity and sorting checks: passed.
- In-memory Python syntax compilation of the modified backend modules: passed.
- Scoped `trunk check --no-fix` on modified backend, frontend, and
  documentation files: passed with no issues.
- `git diff --check`: passed.

No tests or test suites were added, changed, or started. No provider probes,
production access, mappings, scans, releases, or external service retries were
performed.

## Browser evidence

The executor environment did not expose browser automation, GUI control, or a
browser inspection tool for the open Dev browser at `http://127.0.0.1:3100/`.
No browser actions or browser result are claimed. The root's already observed
passed logo checks remain historical evidence only. The remaining human retest
is recorded in the Phase 59 UAT ledger.

## Remaining UAT retest

Run one normal configured Dev media refresh for Hades 43, wait for its visible
terminal result, reload, then activate and delete one root-created logo
candidate. Retest concise German artwork/logo copy, role-aware viewer titles,
390px mobile, and light theme. Provider artwork/logo availability, suppression,
permission, and provider-empty/failure outcomes remain unaccepted until the
human observes them.

---
quick_id: 261218-oyx
status: complete
job_id: 261218-2915
---

# UAT rest points: dialog, readiness, manuals, and queue

## Implemented

- Passed the selection dialog's local desktop width as numeric `860`, so
  `ZADialog` produces a valid pixel length while keeping its existing xs
  viewport handling. The dialog header now presents the ROM title above the
  platform, file count, and total size.
- Added a 15-minute recovery lease for abandoned scanner evidence claims. The
  existing scanner/detail background lifecycle alone may reclaim a stale claim;
  the manifest click remains consumption-only.
- Persisted an explicit `unassigned` operator override when a manual category
  is removed. This prevents auto-detection from restoring that manual on reload
  and leaves the original catalog file untouched.
- Replaced the UAT fixture's literal escape-text PDF with a valid two-page PDF
  in the existing ignored Dev library. `file` identifies it as PDF 1.4 with two
  pages. The existing content endpoint continues to select `application/pdf`
  and inline delivery for an effective catalog manual. ManualSubtab also stops
  the known vue3-pdf-app `_off` teardown exception from aborting navigation.
- Made each queue group use one visible `ZACollapsible` surface, retaining its
  built-in chevron and putting the separate remove action in a plain alignment
  wrapper. The title is localized as Downloads and the summary uses localized
  singular/plural games.

## Verification

- `uv run python -m py_compile` for the two backend modules, with bytecode
  redirected to a temporary directory: passed.
- `npm run typecheck`: passed.
- `npm run build`: passed. It retained existing Vite warnings for legacy
  `:deep` syntax, vue3-pdf-app's direct `eval`, and bundle size.
- Locale parity and sort checks: passed.
- Scoped `trunk fmt` and `trunk check`: passed.
- No new tests or test suite ran. Root owns the authenticated browser UAT.

## Root UAT handoff

Check the regular Dev deployment at `http://127.0.0.1:3100` after its normal
ki-run/Portainer preparation: ROM24 readiness should be retried only by the
background follow-up after an old claim expires, ROM7073's Operator_Guide.pdf
should render two pages and remain removable/reassignable without deleting the
source, the selection dialog should be about 860px on desktop and full-width
on xs, and `/downloads` should show a single-surface group with a visible
chevron and localized game count. No Live-UAT result is asserted here.

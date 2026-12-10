---
quick_id: 261210-gxw
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
title: Repair the confirmed 1024px Hero header pseudo-element overflow
status: planned
created: 2026-12-10
---

# Repair the confirmed 1024px Hero header pseudo-element overflow

## Confirmed cause

At the tablet two-column tier, `GameHeader`'s Hero contrast pseudo-element
extends 72px past the header's right edge. Its visual blend reaches beyond the
available content gutter and contributes exactly the reported document
overflow. The header itself, actions, tab rail, and metric rail are already
within their intended widths.

## Execution

1. In the existing `GameHeader` component only, retain the contrast field and
   its left/vertical soft blend, while reducing its right-side extension at the
   tablet two-column tier to the available tokenized gutter. Do not introduce
   global clipping, JavaScript measurement, or changes to tab/action markup.
2. Inspect source geometry and use the available local browser to check the
   900px, 1024px, and 1200px breakpoint contract without external requests.
   Run only typecheck, scoped Trunk, build, and diff validation. Do not add or
   run tests.
3. Record the actual available browser limitation, update STATE, create the
   quick summary, and commit the isolated repair.

## Acceptance criteria

- The 1024px Hero header cannot extend the document beyond its client width.
- The Hero contrast field remains a soft gradient rather than a clipped global
  overflow workaround.
- Header actions and all tabs retain their existing layout and reachability.

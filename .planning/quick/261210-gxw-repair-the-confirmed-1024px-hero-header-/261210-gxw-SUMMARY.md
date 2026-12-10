---
quick_id: 261210-gxw
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
status: complete
created: 2026-12-10
---

# Hero header overflow repair summary

## Cause and correction

The Hero header itself was correctly constrained. Its `::before` contrast
field retained `right: -72px` at the tablet two-column breakpoint, extending
the document to 1050px when the header ended at 978px. The local tablet rule
now retains the existing left and vertical blend but uses the tokenized 32px
right gutter. No global clipping, JavaScript measurement, tab, action, or
metric-layout change was made.

## Validation

- `frontend npm run typecheck`: passed.
- `trunk check frontend/src/v2/components/GameDetails/GameHeader.vue`: passed.
- `frontend npm run build`: passed. Existing warnings remain for legacy
  `:deep` syntax, large chunks, and a third-party PDF dependency's `eval`.
- `git diff --check`: passed.
- A local browser CSS-DOM probe at the emitted tablet selector measured the
  pseudo-element as `right: -32px` and `scrollWidth == clientWidth` at 900px,
  1024px, and 1200px: 900/900, 1024/1024, and 1200/1200 respectively.
- No tests were added, changed, or run.

## Browser scope

The local browser context has no authenticated library session and redirects
the real ROM route to login, so it cannot click the live ROM 25 actions or
tabs. The measurement above is a browser DOM contract fixture for the exact
confirmed pseudo-element path, not a claim about an authenticated game page.
The next live UAT must recheck ROM 25 with Hero 1800 and Logo 1779 at 900px,
1024px, and 1200px, selecting all eight tabs and confirming actions remain
reachable with `scrollWidth == clientWidth`.

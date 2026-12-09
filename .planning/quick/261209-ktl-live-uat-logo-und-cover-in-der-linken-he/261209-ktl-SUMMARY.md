---
quick_id: 261209-ktl
job_id: 261209-ffff
status: complete-awaiting-live-uat
scope: game-details-hero-follow-up
commits:
  - db5f92e83
  - cab5583d9
  - 4feb11194
  - 45bd4bb11
  - abae26f06
---

# Game Details Hero follow-up

The Game Details Hero keeps its accepted composition while tall logos use their
available upper space without moving the cover, the focus editor explains full
fit axes honestly, and bounded background art retains one sizing viewport while
the reveal boundary follows the Hero edge.

## Rejected overlap repair and correction

The authenticated ROM 25 rejection screenshot is current evidence: the prior
fixed grid track did not establish non-overlapping painted bounds. The portrait
logo could paint outside its track and the left support column did not know the
cover's actual lower edge, allowing both the tall logo and `Abschluss` label to
be covered.

`CoverColumn` now keeps the accepted cover footprint in normal flow and places
the logo relative to its cover slot. After image decoding and every observed
size change it uses the logo's intrinsic ratio and the available viewport space
above the cover to set the logo box. The logo retains `object-fit: contain` and
is separated from the cover by `--r-space-3`; it cannot use paint order to
cross the cover. The `ResizeObserver` disconnects on unmount.

The same recalculation also runs on `window.resize`. This covers responsive
layout changes that move the cover slot without changing its observed size, so
the available upward portrait-logo space and emitted cover projection stay
current across breakpoint changes.

The same observer publishes the real cover bottom through `GameHeroHead` to
`GameDetails`. The view calculates only the amount by which the left lower
column would otherwise start above that bound. `GameDetailSupportColumn` adds
that measured clearance plus `--r-space-3` on desktop. It resets to zero on
the existing stacked mobile layout. This covers changing cover ratios, 3D
fallback, late image decoding and responsive width changes without moving tabs
or the right column.

## Implementation

- Kept the accepted cover track and its positive token gap. A measured tall
  logo is bottom-aligned to that fixed track and grows only upward into the
  otherwise unused area, with `object-fit: contain`. It therefore preserves
  the cover's box, tabs and content positions while neither clipping nor
  intersecting the cover.
- Reserve that logo track only when an active logo exists. Logo-free games now
  auto-place their cover in the first grid row again, preserving the accepted
  no-logo and no-Hero layout without an empty lane.
- Added localized, measured-fit status text to the focus editor. It reports
  each axis that a contained whole-image preview fills exactly, where changing
  `object-position` cannot produce a visible shift. Saving, reset, marker,
  pointer, slider, keyboard and gamepad controls remain unchanged.
- Confirmed `GameHeroBanner` still clamps and applies saved focus coordinates
  to image and WebM foreground and backdrop media. Desktop continues to use
  `contain`; mobile continues to use `cover`, where clipping leaves focus
  visibly meaningful.
- Changed bounded background art from a changing lower render box to a stable
  viewport-sized A/B layer with a Hero-start mask. The mask alone follows the
  measured boundary, preserving the soft 72 px overlap and existing opacity
  cross-fade without scroll-driven cover re-scaling.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing legacy `:deep` CSS,
  third-party `eval`, and bundle-size warnings were emitted unchanged.
- Both locale parity and locale sorting validators passed for all 18 locales.
- Scoped Trunk check passed for all changed production and locale files.
- `git diff --check` passed.
- Follow-up no-logo regression: frontend typecheck, targeted CoverColumn Trunk
  check and whitespace inspection passed after commit `4feb11194`.
- Static inspection confirms a fixed cover track, explicit `--r-space-3` gap,
  finite `contain` logo constraints, stable full-viewport background layer
  geometry, and a mask-only reveal. No stacking-only correction, image zoom,
  Hero height change, new download, provider call, data write or fallback was
  introduced.
- No tests or test suites, media/data changes, Docker actions, or external
  provider requests occurred.
- The corrected follow-up passed `npm run typecheck`, production `npm run
  build`, scoped Trunk for the four changed Vue files, and `git diff --check`.
  The production build emitted only pre-existing legacy `:deep`, third-party
  `eval`, and bundle-size warnings.
- A direct request to the running Vite dev server on port 3100 returned the
  current `CoverColumn.vue` module with `projection-change`, `ResizeObserver`
  and the updated absolute logo contract, plus `GameDetails.vue` with the
  support-clearance calculation. This rules out stale served source or CSS for
  this correction. It is source/HMR evidence, not authenticated visual UAT.

## Browser evidence and full-fit contract

The authenticated human confirmed ROM 25 Hero 1798 (`d81a50cdc25b886525ec3e57015d7e3d.png`)
persists focus changes and renders `object-position: 10% 10%` after reload.
Its natural 1920 x 620 ratio and approximately 1757.25 x 567.44 desktop
contain box have effectively equal ratios, so neither axis has surplus for
`object-position` to move. The original 49.08 / 50.34 point was restored.
This is an inherent whole-image desktop limitation, not a persistence defect.
At responsive/mobile `cover` rendering or any clipped stage with surplus,
the same stored image and WebM focus coordinates remain active.

The human also measured one unchanged active background URL as y=-28 h=1289
at scrollTop 883, y=224.4375 h=1036.5625 at scrollTop 315, and y=539.4375
h=721.5625 at scrollTop 0. The old changing bounded box explained the observed
reframe. This task fixes that cause by keeping the A/B image sizing viewport
fixed; temporal A/B opacity cross-fade remains intentional and distinct.

The local agent has no authenticated browser session and did not create a
browser harness, alter credentials or fixtures. Fresh visual measurements of
this correction remain explicitly open for root Live-UAT rather than inferred.

## Documentation

No architecture document changed. `CoverColumn`, `HeroFocusPreview`,
`GameHeroBanner` and the existing BackgroundArt provider retain their current
owners and boundaries; only their local layout and display contracts changed.

## Deviations from Plan

No production-scope deviations. Authenticated visual verification remains a
Live-UAT responsibility because this agent has no session and must not create
a browser harness.

## Live-UAT recheck

- In ROM 25 Media -> Logos, select wide and tall existing logos. At desktop
  widths verify the complete tall mark, its real painted lower bound and the
  cover's real painted upper bound have a positive gap. Verify that the cover
  bottom has a positive gap before `Abschluss` and every following support
  section. Confirm at 1366, 1920 and 2560 that cover width, tabs, actions and
  right content retain their accepted geometry. Check 390 px plus no-logo and
  no-Hero fallbacks retain the accepted stacked layout with no overflow.
- In ROM 25 Hero focus editor, compare a whole-fit desktop stage with a clipped
  mobile stage. Whole-fit axes show the localized note; marker, pointer drag,
  sliders, keyboard/gamepad, save, reload and reset still work. Confirm image
  and WebM media apply saved focus where clipping exists.
- With one fixed active background URL, scroll down and up through the Hero
  boundary. Its layer box and cover composition must remain stable while the
  reveal starts below the Hero and a media change still cross-fades smoothly.

## Self-Check: PASSED

- The prior production commit `db5f92e83` exists.
- Changed production files, all 18 locale files, this Summary and STATE exist.
- The fixed cover track, token gap, measured fit notice and viewport-sized
  bounded background mask are present in their respective source files.

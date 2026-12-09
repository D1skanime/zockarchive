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
  - 5b2fb889d
  - 4fca234a0
  - 3cf282168
  - d27fe917b
  - d77bff725
  - 0538d5ddd
  - caa5c3ce8
  - 6c0700791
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

## Actual image-bound correction

Fresh authenticated Live-UAT rejected the preceding lane-only fix for ROM 25,
active logo media 1779 (natural 1314 x 1218). At 2671 x 1261 the heading was
only 83.59px high above the cover, but the unconstrained image painted at
270 x 250.27px and crossed 154.67px into the cover. This was not stale HMR.
The support fix is retained and remains a pass: `Abschluss` starts visibly
below the real cover bottom.

The immediately preceding attempt gave every decoded desktop logo, not just
portrait media, a finite heading height from its natural ratio at the fixed
cover width. Its automatic image dimensions plus percentage maximums did not,
however, establish finite painted bounds for an intrinsic replaced element.
The following correction supersedes that incomplete sizing contract without
changing the 270px cover, Hero, tabs, or right column. Mobile retains its
existing stacked fallback because no desktop measured dimensions are set.

## Definite image-bound correction

The prior percentage maximums were still not a definite used-size contract:
the authenticated DOM showed media 1779 at 270 x 250.27px although its heading
was only 270 x 116px. `max-height: 100%` therefore did not constrain the
intrinsic replaced element, and the image crossed the cover by 122.27px.

The follow-up computes both dimensions from the decoded natural ratio and the
measured contain lane: `min(slotWidth / naturalWidth, availableHeight /
naturalHeight)`. It binds the resulting pixel width and height directly to the
actual `img` and uses the finite height for its centered heading. For the
reported 1314 x 1218 logo with a 270px lane and 116px upward space, the height
limit wins, producing approximately 125.3 x 116px. The actual image lower edge
therefore coincides with the finite heading lower edge, leaving the existing
12px `--r-space-3` gap before the unchanged cover. Wide logos retain the full
lane width whenever their width-derived height fits. This is a sizing repair,
not clipping, stacking, cover reduction, or a Hero/layout expansion.

The local Vite module on port 3100 was fetched after the change and exposes
both pixel custom properties plus the two-axis scale calculation. This confirms
served source only. It is not authenticated visual proof; root Live-UAT must
measure the final image rectangle separately from its heading and cover.

The local Vite module and its scoped style were fetched from port 3100 after
the edit. They contain the all-ratio size calculation and both maximum image
dimensions, confirming the changed source and style are served. This is static
HMR evidence only. Authenticated layout bounds remain open for root Live-UAT;
the agent did not create a browser harness, use credentials, or alter media.

The resumed correction passed frontend typecheck, production build, a scoped
Trunk check of `CoverColumn.vue`, and `git diff --check`. The build emitted only
the existing legacy `:deep`, third-party `eval`, and chunk-size warnings. No
tests or test suites, browser automation, providers, Docker, data/media writes,
merge, push, or release actions occurred.

## Deviations from Plan

No production-scope deviations. Authenticated visual verification remains a
Live-UAT responsibility because this agent has no session and must not create
a browser harness.

## Live-UAT recheck

- In ROM 25 Media -> Logos, select wide and tall existing logos. At desktop
  widths verify the heading and actual `img` rectangles separately. The image
  lower bound must be at or above the heading lower bound and retain a positive
  `--r-space-3` gap before the cover's actual upper bound. Verify that the
  cover bottom has a positive gap before `Abschluss` and every following support
  section. Confirm wide and tall marks at 1366, 1920 and 2560, then check 390px
  plus no-logo and no-Hero fallbacks retain the accepted stacked layout with no
  overflow.
- In ROM 25 Hero focus editor, compare a whole-fit desktop stage with a clipped
  mobile stage. Whole-fit axes show the localized note; marker, pointer drag,
  sliders, keyboard/gamepad, save, reload and reset still work. Confirm image
  and WebM media apply saved focus where clipping exists.
- With one fixed active background URL, scroll down and up through the Hero
  boundary. Its layer box and cover composition must remain stable while the
  reveal starts below the Hero and a media change still cross-fades smoothly.

## Navigation-brand clearance follow-up

Root Live-UAT confirmed the explicit two-dimensional logo sizing works and
the support label remains clear. At 1366 x 768, however, the correctly sized
ROM 25 logo occupied y=0..116 while the fixed navigation brand occupied the
same horizontal column at y=7.5..95.5. The logo was therefore hidden behind
the navigation brand. This is a separate occupied-area constraint, not a
failure of the image sizing contract.

`CoverColumn` now queries and observes the navigation `ProjectBrand`. Only
when its horizontal rectangle intersects the local cover column, it adds a
local reservation that starts the finite logo after the brand bottom plus
`--r-space-3` and keeps the same gap before the cover. The finite image pixels
continue to derive from the stable, pre-offset cover anchor. The post-offset
cover bottom is emitted so the accepted `Abschluss` clearance follows the real
cover position. Wide viewports where the two rectangles do not intersect,
mobile, logo-free and no-Hero layouts retain zero additional reservation.

`npm run typecheck`, production build, scoped Trunk, whitespace inspection and
a served-Vite source fetch passed. The build emitted only the existing legacy
`:deep`, third-party `eval`, and chunk-size warnings. No tests, browser
automation, provider request, data/media write, Docker action, merge, push or
release occurred. The served-source check confirms code delivery only; root
Live-UAT remains the authority for authenticated rectangle bounds.

### Live-UAT recheck, navigation clearance

- ROM 25 at 1366 x 768: verify the actual logo image begins below the actual
  navigation-brand bottom by `--r-space-3`, ends before the cover by the same
  gap, and that `Abschluss` remains below the cover.
- Repeat at 1920 and a wide desktop width: the local offset applies only while
  brand and left column overlap horizontally. Test wide and tall selected logos.
- At 390px and with no logo or no Hero, confirm the accepted stacked order,
  no horizontal overflow and no empty desktop reservation. Focus handling and
  stable background scrolling are preserved but not reimplemented here.

## Projection precision follow-up

Source review found that the first navigation-clearance revision could add the
local offset to a cover-slot rectangle which was already post-offset on a later
observer callback. `CoverColumn` now waits for Vue to render the current local
reservation, remeasures the slot, and emits that actual bottom directly. This
keeps the existing support-clearance contract aligned with the painted cover
instead of double-counting the logo reservation.

The follow-up passed typecheck, production build, scoped Trunk, whitespace and
served-Vite source checks. The build emitted only the existing legacy `:deep`,
third-party `eval`, and chunk-size warnings. No tests, browser automation,
provider request, data/media write, Docker action, merge, push or release
occurred. Authenticated geometry remains for root Live-UAT.

## Readable navigation-safe lane follow-up

Fresh authenticated 1366 x 768 UAT confirmed that the prior collision check
removed the navigation overlap but exposed the structural defect: the Hero's
more-specific `padding-top: 0` rule prevented the clearance from moving the
cover. The stable cover anchor remained at y=128, so the calculation subtracted
the clearance from the logo lane itself and reduced ROM 25's tall logo to
9.16 x 8.5px. The tiny result is rejected rather than treated as a valid fit.

`CoverColumn` now applies navigation clearance as `margin-block-start` on its
own desktop grid item. The Hero padding rule cannot reset that margin, so the
cover slot physically moves down when and only when the navigation brand and
left column overlap horizontally. The existing pre-offset measurement keeps
the readable 116px lane stable, preserving the decoded two-dimensional image
dimensions, its token gaps, the 270px cover width, and the compact Hero/right
column geometry. After Vue renders the margin, the existing emission reads the
actual slot bottom, so desktop support clearance continues to start after the
painted cover. Mobile, no-logo and no-Hero variants retain zero reservation.

Typecheck, production build, scoped Trunk, whitespace inspection and a served
Vite module plus scoped-style fetch passed. The build emitted only existing
legacy `:deep`, third-party `eval`, and chunk-size warnings. No tests, browser
automation, credentials, data/media writes, providers, Docker, merge, push or
release actions occurred. Served-source evidence confirms delivery only;
authenticated rectangles remain root Live-UAT evidence.

### Live-UAT recheck, readable lane

- ROM 25 at 1366 x 768: verify the actual logo starts below the navigation
  brand plus `--r-space-3`, remains readable at its finite contain size, ends
  before the cover by the same gap, and that `Abschluss` plus following support
  labels remain below the cover.
- Repeat with tall and wide logos at 1920 and a wide desktop viewport. The
  local margin must be zero when the horizontal rectangles do not intersect.
- At 390px, with no selected logo, and with no Hero, confirm the accepted
  stacked order, zero empty desktop lane and no horizontal overflow. Focus and
  stable background scrolling are preserved and were not reimplemented here.

## Self-Check: PASSED

- The prior production commit `db5f92e83` exists.
- Changed production files, all 18 locale files, this Summary and STATE exist.
- The fixed cover track, token gap, measured fit notice and viewport-sized
  bounded background mask are present in their respective source files.
- Commit `5b2fb889d` exists and its source plus scoped Vite style expose the
  superseded finite all-ratio logo lane and maximum image dimensions.
- Commit `4fca234a0` exists and binds explicit, calculated pixel width and
  height to the actual decoded logo image.
- Commit `d77bff725` exists and applies the navigation reservation as a local
  margin that moves the cover slot.
- Commit `0538d5ddd` records the rejected residual lane and the authenticated
  UAT rectangle checks that remain with root.

## Dynamic logo-switch follow-up

Root accepted the navigation-safe tall-logo geometry: media 1779 paints at
125.14 x 116px from y=107.5 to 223.5 at 1366 x 768 and 1920 x 1080, between
the navigation brand and the 270px cover with 12px gaps. The cover and
`Abschluss` support clearance remain passes. At 2560 x 1440 the horizontal
brand collision disappears, retaining the accepted y=0 to 116 logo and y=128
cover. Mobile remains unchanged.

A separate authenticated sequence exposed stale coordinate bookkeeping: while
scrolled in ROM 25 Media -> Logos, selecting wide media 1781 and returning to
Overview at scrollTop 0 rendered its complete decoded image as 0 x 0 at
y=869.5 and moved the cover to y=881.5. This was neither an image-load nor a
media-persistence failure. The old calculation derived the next lane from a
viewport rectangle that could already include the previous local margin.

`CoverColumn` now caches a pre-reservation slot anchor as the difference
between the cover slot and its `.r-v2-det__game-head-content` ancestor. That
coordinate is local to the same scrolling details tree, so document scroll
cannot move it. A logo-source change or window resize waits for Vue to apply
the reset before invalidating and remeasuring the anchor, preventing stale
margin feedback. Navigation-brand height is likewise measured relative to its
`.r-v2-nav-bar`, while horizontal collision remains a rectangle comparison.
Decoded wide and tall logos therefore receive fresh explicit finite contain
dimensions without reusing an already shifted cover position. The existing
post-layout cover projection still feeds support clearance.

Frontend typecheck, production build, scoped Trunk and `git diff --check`
passed. The build emitted only the existing legacy `:deep`, third-party
`eval`, and bundle-size warnings. A Vite module fetch from port 3100 exposed
the local-anchor reset and nav-relative measurement functions. This is served
source evidence only. No browser automation, tests, provider requests,
credentials, user-media writes, Docker actions, merge, push or release
occurred.

### Live-UAT recheck, dynamic switch

- At 1366 x 768, scroll ROM 25 Media -> Logos, select wide media 1781, return
  to Overview and scroll to top. Confirm a finite visible wide logo, cover and
  support section in the first viewport, with no cumulative vertical shift.
- Repeat the switch to tall media 1779 and up/down scrolling at 1366, 1920 and
  a wide desktop width. Verify actual image, brand, cover and `Abschluss`
  bounds retain positive token gaps.
- At 390px, plus no-logo and no-Hero fallbacks, confirm the accepted stacked
  order and no horizontal overflow. Focus handling and stable background
  scrolling are preserved and not reimplemented here.

## CSS-only logo-frame follow-up

The second approved Hero mockup replaces the measured logo lane. `CoverColumn`
now contains no intrinsic-image, rectangle, observer, scroll, resize, load or
projection calculation: with a Hero it is a normal-flow 270 x 110px logo frame
16px below the navigation row, followed by the unchanged 270px cover after a
14px token gap. The contained image has automatic dimensions and maximum
inline/block sizes inside that definite frame, so choosing another source only
changes `src` and cannot reserve, offset or collapse the cover column.

The mobile Hero frame is a centered, tokenized 320 x 90px maximum lane that
flows with the cover and overlaps only the Hero's lower fade. Without a Hero,
the left column begins with the cover; an owned logo moves to the right header
title position in a 440 x 110px left/bottom-aligned frame. Missing or failed
logos retain the existing text-title fallback and no empty logo lane.

The former measured cover projection composable was removed. Desktop support
clearance is now a CSS `max()` expression from the same fixed cover, logo,
navigation, Hero-cap and tab-offset tokens; mobile explicitly resets it. This
keeps `Abschluss` below the real fixed-cover footprint without DOM rectangle
measurements.

Frontend typecheck, token generation, production build, scoped Trunk and
whitespace checks passed. The build emitted only existing legacy `:deep`,
third-party `eval` and bundle-size warnings. No tests or test suites, browser
harness, provider request, Docker action, data/media mutation, merge, push or
release occurred. The local agent has no authenticated session and therefore
could not execute the required Playwright matrix: neither existing Playwright
storage state was present, and a fresh Chromium request to
`http://127.0.0.1:3100/rom/25` redirected to `/login`; its ROM API request
returned 401. No credentials, fixture accounts or media state were changed.
Root Live-UAT must run the matrix and restore ROM 25 logo 1779 after testing
1776–1785 through both normal selection and source replacement at all specified
viewport and scroll positions.

---
id: 261207-o3j
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: 3847dbc3021886c340d8ec47da63d45a9348d4aa
---

# Repair Root live-UAT remainder: Hero alpha, provider admission, and upload feedback

## Goal

Resolve the three specific failures reported by Root without mutating retained
media, changing placements, bypassing role quotas, raising a request limit, or
claiming that live UAT has passed. The implementation must be handed back to
Root in a waiting-for-UAT state after the quick gate.

## Locked evidence and constraints

- Root's accepted observations remain true: title, logo, and actions share one
  Hero head; Hero labels and animated previews are correct; the existing
  animated Hero remains active after reload; Cyberpunk's ten new static Heroes
  must not be removed; the 115 earlier media rows and background placements
  must remain byte- and metadata-identical; and the terminal operation dialog
  remains visible.
- `GameHeroBanner.vue` currently fades an opaque media rectangle to
  `var(--r-color-bg)` in `::after`. That color cannot reveal the independently
  selected page background. The media layer itself must become transparent at
  all outer edges and at its lower boundary. Do not turn the Hero into a
  separately colored card or alter cover/background assignment.
- `refresh_provider_media_inventories()` currently adds every non-suppressed
  candidate to `approved_by_provider` through `fallback_keys` and subsequently
  reports each non-failed approved candidate as `added`. This bypasses the
  admission order for publication, loses provider fairness, and overstates
  additions when the role cap prevents publication.
- Preserve the established randomized, seeded admission decision and all
  before-download identity, suppression, locked-inventory, duplicate, and
  quota checks. A bounded successor is allowed only when a selected candidate
  actually cannot publish. It must not manufacture a 50/50 animation policy,
  delete a retained Hero, or exceed the per-role cap of ten.
- The 46,405,442-byte valid WebP was rejected before the media endpoint by
  `UploadSizeLimitMiddleware`, so the client sees a bare middleware 413 rather
  than the endpoint's typed `media_too_large` response. Keep the existing
  configured middleware limit and endpoint role limit, but make both paths
  expose the same typed size contract and German 10-MiB feedback. Do not
  relax content validation, decoder/storage failure handling, or any limit.
- No test is added, modified, or run before Root's renewed live UAT. Do not
  start a test suite, browser harness, Docker/container, provider call, or
  data-changing import. Root alone repeats desktop/mobile/browser and the
  non-destructive automatic-animation proof.

## Tasks

1. **Make the shared Hero media layer alpha-fade into the actual page background.**
   - Files: `frontend/src/v2/components/GameDetails/GameHeroBanner.vue`,
     `frontend/src/v2/views/gameDetails.css`, and
     `docs/FRONTEND_ARCHITECTURE.md`.
   - Replace the opaque background-color endpoint in the Hero overlay with a
     mask (including the standards-compatible prefixed form where required) on
     the actual image/video media layer. Its composited alpha must taper at the
     left and right edges and down through the bottom, leaving no hard
     rectangular Hero surface at desktop 1440x1000 or mobile 390x844. Keep the
     Hero container transparent and retain its existing desktop-centred and
     mobile-top focal strategy, image/video rendering, reduced-motion behavior,
     and absolute shared-head placement.
   - If a local text/action scrim is still necessary for contrast, scope it to
     the header-content area and make it gradient/alpha-based. It must not be a
     full-size solid plate and must not change the active Hero, cover,
     background, or background placements.
   - Document that the Hero source itself, rather than a color fade overlay,
     is masked so the existing selected background remains visible through the
     header perimeter. Keep v2 token use and no literal colors.

2. **Restore bounded, provider-balanced randomized admission and truthful terminal outcomes.**
   - Files: `backend/handler/metadata/provider_media_refresh.py`, any focused
     existing admission/publisher helper required to keep the public function
     below the 450-line repository limit, and
     `docs/BACKEND_ARCHITECTURE.md`.
   - Start each role from `admit_provider_media_candidates()` plus retained
     reusable identities. Derive an ordered, deterministic-for-seed sequence
     of admitted candidates using the existing priority/chooser semantics,
     then interleave provider work fairly rather than iterating the source
     provider/catalog order. Do not mark all normalised candidates approved.
   - Publish only admitted candidates and only while the locked role capacity
     permits it. When a candidate is rejected by the existing before-download
     identity filter, is suppressed, duplicates an active/persisted identity,
     fails download/validation/storage/version publication, or loses capacity,
     record its existing contract outcome and consider only the next bounded
     eligible successor required to fill the free slot. Re-read/recheck the
     locked inventory for each publication and retain all suppression and
     expected-version fencing. No successor may replace or reorder a retained
     media row, modify selection/placement, or exceed ten provider rows for a
     role.
   - Build `ProviderMediaOutcome` from the publication result, not from the
     approval set. `added` means a new row was actually published. Retained
     identities remain `present`; suppressed identities remain `suppressed`;
     existing duplicate, missing-association, capacity/skip, and
     provider-failure contracts remain truthful and URL-free. If the current
     API has no capacity/skip outcome, preserve its documented aggregate
     contract rather than mislabelling an unattempted candidate as `added`.
   - Update backend architecture documentation with the seeded admission,
     provider-balanced publication, bounded successor, quota, and outcome
     invariants. Explicitly document that animated candidates participate in
     normal priority selection, not a forced ratio.

3. **Unify early and endpoint 413 feedback as explicit German size feedback.**
   - Files: `backend/handler/middleware/upload_size_middleware.py`,
     `backend/endpoints/roms/media.py`,
     `frontend/src/v2/components/GameDetails/useOwnedMediaMutation.ts`, all
     `frontend/src/locales/*/rom.json`, and the affected backend/frontend
     architecture documentation.
   - Make middleware's matching upload 413 body use the same stable structured
     error shape/code (`media_too_large`) that the endpoint emits, with the
     actual configured byte limit available only as safe, non-path/non-provider
     detail. Keep malformed `Content-Length` as its distinct 400 and leave
     non-media routes and configured `MAX_ASSET_UPLOAD_SIZE_BYTES` unchanged.
   - Ensure the endpoint's post-multipart role bound still emits the identical
     typed 413 contract. This differentiates request admission, decoded/content
     validation, storage failure, and catalog conflict instead of turning all
     failures into size errors.
   - In `useOwnedMediaMutation`, classify both middleware and endpoint 413 by
     status/code before generic error fallback. Accumulate/report the precise
     size failure from the actual file upload rather than unconditionally
     replacing it after the loop with `owned-media-upload-failed`. Add a
     dedicated German `de_DE` value that states the concrete 10 MiB maximum,
     and add translated matching keys to every locale in sorted order. Preserve
     the existing conflict recovery path only for real 409 catalog conflicts.
   - Update architecture documentation to name the pre-body middleware and
     handler admission boundaries and the client mapping, including that no
     upload limit was raised.

4. **Run only the permitted quick gate and prepare Root's repeated live UAT.**
   - Files: `.planning/quick/261207-o3j-repair-uat-hero-alpha-blending-restore-p/SUMMARY.md`
     and `.planning/STATE.md`.
   - Inspect the final diff, enforce the repository line-limit/decomposition
     rule, run the project quick gate/static formatting/type/build checks only
     if they do not invoke tests, and record each command/result precisely.
     Do not run Vitest, pytest, a full regression suite, browser automation,
     Docker, an external provider request, or an import.
   - Record an explicit waiting-for-UAT handoff, not acceptance: Root must
     inspect the shared Hero on 1440x1000 and 390x844 for true perimeter alpha
     blending and readable local header content; confirm no existing
     Cyberpunk/Diablo Heroes or placements changed; exercise the 46,405,442-byte
     WebP to see the German 10-MiB message; and use a different existing game
     with free Hero capacity for a normal non-destructive automatic animated
     import/reload proof. Do not claim these browser observations in the
     summary unless Root supplies them.

## Acceptance

- The Hero image/video source alpha-fades at every relevant outer edge and
  bottom into the actual selected page background, while the title/logo/actions
  remain one readable shared head on both stated viewports.
- Provider candidate publication uses the existing seeded priority and fair
  provider interleaving, permits only bounded successors after a real failed or
  non-publishable attempt, retains pre-download identity/quota fencing, and
  reports `added` only for actually created owned-media rows.
- Both the pre-handler 413 and the endpoint's own 413 classify an oversized
  visual upload as `media_too_large`; the UI shows German feedback with the
  real 10 MiB value while invalid content/storage and 409 conflicts remain
  distinct.
- No retained media, active Hero/logo/cover, background placement, quota, or
  configured request limit is changed to demonstrate the fix.
- No test or prohibited live/runtime operation is performed before Root's
  renewed browser UAT.

## Verification

- Before Root UAT, use only non-test static/quick-gate checks and manual diff
  inspection. Confirm the changed runtime files remain within the 450-line
  rule or are decomposed by responsibility, locale parity/sort remains valid,
  and no generated OpenAPI contract changed.
- Root, not the implementation agent, performs the browser UAT named in Task
  4. The quick summary must say `waiting for UAT` until that evidence arrives.

## Handoff

Create `SUMMARY.md` only after implementation and permitted quick-gate work.
It must list the commit, exact non-test checks, the untouched media/placement
constraints, and the outstanding Root UAT checks. It must not state that UAT,
regression, acceptance, merge, release, or production deployment passed.

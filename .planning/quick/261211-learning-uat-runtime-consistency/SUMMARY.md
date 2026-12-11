---
quick_id: 261211-learning-uat-runtime-consistency
status: complete
---

# Learning UAT runtime consistency

## Implemented

- Explicitly imported the five private filter-cache helpers needed by the ROM
  file/media mixin. The isolated UAT cache-invalidation path now runs without
  the reported `NameError`.
- Suppressed learning evidence when the established provider-media conflict
  response is returned. A conflict is not an explicit successful confirmation.
- Added configurable session and CSRF cookie names, with matching frontend
  build variables. The retained UAT stack uses its own names, so it no longer
  shares browser cookies with the Dev stack on the same host.
- Set isolated NES and SNES IGDB platform identifiers to 18 and 19. This
  restores the local platform filter passed to the bounded real-provider UAT
  smoke cases without making another provider request.
- Added a neutral `no_confirmed_examples` learning explanation in every locale.
  An empty learner no longer claims similar prior confirmations.
- Restored the isolated UAT baseline after the earlier false-500: its active
  ROM 1 confirmation was retracted, not silently deleted. The retained local
  LaunchBox fixture now includes a stable second candidate for the unseen
  similar-case comparison and a visible old A-side candidate for ROM 3.

## Focused evidence

- `python3 frontend/src/locales/check_i18n_locales.py` passed.
- `python3 frontend/src/locales/check_i18n_sorted.py` passed.
- `npm --prefix frontend run typecheck` passed.
- `npm --prefix frontend run build` passed. Existing CSS/dependency warnings
  remained warnings only.
- The retained UAT backend returned a successful heartbeat, emitted the new
  UAT CSRF cookie name, accepted cache invalidation, and resolved the two
  isolated IGDB platform identifiers. No tests or test suite were started.

## Retained UAT

- Address: `http://127.0.0.1:3314`
- Resource: `compose za-metadata-learning-uat`, retained in
  `$TMPDIR/ki-uat-keep.txt` with its isolated database, Valkey, volumes,
  synthetic library, and local fixture.
- Sign in again once: the deliberate UAT cookie-name change invalidates the
  formerly shared Dev/UAT browser session. The compact click sequence and all
  IDs are in `$TMPDIR/metadata-learning-uat/UAT-GUIDE.md`.

Human browser UAT remains open. This task does not claim a completed browser
acceptance, an external-provider result, or a full regression.

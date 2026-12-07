---
id: 261207-ndh
status: complete
type: quick
---

# Repair merged Hero presentation and provider-media UAT findings

## Implementation

- SteamGridDB Hero inventory now explicitly requests and paginates static plus
  animated candidates through the existing provider-media pipeline.
- Provider publication retains its 10 MiB bound and role quota, but continues
  with later eligible candidates after a bounded candidate failure.
- Visual uploads return typed size, invalid-media, and catalog-conflict errors;
  the existing early request-size middleware now also protects ROM media upload.
- The selected Hero is now the background layer of one responsive game head,
  fading into the selected page background while title/logo/actions remain in
  the same head. Hero management has explicit accessible labels and animated
  WebP/WebM previews.
- Media-only refresh waits for its actual terminal operation result, announces
  the backend outcome, and keeps that outcome visible in the dialog.

## Verification

- `python3 frontend/src/locales/check_i18n_sorted.py --fix` completed.
- `python3 frontend/src/locales/check_i18n_locales.py` passed.
- `npm run typecheck` passed.
- `npm run build` passed with existing CSS `:deep`, third-party PDF `eval`, and
  bundle-size warnings.
- Targeted Python compilation could not run under the host Python 3.10 because
  the repository uses Python 3.13 generic syntax already present in
  `steamgriddb.py`; no Python test suite was run.
- No tests were added, changed, or run. No provider call, production data
  mutation, production-stack change, media cleanup, merge, push, or release
  was performed.

## Remaining live-UAT handoff

- A development listener exists on port 3000, but no browser-control capability
  is available in this execution context. Root must inspect desktop and 390x844
  Hero composition, action labels, animated preview, typed 46 MiB feedback,
  small animated upload/select/reload, durable media-only outcome, and the
  agreed non-destructive automatic animated SGDB import before accepting UAT.

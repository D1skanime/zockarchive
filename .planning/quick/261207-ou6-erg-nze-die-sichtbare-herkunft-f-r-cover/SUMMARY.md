---
quick_id: 261207-ou6
status: complete
date: 2026-12-07
---

# Add visible provenance to the real PC Cover catalog

## Implementation

- Commit `fd87d84a4` carries the existing owner response `origin` and
  `provider` fields through the shared main-game and component Cover targets.
- Each owned Cover card now displays its provider name when supplied, the
  localized provider fallback when it is absent, or the existing upload label.
- The original main-game Cover is labelled as an unknown legacy source. No
  source is inferred from its URL, path, filename, or provider identifier.
- The existing candidate filters, owner endpoints, selection, deletion,
  content URLs, versions, and cover inventory are unchanged.
- All locale catalogs received the sorted `pc-media-source-legacy-unknown`
  translation. The frontend architecture documents the response-backed
  provenance boundary.

## Verification

- `npm run typecheck` in `frontend` passed.
- `npm run build` in `frontend` passed. Existing CSS pseudo-class, third-party
  `eval`, and bundle-size warnings remained unchanged.
- `python3 frontend/src/locales/check_i18n_locales.py` passed.
- `python3 frontend/src/locales/check_i18n_sorted.py` passed.
- No testsuite, browser automation, Docker resource, provider request, media
  mutation, regression, merge, push, or release ran.

## Root UAT handoff

**Root UAT remains open and is not claimed as passed.** After reload, Root
checks `http://127.0.0.1:3100/rom/24?tab=media&subtab=cover`: each owned
main-game Cover shows its response-backed provider or upload provenance, the
original legacy Cover states unknown legacy source, and a download-set Cover
retains its component provider/upload provenance. Root also confirms selection,
deletion controls, and inventory are unchanged.

## Self-Check: PASSED

The implementation commit, quick plan, summary, and state entry exist. The
implementation commit contains no file deletions.

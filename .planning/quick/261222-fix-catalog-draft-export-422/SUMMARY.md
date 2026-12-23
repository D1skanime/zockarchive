---
title: Fix local catalog draft export 422
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Fix local catalog draft export 422

## Result

The UAT draft's confirmed `title` was stored with `en-US`. The V1 export DTO
requires a scalar title, so the positive projection classified that title as a
localized text and rejected the package with HTTP 422. The request already
supplied a release identifier and sequence, so no API validation was weakened.

The export projection now accepts exactly one confirmed title value regardless
of a legacy locale marker. New title writes normalize the title field to the
language-neutral slot. Confirmed descriptions stay localized and preserve their
own provenance and rights decision. The export action is disabled until a
confirmed title exists, rather than merely any confirmed field.

## Verification

- `uv run python -m compileall -q handler/metadata_catalog/curation.py handler/database/metadata_catalog_handler.py`
- A data-free export projection using the retained UAT catalog ID, legacy
  `en-US` title, and German own description produced a package accepted by
  `validate_package_files`.
- `npm run typecheck`
- `trunk check backend/handler/metadata_catalog/curation.py backend/handler/database/metadata_catalog_handler.py frontend/src/v2/components/Settings/MetadataCatalogGenerations.vue docs/METADATA_CATALOG.md`

No tests or browser automation ran. Root retains live browser UAT.

## Root UAT continuation

Open the existing draft `db7b7db0-cacd-4da3-a4f9-af0e7b7add28`, keep the
already confirmed title and German own description, then choose **Export local
package**. Select the downloaded `manifest.json` and every downloaded
`entries-00001.jsonl` file in the visible import controls and upload them. The
operator should receive a local, staged generation and can inspect it before
any deliberate activation.

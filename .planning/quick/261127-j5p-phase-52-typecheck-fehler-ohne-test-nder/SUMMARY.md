---
status: complete
---

# Phase 52 type contract repair

The manifest response now permits an absent enhanced-mode standard attachment,
while the server serializer continues to emit its single authorized attachment
for valid standard delivery. The browser queue rejects attachment-less manifests
before changing queue state, and both PC component label maps cover `folder`
with the existing `rom.file` vocabulary.

## Root-cause evidence

The initial `npm run typecheck` reported two missing `folder` properties in
the exhaustive PC component label maps and six missing `standard_delivery`
properties in `useBrowserDownloadQueue/index.test.ts` fixture payloads. No test
file was edited or executed. `_serialize()` already populated the authorized
`/api/download-manifests/{id}/attachment` URL, so it remains unchanged.

## Implementation

- `DownloadManifestResponse.standard_delivery` is nullable with a `None`
  default, and `DownloadManifestResponse.ts` was regenerated from a local
  OpenAPI export using the repository's `openapi-typescript-codegen` binary.
- `useBrowserDownloadQueue.start()` returns `false` before `canStart()`,
  `starting`, or `items` mutation if no standard attachment exists.
- Both exhaustive `Record<PcComponentSchema["kind"], string>` maps now map
  `folder` to `rom.file`.
- `52-07-SUMMARY.md` required removal of its extra blank line at EOF; the
  planning-artifact receipt now records that correction.

## Verification

- `cd frontend && npm run typecheck` passed with zero diagnostics.
- `trunk check --no-progress --ci` on the four production files passed with
  no new issues. Trunk reported the generated model as ignored by its existing
  configuration and reported two unrelated existing issues.
- `git diff --check` passed.
- Final production diff contains only the five files listed in this summary;
  no test file changed.

## Deviations from Plan

None. A temporary local OpenAPI export required an ephemeral `ROMM_BASE_PATH`
and placeholder auth secret because no backend process was running. The export
created no repository files. The generator produced fourteen unrelated current
schema deltas, which were discarded, leaving only the planned generated model.

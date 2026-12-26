---
phase: 86
status: human_needed
verified_at: 2026-12-26
---

# Phase 86 Verification

## Technical evidence

Completed without tests, browser automation, external provider calls, runtime
deployment, database reset, NAS access, or production keys/data:

- `cd backend && uv run python -m compileall config endpoints handler/metadata_catalog handler/database/metadata_catalog_handler.py` passed.
- `cd frontend && npm run typecheck` passed after the changed generated contract
  models were consumed by the settings component.
- `cd frontend && npm run build` passed. It retained pre-existing CSS `:deep`
  and dependency `eval` warnings, but completed successfully.
- Targeted `trunk check` across changed backend, frontend, locale, generated
  model, and documentation paths passed.
- `git diff --check` passed.

`npm run generate` could not contact its configured local OpenAPI source at
`127.0.0.1:3344`; no runtime was started solely to work around that. The two
affected generated model declarations were aligned with the backend schema and
validated by the subsequent typecheck/build.

## Human verification

Root performs this in a second private ZA development installation with separate
database, media, cache, URL, harmless fixture package, and a newly generated
test key pair. The public key is configured only through Portainer. The private
test key remains in the external signer.

### Neu/geändert

- In **Metadata Sources**, choose **Official publisher package**, select a valid
  manifest and its named shards, enter the detached signature, import, verify
  the official trust label, and activate the staged generation.
- Resubmit after changing a shard, then after changing the manifest while keeping
  the original signature. Both must be rejected, and the previously activated
  official generation must remain active.
- Submit with a different test signer, then as a local package. Neither may be
  shown as official or activate over the official namespace.
- With a configured curation owner name, confirm that owner can use draft
  controls and another administrator receives the protected-endpoint denial.
- Confirm an unauthorised caller is rejected by the real package/curation/
  activation endpoints.

### Nur umgestellt, muss aussehen wie vorher

- Local package import, status polling, generation activation, and rollback stay
  usable with their prior behaviour on desktop and mobile.
- Existing curation remains visible and usable when enabled with no owner
  restriction, and stays unavailable when curation is disabled.
- No game, component, media, cache, or local metadata changes as a side effect
  of package rejection or rollback.

## Result

Static verification passed. Live browser and isolated-recipient evidence is
intentionally Root-owned and remains required before acceptance.

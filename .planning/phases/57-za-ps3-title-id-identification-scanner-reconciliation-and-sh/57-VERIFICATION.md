---
status: human_needed
---

# Phase 57 Verification

## Completed technical evidence

- `frontend/npm run typecheck` passed.
- `frontend/npm run build` passed. Existing `:deep`, dependency `eval`, and
  chunk-size warnings remain non-blocking.
- Scoped `trunk check` passed for the changed backend, frontend, and
  architecture files.
- No tests, browser harness, provider polling, production data, Docker stack,
  or external metadata service were used before UAT.

## Open evidence and scope boundary

- The requested `PARAM.SFO`-preferred source read and conflict persistence are
  not implemented: the existing scan metadata seam receives a source name, not
  an authorized SFO payload. It must be added through the scan filesystem
  contract, not guessed from a filename.
- GameDB-PS3 ingestion remains disabled because data distribution/caching and
  attribution approval is absent. The planned local-index component is not
  represented as implemented.
- Rename/rescan behavior was inspected only; no new reconnect behavior was
  added without complete existing identity evidence.

## Human UAT

### Neu/geändert

1. Scan a PS3 game whose folder or filename carries a recognized Title-ID and
   confirm its exact ScreenScraper match keeps the intended regional edition.
2. Check a ready multi-file console game with 21 files below 4 GB opens the
   existing Game Download dialog, while 20 does not.
3. Confirm the standard route displays total size/member count and gives the
   browser one ZIP handoff without claiming completion.

### Nur umgestellt, muss aussehen wie vorher

1. Existing PC, single-file, selected-member, enhanced folder, and ordinary
   small-ROM downloads on desktop and mobile.

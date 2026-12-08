---
id: 261208-mli
title: Repair localized product identity regression assertions
status: complete
date: 2026-12-08
---

# Repair localized product identity regression assertions

## Implementation

- Updated the eighteen explicit ROM digest expectations for the accepted PDF
  manual localization keys.
- Preserved the complete normalized-content, key, brand, interpolation, HTML,
  and plural-branch contracts.

## Verification

- Confirmed every locale added exactly `manual-download-local`,
  `manual-refresh-source`, `pdf-controls-hint`, `pdf-document-region`, and
  `pdf-zoom-state`, with no ROM key removals.
- The targeted `project-locales.test.ts` run passed.

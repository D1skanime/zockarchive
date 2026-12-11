# Phase 71 Context

## Job binding

This phase belongs to job `261210-1714` and follows Phase 70. It preserves the
already implemented learning retraction path while decomposing the ROM database
handler.

## Locked decisions

- Decompose by persistence responsibility, using focused mixins/facades rather
  than duplicate queries or a second handler.
- Preserve transactions, permissions-facing result shapes, scan/media/file
  lifecycle, provider IDs and explicit unmatch retraction.
- Runtime modules remain <=450 lines; no exception and no compatibility copy of
  the original large module.

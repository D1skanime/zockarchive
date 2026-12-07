---
id: 261207-lb5
status: complete
type: quick
---

# Animated Heroes and provider-media outcomes

## Goal

Make verified WebM Hero uploads and provider imports persist as `video/webm`, and surface classified provider-media refresh outcomes to the user without changing metadata-only scans.

## Tasks

1. Add a Hero-only bounded WebM container admission path beside the existing PIL-verified image path, then use it for upload and provider import.
2. Carry explicit refresh outcomes through the direct refresh flow and the durable media-only scan result, then render one translated summary in the existing snackbar flow.
3. Update the affected architecture documentation and run typecheck, scoped Trunk, and build. No tests are added or run before UAT.

## Acceptance

- Only `hero` accepts a valid bounded WebM. Other owned-media roles retain image validation.
- Each direct or media-only refresh can show added, present, suppressed, duplicate, missing-association, and provider-failure counts.
- Metadata-only requests do not run provider-media publication.

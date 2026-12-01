---
quick_id: 261201-bpj
status: complete
---

# Scan-result cover rendering summary

## Result

- `SimpleRomSchema.from_orm_with_factory` now projects a valid selected active
  owned cover as its permission-checked content URL and clears legacy cover
  fields in that socket-only response. This is a projection, not a media or
  selection mutation.
- `ScanPlatformRow` now reuses `useCoverArt` with the standard local then URL
  fallback, including a controlled load-error fallback before its existing
  procedural placeholder.
- An active but unselected candidate remains unselected. Tombstoned or
  operator-suppressed media cannot qualify for the projection.

## Evidence

- Inspected the live socket path from `SimpleRomSchema` through
  `useScanLifecycle` and `ScanPlatformRow`; no result-page or per-row fetch was
  added.
- `npm run typecheck`, `npm run build`, scoped `trunk fmt`/`trunk check`, and
  `git diff --check` passed. The build retained known existing CSS and
  dependency warnings.
- No tests, browser automation, real scan, provider request, data mutation, or
  media recovery operation was run before human UAT. A standalone import smoke
  in the existing container was not usable because the container's normal
  package initialization raises its pre-existing circular-import error.

## UAT required

- Verify an active owned cover with empty legacy paths, a legacy URL fallback
  without an active selection, an actually missing cover, a suppressed cover,
  and cover selection changed after a scan on desktop and mobile.

# Phase 70 Context

## Job binding

This phase belongs to job `261210-1714`. It is the first approved extraction
following the learning-system review. The original learning phase remains 69.

## Locked decisions

- Split the ROM endpoint by HTTP responsibility without changing route paths,
  permissions, scan, provider-ID, media, download or unmatch behaviour.
- Keep the existing manual-match learning capture and its A-to-B negative
  evidence intact, but move it with its update route.
- Every runtime module must be at most 450 lines. Do not retain a legacy
  forwarding monolith.
- No tests are added or run before live UAT. Verification is lint/typecheck/build
  only after all dependent phases.

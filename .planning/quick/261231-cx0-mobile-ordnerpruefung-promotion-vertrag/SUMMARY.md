---
quick: 261231-cx0
status: complete
---
# Mobile folder review and promotion contract

- The scan page's responsive `1fr` track retains an intrinsic minimum. The folder picker also renders arbitrary directory names in no-wrap buttons. Either can contribute to the operator's observed overflow; a live DOM measurement identifying the sole cause is not available. The responsive track now uses `minmax(0, 1fr)`, scan flex descendants may shrink, the picker wraps long labels, and folder paths and review text wrap within their containers. Existing component stories include mobile states.
- An isolated FastAPI TestClient request used the real route, scope guard, DELETE permission check and normalization error path. Local fake authentication, permissions, mapping and replay replaced external dependencies. Missing DELETE returned 403; DELETE granted returned 409 `collection_correction_unavailable`; an acceptance stub would fail if called. No real database, NAS, queue or provider was accessed.
- Targeted Trunk checks, frontend production build and `vue-tsc` passed. The first typecheck ran out of its default heap; the repeat with 6144 MB passed. The build emitted existing dependency/CSS warnings. No tests were added and no suite was run.
- Operator accepted the desktop re-inventory/revoke case on Dev `20d7217f9`; the temporary Saturn decision was revoked, with no scan. Previous passed UAT remains valid. Browser proof of the changed layout at 390px and desktop remains for the centrally deployed exact commit. No claim of browser verification is made.

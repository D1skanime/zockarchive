# Phase 91 Research

## Observed integration points

- `handler/scan_metadata_context.py` constructs a `ScanDecision` with platform and source context once before provider work. Resolver failure produces an OPEN decision and must remain non-blocking.
- `handler/scan_metadata_result.py` carries only origin, reason and exact provider targets on the transient ROM. Ranked candidates, model and index versions are not currently persisted there. `transfer_scan_decision_attribution` preserves those facts through ROM reconstruction. Any capture extension must remain bounded and preserve the existing privacy and failure boundaries.
- `handler/scan_operation_checkpoint.py::record_checked_game` records one canonical result using operation, mapping and ROM identity after completion. `ScanOperationItem` has a unique operation/target/provider key but is mutable on repeat writes. Durable review history cannot assume it is an immutable event ledger or infer unrecorded decisions from it.
- `models/metadata_learning.py` persists manual events, active links and candidates. `endpoints/metadata_learning.py` guards link reads/writes with ROM scopes and visibility; `endpoints/roms/manual_match.py` owns manual matching. Reuse these paths rather than inventing labels.
- `phase90_review_inputs.py` operates on offline fixtures only. Its digests and qualitative priority helpers are not themselves a persistent queue.
- The current migration head is `0173_catalog_learning_evidence`; models are imported through `models/__init__.py` and routers included in `backend/main.py`.
- V2 routes are registered via `frontend/src/plugins/router.ts`, `frontend/src/v2/router/routes.ts` and `routeInventory.ts`. Library actions are available through `UserMenu`, not the primary navigation.

## Sketch and scope

The approved sketch has Lernfälle navigation, search, period/model/platform/status filters, problem groups, qualitative ordering, list/detail and focused-list modes, 50/100 pagination and a reservation preview. Its count and quality examples are synthetic. Review history belongs to the case, and no-candidate cases must remain distinct. Other tabs are later stages and must not promise existing metrics.

## Design risks to resolve in plans

- Tie a case to a stable game identity and mapping, not normalized title alone; keep candidate/provider identities, edition context and independent evidence distinct.
- An idempotent per-operation observation key and case revision must prevent duplicate accumulation and detect changes between preview and execution. Do not reinterpret the mutable checkpoint as historical observations.
- Bind selection to actor, instance, filters, authorized visibility and a frozen revision; ensure a stable set under concurrent scans or corrections and avoid browser ID lists. Permission changes and new matching rows invalidate the preview.
- Scanner diagnostic persistence must be bounded and fail open, but corrections and revocations remain authoritative; missing diagnostics must be visible as missing rather than invented.
- Stable server-side ordering needs a unique tie-breaker and query indexes for common filters. Small synthetic measurements and query plans must be separated from explicitly deferred load claims.
- Do not add or run tests, Storybook or browser harnesses before human acceptance. Check types, lint and build; human performs live browser UAT.

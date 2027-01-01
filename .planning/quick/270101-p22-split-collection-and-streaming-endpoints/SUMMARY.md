---
status: complete
---
# Endpoint responsibility split

Collection visibility and streaming broker, request, capability, session and cached-name responsibilities now live in focused modules. Existing route modules retain registration order and broker launch compatibility. The backend architecture describes the boundaries.

## Verification

- Python compilation passed for all eight changed endpoint modules with a temporary bytecode cache.
- Scoped `trunk check --no-fix` passed for all eight modules; the only subsequent change shortened an existing comment.
- AST comparison against the prior commit confirmed all 21 route signatures and decorators in their original order, and 52 unchanged function/class definitions. The broker launch wrapper and the shortened session-resolution docstring were reviewed separately.
- `collections.py` has 402 lines and `streaming.py` has 449 lines. All extracted modules are below 450 lines.
- No test suite, new tests, real services or browser were used. Runtime OpenAPI comparison was not performed.

## Self-Check: PASSED

The plan, extracted modules and architecture update are present. No runtime API or storage contract was intentionally changed.

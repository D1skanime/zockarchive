---
quick_id: 261210-o1k
status: complete
---
# Learning endpoint size correction summary

## Result

Removed the Phase-68 unmatch retraction block from
`backend/endpoints/roms/__init__.py`, returning the file to its pre-Phase-68
contents. Explicit successful manual provider-ID choices continue to record
learning evidence through the focused `manual_match` helper.

## Cause and decision

The legacy ROM endpoint was already above the configured size boundary.
Adding the retraction block touched that monolith and triggered the line-limit
quality gate. A broad endpoint split is outside this small corrective task, so
the safe correction is to leave the endpoint untouched. The learning repository
retains its idempotent retraction API for a future focused lifecycle integration.

## Verification

- Confirmed no Phase-68 diff remains in `backend/endpoints/roms/__init__.py`
  relative to `3385581d7`.
- `trunk check backend/endpoints/roms/manual_match.py backend/handler/metadata/learning`
  passed.
- No tests or test suites were added or run, per pre-UAT policy.

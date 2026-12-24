---
quick_id: 261224-accepted-uat-logic-tests
title: Add direct regressions after accepted media and manual-match UAT
status: complete
date: 2026-12-24
---

# Direct regressions after accepted UAT

## Outcome

Added direct backend contracts for deferred owned-media selection: initially
pending roles fill after normal publication, screenshots remain role-correct
and capped at five, backgrounds remain a stable artwork/screenshot mix, and
manual logo/background intent stays independent. Added bounded provider-search
contracts for provider-native deduplication, successful missing-provider
fallback, DX rejection, and partial provider failure. Extended manual-match
finalization coverage to prove the first successful identification invokes the
persisted selection boundary exactly once, while an existing identification
does not restart it.

No product source changed. No browser, click simulation, snapshot, external
provider, Dev database, NAS, Portainer, deployment, merge, push, or release
action ran.

## Verification

- `uv run --project backend python backend/tools/phase34.py backend --dialect mariadb --timeout 300 tests/handler/database/test_roms_media_auto_selection.py tests/handler/metadata/test_manual_match_search_variants.py tests/endpoints/roms/test_manual_match.py -q` passed, 12 tests passed in the disposable guarded target.
- `trunk fmt` and focused `trunk check --no-fix` passed for the three touched
  test files.
- `git diff --check` passed.

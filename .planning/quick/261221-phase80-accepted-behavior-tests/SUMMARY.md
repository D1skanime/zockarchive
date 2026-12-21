---
quick_id: 261221-phase80-accepted-behavior-tests
job_id: "261220-881c"
phase_dir: ".planning/phases/80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un"
status: complete
date: 2026-12-21
---

# Accepted Phase 80 behavior tests - Summary

After the approved Live-UAT, direct logic tests now cover the connection
contract without rendering a component or simulating input. A canceled Axios
request remains neutral; response-less endpoint failures emit only suspect
evidence; 401 and 403 responses provide online evidence while the normal login
path remains intact. The connection coordinator stays online after one failed
heartbeat, requires the second failure to confirm offline, and coalesces late
online evidence into one heartbeat-confirmed recovery and one config/current
user refresh.

The parent owned-media route is tested directly with a temporary local file
descriptor. It keeps its inline MIME and safety headers, returns all authorized
bytes through the bounded iterator, closes the descriptor, and rejects an
unknown media id before attempting storage access. No production behavior or
appearance changed, and no Storybook work applies to ZA.

## Verification

- `npm --prefix frontend test -- src/services/api/index.test.ts src/v2/composables/useServerConnection/index.test.ts` — 9 passed.
- `PYTHONDONTWRITEBYTECODE=1 python3 backend/tools/phase34.py backend --dialect mariadb --timeout 600 tests/endpoints/roms/test_media_streaming.py -q` — 2 passed in the disposable guarded backend target.
- `npm --prefix frontend run typecheck` — passed.
- `git diff --check` — passed.

---
quick_id: 261221-phase80-accepted-behavior-tests
job_id: 261220-881c
phase_dir: .planning/phases/80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un
status: complete
---

# Accepted Phase 80 behavior tests

## Scope

After the explicit Live-UAT approval, add direct logic coverage for the
accepted connection-recovery and owned-media delivery behavior. The tests use
the composable's existing stores and DOM reachability events, plus the backend
route function with a temporary authorized file descriptor. They do not render
components, simulate pointer input, contact external services, or use runtime
libraries.

## Implementation

1. Cover the connection coordinator's confirmation threshold, heartbeat-only
   recovery, single config/current-user refresh, and coalescing of late online
   evidence with mocked existing stores.
2. Cover the protected parent-media route directly: it streams an authorized
   local descriptor in bounded chunks with the established response metadata,
   closes it, and rejects a missing catalog entry before opening storage.
3. Run only these directly affected frontend and backend test files, record
   their result, update STATE, and commit the test and Quick artifacts.

## Acceptance criteria

- One failed heartbeat does not mark the application offline.
- A confirmed recovery refreshes the existing stores exactly once without a
  document reload, including when late online evidence arrives.
- Authorized media remains an inline typed response, streams its bytes in
  bounded chunks, and a missing media id never opens storage.

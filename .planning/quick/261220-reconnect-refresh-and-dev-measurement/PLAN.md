---
quick_id: 261220-reconnect-refresh-and-dev-measurement
job_id: 261220-881c
phase_dir: .planning/phases/80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un
status: in_progress
---

# Confirmed recovery refresh and Dev media measurement

## Scope

Address the two Live-UAT findings without weakening the Phase 80 evidence
rules: a confirmed heartbeat recovery after a confirmed outage must refresh the
existing config and current-user stores without reloading the SPA, and the
approved loopback Dev stack must receive one bounded authenticated media/control
measurement.

## Implementation

1. Keep the central heartbeat coordinator as the only global availability
   authority. Track a confirmed-outage transition separately from suspect
   evidence, and on its confirmed heartbeat recovery refresh the existing
   config and auth stores once. Preserve route, dialog, selection, and draft
   state by avoiding a document reload.
2. Run a bounded, authenticated request matrix only against
   `http://127.0.0.1:3100`, using temporary scripts, cookie material, manifests,
   and receipts below `TMPDIR`. Discover an existing authorized owned-media
   route without recording identifiers, credentials, response payloads, or
   storage paths. Compare control requests alone with controls concurrent with
   a small number of full media reads.
3. Update the connection and operations documentation with the resulting
   recovery contract and measured, bounded conclusion. Record the Quick task
   in STATE and summarize source, safety limits, verification, and remaining
   operational boundaries.

## Acceptance criteria

- A single endpoint failure or canceled request still cannot commit offline.
- Two current heartbeat failures are required for confirmed offline, and only a
  subsequent confirmed heartbeat recovery refreshes config and `/users/me`.
- Late successful parallel responses cannot cause a reload or repeated refresh.
- The measurement has an explicit local-only, bounded receipt and a supported
  code, proxy, or host conclusion without changing runtime infrastructure.
- No new tests or test suites are added or run before Live-UAT.

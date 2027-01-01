---
phase: 95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge
reviewed: 2027-01-01T17:52:04Z
depth: standard
files_reviewed: 13
files_reviewed_list:
  - backend/endpoints/activity.py
  - backend/endpoints/netplay.py
  - backend/endpoints/sockets/activity.py
  - backend/endpoints/sockets/netplay.py
  - backend/endpoints/sockets/sync.py
  - backend/endpoints/streaming.py
  - backend/endpoints/sync.py
  - backend/handler/activity_handler.py
  - backend/handler/database/collections_handler.py
  - backend/handler/database/download_manifest_access.py
  - backend/handler/database/roms_music_filter.py
  - backend/handler/netplay_handler.py
  - docs/BACKEND_ARCHITECTURE.md
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
status: issues_found
---

# Phase 95: Code Review Report

## Narrative Findings (AI reviewer)

### CR-01: BLOCKER - Activity clear is lost after the ROM disappears

**File:** `backend/endpoints/sockets/activity.py:223` (also lines 244 and `backend/endpoints/activity.py:152`)

**Issue:** When a ROM is deleted during an active session, the new existence check returns false and suppresses `activity:clear` after the Redis activity has already been removed. Connected clients that previously received the activity retain it in `frontend/src/stores/activity.ts`, whose socket handler removes entries only on `activity:clear`. The same failure occurs if a future policy hides the ROM before the session stops. Reloading the page is then required to clear the obsolete activity, contrary to normal live behavior.

**Fix:** Emit a safe invalidation for the user/device even when the ROM is no longer visible, without exposing a restricted ROM identity to unauthorized recipients. Apply the same contract to REST stop, socket stop and disconnect.

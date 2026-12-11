---
quick_id: 261211-isolated-uat-provider-config
title: Complete isolated learning UAT provider configuration
status: complete
date: 2026-12-11
---

# Complete isolated learning UAT provider configuration

## Result

- The retained `za-metadata-learning-uat` app now reads a restricted,
  untracked provider environment file in the job temporary directory.
- Only the active IGDB and ScreenScraper search credentials were transferred
  from the Dev runtime. Database, Valkey, library, media, volumes, and network
  targets remain isolated from Dev and production.
- The deterministic local LaunchBox fixture remains active and does not make a
  network request. The UAT guide now distinguishes it from live-provider
  checks and gives the manual source-switch procedure.
- Added three disposable, real-title UAT cases: ROM 10, ROM 11, and ROM 12.
  They cover two alternate spellings and a sequel-conflict case.

## Verification

- Recreated only the isolated app container. The UAT database and queue were
  not restarted, reset, or modified outside the three new disposable ROM rows.
- `http://127.0.0.1:3314/api/heartbeat` is reachable after the restart.
- The local LaunchBox heartbeat returned true.
- One bounded IGDB heartbeat request returned HTTP 200 with no IGDB error in
  the isolated app log. No media request, bulk scan, or further external
  provider request was made.
- The temporary Compose interpolation file was emptied after use; provider
  values are absent from Git, planning artifacts, output, and this summary.
- No test suite, new test, browser harness, or agent browser check was run.
  Human UAT remains required.

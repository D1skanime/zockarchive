---
quick_id: 261211-uat-setup-auth-loop
title: Repair isolated UAT setup and authentication loop
status: complete
date: 2026-12-11
---

# Repair isolated UAT setup and authentication loop

## Root cause

The isolated backend correctly used its distinct CSRF cookie name, while the
Vite process still used the default frontend cookie name. After the initial
heartbeat had set the UAT cookie, the setup account POST therefore lacked the
matching CSRF header and was rejected before `add_user` could create a user.
The observed 403 was not an authorization bypass or a reason to weaken the
admin guard.

## Result

- The isolated Compose runtime now provides the same UAT CSRF cookie name to
  Vite as to the backend. Session and CSRF names remain distinct and unchanged;
  no product authentication code or protection was weakened.
- Runtime inspection found zero users and zero admins in the isolated database,
  and an incomplete account setup snapshot. No account, password, user record
  or other UAT data was deleted, reset, recreated or modified by this task.
- After recreating only the UAT app container, the served Vite CSRF module uses
  the configured UAT name and the frontend plus heartbeat endpoint return HTTP
  200. The regular setup can now create the first account and then continue
  through folder assignment and metadata completion.

## Verification

- Read-only runtime probes recorded user/admin counts, setup snapshot,
  heartbeat wizard state and cookie-security flags without hashes, tokens or
  secret values.
- No browser automation, test suite, new test, full regression, Dev/production
  mutation, stack cleanup, scanner work, merge, push or release was run.
- The job-local keep registration remains in place. Human Live-UAT remains
  pending.

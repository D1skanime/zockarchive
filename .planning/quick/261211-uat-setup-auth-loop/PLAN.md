---
quick_id: 261211-uat-setup-auth-loop
title: Repair isolated UAT setup and authentication loop
status: complete
---

# Repair isolated UAT setup and authentication loop

1. Record the runtime state without user data: count users/admins, inspect the
   setup snapshot and heartbeat, and confirm the UAT cookie configuration.
2. Repair only the isolated Vite runtime configuration so its CSRF header uses
   the already configured UAT cookie name, preserving authentication checks,
   user records and cookie names.
3. Restart the retained UAT application, prove its setup/API state and document
   the fresh-account handoff. Keep the supervisor registration intact and make
   no scanner or production change.

## Acceptance criteria

- The setup account request has a matching UAT CSRF cookie/header contract.
- Existing users are not reset, deleted, recreated or altered by this task.
- Login is reachable after setup is complete and setup no longer traps a
  valid admin through stale/contradictory state.
- The isolated stack remains retained at port 3314 through the job-local keep
  registration.

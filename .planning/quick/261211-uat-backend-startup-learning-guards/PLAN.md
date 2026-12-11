---
id: 261211-uat-backend-startup-learning-guards
status: complete
---

# Restore UAT backend startup and learning guards

1. Restore the missing listing-page type import that prevents backend startup.
2. Scope learned-link visibility and revocation to the caller's permitted
   platforms, correct revocation to the originating ROM, and clarify the
   settings empty state.
3. Start the existing dev backend without resetting data, verify read-only API
   access and record focused checks without running tests.

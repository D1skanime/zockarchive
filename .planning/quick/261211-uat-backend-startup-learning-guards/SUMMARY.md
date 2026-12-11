---
id: 261211-uat-backend-startup-learning-guards
status: complete
---

# UAT backend startup and learning guards

The ROM-list page serializer now imports `CustomLimitOffsetPage` from its
focused shared module, eliminating the startup `NameError`. The existing dev
container was restarted without data, volume, migration or scan changes.
Backend startup completed, the in-container heartbeat returned successfully,
and the live Vite client resumed successful read-only library requests.

Learned-link listing and revocation now honor platform visibility. Explicit
unmatch targets the confirmation belonging to the originating ROM as well as
its platform and source context, preventing same-context evidence on another
ROM from being retracted. The compact settings surface now describes learned
corrections accurately and uses a neutral empty state.

Focused Trunk checks, frontend typecheck and production build passed. The
build retained pre-existing CSS `:deep` and third-party PDF `eval` warnings.
No tests were added or run. Browser interaction was not performed because the
project's UAT rule reserves browser review for the human; UAT remains pending.

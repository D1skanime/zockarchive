# Phase 79 Plan 01 Summary

Implemented the shared Redis password-attempt limiter for browser login, OAuth password grant,
and HTTP Basic. The key hashes username and direct ASGI client address, keeps eight failures for
five minutes, responds with HTTP 429 and Retry-After after the bound, and does not process
forwarding headers. Successful local password authentication clears its matching counter.

Password mutations now revoke the target user's indexed Redis browser sessions after persistence.
The session middleware increments a per-user epoch so a concurrently finishing old request cannot
recreate a valid old session. Self-service mutation clears the caller session; administrator
sessions and bearer/client/OIDC credentials are not revoked. Documentation was updated.

No tests were added or run before UAT. Python compilation and targeted Trunk checks pass.

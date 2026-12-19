# Phase 79: ZA: Sitzungen bei Passwortaenderungen widerrufen und Passwortversuche begrenzen - Context

**Gathered:** 2026-12-19
**Status:** Ready for planning

**ki-run job binding:** `job_id: 261219-c22a`, `phase_dir: .planning/phases/79-za-sitzungen-bei-passwortaenderungen-widerrufen-und-passwort`.
This context, its phase plans, execution summary, and verification belong exclusively to that job.

<domain>
## Phase Boundary

For local password authentication only, revoke every existing Redis-backed browser session
of the password owner after a successful self-service or administrative password change, and
apply a shared, Redis-backed temporary limit to failed password attempts at browser login,
OAuth password grant, and HTTP Basic authentication. Existing API/client tokens, OIDC access,
password policy, unrelated security audit items, and production changes are outside this phase.
</domain>

<decisions>
## Implementation Decisions

### Session revocation
- Reuse the established Redis session index and central invalidation path rather than adding a
  second authentication store.
- Revoke the target user's complete browser-session set only after their password hash was
  successfully persisted, including the caller's current session on self-service changes.
- An administrator changing another account revokes only the target account. The administrator
  and unrelated users retain their sessions.
- Preserve the existing password-reset revocation behaviour and reject old cookies through the
  Redis session lookup, not merely by clearing frontend state.

### Failed password attempt limiting
- Use the existing Redis/Valkey service for a shared, atomic limiter covering login, password
  grant, and HTTP Basic paths across workers.
- Limit failed local password authentications by a privacy-preserving source/account key with
  a finite recovery window. Never store raw passwords, Authorization values, or cookies.
- Return protocol-appropriate HTTP 429 with Retry-After while preserving non-enumerating
  authentication failures. Valid sessions, bearer/client tokens, and OIDC paths do not count.
- Resolve client IP centrally and trust forwarding headers only through the existing configured
  proxy trust boundary. A cache failure must be explicit and documented, without permanent
  account locking.

### Verification and operations
- Before live UAT, run only targeted typecheck/lint/build checks. Do not add or run new tests.
- Do not make browser harnesses or contact external services. Root performs live Dev UAT with
  safe test accounts through the regular ki-run handoff.
- Document the security boundary, cache behaviour, chosen window/threshold, and UAT procedure
  without credentials or resolved environment values.

### the agent's Discretion
- Select bounded threshold and window values appropriate for shared NATs while preventing
  rapid guessing, and use established project error and logging conventions.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `RedisSessionMiddleware.clear_user_sessions` deletes Redis session records indexed by user.
- `AuthHandler.set_user_new_password` already performs the password-reset persistence and
  session invalidation sequence.
- Redis handlers are available to endpoints and authentication middleware.

### Established Patterns
- `AuthHandler.authenticate_user` is the shared local username/password verification point.
- Browser session authentication is Redis-backed, while bearer, client-token, and OIDC paths
  are separate mechanisms.

### Integration Points
- Password updates enter through `endpoints/user.py`; browser login and password grant enter
  through `endpoints/auth.py`; HTTP Basic is handled by `handler/auth/hybrid_auth.py`.
</code_context>

<specifics>
## Specific Ideas

The human selected exactly the first two Beta34 security findings. The supplied acceptance
matrix, scope fences, and UAT requirements are binding.
</specifics>

<deferred>
## Deferred Ideas

Handbook download limits, RA authorization, image hardening, personal production environment,
key rotation, password complexity, MFA, and an authentication architecture replacement.
</deferred>

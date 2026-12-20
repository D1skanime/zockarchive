---
status: passed
---

# Phase 79 Verification

Static pre-UAT verification passed: Python compilation and targeted Trunk formatting/lint/type
checks are green. No tests or browser checks were run, per the explicit pre-UAT rule.

## Human verification

- Use two safe Dev test-browser sessions for one account. Change that account password and confirm
  both old cookies are rejected, the old password fails, and the new one logs in.
- As a test admin, set another test account password and confirm only target sessions are revoked.
- Make a small bounded failed-login sequence through browser login, OAuth password grant and one
  protected Basic route. Confirm HTTP 429 and Retry-After, then recovery after five minutes.
- Confirm existing bearer/client-token and OIDC access are not affected.

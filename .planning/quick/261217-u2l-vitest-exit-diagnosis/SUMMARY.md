---
quick_id: 261217-u2l
status: complete
---

# Vitest exit diagnosis

## Result

The frontend full-run evidence is internally inconsistent but not greenwashed:
the authentic Vitest JSON report records 1923 passing assertions and zero
failed or pending assertions, while its sidecar records process exit 1.

Vitest 4.1.11 can set exit 1 for unhandled errors after all assertions pass.
Its JSON reporter does not serialize those unhandled errors, so the original
error payload was not retained. The central runner blocks the mismatch as it
must, rather than accepting the exit code.

## Scope

- Retained frontend evidence was checked for JSON validity, process-receipt
  hash integrity, suite and assertion totals, failed suite messages, signal,
  runner command, and reporter behavior.
- The existing backend result of 5580 passed tests and 10 established skips,
  plus all other passing gate steps, remains accepted.
- No frontend test was rerun: the only remaining frontend issue is central
  diagnostic capture, and repeating the complete 1923-test run is prohibited.
- No product code, test code, deployment, or UAT state changed.

## Root handoff

See [ROOT-HANDOFF.md](./ROOT-HANDOFF.md) for the concrete central files and
the required dual-reporter diagnostic capture. A future central run must retain
the unhandled-error payload before the process result can be resolved.

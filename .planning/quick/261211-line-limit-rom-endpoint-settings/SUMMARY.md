---
id: 261211-line-limit-rom-endpoint-settings
status: complete
---

# ROM endpoint line-limit repair

The former 2,225-line `endpoints/roms/__init__.py` is now a 42-line
compatibility router. Focused modules own its router setup, listing, lookup,
content delivery, ROM mutation, user mutation and provider-metadata work.
The learning lifecycle remains in the mutation flow: manual assignment
snapshots, A-to-B evidence and explicit unmatch retraction are still called by
the same public update route.

The largest new route module is 427 lines; all newly created modules are at or
below the required 450-line limit. `docs/BACKEND_ARCHITECTURE.md` describes the
package responsibility split.

Verification: targeted `trunk fmt` and `trunk check` passed for all touched
route modules, `git diff --check` passed, and line counts were recorded. No
tests were added or run before Live-UAT. A direct backend import was attempted
but intentionally stopped at the existing configuration guard because the
required authentication-key environment variable is absent; no environment
value was read or written.

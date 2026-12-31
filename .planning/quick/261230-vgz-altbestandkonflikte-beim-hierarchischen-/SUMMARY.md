---
status: complete
---
# Historical source conflicts during hierarchical scans

Legacy mapping-relative file paths are compared against each candidate, preserving the write fence and blocking plausible overlap without blocking independent sources. A blocked worker writes bounded candidate paths as scoped scan result items. The operation UI explains the possible existing-entry overlap and does not offer metadata retry. It does not modify historical records.

Verification: isolated MariaDB 11.3.2 worker probe reached blocked state and published the scoped candidate path; another actor was denied access. A separate isolated comparison blocked an overlapping source and admitted an independent candidate. Typecheck, production build, Python compilation, locale parity and scoped Trunk formatting passed. No browser, live provider, NAS writes or new test suite were used. Real Dev UAT remains open.

Stories for the affected operation status and result components and backend/frontend architecture descriptions were updated. GBA fixture availability and live UAT handoff are managed by the phase coordinator.

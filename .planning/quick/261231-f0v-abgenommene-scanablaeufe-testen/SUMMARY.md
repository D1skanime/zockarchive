---
quick: 261231-f0v
status: complete
---
# Post-acceptance focused tests

- Added 13 backend cases covering active-run limits after revocation, stale review evidence, hidden pending choices, conservative classification, distinct same-named nested identities and file scope, grouped selection, missing files on an existing ROM, and actual HTTP permission/409 behavior with fake authentication, mapping and persistence. An isolated real repository acceptance probe confirms the old-operation fixture can be seeded without reopening promotion admission.
- Added four direct composable tests for idempotent revoke continuation, fresh inventory after revocation, same-run deferral, fingerprint rejection, platform reset and stale-response handling. No browser clicks, render snapshots or production changes.
- Updated the old promotion authorization test to seed a pre-existing operation through the actual repository rather than rely on newly forbidden promotion admission. Its existing 403 replay assertion remains, and a separate 409 contract assertion was added. The four cases in that existing DB-backed file were collected, but not executed: its autouse fixtures require the protected isolated MariaDB runner. They must be run by the central regression; no passing result is claimed for that file. The new self-contained tests use in-memory SQLite and HTTP fakes, not the Dev database.
- Results: backend 13 passed (`pytest --noconftest` for the new file), frontend 4 passed (one Vitest file), frontend typecheck passed and targeted Trunk passed. SQLAlchemy emitted two existing mapper warnings. No full suite, NAS write, external service, merge or release.

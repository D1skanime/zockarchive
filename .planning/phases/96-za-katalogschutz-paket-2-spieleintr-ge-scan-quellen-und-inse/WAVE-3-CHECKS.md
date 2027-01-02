# Wave 3 checks

Stand: 979655b6c. Earlier collection attempts were incomplete; the continuation below records the successful admitted M3U collection and retry.

- The earlier run at 979655b6c observed an unspecified InnoDB wait after the source-lock entry marker; it did not establish which transactions or lock object caused that wait. It is not evidence of a specific source-lock wait.
- Quick 270102-7of, `python3 backend/tools/za_catalog_source_uat.py`: passed on the isolated MariaDB fixture. The scan connection and holder connection were joined to their InnoDB transactions and requested/held PRIMARY locks on the same `catalog_source_locks` logical identity digest. Overwrite: scan connection 9 / transaction 6294 waited for holder 8 / transaction 6295 on digest `3338abe1c9134e70632ec37c09dc4abd355db6990afad6b37bcb97e0ea505928`. Missing row: scan 11 / transaction 6381 waited for holder 8 / transaction 6382 on digest `f62012bfd5070fdc7d8e8f187e83fa1de61a097d6d353ea345aeaddd0f5d47b8`. After each holder commit the real scan reported `inventory_conflict_unresolved`; the corrected row and exactly one inserted row respectively remained. Synthetic single-file fixture; no physical-source or collection coverage. Resources removed and source unchanged.
- `python3 backend/tools/za_catalog_source_uat.py --collection`: not passed; `inventory_review_required` occurred before the race. The artificial Game Boy directory's stat identity was obtained but no corresponding race was observed.
- Quick 270102-7sf identified that the original collection fixture used the Genesis platform slug for `.gb` files. With the actual GB slug, the separate `--inventory` probe completed through the normal inventory service without review cases and admitted three individual flat `.gb` candidates. With an existing parent collection and actual directory stat identity, the real scan stopped before the source lock with `inventory_historical_conflict`, preserving the existing overlap protection. The missing-parent race did not reach the barrier before its deadline; no lock wait or after-state was established, and that timed case was not rerun. No classification or conflict protection was bypassed.
- Targeted Trunk checks and Python compilation: passed. Full independent RQ source, real collection race, and rollback/retry within this reusable fixture remain open. No browser or full suite.
- `$KI_HOME/bin/ki-storybook-check za --base main --job 270102-22d4 --wave 3`: Storybook vollständig.

## Bausteine und Storybook

nichts Sichtbares: Backend tooling only; no stories to inspect.

## Continuation evidence

- Stand dfb30d307: `python3 backend/tools/za_catalog_source_uat.py --inventory`, `--collection`, and `--collection-rollback` passed. The real inventory admitted one fully referenced synthetic M3U group; both actual RQ races observed the matching lock owner/waiter and physical directory identity. Rollback preserved the entry and scan completed.
- Stand 1bc7e3fdd: `python3 backend/tools/za_catalog_source_uat.py --retry` passed with a naturally produced checkpoint and two real RQ workers; provider response is synthetic.
- Fixture uses only isolated resources and blocked external DNS; no resources retained. Exact events, safe instructions and scoped limitations are in 96-UAT-HANDOFF.md. Targeted Trunk and compilation passed.
- Storybook recount after continuation: `ki-storybook-check za --base main --job 270102-22d4 --wave 3`, vollständig; backend only.

## Final physical assertion check

At b71ee3fda, `python3 backend/tools/za_catalog_source_uat.py --collection` passed both current explicit physical assertions and exact lock-wait observation. `--collection-rollback` first exited 1 after the before event without retained raw detail; cause unknown. One targeted rerun passed with the lock wait, completed scan and unchanged physical identity and values. Quick 270102-8ii, d84393902, records this and adds value-free failure categories; no claim about the first failure cause.

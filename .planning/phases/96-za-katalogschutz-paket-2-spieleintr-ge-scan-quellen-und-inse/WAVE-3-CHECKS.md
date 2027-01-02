# Wave 3 checks

Stand: 979655b6c. Plan 03 remains incomplete; see 96-UAT-HANDOFF.md.

- `python3 backend/tools/za_catalog_source_uat.py`: isolated real RQ quick scan, concurrent correction and missing-row insertion. Both observed a database lock wait, reported a conflict after commit and preserved the fixture source files. Exactly one inserted row remained. Isolated resources cleaned up. Synthetic single-file fixture; not collection or physical-source coverage.
- `python3 backend/tools/za_catalog_source_uat.py --collection`: not passed; `inventory_review_required` occurred before the race. The artificial Game Boy directory's stat identity was obtained but no corresponding race was observed.
- Targeted Trunk checks and Python compilation: passed. Full independent RQ source, real collection race, and rollback/retry within this reusable fixture remain open. No browser or full suite.
- `$KI_HOME/bin/ki-storybook-check za --base main --job 270102-22d4 --wave 3`: Storybook vollständig.

## Bausteine und Storybook

nichts Sichtbares: Backend tooling only; no stories to inspect.

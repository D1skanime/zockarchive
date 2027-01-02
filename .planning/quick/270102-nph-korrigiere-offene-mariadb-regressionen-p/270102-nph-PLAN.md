---
phase: quick-270102-nph
plan: 01
status: planned
---
# Fix post-UAT MariaDB regression findings

- Inspect preserved failure traces and classify product defects, obsolete test fixtures and timeout outliers.
- Correct source fencing and affected fixtures without weakening guards, preserving isolation and transaction lock order. Update domain documentation if behavior or transaction contracts change.
- Run only failed cases and directly affected tests on the isolated MariaDB profile; retain already passed evidence. Do not rerun the full suite or the deadline outlier.
- Record results and commit code, tests and GSD artifacts on the job branch.

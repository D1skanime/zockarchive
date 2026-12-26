---
quick_id: 261226-tighten-title-anchor
status: complete
job_id: 261224-3ae8
---

# Tightened learned title anchors

## Outcome

Learned title anchors now accept an exact token or a conservative, nonleading
single edit on a token of at least four characters. Adjacent internal character
transpositions remain supported, preserving the accepted `Dibalo` to `Diablo`
correction, while `Mario` to `Wario` cannot become an identity anchor.

The existing direct anchor contract now covers that cross-title rejection. No
region, edition, serial, provider, query-variant, or source-context policy was
changed.

## Verification

- Scoped `trunk check --no-fix` passed for the changed learning module and
  direct contract.
- The isolated Phase-34 MariaDB run executed the direct contract: 4 passed,
  with a real XML report and clean temporary-resource cleanup.

The project-specific ZA browser rule assigns browser UAT to the human, so no
browser automation was started. No full suite, external provider, database or
NAS mutation, deployment, release, tag, merge, or push ran.

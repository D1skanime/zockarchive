---
quick_id: 261226-ss-import-cycle-repair
status: complete
job_id: 261224-3ae8
---

# ScreenScraper import-cycle repair

## Outcome

`ss_media` no longer eagerly imports the metadata mapper that already imports
media extraction. Internal matcher and handler consumers use the responsible
mapping module directly. The legacy media-module exports remain available by
lazy resolution after media extraction has initialized, so collection order no
longer creates a partially initialized `SSAgeRating` import.

## Verification

- Scoped `trunk check --no-fix` passed for the three affected modules.
- Isolated Phase-34 MariaDB collection of the ScreenScraper and manifest test
  modules collected 167 tests and produced `backend.xml`.
- The same isolated module selection executed 167 passed. The real XML report
  was produced, and cleanup plus source-immutability checks passed.

No frontend test or complete regression was rerun. No skip, synthetic XML,
database reset, media or NAS mutation, Docker/Portainer deployment, release,
or tag action ran.

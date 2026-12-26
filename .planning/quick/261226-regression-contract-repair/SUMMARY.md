---
quick_id: 261226-regression-contract-repair
status: complete
job_id: 261224-3ae8
---

# Regression contract repair

## Outcome

Updated the settings-locale integrity baselines for the reviewed five catalog
boundary strings in every supported locale. The test still hashes every key and
every non-brand value.

Updated direct test contracts for the accepted provider and scanner boundaries:
IGDB external Steam references do not overwrite an explicit Steam selection,
and ScreenScraper lookup fixtures now model the scanner's explicit game-root
and file-path relationship. The automatic-media fixture includes the published
MIME fact required by the animation policy.

The focused media contract exposed that a missing owned asset escaped the
documented fail-closed animation probe. `StorageResolutionError` is now handled
alongside decode and OS errors, preserving deterministic ordinary selection.

## Verification

- `npm test -- src/v2/config/project-locales.test.ts`: 21 passed.
- Isolated Phase-34 harness ran only the three reported backend modules: 143
  passed; cleanup and source-immutability checks passed.
- Scoped `trunk check --no-fix` passed for all changed product and test files.

No full suite, browser/UAT harness, external provider, database, media, NAS,
Docker/Portainer, deployment, merge, push, release, or tag action ran.

---
quick_id: 261226-accepted-uat-contract-tests
status: complete
job_id: 261224-3ae8
---

# Accepted UAT contract tests

## Outcome

Added direct backend contracts for two accepted safeguards that were not yet
isolated by the existing learning-transfer and QUICK-provider tests:

- Community generation IDs and nullable lifecycle markers sort
  deterministically, and any lifecycle version change alters the cache token.
- A Game Boy source folder admits only its direct cartridge member, while a
  direct Game Boy archive retains its established ScreenScraper eligibility.

The tests call selection and evidence functions directly. They do not use
browser rendering, mouse or click simulation, external providers, NAS files,
or runtime Dev data.

## Verification

- `trunk check --no-fix` passed for both new modules and the directly related
  learned-query and QUICK-provider test modules.
- The disposable token-bound Phase-34 MariaDB harness ran only those four
  modules: `10 passed, 3 warnings`. Cleanup and source-immutability checks
  passed.

## Documentation

No product documentation changed because this task adds regression contracts
only and does not alter a product interface or workflow. No Team4S component,
primitive, CSS, or Storybook story was in scope for this ZA backend task.

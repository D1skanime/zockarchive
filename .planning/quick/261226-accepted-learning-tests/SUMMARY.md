---
quick_id: 261226-accepted-learning-tests
status: complete
job_id: 261224-3ae8
---

# Accepted learning-transfer tests

## Outcome

Added direct backend logic tests for the accepted transferable regional-marker
grammar. They cover unseen Europe, USA, and World contexts, preserve edition,
serial, and sequel tokens, and show that removal of active evidence leaves no
learned transformation.

Added provider-orchestration tests for newly discovered open QUICK scans. They
verify the bounded original and learned query order through IGDB, MobyGames,
ScreenScraper, and LaunchBox without querying external services.

One existing resolver test exposed an overly strict exact-token identity-anchor
guard. The minimal correction accepts a near-identical title token for ordinary
typo corrections while retaining the multi-anchor context requirement, so a
shared regional/local suffix still cannot establish a different game identity.

## Verification

- `trunk check --no-fix` passed for the two new tests, the directly affected
  learning repository test, and the corrected feature helper.
- The disposable, token-bound MariaDB/Redis Phase-34 harness ran only the two
  new files and `test_learning_repository.py`: 17 passed.
- Harness cleanup completed with no remaining containers, volumes, or network;
  its source-unchanged check passed.

## Documentation

`docs/BACKEND_ARCHITECTURE.md` now distinguishes strict spelling-near title
anchors from shared local suffixes. No Team4S component, primitive, CSS, or
Storybook story was in scope for this ZA backend-only task.

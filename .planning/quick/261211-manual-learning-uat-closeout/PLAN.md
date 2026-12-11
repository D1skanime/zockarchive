---
quick_id: 261211-manual-learning-uat-closeout
title: Close the manual metadata-learning UAT scope
status: complete
---

# Close the manual metadata-learning UAT scope

1. Keep the human-approved scope boundary: no scanner/identification integration
   in this quick task.  Record that it is a separate follow-up plan while
   retaining the existing manual-learning implementation and UAT state.
2. Make the manual search ranker evaluate the original ROM source context,
   rather than an operator-edited provider query, and distinguish insufficient
   confirmed evidence from genuine ambiguity in every locale.
3. Return all locally matching LaunchBox fixture candidates through the normal
   provider search interface so the retained UAT environment has a stable,
   comparable two-candidate case.  Verify with focused static/type/build
   checks only; do not create tests or run a test suite before UAT.

## Acceptance criteria

- Edited provider search text never bypasses original filename, platform,
  sequel, edition, serial, region, or language signals used by manual learning.
- A one-class or otherwise untrained model explains that evidence is
  insufficient rather than claiming multiple confirmations.
- The normal local LaunchBox search lists both retained comparable fixture
  candidates without an UAT-only product-code branch.
- Scanner integration is explicitly deferred and not claimed as delivered.

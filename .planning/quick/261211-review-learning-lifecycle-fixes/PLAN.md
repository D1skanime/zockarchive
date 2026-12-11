---
id: 261211-review-learning-lifecycle-fixes
status: complete
---

# Repair learning lifecycle review findings

1. Restore the static owned-media row lock helper and the compatibility import
   for normalized catalog paths after the database-handler decomposition.
2. Make exact learned-link comparison use a common provider-ID representation.
3. Run focused static checks only, document the result and commit the repair.

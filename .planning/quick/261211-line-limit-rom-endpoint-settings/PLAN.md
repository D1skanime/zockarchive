---
id: 261211-line-limit-rom-endpoint-settings
status: in_progress
---

# Repair ROM endpoint and metadata settings line limits

1. Extract the metadata-learning settings surface and reusable provider group
   without changing link revocation or provider status behaviour.
2. Decompose the ROM endpoint by route responsibility while retaining its
   public router, permissions, metadata lifecycle and provider-ID behaviour.
3. Verify all touched production modules meet the 450-line limit with the
   allowed lint/typecheck/build checks. Do not add or run tests before UAT.

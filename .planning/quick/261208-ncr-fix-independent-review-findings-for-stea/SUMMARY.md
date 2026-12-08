---
quick_id: 261208-ncr
status: complete
---

# Summary

- SteamGridDB selections now preserve the complete existing classic-match
  payload whenever a native `sgdb_id` is selected, including no-cover results.
- Successful SteamGridDB ID lookups now include the provider game name, keeping
  the existing search response schema serializable.
- The local LaunchBox image mirror now enumerates `Banner`, which the existing
  provider-media projection offers only as an optional Hero candidate.
- Updated the backend architecture documentation for the local and remote
  LaunchBox Banner path.

## Verification

- Scoped Trunk check passed.
- Frontend typecheck and production build passed.
- No tests or test suites were added or run before live UAT.

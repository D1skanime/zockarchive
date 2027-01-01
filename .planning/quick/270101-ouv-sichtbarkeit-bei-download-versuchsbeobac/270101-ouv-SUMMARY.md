---
status: complete
---

# Download attempt visibility

The observation and finish routes now load the owner-scoped order and enforce the existing ROM visibility rule before invoking their mutating handlers. Previously observation returned attempt data without this visibility check, while finish performed it only after its independently committed mutation. Claim and entry dismissal already check first; transfer observations use the corresponding transfer visibility loader.

The loaders check order ownership, then apply the shared catalog and user permission masking as 404. Both handlers also constrain their locked attempt lookup by owner. The handler's `begin_session` owns its write transaction, separate from the endpoint's visibility check. The added precheck does not introduce atomic visibility fencing: a concurrent permission or catalog change between transactions remains outside its guarantee. The catalog correction guards remain closed; later packages must provide the required transactional fencing before those guards can open.

Verification: an isolated in-memory AST execution with stubbed visibility and handlers confirmed that rejected visibility prevents both mutations, and that a permitted request invokes each handler with the caller's owner ID. This probe does not exercise a real database or prove concurrent isolation. `trunk check backend/endpoints/download_transfers.py` passed. No new persistent tests or real data were used. No architecture update was needed because the existing order visibility contract and API shape are unchanged.

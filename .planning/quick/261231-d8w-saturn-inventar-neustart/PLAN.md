---
quick: 261231-d8w
status: complete
---
# Resume inventory after revoked decisions

1. Read the real Saturn mapping's inventory admission state without writes and identify the specific 409 source.
2. Exclude capabilities already invalidated by decision watermark, mapping binding, revision or classifier from the concurrent active-run count; preserve valid-run limit, persistent row quota and all authority and freshness checks.
3. Exercise the actual admission logic in an isolated database with stale and valid runs, document the cause and preserve prior UAT, then commit and request only the open Dev review flow.

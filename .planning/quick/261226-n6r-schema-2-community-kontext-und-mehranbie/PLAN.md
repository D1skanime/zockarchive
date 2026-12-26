---
quick_id: 261226-n6r
status: complete
---

# Quick task: Repair Schema-2 context matching and multi-provider references

## Cause

The accepted Schema-2 package can retain the complete decorated source name in
`original_context.title`. The scan path parses that name into protected facts,
while the Community path previously normalized the packed title literally.
Matching therefore failed before any provider-ID lookup. In addition, the exact
Community projection treated different provider IDs for one catalog identity as
game ambiguity instead of retaining them as provider-qualified targets.

## Task

1. Parse compatible legacy packed context titles into the same protected facts
   as the scan path, while rejecting any explicit protected-fact conflict.
2. Emit the same structured context for new operator exports.
3. Preserve one exact target per provider when all active Community evidence
   proves one catalog identity; retain ambiguity for conflicting identities or
   conflicting IDs in one provider namespace.

## Verification

- Focused compilation, Scoped Trunk, whitespace validation, and static source
  inspection only.
- No tests, provider calls, scans, database changes, NAS access, or media
  writes before the Root-led UAT repeat.

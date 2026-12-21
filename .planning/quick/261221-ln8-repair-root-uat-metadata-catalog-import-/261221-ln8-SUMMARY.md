---
status: complete
---
# Quick Task 261221-ln8 Summary

The metadata catalog operator section now has a distinct localized title,
separate manifest and JSONL input labels, visible import errors, terminal-state
polling cleanup, and a visible disabled-curation state. When curation is
enabled, it uses the existing library picker for exactly one ROM and keeps
private draft fields visible with their export eligibility.

The API now exposes the curation deployment state and per-field draft preview.
No field receives inferred provenance or rights: each title or localized
description needs an operator-supplied provenance value and explicit rights
confirmation. Local export downloads `manifest.json` and every referenced
JSONL shard, which is the same V1 selection set consumed by import.

Verification passed: backend compilation, locale parity/sorting, scoped Trunk,
frontend typecheck, frontend production build, and whitespace validation. No
tests or browser automation ran before Root UAT.

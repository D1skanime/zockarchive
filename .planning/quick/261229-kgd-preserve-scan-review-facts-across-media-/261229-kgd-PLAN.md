---
phase: quick
plan: 261229-kgd
wave: 1
depends_on: []
---

# Preserve review facts across completion reloads

Keep bounded decision facts with the context-local identification completion and transfer them to the matching persisted ROM immediately before recording, including media reloads and fallback completion. Do not transfer between different ROM identities. Preserve existing fallback and outbox contracts.

Extend the existing isolated technical approach to run the regular media continuation, canonical checkpoint, outbox insertion and case projection with synthetic data and no live providers or Dev/NAS access. Run scoped static checks and frontend typecheck/build; no tests, test suites or live scans. Root performs browser acceptance.

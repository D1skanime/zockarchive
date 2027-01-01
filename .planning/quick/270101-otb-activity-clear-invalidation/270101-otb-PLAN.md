---
phase: quick
plan: 270101-otb
type: execute
---

# Activity clear invalidation

When a cleared activity references a ROM that is no longer public, broadcast an
identity-free invalidation instead of suppressing the clear. The client reloads
its authorized activity projection. Keep ordinary clear events unchanged.
Document the socket contract and verify both paths with isolated probes and
targeted static checks. Do not add persistent tests or change closed guards.

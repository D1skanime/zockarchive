---
id: 261208-l9f
title: Fix AppLayout test lint component declarations
status: complete
date: 2026-12-08
---

# Fix AppLayout test lint component declarations

## Implementation

- Converted the two local test doubles to plain Vue options objects.
- Preserved the direct injected background-provider and decoded-layer lifecycle
  assertions without modifying production code.

## Verification

- Targeted Trunk lint check for `AppLayout.test.ts` passed.
- No test suite was run and no tests were weakened.

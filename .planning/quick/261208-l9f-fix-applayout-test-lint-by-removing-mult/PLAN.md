---
id: 261208-l9f
title: Fix AppLayout test lint component declarations
status: complete
---

# Fix AppLayout test lint component declarations

## Scope

Resolve the two new `vue/one-component-per-file` findings in the accepted
AppLayout background lifecycle test without changing product code or reducing
the test's direct provider coverage.

## Steps

1. Replace the two local `defineComponent` test doubles with equivalent plain
   Vue options objects so the test keeps its provider and layer assertions.
2. Run the targeted lint check only, then record the result and commit the
   test and planning artifacts.
